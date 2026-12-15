"""ATS compatibility, resume parsing safety, and rejection-risk analysis."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import Dict, List

from docx import Document
from pypdf import PdfReader

from src.jd_extractor import ExtractedJD


@dataclass
class ATSAnalysis:
    """Result of comparing a master profile (or uploaded resume) against an extracted JD."""

    estimated_skill_match: int
    estimated_resume_match: int
    matched_skills: List[str]
    missing_skills: List[str]
    eligibility_summary: str
    optional_missing_skills: List[str] = field(default_factory=list)


@dataclass
class ATSRejectionReport:
    """Assessment of whether a resume will pass or be rejected by company ATS / parsing AI."""

    risk_level: str  # "Low Risk", "Medium Risk", "High Risk"
    verdict: str
    estimated_pass_likelihood: int
    passed_checks: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    actionable_fixes: List[str] = field(default_factory=list)


def extract_text_from_resume_bytes(file_bytes: bytes, filename: str) -> str:
    """Extract plain text from an uploaded PDF or DOCX resume for ATS checking."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(file_bytes))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        return "\n".join(parts)
    raise ValueError("Unsupported file format. Please upload a .pdf or .docx resume.")


def flatten_profile_skills(profile: Dict) -> List[str]:
    """Collect all verified skills from the master profile."""
    skills_section = profile.get("skills", {})
    all_skills: List[str] = []
    if isinstance(skills_section, dict):
        for group in skills_section.values():
            if isinstance(group, list):
                all_skills.extend(str(s).strip() for s in group if str(s).strip())
    elif isinstance(skills_section, list):
        all_skills.extend(str(s).strip() for s in skills_section if str(s).strip())
    return all_skills


def _profile_searchable_text(profile: Dict) -> str:
    """Build a lowercase text blob of all verified profile content."""
    parts: List[str] = []
    parts.extend(flatten_profile_skills(profile))
    for exp in profile.get("experience_and_training", []):
        parts.append(exp.get("title", ""))
        parts.extend(exp.get("bullets", []))
    for proj in profile.get("projects", []):
        parts.append(proj.get("name", ""))
        parts.extend(proj.get("tech_stack", []))
        parts.extend(proj.get("bullets", []))
    for cert in profile.get("certifications", []):
        parts.append(str(cert))
    return " ".join(parts).lower()


def analyze_ats_match(
    jd: ExtractedJD,
    profile: Dict,
    raw_resume_text: str | None = None,
) -> ATSAnalysis:
    """Compute matched skills, missing skills, and estimated ATS compatibility."""
    if raw_resume_text is not None:
        searchable_blob = raw_resume_text.lower()
        profile_skills_lower: set[str] = set()
    else:
        searchable_blob = _profile_searchable_text(profile)
        profile_skills_lower = {s.lower() for s in flatten_profile_skills(profile)}

    jd_skills = jd.skills
    matched: List[str] = []
    missing: List[str] = []

    for skill in jd_skills:
        s_low = skill.lower()
        if s_low in profile_skills_lower or re.search(r"(?<!\w)" + re.escape(s_low) + r"(?!\w)", searchable_blob):
            matched.append(skill)
        else:
            missing.append(skill)

    # Do not penalize for alternative skills in 'such as X, Y or Z' groups if at least 1 in the group is matched
    matched_lower = {m.lower() for m in matched}
    satisfied_optional_lower: set[str] = set()
    for group in getattr(jd, "alternative_skill_groups", []):
        if any(g.lower() in matched_lower for g in group):
            for g in group:
                if g.lower() not in matched_lower:
                    satisfied_optional_lower.add(g.lower())

    optional_missing = [m for m in missing if m.lower() in satisfied_optional_lower]
    effective_missing = [m for m in missing if m.lower() not in satisfied_optional_lower]
    missing = effective_missing

    effective_total = len(matched) + len(missing)
    if effective_total > 0:
        skill_pct = round((len(matched) / effective_total) * 100)
    else:
        skill_pct = 75

    eligibility_bonus = 20
    if jd.accepts_2024_grad is False:
        eligibility_bonus -= 10
    if jd.accepts_electrical_eng is False:
        eligibility_bonus -= 10

    resume_pct = min(98, max(10, round(skill_pct * 0.8 + eligibility_bonus)))

    if jd.accepts_2024_grad is False or jd.accepts_electrical_eng is False:
        elig_summary = "Review Needed — Check batch/branch restrictions in JD"
    elif jd.accepts_2024_grad is True and jd.accepts_electrical_eng is True:
        elig_summary = "Eligible — Matches 2024 batch & Engineering/Electrical criteria"
    else:
        elig_summary = "Likely Eligible — No explicit 2024/EE restriction found"

    return ATSAnalysis(
        estimated_skill_match=skill_pct,
        estimated_resume_match=resume_pct,
        matched_skills=matched,
        missing_skills=missing,
        eligibility_summary=elig_summary,
        optional_missing_skills=optional_missing,
    )


