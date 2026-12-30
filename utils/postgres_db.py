"""Direct PostgreSQL backend adapter (Supabase DATABASE_URL via psycopg2)."""
from __future__ import annotations

from contextlib import contextmanager
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor

from utils.database import (
    compute_analytics_summary,
    default_seed_drives,
    default_seed_students,
    filter_eligible_students,
    hash_password,
    normalize_bulk_students,
    verify_password,
)


def is_usable_database_url(url: str | None) -> bool:
    """Return True if url is a non-placeholder Postgres URI."""
    if not url:
        return False
    stripped = url.strip()
    if (
        not stripped
        or "[YOUR-DATABASE-PASSWORD]" in stripped
        or "[YOUR-PASSWORD]" in stripped
        or "YOUR-PASSWORD" in stripped
        or "•" in stripped
    ):
        return False
    parsed = urlparse(stripped)
    return parsed.scheme in ("postgresql", "postgres") and bool(parsed.hostname)


def sanitize_libpq_dsn(dsn: str) -> str:
    """Strip Prisma-only query parameters (e.g., pgbouncer=true) rejected by libpq."""
    parsed = urlparse(dsn.strip())
    if not parsed.query:
        return dsn.strip()
    filtered = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k.lower() != "pgbouncer"]
    return urlunparse(parsed._replace(query=urlencode(filtered)))


