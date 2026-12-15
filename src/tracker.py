"""SQLite-backed job application tracker with JD storage and interview prep."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "applications.db"


class ApplicationTracker:
    """Manage job applications, saved JDs, and interview prep in SQLite."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL DEFAULT 'abhinav',
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    job_url TEXT,
                    jd_text TEXT,
                    match_score INTEGER,
                    status TEXT NOT NULL DEFAULT 'Prepared',
                    docx_path TEXT,
                    pdf_path TEXT,
                    notes TEXT,
                    interview_prep TEXT,
                    applied_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    profile_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_settings (
                    user_id TEXT PRIMARY KEY,
                    ai_provider TEXT NOT NULL DEFAULT 'Google Gemini',
                    api_key TEXT NOT NULL DEFAULT '',
                    gemini_key TEXT NOT NULL DEFAULT '',
                    openai_key TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            # Migrate older databases safely if columns are missing
            existing_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(applications)").fetchall()
            }
            migrations = {
                "user_id": "TEXT NOT NULL DEFAULT 'abhinav'",
                "jd_text": "TEXT",
                "interview_prep": "TEXT",
            }
            for col, col_def in migrations.items():
                if col not in existing_cols:
                    conn.execute(f"ALTER TABLE applications ADD COLUMN {col} {col_def}")

            settings_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(user_settings)").fetchall()
            }
            for col in ("gemini_key", "openai_key"):
                if col not in settings_cols:
                    conn.execute(f"ALTER TABLE user_settings ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")

            users_cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()
            }
            if "password_hash" not in users_cols:
                conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT NOT NULL DEFAULT ''")
            if "display_name" not in users_cols:
                conn.execute("ALTER TABLE users ADD COLUMN display_name TEXT NOT NULL DEFAULT ''")

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def register_user_auth(self, user_id: str, display_name: str, password: str) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        pw_hash = self._hash_password(password)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, profile_json, updated_at, password_hash, display_name)
                VALUES (?, '{}', ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    display_name = excluded.display_name,
                    updated_at = excluded.updated_at
                """,
                (user_id, now, pw_hash, display_name),
            )

    def verify_user_auth(self, user_id: str, password: str) -> bool:
        if not password or not password.strip():
            return False
        with self._connect() as conn:
            row = conn.execute("SELECT password_hash FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if not row or not row["password_hash"]:
                # First-time password setup for legacy accounts
                self.register_user_auth(user_id, user_id, password)
                return True
            return row["password_hash"] == self._hash_password(password)

    def delete_application(self, app_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))

    def update_application_details(self, app_id: int, company: str, role: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE applications SET company = ?, role = ?, status = ? WHERE id = ?",
                (company, role, status, app_id),
            )

    def save_user_to_db(self, user_id: str, profile_json: str) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, profile_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    profile_json = excluded.profile_json,
                    updated_at = excluded.updated_at
                """,
                (user_id, profile_json, now),
            )

    def save_user_settings(
        self,
        user_id: str,
        ai_provider: str,
        api_key: str = "",
        gemini_key: Optional[str] = None,
        openai_key: Optional[str] = None,
    ) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        current = self.get_user_settings(user_id)
        g_key = gemini_key if gemini_key is not None else (api_key if ai_provider == "Google Gemini" else current["gemini_key"])
        o_key = openai_key if openai_key is not None else (api_key if ai_provider == "OpenAI ChatGPT" else current["openai_key"])
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_settings (user_id, ai_provider, api_key, gemini_key, openai_key, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    ai_provider = excluded.ai_provider,
                    api_key = excluded.api_key,
                    gemini_key = excluded.gemini_key,
                    openai_key = excluded.openai_key,
                    updated_at = excluded.updated_at
                """,
                (user_id, ai_provider, api_key, g_key, o_key, now),
            )

    def get_user_settings(self, user_id: str) -> Dict[str, str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT ai_provider, api_key, gemini_key, openai_key FROM user_settings WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if row:
                return {
                    "ai_provider": row["ai_provider"],
                    "api_key": row["api_key"],
                    "gemini_key": row["gemini_key"],
                    "openai_key": row["openai_key"],
                }
            return {"ai_provider": "Google Gemini", "api_key": "", "gemini_key": "", "openai_key": ""}

    def add_application(
        self,
        company: str,
        role: str,
        job_url: str = "",
        jd_text: str = "",
        match_score: int = 0,
        status: str = "Prepared",
        docx_path: str = "",
        pdf_path: str = "",
        notes: str = "",
        user_id: str = "abhinav",
        interview_prep: str = "",
    ) -> int:
        applied_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO applications
                (user_id, company, role, job_url, jd_text, match_score, status, docx_path, pdf_path, notes, interview_prep, applied_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    company,
                    role,
                    job_url,
                    jd_text,
                    match_score,
                    status,
                    docx_path,
                    pdf_path,
                    notes,
                    interview_prep,
                    applied_at,
                ),
            )
            return int(cur.lastrowid)

    def list_applications(
        self,
        status_filter: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[Dict]:
        query = "SELECT * FROM applications WHERE 1=1"
        params: List[object] = []
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        if status_filter and status_filter != "All":
            query += " AND status = ?"
            params.append(status_filter)
        query += " ORDER BY id DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_application(self, app_id: int) -> Optional[Dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
            return dict(row) if row else None

    def get_stats(self, user_id: Optional[str] = None) -> Dict[str, int]:
        apps = self.list_applications(user_id=user_id)
        return {
            "total": len(apps),
            "applied": sum(1 for a in apps if a["status"] == "Applied"),
            "interview": sum(1 for a in apps if a["status"] == "Interview"),
            "offer": sum(1 for a in apps if a["status"] == "Offer"),
        }

    def update_status(self, app_id: int, status: str, notes: Optional[str] = None) -> None:
        with self._connect() as conn:
            if notes is not None:
                conn.execute(
                    "UPDATE applications SET status = ?, notes = ? WHERE id = ?",
                    (status, notes, app_id),
                )
            else:
                conn.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))

    def save_interview_prep(self, app_id: int, prep_text: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE applications SET interview_prep = ? WHERE id = ?",
                (prep_text, app_id),
            )