def check_ats_rejection_risk(
    jd: ExtractedJD,
    analysis: ATSAnalysis,
    profile: Dict,
    resume_text: str | None = None,
) -> ATSRejectionReport:
    """
    Evaluate whether a resume is likely to pass or be rejected by company ATS / parsing AI.
    Checks keyword coverage, eligibility blockers, contact info, and ATS structure signals.
    """
    passed: List[str] = []
    warnings: List[str] = []
    fixes: List[str] = []

    personal = profile.get("personal", {})
    blob = (resume_text or _profile_searchable_text(profile)).lower()

    # 1. Contact info check
    has_email = bool(personal.get("email")) or bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", blob))
    has_phone = bool(personal.get("phone")) or bool(re.search(r"\b\d{10}\b|\+\d{1,3}[-\s]?\d{8,12}", blob))
    if has_email and has_phone:
        passed.append("Contact details (email & phone) are present and machine-readable.")
    else:
        warnings.append("Missing or unparseable email/phone number.")
        fixes.append("Ensure plain-text email and phone number appear at the top of the resume.")

    # 2. Keyword match check
    if analysis.estimated_skill_match >= 70:
        passed.append(f"Strong keyword match ({analysis.estimated_skill_match}% of recognized JD skills).")
    elif analysis.estimated_skill_match >= 45:
        warnings.append(f"Moderate keyword match ({analysis.estimated_skill_match}%). Some ATS filters require 65%+.")
        if analysis.missing_skills:
            fixes.append(f"Add verified experience/projects mentioning: {', '.join(analysis.missing_skills[:5])}.")
    else:
        warnings.append(f"Low keyword match ({analysis.estimated_skill_match}%). High risk of automated keyword filtering.")
        if analysis.missing_skills:
            fixes.append(f"Address missing JD skills if you have them: {', '.join(analysis.missing_skills[:6])}.")

    # 3. Eligibility blockers
    if jd.accepts_2024_grad is False:
        warnings.append("JD specifies a different graduation batch than 2024.")
        fixes.append("Verify whether 2024 graduates are eligible before spending time applying.")
    else:
        passed.append("No graduation-year blocker detected for 2024 batch.")

    if jd.accepts_electrical_eng is False:
        warnings.append("JD appears restricted to CS/IT branches.")
        fixes.append("Check if Electrical Engineering candidates with software/QA skills are considered.")
    else:
        passed.append("No degree-branch blocker detected.")

    # 4. Quantified impact / action verbs
    if re.search(r"\b\d+\+?\b", blob):
        passed.append("Contains measurable metrics/numbers (e.g., test case counts, years, CGPA).")
    else:
        warnings.append("Few or no quantified metrics found in project/experience bullets.")
        fixes.append("Add measurable outcomes (e.g., 'Executed 100+ test cases', 'Reduced defect leakage').")

    # 5. Formatting safety (for generated resumes)
    if resume_text is None:
        passed.append("Single-column ATS-safe layout (no images, text boxes, or multi-column tables).")
    elif len(resume_text.strip()) < 250:
        warnings.append("Extracted text from uploaded resume is very short — it may be image-based or scanned.")
        fixes.append("Export your resume as a text-selectable PDF or DOCX (not a scanned image).")

    # Calculate risk verdict
    score = analysis.estimated_resume_match - (len(warnings) * 8)
    pass_likelihood = min(96, max(12, score))

    if len(warnings) == 0 and analysis.estimated_skill_match >= 70:
        risk_level = "Low Risk"
        verdict = "Likely to pass ATS parsing and initial keyword screening."
    elif len(warnings) <= 2 and analysis.estimated_skill_match >= 45:
        risk_level = "Medium Risk"
        verdict = "May pass parsing, but missing keywords or warnings could lower recruiter ranking."
    else:
        risk_level = "High Risk"
        verdict = "High chance of being filtered out by ATS or eligibility screening without updates."

    return ATSRejectionReport(
        risk_level=risk_level,
        verdict=verdict,
        estimated_pass_likelihood=pass_likelihood,
        passed_checks=passed,
        warnings=warnings,
        actionable_fixes=fixes,
    )
