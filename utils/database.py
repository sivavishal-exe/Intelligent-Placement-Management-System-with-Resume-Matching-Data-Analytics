"""SQLite database layer for ResumeIQ placement management, drives, and analytics."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager

import pandas as pd

DEFAULT_DB_PATH = os.path.join("data", "resumeiq.db")
_PBKDF2_ITERATIONS = 120_000


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2 hash in constant time."""
    try:
        scheme, iter_s, salt, expected = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iter_s)
        ).hex()
        return hmac.compare_digest(digest, expected)
    except Exception:
        return False


def default_seed_drives() -> list[dict]:
    """Return initial sample drives used to seed an empty database."""
    from utils.jd_presets import JD_PRESETS

    return [
        {
            "company": "Infosys AI Labs",
            "role": "Senior Machine Learning Engineer",
            "package_lpa": 12.5,
            "min_cgpa": 7.5,
            "max_backlogs": 0,
            "department_eligibility": "CSE, AIML, IT",
            "deadline": "2027-02-15",
            "jd_text": JD_PRESETS["Senior Machine Learning Engineer"],
            "status": "Open",
        },
        {
            "company": "TCS Digital",
            "role": "Full-Stack Software Engineer",
            "package_lpa": 7.5,
            "min_cgpa": 6.5,
            "max_backlogs": 0,
            "department_eligibility": "All",
            "deadline": "2027-02-20",
            "jd_text": JD_PRESETS["Full-Stack Software Engineer"],
            "status": "Open",
        },
        {
            "company": "Deloitte Analytics",
            "role": "Data Analyst (Campus Fresher)",
            "package_lpa": 8.5,
            "min_cgpa": 7.0,
            "max_backlogs": 0,
            "department_eligibility": "CSE, AIML, IT, ECE",
            "deadline": "2027-02-28",
            "jd_text": JD_PRESETS["Data Analyst (Campus Fresher)"],
            "status": "Open",
        },
        {
            "company": "Zoho Corp",
            "role": "Backend Python Developer",
            "package_lpa": 9.0,
            "min_cgpa": 6.5,
            "max_backlogs": 1,
            "department_eligibility": "CSE, AIML, IT",
            "deadline": "2027-03-05",
            "jd_text": JD_PRESETS["Backend Python Developer"],
            "status": "Open",
        },
    ]


