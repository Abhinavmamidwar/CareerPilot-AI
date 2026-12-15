"""Multi-user profile storage and management."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PROFILES_DIR = DATA_DIR / "profiles"
LEGACY_PROFILE = DATA_DIR / "master_profile.json"


def sanitize_username(name: str) -> str:
    """Convert a display name into a safe filename slug."""
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip().lower()).strip("_")
    return slug or "default_user"


def ensure_default_profile() -> None:
    """Ensure profiles directory exists and migrate legacy master_profile.json if needed."""
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    default_file = PROFILES_DIR / "abhinav.json"
    if not any(PROFILES_DIR.glob("*.json")):
        if LEGACY_PROFILE.exists():
            default_file.write_text(LEGACY_PROFILE.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            default_file.write_text(json.dumps(blank_profile("Abhinav"), indent=2), encoding="utf-8")


def blank_profile(full_name: str = "New User") -> Dict:
    """Return a clean starter profile template for a new user."""
    return {
        "personal": {
            "full_name": full_name,
            "email": "",
            "phone": "",
            "location": "",
            "linkedin": "",
            "github": "",
            "portfolio": "",
        },
        "education": [
            {
                "degree": "",
                "institution": "",
                "location": "",
                "graduation_year": 2024,
                "cgpa_or_percentage": "",
                "coursework": [],
            }
        ],
        "summary_templates": {
            "Manual QA Tester": "",
            "API Tester": "",
            "SQL Developer": "",
            "Automation Tester": "",
            "Data Analyst": "",
            "Software Engineer": "",
            "Technical Support": "",
        },
        "skills": {
            "Testing & QA": [],
            "Automation & Programming": [],
            "Databases": [],
            "Tools & Platforms": [],
        },
        "experience_and_training": [],
        "projects": [],
        "certifications": [],
    }


def list_users(profiles_dir: Path = PROFILES_DIR) -> List[str]:
    """Return sorted list of saved user profile IDs."""
    if profiles_dir == PROFILES_DIR:
        ensure_default_profile()
    profiles_dir.mkdir(parents=True, exist_ok=True)
    return sorted(p.stem for p in profiles_dir.glob("*.json"))


def load_user_profile(username: str, profiles_dir: Path = PROFILES_DIR) -> Dict:
    """Load a user's profile JSON by username."""
    if profiles_dir == PROFILES_DIR:
        ensure_default_profile()
    path = profiles_dir / f"{sanitize_username(username)}.json"
    if not path.exists():
        raise FileNotFoundError(f"User profile '{username}' not found.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_user_profile(username: str, data: Dict, profiles_dir: Path = PROFILES_DIR) -> Path:
    """Save a user's profile JSON to disk (and SQLite when using default directory)."""
    profiles_dir.mkdir(parents=True, exist_ok=True)
    slug = sanitize_username(username)
    path = profiles_dir / f"{slug}.json"
    serialized = json.dumps(data, indent=2)
    path.write_text(serialized, encoding="utf-8")
    if profiles_dir == PROFILES_DIR:
        from src.tracker import ApplicationTracker

        ApplicationTracker().save_user_to_db(slug, serialized)
    return path


def create_user(display_name: str, profiles_dir: Path = PROFILES_DIR) -> str:
    """Create a new user profile and return its username slug."""
    slug = sanitize_username(display_name)
    path = profiles_dir / f"{slug}.json"
    if not path.exists():
        save_user_profile(slug, blank_profile(display_name.strip() or slug), profiles_dir=profiles_dir)
    return slug
