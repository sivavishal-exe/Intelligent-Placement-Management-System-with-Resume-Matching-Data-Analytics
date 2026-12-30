"""Supabase Postgres backend adapter with JWKS verification and automatic SQLite fallback."""
from __future__ import annotations

import os
from typing import Any

import jwt
import pandas as pd
from dotenv import load_dotenv
from supabase import Client, create_client

from utils.database import (
    PlacementDB,
    compute_analytics_summary,
    default_seed_drives,
    default_seed_students,
    filter_eligible_students,
    hash_password,
    normalize_bulk_students,
    verify_password,
)
from utils.postgres_db import PostgresPlacementDB, is_usable_database_url


def _is_usable_key(value: str | None) -> bool:
    if not value:
        return False
    stripped = value.strip()
    if not stripped or "•" in stripped or stripped.startswith("your_"):
        return False
    return stripped.isascii()


def _read_setting(name: str) -> str:
    val = os.getenv(name, "").strip()
    if val:
        return val
    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        pass
    return ""


def load_supabase_config() -> dict[str, str]:
    """Load Supabase environment variables from .env, OS env, or Streamlit secrets."""
    load_dotenv(override=False)
    url = _read_setting("SUPABASE_URL")
    pub_key = _read_setting("SUPABASE_PUBLISHABLE_KEY") or _read_setting("SUPABASE_ANON_KEY")
    sec_key = _read_setting("SUPABASE_SECRET_KEY") or _read_setting("SUPABASE_SERVICE_ROLE_KEY")
    jwks_url = _read_setting("SUPABASE_JWKS_URL") or (
        f"{url.rstrip('/')}/auth/v1/.well-known/jwks.json" if url else ""
    )
    return {
        "url": url,
        "publishable_key": pub_key,
        "secret_key": sec_key,
        "jwks_url": jwks_url,
        "database_url": _read_setting("DATABASE_URL"),
        "direct_url": _read_setting("DIRECT_URL"),
    }


def verify_supabase_jwt(token: str, jwks_url: str) -> dict[str, Any]:
    """Verify a Supabase Auth JWT using the project's JWKS endpoint."""
    jwk_client = jwt.PyJWKClient(jwks_url)
    signing_key = jwk_client.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256", "ES256"],
        options={"verify_aud": False},
    )