def default_seed_students() -> list[dict]:
    """Return initial sample student placement records for empty databases."""
    raw = [
        ("23AI001", "Aarav Sharma", "aarav@campus.edu", "AIML", 8.9, 0, 12, 3, 4, 2, 1, "Infosys AI Labs", 12.5),
        ("23AI002", "Diya Nair", "diya@campus.edu", "AIML", 8.4, 0, 10, 2, 3, 1, 1, "Deloitte Analytics", 8.5),
        ("23AI003", "Rohan Verma", "rohan@campus.edu", "AIML", 7.1, 1, 6, 1, 2, 0, 0, "", 0.0),
        ("23AI004", "Sneha Iyer", "sneha@campus.edu", "AIML", 9.1, 0, 13, 3, 4, 2, 1, "Infosys AI Labs", 12.5),
        ("23AI005", "Karan Patel", "karan@campus.edu", "AIML", 6.2, 2, 4, 0, 1, 0, 0, "", 0.0),
        ("23CS001", "Ananya Rao", "ananya@campus.edu", "CSE", 8.7, 0, 11, 2, 3, 1, 1, "Zoho Corp", 9.0),
        ("23CS002", "Vikram Singh", "vikram@campus.edu", "CSE", 7.9, 0, 9, 2, 3, 1, 1, "TCS Digital", 7.5),
        ("23CS003", "Meera Menon", "meera@campus.edu", "CSE", 6.8, 0, 7, 1, 2, 0, 0, "", 0.0),
        ("23CS004", "Arjun Reddy", "arjun@campus.edu", "CSE", 8.3, 0, 10, 2, 4, 1, 1, "Zoho Corp", 9.0),
        ("23CS005", "Priya Das", "priya@campus.edu", "CSE", 5.9, 2, 4, 0, 1, 0, 0, "", 0.0),
        ("23IT001", "Nikhil Joshi", "nikhil@campus.edu", "IT", 8.1, 0, 9, 2, 3, 1, 1, "TCS Digital", 7.5),
        ("23IT002", "Kavya Gupta", "kavya@campus.edu", "IT", 7.6, 0, 8, 1, 2, 1, 1, "Deloitte Analytics", 8.5),
        ("23IT003", "Siddharth Roy", "sid@campus.edu", "IT", 6.9, 1, 5, 1, 2, 0, 0, "", 0.0),
        ("23IT004", "Pooja Kulkarni", "pooja@campus.edu", "IT", 8.6, 0, 11, 2, 3, 2, 1, "Infosys AI Labs", 12.5),
        ("23EC001", "Aditya Krishnan", "aditya@campus.edu", "ECE", 8.2, 0, 8, 2, 3, 1, 1, "Deloitte Analytics", 8.5),
        ("23EC002", "Neha Bansal", "neha@campus.edu", "ECE", 7.3, 0, 6, 1, 2, 0, 0, "", 0.0),
        ("23EC003", "Rahul Mishra", "rahul@campus.edu", "ECE", 6.4, 1, 5, 0, 1, 0, 0, "", 0.0),
        ("23EC004", "Tanvi Hegde", "tanvi@campus.edu", "ECE", 7.8, 0, 9, 2, 2, 1, 1, "TCS Digital", 7.5),
        ("23ME001", "Suresh Babu", "suresh@campus.edu", "MECH", 7.4, 0, 5, 1, 2, 0, 0, "", 0.0),
        ("23ME002", "Divya Pillai", "divya@campus.edu", "MECH", 8.0, 0, 7, 1, 2, 1, 1, "TCS Digital", 7.5),
    ]
    keys = (
        "roll_no", "name", "email", "department", "cgpa", "backlogs",
        "skills_count", "certifications", "projects", "internships",
        "placed", "placed_company", "package_lpa",
    )
    return [dict(zip(keys, row)) for row in raw]


def compute_analytics_summary(
    students: list[dict],
    drives: list[dict],
    apps: list[dict],
    min_cgpa_eligible: float = 6.5,
    max_backlogs_eligible: int = 0,
) -> dict:
    """Compute department, company, package, and funnel analytics from record lists."""
    total_students = len(students)
    eligible_students = sum(
        1 for s in students
        if float(s["cgpa"]) >= min_cgpa_eligible and int(s["backlogs"]) <= max_backlogs_eligible
    )
    placed_rows = [s for s in students if int(s["placed"]) == 1]
    placed_count = len(placed_rows)
    unplaced_count = total_students - placed_count
    placement_pct = round(100 * placed_count / total_students, 1) if total_students else 0.0
    packages = [float(s["package_lpa"]) for s in placed_rows if float(s["package_lpa"]) > 0]
    avg_package = round(sum(packages) / len(packages), 2) if packages else 0.0
    max_package = round(max(packages), 2) if packages else 0.0

    dept_map: dict[str, dict] = {}
    for s in students:
        d = s["department"]
        entry = dept_map.setdefault(d, {"department": d, "total": 0, "placed": 0, "packages": []})
        entry["total"] += 1
        if int(s["placed"]) == 1:
            entry["placed"] += 1
            if float(s["package_lpa"]) > 0:
                entry["packages"].append(float(s["package_lpa"]))
    dept_stats = [
        {
            "department": d,
            "total": v["total"],
            "placed": v["placed"],
            "unplaced": v["total"] - v["placed"],
            "placement_pct": round(100 * v["placed"] / v["total"], 1) if v["total"] else 0.0,
            "avg_package": round(sum(v["packages"]) / len(v["packages"]), 2) if v["packages"] else 0.0,
        }
        for d, v in sorted(dept_map.items())
    ]

    comp_map: dict[str, dict] = {}
    for s in placed_rows:
        comp = s.get("placed_company") or "Other"
        entry = comp_map.setdefault(comp, {"company": comp, "hires": 0, "packages": []})
        entry["hires"] += 1
        if float(s["package_lpa"]) > 0:
            entry["packages"].append(float(s["package_lpa"]))
    company_stats = sorted(
        [
            {
                "company": c,
                "hires": v["hires"],
                "avg_package": round(sum(v["packages"]) / len(v["packages"]), 2) if v["packages"] else 0.0,
            }
            for c, v in comp_map.items()
        ],
        key=lambda x: (x["hires"], x["avg_package"]),
        reverse=True,
    )

    status_counts: dict[str, int] = {
        s: 0 for s in ("Applied", "Shortlisted", "Interview", "Selected", "Rejected")
    }
    for app in apps:
        st_val = app.get("status", "Applied")
        if st_val in status_counts:
            status_counts[st_val] += 1

    return {
        "total_students": total_students,
        "eligible_students": eligible_students,
        "placed_count": placed_count,
        "unplaced_count": unplaced_count,
        "placement_pct": placement_pct,
        "avg_package": avg_package,
        "max_package": max_package,
        "packages": packages,
        "status_counts": status_counts,
        "open_drives": sum(1 for d in drives if d.get("status") == "Open"),
        "total_drives": len(drives),
        "total_applications": len(apps),
        "dept_stats": dept_stats,
        "company_stats": company_stats,
    }


