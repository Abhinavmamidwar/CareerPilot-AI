"""End-to-end integration tests across all CareerPilot AI components."""

from __future__ import annotations

from src.ats_analyzer import analyze_ats_match, check_ats_rejection_risk, extract_text_from_resume_bytes
from src.google_ai import draft_cover_letter, verify_resume_offline
from src.jd_extractor import extract_jd
from src.question_bank import build_jd_study_plan
from src.resume_customizer import customize_resume
from src.resume_exporter import export_docx, export_pdf, get_pdf_page_count, render_resume_html_preview
from src.tracker import ApplicationTracker
from src.user_manager import create_user, load_user_profile, save_user_profile


AMAZON_QA_JD = """
Job Title: Quality Assurance Tech 1
Company: Amazon
Eligibility: Bachelor's degree in engineering, 2024 Freshers welcome.
Key Responsibilities:
- Build comprehensive test plans and test strategies.
- Conduct functional regression testing, integration testing, and Selenium automation.
- Knowledge of programming languages such as C/C++, Python, Java or Perl.
- Relational databases and SQL.
"""


def test_full_end_to_end_pipeline(tmp_path):
    profiles_dir = tmp_path / "profiles"
    db_path = tmp_path / "app.db"
    tracker = ApplicationTracker(db_path=db_path)

    # 1. Register & authenticate user
    slug = create_user("Abhinav Test", profiles_dir=profiles_dir)
    tracker.register_user_auth(slug, "Abhinav Test", "Pass@123")
    assert tracker.verify_user_auth(slug, "Pass@123") is True
    assert tracker.verify_user_auth(slug, "WrongPass") is False

    # 2. Populate profile & save
    prof = load_user_profile(slug, profiles_dir=profiles_dir)
    prof["personal"].update({"full_name": "Abhinav Mamidwar", "email": "abhinav@example.com", "phone": "+91-7038797238"})
    prof["skills"]["Testing & QA"] = ["Manual Testing", "Regression Testing", "Integration Testing", "Selenium"]
    prof["skills"]["Automation & Programming"] = ["Python", "Java"]
    prof["skills"]["Databases"] = ["SQL"]
    prof["projects"] = [
        {
            "name": "Banking Fraud QA",
            "role_tags": ["Manual QA Tester", "Automation Tester"],
            "tech_stack": ["Python", "Selenium", "SQL"],
            "bullets": ["Automated 50+ regression scenarios."],
        }
    ]
    save_user_profile(slug, prof, profiles_dir=profiles_dir)

    # 3. Extract JD, analyze ATS (mandatory vs optional), and check rejection risk
    jd = extract_jd(AMAZON_QA_JD)
    analysis = analyze_ats_match(jd, prof)
    assert "Python" in analysis.matched_skills
    assert "C++" in analysis.optional_missing_skills
    assert "C++" not in analysis.missing_skills

    risk = check_ats_rejection_risk(jd, analysis, prof)
    assert risk.risk_level in {"Low Risk", "Medium Risk"}

    # 4. Customize resume & export all 3 printing formats (PDF, DOCX, HTML)
    tailored = customize_resume(prof, jd)
    tailored.summary = ""
    docx_out = export_docx(tailored, tmp_path / "resume.docx", template_style="Jake's Resume ATS")
    pdf_out = export_pdf(tailored, tmp_path / "resume.pdf", template_style="Jake's Resume ATS")
    html_out = render_resume_html_preview(tailored, template_style="Jake's Resume ATS")

    assert docx_out.exists() and pdf_out.exists()
    assert get_pdf_page_count(pdf_out) == 1
    assert "Abhinav Mamidwar" in html_out

    # Verify uploaded PDF bytes can be re-parsed by ATS analyzer
    parsed_pdf_text = extract_text_from_resume_bytes(pdf_out.read_bytes(), "resume.pdf")
    assert "Abhinav Mamidwar" in parsed_pdf_text

    # 5. Offline verification + cover letter
    offline_rep = verify_resume_offline(prof["personal"], prof["education"], tailored.projects, tailored.skills, jd.skills)
    assert "Verified email" in offline_rep
    cl = draft_cover_letter(prof["personal"], jd.job_title, jd.company, jd.raw_text, analysis.matched_skills)
    assert "Amazon" in cl

    # 6. Save to tracker, open 1000-question study plan, update & delete
    app_id = tracker.add_application(
        user_id=slug,
        company=jd.company,
        role=jd.job_title,
        jd_text=jd.raw_text,
        match_score=analysis.estimated_resume_match,
        status="Applied",
        docx_path=str(docx_out),
        pdf_path=str(pdf_out),
    )
    saved_job = tracker.get_application(app_id)
    assert saved_job is not None
    plan = build_jd_study_plan(saved_job["jd_text"])
    assert len(plan["questions"]) == 1000
    assert plan["questions"][99]["priority"] == "VVI"

    tracker.update_application_details(app_id, "Amazon India", "QAE 1", "Interview")
    assert tracker.get_stats(user_id=slug)["interview"] == 1
    tracker.delete_application(app_id)
    assert tracker.get_stats(user_id=slug)["total"] == 0