class SupabasePlacementDB:
    """Supabase PostgREST storage matching the PlacementDB interface."""

    def __init__(self, url: str, key: str, jwks_url: str = "", client: Client | None = None):
        self.url = url
        self.jwks_url = jwks_url
        self.client: Client = client if client is not None else create_client(url, key)
        self._verify_schema()
        self._seed_defaults_if_empty()

    def _verify_schema(self) -> None:
        for tbl in ("users", "drives", "students", "applications"):
            self.client.table(tbl).select("id").limit(1).execute()

    def _seed_defaults_if_empty(self) -> None:
        if not self.client.table("drives").select("id").limit(1).execute().data:
            self.client.table("drives").insert(default_seed_drives()).execute()
        if not self.client.table("students").select("id").limit(1).execute().data:
            self.client.table("students").insert(default_seed_students()).execute()

    # ------------------------------------------------------------------
    # AUTH / USERS
    # ------------------------------------------------------------------
    def has_admin(self) -> bool:
        res = self.client.table("users").select("id").eq("role", "admin").limit(1).execute()
        return bool(res.data)

    def register_user(
        self,
        username: str,
        full_name: str,
        password: str,
        role: str = "student",
        department: str = "CSE",
        cgpa: float = 7.5,
    ) -> dict:
        username = username.strip()
        full_name = full_name.strip()
        if len(username) < 3:
            raise ValueError("Username must be at least 3 characters.")
        if not full_name:
            raise ValueError("Full name is required.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")
        if role not in ("student", "admin"):
            raise ValueError("Invalid role.")

        existing = self.client.table("users").select("id").ilike("username", username).limit(1).execute()
        if existing.data:
            raise ValueError("Username already exists.")

        payload = {
            "username": username,
            "full_name": full_name,
            "role": role,
            "password_hash": hash_password(password),
            "department": department.strip() or "CSE",
            "cgpa": float(cgpa),
        }
        res = self.client.table("users").insert(payload).execute()
        row = res.data[0]
        return {
            "id": row["id"],
            "username": row["username"],
            "full_name": row["full_name"],
            "role": row["role"],
            "department": row["department"],
            "cgpa": row["cgpa"],
        }

    def authenticate_user(self, username: str, password: str) -> dict | None:
        res = (
            self.client.table("users")
            .select("id,username,full_name,role,password_hash,department,cgpa")
            .ilike("username", username.strip())
            .limit(1)
            .execute()
        )
        if not res.data:
            return None
        row = res.data[0]
        if not verify_password(password, row["password_hash"]):
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "full_name": row["full_name"],
            "role": row["role"],
            "department": row["department"],
            "cgpa": row["cgpa"],
        }

    # ------------------------------------------------------------------
    # DRIVES CRUD
    # ------------------------------------------------------------------
    def list_drives(self, status: str | None = None) -> list[dict]:
        q = self.client.table("drives").select("*")
        if status in ("Open", "Closed"):
            q = q.eq("status", status)
        return q.order("id", desc=True).execute().data or []

    def add_drive(
        self,
        company: str,
        role: str,
        package_lpa: float,
        min_cgpa: float,
        max_backlogs: int,
        department_eligibility: str,
        deadline: str,
        jd_text: str,
        created_by: str = "officer",
    ) -> int:
        if not company.strip() or not role.strip() or not jd_text.strip():
            raise ValueError("Company, role, and job description are required.")
        payload = {
            "company": company.strip(),
            "role": role.strip(),
            "package_lpa": max(0.0, float(package_lpa)),
            "min_cgpa": max(0.0, min(10.0, float(min_cgpa))),
            "max_backlogs": max(0, int(max_backlogs)),
            "department_eligibility": department_eligibility.strip() or "All",
            "deadline": deadline.strip() or "2027-03-31",
            "jd_text": jd_text.strip(),
            "created_by": created_by.strip() or "officer",
        }
        res = self.client.table("drives").insert(payload).execute()
        return int(res.data[0]["id"])

    def update_drive_status(self, drive_id: int, status: str) -> None:
        if status not in ("Open", "Closed"):
            raise ValueError("Drive status must be Open or Closed.")
        self.client.table("drives").update({"status": status}).eq("id", int(drive_id)).execute()

    def delete_drive(self, drive_id: int) -> None:
        self.client.table("drives").delete().eq("id", int(drive_id)).execute()

    # ------------------------------------------------------------------
    # STUDENTS CRUD
    # ------------------------------------------------------------------
    def list_students(self, department: str | None = None) -> list[dict]:
        q = self.client.table("students").select("*")
        if department and department != "All":
            q = q.eq("department", department)
        return q.order("roll_no").execute().data or []

    def add_student(
        self,
        roll_no: str,
        name: str,
        email: str,
        department: str,
        cgpa: float,
        backlogs: int,
        skills_count: int,
        certifications: int,
        projects: int,
        internships: int,
        placed: bool = False,
        placed_company: str = "",
        package_lpa: float = 0.0,
    ) -> int:
        if not roll_no.strip() or not name.strip():
            raise ValueError("Roll number and student name are required.")
        dup = self.client.table("students").select("id").eq("roll_no", roll_no.strip()).limit(1).execute()
        if dup.data:
            raise ValueError("A student with this roll number already exists.")
        payload = {
            "roll_no": roll_no.strip(),
            "name": name.strip(),
            "email": email.strip(),
            "department": department.strip() or "CSE",
            "cgpa": max(0.0, min(10.0, float(cgpa))),
            "backlogs": max(0, int(backlogs)),
            "skills_count": max(0, int(skills_count)),
            "certifications": max(0, int(certifications)),
            "projects": max(0, int(projects)),
            "internships": max(0, int(internships)),
            "placed": 1 if placed else 0,
            "placed_company": placed_company.strip() if placed else "",
            "package_lpa": max(0.0, float(package_lpa)) if placed else 0.0,
        }
        res = self.client.table("students").insert(payload).execute()
        return int(res.data[0]["id"])

    def update_student_placement(
        self, student_id: int, placed: bool, placed_company: str = "", package_lpa: float = 0.0
    ) -> None:
        self.client.table("students").update({
            "placed": 1 if placed else 0,
            "placed_company": placed_company.strip() if placed else "",
            "package_lpa": max(0.0, float(package_lpa)) if placed else 0.0,
        }).eq("id", int(student_id)).execute()

    def delete_student(self, student_id: int) -> None:
        self.client.table("students").delete().eq("id", int(student_id)).execute()

    def bulk_upsert_students(self, df: pd.DataFrame) -> dict[str, int]:
        rows, skipped = normalize_bulk_students(df)
        existing_rolls = {
            r["roll_no"] for r in (self.client.table("students").select("roll_no").execute().data or [])
        }
        inserted = sum(1 for r in rows if r["roll_no"] not in existing_rolls)
        updated = len(rows) - inserted
        if rows:
            self.client.table("students").upsert(rows, on_conflict="roll_no").execute()
        return {"inserted": inserted, "updated": updated, "skipped": skipped}

    # ------------------------------------------------------------------
    # APPLICATIONS
    # ------------------------------------------------------------------
    def save_screening_results(
        self, drive_id: int, results: list[dict], min_ats: int = 50, min_match: int = 60
    ) -> int:
        if not results:
            return 0
        drive = self.client.table("drives").select("id").eq("id", int(drive_id)).limit(1).execute()
        if not drive.data:
            raise ValueError("Selected job drive does not exist.")
        rows = []
        for r in results:
            match_score = float(r.get("match_score", 0))
            ats_score = float(r.get("ats_score", 0))
            status = "Shortlisted" if (match_score >= min_match and ats_score >= min_ats) else "Applied"
            rows.append({
                "drive_id": int(drive_id),
                "candidate_name": str(r.get("name", "Candidate")),
                "filename": str(r.get("filename", "")),
                "match_score": match_score,
                "ats_score": ats_score,
                "skill_score": float(r.get("skill_score", 0)),
                "sim": float(r.get("sim", 0)),
                "matched_skills": ", ".join(r.get("matched_skills", [])),
                "missing_skills": ", ".join(r.get("missing_skills", [])),
                "status": status,
            })
        self.client.table("applications").insert(rows).execute()
        return len(rows)

    def list_applications(self, drive_id: int | None = None) -> list[dict]:
        q = self.client.table("applications").select("*")
        if drive_id is not None:
            q = q.eq("drive_id", int(drive_id))
        apps = q.order("id", desc=True).execute().data or []
        drives = {d["id"]: d for d in self.list_drives()}
        for app in apps:
            drv = drives.get(app.get("drive_id"), {})
            app["company"] = drv.get("company", "Drive")
            app["role"] = drv.get("role", "")
        if drive_id is not None:
            apps.sort(key=lambda a: (float(a.get("match_score", 0)), int(a.get("id", 0))), reverse=True)
        return apps

    def update_application_status(self, app_id: int, status: str) -> None:
        if status not in ("Applied", "Shortlisted", "Interview", "Selected", "Rejected"):
            raise ValueError("Invalid application status.")
        self.client.table("applications").update({"status": status}).eq("id", int(app_id)).execute()

    # ------------------------------------------------------------------
    # ANALYTICS & TRAINING DATA
    # ------------------------------------------------------------------
    def get_analytics_summary(self, min_cgpa_eligible: float = 6.5, max_backlogs_eligible: int = 0) -> dict:
        students = self.list_students()
        drives = self.list_drives()
        apps = self.client.table("applications").select("*").execute().data or []
        return compute_analytics_summary(
            students, drives, apps,
            min_cgpa_eligible=min_cgpa_eligible,
            max_backlogs_eligible=max_backlogs_eligible,
        )

    def get_eligible_students_for_drive(self, drive_id: int, include_placed: bool = False) -> list[dict]:
        drv_res = self.client.table("drives").select("*").eq("id", int(drive_id)).limit(1).execute()
        if not drv_res.data:
            return []
        students = self.list_students()
        return filter_eligible_students(drv_res.data[0], students, include_placed=include_placed)

    def get_training_dataframe(self) -> pd.DataFrame:
        rows = self.list_students()
        cols = ["cgpa", "skills_count", "certifications", "projects", "internships", "backlogs", "placed"]
        if not rows:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame(rows)[cols]