def filter_eligible_students(
    drive: dict, students: list[dict], include_placed: bool = False
) -> list[dict]:
    """Filter students qualifying for a drive based on CGPA, backlogs, and department."""
    dept_raw = (drive.get("department_eligibility") or "All").strip()
    allowed_depts = {d.strip().upper() for d in dept_raw.split(",") if d.strip()}
    allow_all = "ALL" in allowed_depts or not allowed_depts

    eligible = []
    for s in students:
        if not include_placed and int(s["placed"]) == 1:
            continue
        if float(s["cgpa"]) < float(drive["min_cgpa"]):
            continue
        if int(s["backlogs"]) > int(drive["max_backlogs"]):
            continue
        if not allow_all and str(s["department"]).strip().upper() not in allowed_depts:
            continue
        eligible.append(s)
    return sorted(eligible, key=lambda x: (float(x["cgpa"]), int(x["skills_count"])), reverse=True)


def normalize_bulk_students(df: pd.DataFrame) -> tuple[list[dict], int]:
    """Validate and coerce student DataFrame rows for bulk upsert."""
    required = ["roll_no", "name", "email", "department", "cgpa"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required CSV columns: {missing}")

    cleaned = df.copy()
    if len(cleaned) == 0:
        raise ValueError("Uploaded CSV contains no student rows.")

    defaults = {
        "backlogs": 0,
        "skills_count": 6,
        "certifications": 1,
        "projects": 2,
        "internships": 0,
        "placed": 0,
        "placed_company": "",
        "package_lpa": 0.0,
    }
    for col, val in defaults.items():
        if col not in cleaned.columns:
            cleaned[col] = val

    cleaned["cgpa"] = pd.to_numeric(cleaned["cgpa"], errors="coerce")
    for num_col in ("backlogs", "skills_count", "certifications", "projects", "internships", "placed", "package_lpa"):
        cleaned[num_col] = pd.to_numeric(cleaned[num_col], errors="coerce").fillna(defaults[num_col])

    rows: list[dict] = []
    skipped = 0
    for _, row in cleaned.iterrows():
        roll_no = "" if pd.isna(row["roll_no"]) else str(row["roll_no"]).strip()
        name = "" if pd.isna(row["name"]) else str(row["name"]).strip()
        if not roll_no or not name or pd.isna(row["cgpa"]):
            skipped += 1
            continue
        email = "" if pd.isna(row["email"]) else str(row["email"]).strip()
        dept = "CSE" if pd.isna(row["department"]) or not str(row["department"]).strip() else str(row["department"]).strip()
        placed = 1 if int(row["placed"]) != 0 else 0
        company = "" if pd.isna(row["placed_company"]) or not placed else str(row["placed_company"]).strip()
        rows.append({
            "roll_no": roll_no,
            "name": name,
            "email": email,
            "department": dept,
            "cgpa": max(0.0, min(10.0, float(row["cgpa"]))),
            "backlogs": max(0, int(row["backlogs"])),
            "skills_count": max(0, int(row["skills_count"])),
            "certifications": max(0, int(row["certifications"])),
            "projects": max(0, int(row["projects"])),
            "internships": max(0, int(row["internships"])),
            "placed": placed,
            "placed_company": company,
            "package_lpa": max(0.0, float(row["package_lpa"])) if placed else 0.0,
        })
    return rows, skipped


class PlacementDB:
    """Parameterized SQLite storage for users, drives, student placements, and applications."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        parent = os.path.dirname(db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._init_schema()
        self._seed_defaults_if_empty()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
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
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('student', 'admin')),
                    password_hash TEXT NOT NULL,
                    department TEXT DEFAULT 'CSE',
                    cgpa REAL DEFAULT 7.5,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS drives (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    package_lpa REAL NOT NULL DEFAULT 6.0,
                    min_cgpa REAL NOT NULL DEFAULT 6.5,
                    max_backlogs INTEGER NOT NULL DEFAULT 0,
                    department_eligibility TEXT NOT NULL DEFAULT 'All',
                    deadline TEXT NOT NULL DEFAULT '2026-12-31',
                    jd_text TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Closed')),
                    created_by TEXT NOT NULL DEFAULT 'system',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    roll_no TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    department TEXT NOT NULL,
                    cgpa REAL NOT NULL,
                    backlogs INTEGER NOT NULL DEFAULT 0,
                    skills_count INTEGER NOT NULL DEFAULT 6,
                    certifications INTEGER NOT NULL DEFAULT 1,
                    projects INTEGER NOT NULL DEFAULT 2,
                    internships INTEGER NOT NULL DEFAULT 0,
                    placed INTEGER NOT NULL DEFAULT 0 CHECK (placed IN (0, 1)),
                    placed_company TEXT DEFAULT '',
                    package_lpa REAL NOT NULL DEFAULT 0.0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drive_id INTEGER NOT NULL REFERENCES drives(id) ON DELETE CASCADE,
                    candidate_name TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    match_score REAL NOT NULL,
                    ats_score REAL NOT NULL,
                    skill_score REAL NOT NULL,
                    sim REAL NOT NULL,
                    matched_skills TEXT NOT NULL DEFAULT '',
                    missing_skills TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Applied'
                        CHECK (status IN ('Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected')),
                    screened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def _seed_defaults_if_empty(self) -> None:
        with self._connect() as conn:
            drive_count = conn.execute("SELECT COUNT(*) FROM drives").fetchone()[0]
            if drive_count == 0:
                conn.executemany(
                    """
                    INSERT INTO drives
                    (company, role, package_lpa, min_cgpa, max_backlogs, department_eligibility, deadline, jd_text, status)
                    VALUES (:company, :role, :package_lpa, :min_cgpa, :max_backlogs, :department_eligibility, :deadline, :jd_text, :status)
                    """,
                    default_seed_drives(),
                )

            student_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            if student_count == 0:
                conn.executemany(
                    """
                    INSERT INTO students
                    (roll_no, name, email, department, cgpa, backlogs, skills_count, certifications, projects, internships, placed, placed_company, package_lpa)
                    VALUES (:roll_no, :name, :email, :department, :cgpa, :backlogs, :skills_count, :certifications, :projects, :internships, :placed, :placed_company, :package_lpa)
                    """,
                    default_seed_students(),
                )

    # ------------------------------------------------------------------
    # AUTH / USERS (OPTIONAL LIGHTWEIGHT ROLE PORTAL)
    # ------------------------------------------------------------------
    def has_admin(self) -> bool:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0] > 0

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
            try:
                cur = conn.execute(
                    """
                    INSERT INTO users (username, full_name, role, password_hash, department, cgpa)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (username, full_name, role, pw_hash, department.strip() or "CSE", float(cgpa)),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("Username already exists.") from exc
            row = conn.execute(
                "SELECT id, username, full_name, role, department, cgpa FROM users WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def authenticate_user(self, username: str, password: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, username, full_name, role, password_hash, department, cgpa FROM users WHERE username = ?",
                (username.strip(),),
            ).fetchone()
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

    # ------------------------------------------------------------------
    # DRIVES CRUD
    # ------------------------------------------------------------------
    def list_drives(self, status: str | None = None) -> list[dict]:
        with self._connect() as conn:
            if status in ("Open", "Closed"):
                rows = conn.execute(
                    "SELECT * FROM drives WHERE status = ? ORDER BY id DESC", (status,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM drives ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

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
            cur = conn.execute(
                """
                INSERT INTO drives
                (company, role, package_lpa, min_cgpa, max_backlogs, department_eligibility, deadline, jd_text, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            return int(cur.lastrowid)

    def update_drive_status(self, drive_id: int, status: str) -> None:
        if status not in ("Open", "Closed"):
            raise ValueError("Drive status must be Open or Closed.")
        with self._connect() as conn:
            conn.execute("UPDATE drives SET status = ? WHERE id = ?", (status, int(drive_id)))

    def delete_drive(self, drive_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM drives WHERE id = ?", (int(drive_id),))

    # ------------------------------------------------------------------
    # STUDENTS CRUD
    # ------------------------------------------------------------------
    def list_students(self, department: str | None = None) -> list[dict]:
        with self._connect() as conn:
            if department and department != "All":
                rows = conn.execute(
                    "SELECT * FROM students WHERE department = ? ORDER BY roll_no", (department,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM students ORDER BY roll_no").fetchall()
            return [dict(r) for r in rows]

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
            try:
                cur = conn.execute(
                    """
                    INSERT INTO students
                    (roll_no, name, email, department, cgpa, backlogs, skills_count, certifications, projects, internships, placed, placed_company, package_lpa)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            except sqlite3.IntegrityError as exc:
                raise ValueError("A student with this roll number already exists.") from exc
            return int(cur.lastrowid)

    def update_student_placement(
        self, student_id: int, placed: bool, placed_company: str = "", package_lpa: float = 0.0
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE students
                SET placed = ?, placed_company = ?, package_lpa = ?
                WHERE id = ?
                """,
                (
                    1 if placed else 0,
                    placed_company.strip() if placed else "",
                    max(0.0, float(package_lpa)) if placed else 0.0,
                    int(student_id),
                ),
            )

    def delete_student(self, student_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM students WHERE id = ?", (int(student_id),))

    # ------------------------------------------------------------------
    # SCREENING APPLICATIONS
    # ------------------------------------------------------------------
    def save_screening_results(
        self, drive_id: int, results: list[dict], min_ats: int = 50, min_match: int = 60
    ) -> int:
        if not results:
            return 0
        with self._connect() as conn:
            drive = conn.execute("SELECT id FROM drives WHERE id = ?", (int(drive_id),)).fetchone()
            if drive is None:
                raise ValueError("Selected job drive does not exist.")
            rows = []
            for r in results:
                match_score = float(r.get("match_score", 0))
                ats_score = float(r.get("ats_score", 0))
                status = "Shortlisted" if (match_score >= min_match and ats_score >= min_ats) else "Applied"
                rows.append((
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
                ))
            conn.executemany(
                """
                INSERT INTO applications
                (drive_id, candidate_name, filename, match_score, ats_score, skill_score, sim, matched_skills, missing_skills, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            return len(rows)

    def list_applications(self, drive_id: int | None = None) -> list[dict]:
        with self._connect() as conn:
            base = """
                SELECT a.*, d.company, d.role
                FROM applications a
                JOIN drives d ON d.id = a.drive_id
            """
            if drive_id is not None:
                rows = conn.execute(
                    base + " WHERE a.drive_id = ? ORDER BY a.match_score DESC, a.id DESC",
                    (int(drive_id),),
                ).fetchall()
            else:
                rows = conn.execute(base + " ORDER BY a.id DESC").fetchall()
            return [dict(r) for r in rows]

    def update_application_status(self, app_id: int, status: str) -> None:
        if status not in ("Applied", "Shortlisted", "Interview", "Selected", "Rejected"):
            raise ValueError("Invalid application status.")
        with self._connect() as conn:
            conn.execute("UPDATE applications SET status = ? WHERE id = ?", (status, int(app_id)))

    # ------------------------------------------------------------------
    # DYNAMIC ANALYTICS
    # ------------------------------------------------------------------
    def get_analytics_summary(self, min_cgpa_eligible: float = 6.5, max_backlogs_eligible: int = 0) -> dict:
        with self._connect() as conn:
            students = [dict(r) for r in conn.execute("SELECT * FROM students").fetchall()]
            drives = [dict(r) for r in conn.execute("SELECT * FROM drives").fetchall()]
            apps = [dict(r) for r in conn.execute("SELECT * FROM applications").fetchall()]
        return compute_analytics_summary(
            students, drives, apps,
            min_cgpa_eligible=min_cgpa_eligible,
            max_backlogs_eligible=max_backlogs_eligible,
        )

    def get_eligible_students_for_drive(self, drive_id: int, include_placed: bool = False) -> list[dict]:
        """Return students matching drive min_cgpa, max_backlogs, and department eligibility."""
        with self._connect() as conn:
            drive = conn.execute("SELECT * FROM drives WHERE id = ?", (int(drive_id),)).fetchone()
            if drive is None:
                return []
            students = [dict(r) for r in conn.execute("SELECT * FROM students").fetchall()]
        return filter_eligible_students(dict(drive), students, include_placed=include_placed)

    def bulk_upsert_students(self, df: pd.DataFrame) -> dict[str, int]:
        """Validate and bulk insert/update student placement records from a DataFrame."""
        rows, skipped = normalize_bulk_students(df)
        inserted = 0
        updated = 0
        with self._connect() as conn:
            existing_rolls = {
                r[0] for r in conn.execute("SELECT roll_no FROM students").fetchall()
            }
            for item in rows:
                conn.execute(
                    """
                    INSERT INTO students
                    (roll_no, name, email, department, cgpa, backlogs, skills_count, certifications, projects, internships, placed, placed_company, package_lpa)
                    VALUES (:roll_no, :name, :email, :department, :cgpa, :backlogs, :skills_count, :certifications, :projects, :internships, :placed, :placed_company, :package_lpa)
                    ON CONFLICT(roll_no) DO UPDATE SET
                        name=excluded.name,
                        email=excluded.email,
                        department=excluded.department,
                        cgpa=excluded.cgpa,
                        backlogs=excluded.backlogs,
                        skills_count=excluded.skills_count,
                        certifications=excluded.certifications,
                        projects=excluded.projects,
                        internships=excluded.internships,
                        placed=excluded.placed,
                        placed_company=excluded.placed_company,
                        package_lpa=excluded.package_lpa
                    """,
                    item,
                )
                if item["roll_no"] in existing_rolls:
                    updated += 1
                else:
                    existing_rolls.add(item["roll_no"])
                    inserted += 1
        return {"inserted": inserted, "updated": updated, "skipped": skipped}

    def get_training_dataframe(self) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query(
                "SELECT cgpa, skills_count, certifications, projects, internships, backlogs, placed FROM students",
                conn,
            )
