"""Comprehensive component-level unit tests for CareerPilot AI."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from docx import Document

from src.ats_analyzer import (
    analyze_ats_match,
    check_ats_rejection_risk,
    extract_text_from_resume_bytes,
    flatten_profile_skills,
)
from src.form_filler import _profile_field_map
from src.google_ai import (
    call_chatgpt,
    call_gemini,
    draft_cover_letter,
    verify_resume_offline,
)
from src.interview_prep import generate_interview_prep
from src.jd_extractor import extract_jd, fetch_text_from_url
from src.question_bank import build_jd_study_plan
from src.resume_customizer import customize_resume
from src.resume_exporter import (
    export_docx,
    export_pdf,
    get_pdf_page_count,
    render_resume_html_preview,
)
from src.tracker import ApplicationTracker
from src.user_manager import (
    create_user,
    list_users,
    load_user_profile,
    sanitize_username,
    save_user_profile,
)


@pytest.fixture
def base_profile() -> dict:
    return {
        "personal": {
            "full_name": "Abhinav Mamidwar",
            "email": "abhinav@example.com",
            "phone": "+91-7038797238",
            "location": "Pune, India",
            "linkedin": "https://linkedin.com/in/abhinav1042",
        },
        "education": [
            {
                "degree": "B.Tech Electrical Engineering",
                "institution": "DBATU",
                "location": "Maharashtra",
                "graduation_year": "2021 - 2024",
                "cgpa": "7.8 CGPA",
            }
        ],
        "summary_templates": {
            "Manual QA Tester": "QA graduate skilled in Manual Testing and SQL.",
            "API Tester": "QA graduate skilled in Postman and REST API.",
        },
        "skills": {
            "Testing": ["Manual Testing", "API Testing", "Postman"],
            "Programming": ["Python", "SQL"],
        },
        "experience_and_training": [
            {
                "title": "Data Analyst Intern",
                "organization": "PrepInsta",
                "duration": "2024",
                "role_tags": ["Manual QA Tester"],
                "bullets": ["Validated 500+ records using Python and SQL."],
            }
        ],
        "projects": [
            {
                "name": "OrangeHRM Testing",
                "role_tags": ["Manual QA Tester"],
                "tech_stack": ["Manual Testing", "SQL"],
                "bullets": ["Executed 50+ test cases."],
            }
        ],
        "certifications": ["Software Testing - QSpiders"],
    }


# 1. jd_extractor.py
def test_jd_extractor_url_validation_and_mocked_fetch():
    with pytest.raises(ValueError):
        fetch_text_from_url("not-a-url")

    mock_resp = MagicMock()
    mock_resp.text = (
        "<html><body><h1>QA Engineer</h1>"
        "<p>Required: Python, SQL, Postman, Manual Testing, REST API, JIRA, Selenium, 2024 batch, Electrical Engineering. "
        "Responsibilities: design and execute test cases and verify database records.</p></body></html>"
    )
    mock_resp.raise_for_status.return_value = None
    with patch("src.jd_extractor.requests.get", return_value=mock_resp):
        text = fetch_text_from_url("https://example.com/job")
    assert "QA Engineer" in text
    jd = extract_jd(text)
    assert "Python" in jd.skills
    assert jd.accepts_2024_grad is True
    assert jd.accepts_electrical_eng is True


# 2. ats_analyzer.py
def test_ats_analyzer_bytes_extraction_and_high_risk(base_profile, tmp_path):
    docx_p = tmp_path / "sample.docx"
    doc = Document()
    doc.add_paragraph("Abhinav | Python | SQL")
    doc.save(str(docx_p))
    extracted = extract_text_from_resume_bytes(docx_p.read_bytes(), "sample.docx")
    assert "Python" in extracted

    with pytest.raises(ValueError):
        extract_text_from_resume_bytes(b"abc", "resume.txt")

    assert "Postman" in flatten_profile_skills(base_profile)

    restrictive_jd = extract_jd("Senior Architect\nOnly CS/IT 2020 batch.\nRequired: Jenkins, Docker, Kubernetes, Java, C++")
    empty_profile = {"personal": {}, "skills": {}, "experience_and_training": [], "projects": [], "certifications": []}
    analysis = analyze_ats_match(restrictive_jd, empty_profile)
    report = check_ats_rejection_risk(restrictive_jd, analysis, empty_profile)
    assert report.risk_level == "High Risk"
    assert len(report.warnings) >= 2


# 3. resume_customizer.py
def test_resume_customizer_prioritizes_role(base_profile):
    jd = extract_jd("API Tester\nSkills: Postman, REST API, SQL")
    tailored = customize_resume(base_profile, jd, target_role="API Tester")
    assert tailored.target_role == "API Tester"
    assert "Postman" in tailored.summary
    assert tailored.skills["Testing"][0] in {"API Testing", "Postman"}


# 4. resume_exporter.py
def test_resume_exporter_custom_docx_template_and_a4_pdf(base_profile, tmp_path):
    tpl = tmp_path / "tpl.docx"
    d = Document()
    d.add_paragraph("{{FULL_NAME}}")
    d.add_paragraph("{{SUMMARY}}")
    d.save(str(tpl))

    jd = extract_jd("QA Engineer\nSkills: Python, SQL")
    tailored = customize_resume(base_profile, jd)
    tailored.section_order = ["skills", "projects", "education", "experience", "certifications", "summary"]
    tailored.custom_sections = [{"heading": "Languages", "items": ["English", "Hindi"]}]

    out_docx = export_docx(tailored, tmp_path / "out.docx", template_path=tpl)
    assert out_docx.exists()
    out_doc = Document(str(out_docx))
    assert "Abhinav Mamidwar" in out_doc.paragraphs[0].text

    out_pdf = export_pdf(
        tailored,
        tmp_path / "out_a4.pdf",
        design_options={"page_size": "A4", "accent_hex": "#ff9100", "font_preset": "Sans-Serif (Helvetica / Clean)"},
    )
    assert get_pdf_page_count(out_pdf) == 1

    html = render_resume_html_preview(tailored, design_options={"layout_mode": "Two-Column Modern", "show_role_subtitle": True})
    assert "LANGUAGES" in html
    assert "grid-template-columns" in html


# 5. tracker.py
def test_tracker_auth_settings_and_crud(tmp_path):
    t = ApplicationTracker(db_path=tmp_path / "db.sqlite")
    t.register_user_auth("alice", "Alice", "secret123")
    assert t.verify_user_auth("alice", "secret123") is True
    assert t.verify_user_auth("alice", "wrong") is False
    assert t.verify_user_auth("alice", "") is False

    t.save_user_settings("alice", "Google Gemini", "AIza-test")
    t.save_user_settings("alice", "OpenAI ChatGPT", "sk-test")
    s = t.get_user_settings("alice")
    assert s["gemini_key"] == "AIza-test"
    assert s["openai_key"] == "sk-test"

    app_id = t.add_application("Amazon", "QAE", jd_text="Python, SQL", user_id="alice")
    t.update_application_details(app_id, "Amazon India", "QAE 1", "Interview")
    row = t.get_application(app_id)
    assert row is not None and row["company"] == "Amazon India" and row["status"] == "Interview"
    t.delete_application(app_id)
    assert t.get_application(app_id) is None


# 6. user_manager.py
def test_user_manager_sanitize_and_missing(tmp_path):
    assert sanitize_username("Abhinav M!") == "abhinav_m"
    slug = create_user("John Doe", profiles_dir=tmp_path)
    assert slug == "john_doe"
    assert "john_doe" in list_users(profiles_dir=tmp_path)
    prof = load_user_profile("john_doe", profiles_dir=tmp_path)
    prof["personal"]["location"] = "Pune"
    save_user_profile("john_doe", prof, profiles_dir=tmp_path)
    assert load_user_profile("john_doe", profiles_dir=tmp_path)["personal"]["location"] == "Pune"
    with pytest.raises(FileNotFoundError):
        load_user_profile("missing_user", profiles_dir=tmp_path)


# 7. question_bank.py
def test_question_bank_structure():
    plan = build_jd_study_plan("QA Engineer\nSkills: Python, SQL, Postman")
    assert len(plan["questions"]) == 1000
    assert plan["questions"][0]["priority"] == "VVI"
    assert plan["questions"][99]["priority"] == "VVI"
    assert plan["questions"][100]["priority"] == "Practice"


# 8. interview_prep.py
def test_interview_prep_empty_and_populated():
    assert "No JD text" in generate_interview_prep("")
    prep = generate_interview_prep("QA\nSkills: SQL, Postman", role="QA", company="Acme")
    assert "Acme" in prep and "SQL" in prep


# 9. google_ai.py
def test_google_ai_offline_and_mocked_endpoints(base_profile):
    report = verify_resume_offline(
        base_profile["personal"],
        base_profile["education"],
        base_profile["projects"],
        base_profile["skills"],
        ["Python", "Jenkins", "Rust"],
    )
    assert "Missing Tools & Methodologies" in report and "Jenkins" in report
    assert "Missing Core Skills" in report and "Rust" in report

    cl = draft_cover_letter(base_profile["personal"], "QAE", "Amazon", "Python, SQL", ["Python", "SQL"])
    assert "Amazon" in cl and "Abhinav Mamidwar" in cl

    ok_resp = MagicMock(ok=True, status_code=200)
    ok_resp.json.return_value = {"candidates": [{"content": {"parts": [{"text": "Gemini OK"}]}}]}
    with patch("src.google_ai.requests.get", return_value=MagicMock(ok=False)), patch(
        "src.google_ai.requests.post", return_value=ok_resp
    ):
        assert call_gemini("Hi", api_key="AIza-dummy") == "Gemini OK"

    unauth_resp = MagicMock(status_code=401)
    with patch("src.google_ai.requests.post", return_value=unauth_resp):
        with pytest.raises(RuntimeError, match="401 Unauthorized"):
            call_chatgpt("Hi", api_key="sk-bad")


# 10. form_filler.py
def test_form_filler_profile_field_map(base_profile):
    fmap = _profile_field_map(base_profile)
    assert fmap["first_name"] == "Abhinav"
    assert fmap["last_name"] == "Mamidwar"
    assert fmap["email"] == "abhinav@example.com"
    assert fmap["college"] == "DBATU"