def get_active_database() -> tuple[PlacementDB | SupabasePlacementDB | PostgresPlacementDB, dict[str, str]]:
    """Return Supabase Postgres (via REST secret key or direct DATABASE_URL) when ready, else SQLite PlacementDB."""
    cfg = load_supabase_config()
    url = cfg["url"]
    sec_key = cfg["secret_key"]
    pub_key = cfg["publishable_key"]
    jwks_url = cfg["jwks_url"]
    db_url = cfg.get("database_url", "")
    direct_url = cfg.get("direct_url", "")
    pg_dsn = direct_url if is_usable_database_url(direct_url) else db_url

    if is_usable_database_url(pg_dsn):
        try:
            pg_db = PostgresPlacementDB(pg_dsn)
            return pg_db, {
                "backend": "supabase",
                "mode": "postgres",
                "supabase_url": url,
                "reason": "Connected directly to Supabase PostgreSQL via DATABASE_URL.",
            }
        except Exception as exc:
            if not _is_usable_key(sec_key):
                return PlacementDB(), {
                    "backend": "sqlite_fallback",
                    "supabase_url": url,
                    "reason": (
                        f"Direct Postgres connection failed ({exc}). "
                        "Check your password (percent-encode special characters) or use the Supabase Session Pooler URI. "
                        "Using local SQLite fallback until resolved."
                    ),
                }

    if not url:
        return PlacementDB(), {"backend": "sqlite", "reason": "SUPABASE_URL / DATABASE_URL not configured."}

    if not _is_usable_key(sec_key):
        return PlacementDB(), {
            "backend": "sqlite_fallback",
            "supabase_url": url,
            "reason": (
                "Supabase is configured, waiting for your Postgres password in DATABASE_URL "
                "(or unmasked SUPABASE_SECRET_KEY) in .env. Using local SQLite fallback until then."
            ),
        }

    try:
        db = SupabasePlacementDB(url=url, key=sec_key, jwks_url=jwks_url)
        return db, {"backend": "supabase", "mode": "rest", "supabase_url": url, "reason": "Connected to Supabase Postgres."}
    except Exception as exc:
        key_note = "publishable key ready" if _is_usable_key(pub_key) else "check keys"
        return PlacementDB(), {
            "backend": "sqlite_fallback",
            "supabase_url": url,
            "reason": (
                f"Supabase not ready ({key_note}): {exc}. "
                "Ensure supabase_schema.sql has been executed in Supabase SQL Editor. "
                "Using local SQLite fallback."
            ),
        }
