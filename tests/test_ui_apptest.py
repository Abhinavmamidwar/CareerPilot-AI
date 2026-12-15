"""Streamlit AppTest UI integration tests across every page."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _logged_in_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["logged_in"] = True
    at.session_state["active_user"] = "abhinav"
    at.run()
    assert len(at.exception) == 0, f"Initial Home exception: {at.exception}"
    return at


def test_ui_home_and_navigation():
    at = _logged_in_app()
    for nav_idx in range(5):
        at.button[nav_idx].click().run()
        assert len(at.exception) == 0, f"Exception on nav {nav_idx}: {at.exception}"


def test_ui_create_resume_and_user_workspace_flow():
    at = _logged_in_app()
    # Navigate to Create Resume (index 2)
    at.button[2].click().run()
    assert len(at.exception) == 0

    # Enter JD in the main JD text area
    jd_area = [ta for ta in at.text_area if "Job Link" in ta.label][0]
    jd_area.set_value(
        "Job Title: QA Engineer\nCompany: TestCorp\n"
        "Skills: Manual Testing, SQL, Postman, Python, Selenium\n"
        "2024 batch Electrical Engineering."
    ).run()

    # Click Create Tailored Resume
    create_btn = [b for b in at.button if "Create Tailored Resume" in b.label][0]
    create_btn.click().run()
    assert len(at.exception) == 0, f"Create Resume exception: {at.exception}"

    # Click Update Preview & Re-Generate Printing Formats
    upd_btn = [b for b in at.button if "Update Preview" in b.label][0]
    upd_btn.click().run()
    assert len(at.exception) == 0, f"Update Preview exception: {at.exception}"

    # Click Show the Review
    show_btns = [b for b in at.button if "Show the Review" in b.label]
    if show_btns:
        show_btns[0].click().run()
        assert len(at.exception) == 0, f"Show Review exception: {at.exception}"

    # Click Draft Tailored Cover Letter
    cl_btn = [b for b in at.button if "Draft Tailored Cover Letter" in b.label][0]
    cl_btn.click().run()
    assert len(at.exception) == 0, f"Cover Letter exception: {at.exception}"
