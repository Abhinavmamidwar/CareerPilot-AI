"""Playwright browser autofill helper with human-in-the-loop review."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


FIELD_RULES = [
    ("first_name", ["first name", "firstname", "given name"]),
    ("last_name", ["last name", "lastname", "family name", "surname"]),
    ("name", ["full name", "your name", "candidate name", "name"]),
    ("email", ["email", "e-mail"]),
    ("phone", ["phone", "mobile", "contact number", "telephone"]),
    ("location", ["location", "city", "address", "current city"]),
    ("linkedin", ["linkedin"]),
    ("github", ["github"]),
    ("college", ["college", "university", "institution", "school"]),
    ("degree", ["degree", "qualification", "course"]),
    ("graduation_year", ["graduation", "passing year", "batch", "year of passing"]),
]


def _profile_field_map(profile: Dict) -> Dict[str, str]:
    personal = profile.get("personal", {})
    full_name = personal.get("full_name", "").strip()
    parts = full_name.split()
    first_name = parts[0] if parts else ""
    last_name = parts[-1] if len(parts) > 1 else ""
    edu = (profile.get("education") or [{}])[0]
    return {
        "first_name": first_name,
        "last_name": last_name,
        "name": full_name,
        "email": personal.get("email", ""),
        "phone": personal.get("phone", ""),
        "location": personal.get("location", ""),
        "linkedin": personal.get("linkedin", ""),
        "github": personal.get("github", ""),
        "college": edu.get("institution", ""),
        "degree": edu.get("degree", ""),
        "graduation_year": str(edu.get("graduation_year", "")),
    }


def launch_and_autofill(url: str, profile: Dict, resume_path: str | Path | None = None) -> List[str]:
    """
    Open a career portal in a visible Chromium browser, populate common fields,
    and keep the browser open for human review & manual submission.
    """
    from playwright.sync_api import sync_playwright

    log_file = Path(__file__).resolve().parent.parent / "output" / "autofill_log.txt"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    filled_log: List[str] = []

    def log(msg: str) -> None:
        filled_log.append(msg)
        log_file.write_text("\n".join(filled_log), encoding="utf-8")

    values = _profile_field_map(profile)
    log(f"Opening Chromium for: {url}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, args=["--start-maximized"])
        context = browser.new_context(no_viewport=True)
        page = context.new_page()
        page.bring_to_front()
        page.goto(url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(3500)
        log("Page loaded. Scanning form fields...")

        # If on a Workday / portal job description page, try clicking Apply first
        try:
            apply_btn = page.locator("a:has-text('Apply'), button:has-text('Apply')").first
            if apply_btn.is_visible(timeout=2000):
                log("Detected 'Apply' button on job page — click or sign in if prompted.")
        except Exception:
            pass

        inputs = page.locator("input:not([type='hidden']):not([type='submit']):not([type='button']), textarea")
        count = inputs.count()
        for idx in range(count):
            el = inputs.nth(idx)
            input_type = (el.get_attribute("type") or "text").lower()
            if input_type == "file" and resume_path and Path(resume_path).exists():
                try:
                    el.set_input_files(str(resume_path))
                    log(f"Uploaded resume: {Path(resume_path).name}")
                except Exception:
                    pass
                continue

            attrs = " ".join(
                filter(
                    None,
                    [
                        el.get_attribute("name"),
                        el.get_attribute("id"),
                        el.get_attribute("placeholder"),
                        el.get_attribute("aria-label"),
                        el.get_attribute("data-automation-id"),
                    ],
                )
            ).lower()

            for key, keywords in FIELD_RULES:
                if values.get(key) and any(kw in attrs for kw in keywords):
                    try:
                        if el.is_visible():
                            el.fill(values[key])
                            log(f"Filled {key}")
                    except Exception:
                        pass
                    break

        log("Browser is open for human review. Complete login/CAPTCHA/screening questions and submit manually.")
        try:
            page.wait_for_event("close", timeout=600000)
        except Exception:
            pass
        browser.close()

    return filled_log


def launch_autofill_background(url: str, profile_path: str | Path, resume_path: str | Path | None = None) -> int:
    """Launch Playwright autofill in a separate process so it never blocks Streamlit's event loop."""
    cmd = [
        sys.executable,
        "-m",
        "src.form_filler",
        "--url",
        url,
        "--profile",
        str(profile_path),
    ]
    if resume_path:
        cmd.extend(["--resume", str(resume_path)])
    proc = subprocess.Popen(cmd, cwd=str(Path(__file__).resolve().parent.parent))
    return proc.pid


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--resume", default="")
    args = parser.parse_args()

    with open(args.profile, "r", encoding="utf-8") as f:
        prof = json.load(f)
    logs = launch_and_autofill(args.url, prof, args.resume or None)
    for line in logs:
        print(line)