class PostgresPlacementDB:
    """Direct PostgreSQL storage matching the PlacementDB interface."""

    def __init__(self, dsn: str):
        self.dsn = sanitize_libpq_dsn(dsn)
        self._init_schema()
        self._seed_defaults_if_empty()

    @contextmanager
    def _connect(self):
        kwargs = {"cursor_factory": RealDictCursor, "connect_timeout": 8}
        if "sslmode=" not in self.dsn and "localhost" not in self.dsn and "127.0.0.1" not in self.dsn:
            kwargs["sslmode"] = "require"
        conn = psycopg2.connect(self.dsn, **kwargs)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS public.users (
                        id BIGSERIAL PRIMARY KEY,
                        username TEXT NOT NULL UNIQUE,
                        full_name TEXT NOT NULL,
                        role TEXT NOT NULL CHECK (role IN ('student', 'admin')),
                        password_hash TEXT NOT NULL,
                        department TEXT NOT NULL DEFAULT 'CSE',
                        cgpa DOUBLE PRECISION NOT NULL DEFAULT 7.5,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS public.drives (
                        id BIGSERIAL PRIMARY KEY,
                        company TEXT NOT NULL,
                        role TEXT NOT NULL,
                        package_lpa DOUBLE PRECISION NOT NULL DEFAULT 6.0,
                        min_cgpa DOUBLE PRECISION NOT NULL DEFAULT 6.5,
                        max_backlogs INTEGER NOT NULL DEFAULT 0,
                        department_eligibility TEXT NOT NULL DEFAULT 'All',
                        deadline TEXT NOT NULL DEFAULT '2027-03-31',
                        jd_text TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Closed')),
                        created_by TEXT NOT NULL DEFAULT 'system',
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS public.students (
                        id BIGSERIAL PRIMARY KEY,
                        roll_no TEXT NOT NULL UNIQUE,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL DEFAULT '',
                        department TEXT NOT NULL DEFAULT 'CSE',
                        cgpa DOUBLE PRECISION NOT NULL,
                        backlogs INTEGER NOT NULL DEFAULT 0,
                        skills_count INTEGER NOT NULL DEFAULT 6,
                        certifications INTEGER NOT NULL DEFAULT 1,
                        projects INTEGER NOT NULL DEFAULT 2,
                        internships INTEGER NOT NULL DEFAULT 0,
                        placed INTEGER NOT NULL DEFAULT 0 CHECK (placed IN (0, 1)),
                        placed_company TEXT NOT NULL DEFAULT '',
                        package_lpa DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS public.applications (
                        id BIGSERIAL PRIMARY KEY,
                        drive_id BIGINT NOT NULL REFERENCES public.drives(id) ON DELETE CASCADE,
                        candidate_name TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        match_score DOUBLE PRECISION NOT NULL,
                        ats_score DOUBLE PRECISION NOT NULL,
                        skill_score DOUBLE PRECISION NOT NULL,
                        sim DOUBLE PRECISION NOT NULL,
                        matched_skills TEXT NOT NULL DEFAULT '',
                        missing_skills TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'Applied'
                            CHECK (status IN ('Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected')),
                        screened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )

    def _seed_defaults_if_empty(self) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS c FROM public.drives")
                if cur.fetchone()["c"] == 0:
                    for d in default_seed_drives():
                        cur.execute(
                            """
                            INSERT INTO public.drives
                            (company, role, package_lpa, min_cgpa, max_backlogs, department_eligibility, deadline, jd_text, status)
                            VALUES (%(company)s, %(role)s, %(package_lpa)s, %(min_cgpa)s, %(max_backlogs)s, %(department_eligibility)s, %(deadline)s, %(jd_text)s, %(status)s)
                            """,
                            d,
                        )
                cur.execute("SELECT COUNT(*) AS c FROM public.students")
                if cur.fetchone()["c"] == 0:
                    for s in default_seed_students():
                        cur.execute(
                            """
                            INSERT INTO public.students
                            (roll_no, name, email, department, cgpa, backlogs, skills_count, certifications, projects, internships, placed, placed_company, package_lpa)
                            VALUES (%(roll_no)s, %(name)s, %(email)s, %(department)s, %(cgpa)s, %(backlogs)s, %(skills_count)s, %(certifications)s, %(projects)s, %(internships)s, %(placed)s, %(placed_company)s, %(package_lpa)s)
                            """,
                            s,
                        )

    def has_admin(self) -> bool:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS c FROM public.users WHERE role = 'admin'")
                return cur.fetchone()["c"] > 0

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

        pw_hash = hash_password(password)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM public.users WHERE LOWER(username) = LOWER(%s) LIMIT 1", (username,))
                if cur.fetchone() is not None:
                    raise ValueError("Username already exists.")
                cur.execute(
                    """
                    INSERT INTO public.users (username, full_name, role, password_hash, department, cgpa)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id, username, full_name, role, department, cgpa
                    """,
                    (username, full_name, role, pw_hash, department.strip() or "CSE", float(cgpa)),
                )
                return dict(cur.fetchone())

    def authenticate_user(self, username: str, password: str) -> dict | None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, username, full_name, role, password_hash, department, cgpa FROM public.users WHERE LOWER(username) = LOWER(%s) LIMIT 1",
                    (username.strip(),),
                )
                row = cur.fetchone()
        if row is None or not verify_password(password, row["password_hash"]):
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "full_name": row["full_name"],
            "role": row["role"],
            "department": row["department"],
            "cgpa": row["cgpa"],
        }

    def list_drives(self, status: str | None = None) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                if status in ("Open", "Closed"):
                    cur.execute("SELECT * FROM public.drives WHERE status = %s ORDER BY id DESC", (status,))
                else:
                    cur.execute("SELECT * FROM public.drives ORDER BY id DESC")
                return [dict(r) for r in cur.fetchall()]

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
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO public.drives
                    (company, role, package_lpa, min_cgpa, max_backlogs, department_eligibility, deadline, jd_text, created_by)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        company.strip(),
                        role.strip(),
                        max(0.0, float(package_lpa)),
                        max(0.0, min(10.0, float(min_cgpa))),
                        max(0, int(max_backlogs)),
                        department_eligibility.strip() or "All",
                        deadline.strip() or "2027-03-31",
                        jd_text.strip(),
                        created_by.strip() or "officer",
                    ),
                )
                return int(cur.fetchone()["id"])

    def update_drive_status(self, drive_id: int, status: str) -> None:
        if status not in ("Open", "Closed"):
            raise ValueError("Drive status must be Open or Closed.")
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE public.drives SET status = %s WHERE id = %s", (status, int(drive_id)))

    def delete_drive(self, drive_id: int) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM public.drives WHERE id = %s", (int(drive_id),))

    def list_students(self, department: str | None = None) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                if department and department != "All":
                    cur.execute("SELECT * FROM public.students WHERE department = %s ORDER BY roll_no", (department,))
                else:
                    cur.execute("SELECT * FROM public.students ORDER BY roll_no")
                return [dict(r) for r in cur.fetchall()]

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
        with self._connect() as conn:
            with conn.cursor() as cur:
                try:
                    cur.execute(
                        """
                        INSERT INTO public.students
                        (roll_no, name, email, department, cgpa, backlogs, skills_count, certifications, projects, internships, placed, placed_company, package_lpa)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            roll_no.strip(),
                            name.strip(),
                            email.strip(),
                            department.strip() or "CSE",
                            max(0.0, min(10.0, float(cgpa))),
                            max(0, int(backlogs)),
                            max(0, int(skills_count)),
                            max(0, int(certifications)),
                            max(0, int(projects)),
                            max(0, int(internships)),
                            1 if placed else 0,
                            placed_company.strip() if placed else "",
                            max(0.0, float(package_lpa)) if placed else 0.0,
                        ),
                    )
                    return int(cur.fetchone()["id"])
                except psycopg2.IntegrityError as exc:
                    raise ValueError("A student with this roll number already exists.") from exc

    def update_student_placement(
        self, student_id: int, placed: bool, placed_company: str = "", package_lpa: float = 0.0
    ) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE public.students SET placed = %s, placed_company = %s, package_lpa = %s WHERE id = %s",
                    (1 if placed else 0, placed_company.strip() if placed else "", max(0.0, float(package_lpa)) if placed else 0.0, int(student_id)),
                )

    def delete_student(self, student_id: int) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM public.students WHERE id = %s", (int(student_id),))

    def bulk_upsert_students(self, df: pd.DataFrame) -> dict[str, int]:
        rows, skipped = normalize_bulk_students(df)
        inserted = 0
        updated = 0
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT roll_no FROM public.students")
                existing_rolls = {r["roll_no"] for r in cur.fetchall()}
                for item in rows:
                    cur.execute(
                        """
                        INSERT INTO public.students
                        (roll_no, name, email, department, cgpa, backlogs, skills_count, certifications, projects, internships, placed, placed_company, package_lpa)
                        VALUES (%(roll_no)s, %(name)s, %(email)s, %(department)s, %(cgpa)s, %(backlogs)s, %(skills_count)s, %(certifications)s, %(projects)s, %(internships)s, %(placed)s, %(placed_company)s, %(package_lpa)s)
                        ON CONFLICT (roll_no) DO UPDATE SET
                            name=EXCLUDED.name,
                            email=EXCLUDED.email,
                            department=EXCLUDED.department,
                            cgpa=EXCLUDED.cgpa,
                            backlogs=EXCLUDED.backlogs,
                            skills_count=EXCLUDED.skills_count,
                            certifications=EXCLUDED.certifications,
                            projects=EXCLUDED.projects,
                            internships=EXCLUDED.internships,
                            placed=EXCLUDED.placed,
                            placed_company=EXCLUDED.placed_company,
                            package_lpa=EXCLUDED.package_lpa
                        """,
                        item,
                    )
                    if item["roll_no"] in existing_rolls:
                        updated += 1
                    else:
                        existing_rolls.add(item["roll_no"])
                        inserted += 1
        return {"inserted": inserted, "updated": updated, "skipped": skipped}

    def save_screening_results(
        self, drive_id: int, results: list[dict], min_ats: int = 50, min_match: int = 60
    ) -> int:
        if not results:
            return 0
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM public.drives WHERE id = %s LIMIT 1", (int(drive_id),))
                if cur.fetchone() is None:
                    raise ValueError("Selected job drive does not exist.")
                for r in results:
                    match_score = float(r.get("match_score", 0))
                    ats_score = float(r.get("ats_score", 0))
                    status = "Shortlisted" if (match_score >= min_match and ats_score >= min_ats) else "Applied"
                    cur.execute(
                        """
                        INSERT INTO public.applications
                        (drive_id, candidate_name, filename, match_score, ats_score, skill_score, sim, matched_skills, missing_skills, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            int(drive_id),
                            str(r.get("name", "Candidate")),
                            str(r.get("filename", "")),
                            match_score,
                            ats_score,
                            float(r.get("skill_score", 0)),
                            float(r.get("sim", 0)),
                            ", ".join(r.get("matched_skills", [])),
                            ", ".join(r.get("missing_skills", [])),
                            status,
                        ),
                    )
        return len(results)

    def list_applications(self, drive_id: int | None = None) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                base = """
                    SELECT a.*, d.company, d.role
                    FROM public.applications a
                    JOIN public.drives d ON d.id = a.drive_id
                """
                if drive_id is not None:
                    cur.execute(base + " WHERE a.drive_id = %s ORDER BY a.match_score DESC, a.id DESC", (int(drive_id),))
                else:
                    cur.execute(base + " ORDER BY a.id DESC")
                return [dict(r) for r in cur.fetchall()]

    def update_application_status(self, app_id: int, status: str) -> None:
        if status not in ("Applied", "Shortlisted", "Interview", "Selected", "Rejected"):
            raise ValueError("Invalid application status.")
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE public.applications SET status = %s WHERE id = %s", (status, int(app_id)))

    def get_analytics_summary(self, min_cgpa_eligible: float = 6.5, max_backlogs_eligible: int = 0) -> dict:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM public.students")
                students = [dict(r) for r in cur.fetchall()]
                cur.execute("SELECT * FROM public.drives")
                drives = [dict(r) for r in cur.fetchall()]
                cur.execute("SELECT * FROM public.applications")
                apps = [dict(r) for r in cur.fetchall()]
        return compute_analytics_summary(
            students, drives, apps,
            min_cgpa_eligible=min_cgpa_eligible,
            max_backlogs_eligible=max_backlogs_eligible,
        )

    def get_eligible_students_for_drive(self, drive_id: int, include_placed: bool = False) -> list[dict]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM public.drives WHERE id = %s LIMIT 1", (int(drive_id),))
                drive = cur.fetchone()
                if drive is None:
                    return []
                cur.execute("SELECT * FROM public.students")
                students = [dict(r) for r in cur.fetchall()]
        return filter_eligible_students(dict(drive), students, include_placed=include_placed)

    def get_training_dataframe(self) -> pd.DataFrame:
        rows = self.list_students()
        cols = ["cgpa", "skills_count", "certifications", "projects", "internships", "backlogs", "placed"]
        if not rows:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame(rows)[cols]
