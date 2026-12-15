"""Automated test suite for CareerPilot AI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.ats_analyzer import analyze_ats_match, check_ats_rejection_risk
from src.interview_prep import generate_interview_prep
from src.jd_extractor import extract_jd
from src.question_bank import build_jd_study_plan
from src.resume_customizer import customize_resume
from src.resume_exporter import (
    TEMPLATE_STYLES,
    export_docx,
    export_pdf,
    get_pdf_page_count,
    render_resume_html_preview,
)
from src.tracker import ApplicationTracker
from src.user_manager import create_user, list_users, load_user_profile, save_user_profile

PROFILE_PATH = Path(__file__).resolve().parent.parent / "data" / "master_profile.json"


@pytest.fixture
def sample_profile() -> dict:
    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


SAMPLE_JD = """
Job Title: Junior QA Engineer (Manual & API)
Company: HealthTech Solutions
Eligibility: B.E./B.Tech (All Branches including Electrical Engineering), 2024 Batch Freshers.
Skills Required: Manual Testing, SQL, Postman, REST API, Python, JIRA, Selenium.
Responsibilities:
- Design and execute manual test cases for web applications.
- Perform REST API testing using Postman and validate JSON responses.
- Write SQL queries with joins to verify database records.
"""


def test_jd_extraction_parses_fields():
    jd = extract_jd(SAMPLE_JD)
    assert jd.job_title == "Junior QA Engineer (Manual & API)"
    assert jd.company == "HealthTech Solutions"
    assert jd.accepts_2024_grad is True
    assert jd.accepts_electrical_eng is True
    assert "Manual Testing" in jd.skills
    assert "Postman" in jd.skills
    assert "SQL" in jd.skills
    assert len(jd.responsibilities) == 3


def test_jd_extraction_rejects_empty():
    with pytest.raises(ValueError):
        extract_jd("   ")


def test_ats_analysis_and_rejection_risk(sample_profile):
    jd = extract_jd(SAMPLE_JD + "\nNice to have: Jenkins")
    analysis = analyze_ats_match(jd, sample_profile)
    assert 0 <= analysis.estimated_skill_match <= 100
    assert "SQL" in analysis.matched_skills
    assert "Jenkins" in analysis.missing_skills

    report = check_ats_rejection_risk(jd, analysis, sample_profile)
    assert report.risk_level in {"Low Risk", "Medium Risk", "High Risk"}
    assert 0 <= report.estimated_pass_likelihood <= 100
    assert len(report.passed_checks) >= 1


def test_resume_customizer_no_invented_experience(sample_profile):
    jd = extract_jd(SAMPLE_JD)
    tailored = customize_resume(profile=sample_profile, jd=jd, target_role="API Tester")
    assert tailored.target_role == "API Tester"
    assert "Postman" in tailored.summary
    assert len(tailored.projects) <= 3


@pytest.mark.parametrize("style", list(TEMPLATE_STYLES.keys()))
def test_exporters_support_multiple_templates(sample_profile, tmp_path, style):
    jd = extract_jd(SAMPLE_JD)
    tailored = customize_resume(profile=sample_profile, jd=jd)
    docx_file = export_docx(tailored, tmp_path / "resume.docx", template_style=style)
    pdf_file = export_pdf(tailored, tmp_path / "resume.pdf", template_style=style)
    assert docx_file.exists() and docx_file.stat().st_size > 1000
    assert pdf_file.exists() and pdf_file.stat().st_size > 1000
    assert get_pdf_page_count(pdf_file) >= 1
    html_preview = render_resume_html_preview(tailored, template_style=style)
    assert sample_profile["personal"]["full_name"] in html_preview


def test_application_tracker_with_jd_and_interview_prep(tmp_path):
    db = tmp_path / "test_apps.db"
    tracker = ApplicationTracker(db_path=db)
    app_id = tracker.add_application(
        user_id="abhinav",
        company="HealthTech Solutions",
        role="Junior QA Engineer",
        jd_text=SAMPLE_JD,
        match_score=90,
        status="Applied",
    )
    stats = tracker.get_stats(user_id="abhinav")
    assert stats["total"] == 1
    assert stats["applied"] == 1

    prep = generate_interview_prep(SAMPLE_JD, "Junior QA Engineer", "HealthTech Solutions")
    assert "Interview Prep" in prep
    assert "Postman" in prep or "SQL" in prep
    tracker.save_interview_prep(app_id, prep)
    saved = tracker.get_application(app_id)
    assert saved is not None
    assert saved["interview_prep"] == prep


def test_jakes_template_fits_one_page_with_abhinav_profile(tmp_path):
    abhinav_path = Path(__file__).resolve().parent.parent / "data" / "profiles" / "abhinav.json"
    abhinav = json.loads(abhinav_path.read_text(encoding="utf-8"))
    jd = extract_jd(SAMPLE_JD)
    tailored = customize_resume(profile=abhinav, jd=jd)
    tailored.summary = ""  # Jake's Resume ATS omits summary by default
    pdf_file = export_pdf(tailored, tmp_path / "abhinav_jakes.pdf", template_style="Jake's Resume ATS")
    assert get_pdf_page_count(pdf_file) == 1


def test_build_jd_study_plan_1000_questions():
    plan = build_jd_study_plan(SAMPLE_JD)
    assert len(plan["skills_needed"]) >= 3
    assert len(plan["topics"]) == len(plan["skills_needed"])
    assert len(plan["subtopics"]) >= 3
    assert len(plan["questions"]) == 1000
    assert all(q["priority"] == "VVI" for q in plan["questions"][:100])
    assert plan["questions"][100]["priority"] == "Practice"


def test_ats_ignores_optional_alternative_skills(sample_profile):
    jd = extract_jd("QA Engineer\nKnowledge of programming languages such as C++, Python, Java or Perl\nRequired: SQL")
    analysis = analyze_ats_match(jd, sample_profile)
    assert "Python" in analysis.matched_skills
    assert "C++" not in analysis.missing_skills
    assert "Perl" not in analysis.missing_skills
    assert "C++" in analysis.optional_missing_skills
    assert "Perl" in analysis.optional_missing_skills


def test_multi_user_profile_management(tmp_path):
    slug = create_user("Test User", profiles_dir=tmp_path)
    assert slug == "test_user"
    assert "test_user" in list_users(profiles_dir=tmp_path)

    prof = load_user_profile("test_user", profiles_dir=tmp_path)
    prof["personal"]["email"] = "test@example.com"
    save_user_profile("test_user", prof, profiles_dir=tmp_path)

    reloaded = load_user_profile("test_user", profiles_dir=tmp_path)
    assert reloaded["personal"]["email"] == "test@example.com"
