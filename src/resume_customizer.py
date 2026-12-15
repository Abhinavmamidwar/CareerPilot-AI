"""Role-aware resume customization using only verified master profile data."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from src.jd_extractor import ExtractedJD


@dataclass
class TailoredResume:
    """Tailored resume content ready for DOCX/PDF export."""

    target_role: str
    personal: Dict
    summary: str
    skills: Dict[str, List[str]]
    education: List[Dict]
    experience_and_training: List[Dict]
    projects: List[Dict]
    certifications: List[str]
    section_titles: Dict[str, str] = field(default_factory=dict)
    section_order: List[str] = field(
        default_factory=lambda: ["summary", "education", "experience", "projects", "skills", "certifications"]
    )
    custom_sections: List[Dict] = field(default_factory=list)


def _score_item(item_tags: List[str], item_text: str, target_role: str, jd_skills_lower: set[str]) -> int:
    """Rank profile items by relevance to the target role and JD skills."""
    score = 0
    if target_role in item_tags:
        score += 10
    lower_text = item_text.lower()
    for skill in jd_skills_lower:
        if skill in lower_text:
            score += 3
    return score


def customize_resume(profile: Dict, jd: ExtractedJD, target_role: str | None = None) -> TailoredResume:
    """
    Build a tailored resume from verified profile entries without inventing experience.

    Prioritizes skills, training/internships, and projects matching the JD and role focus.
    """
    role = target_role or jd.detected_role_category
    jd_skills_lower = {s.lower() for s in jd.skills}

    summary_map = profile.get("summary_templates", {})
    summary = summary_map.get(role) or next(iter(summary_map.values()), "")

    # Prioritize JD-matched skills first within each category
    raw_skills = profile.get("skills", {})
    ordered_skills: Dict[str, List[str]] = {}
    if isinstance(raw_skills, dict):
        for cat, items in raw_skills.items():
            matched = [s for s in items if s.lower() in jd_skills_lower]
            others = [s for s in items if s.lower() not in jd_skills_lower]
            ordered_skills[cat] = matched + others

    # Rank experience/training entries
    exp_list = list(profile.get("experience_and_training", []))
    exp_list.sort(
        key=lambda e: _score_item(
            e.get("role_tags", []),
            f"{e.get('title', '')} {' '.join(e.get('bullets', []))}",
            role,
            jd_skills_lower,
        ),
        reverse=True,
    )

    # Rank projects and keep top 3 most relevant for one-page fit
    proj_list = list(profile.get("projects", []))
    proj_list.sort(
        key=lambda p: _score_item(
            p.get("role_tags", []),
            f"{p.get('name', '')} {' '.join(p.get('tech_stack', []))} {' '.join(p.get('bullets', []))}",
            role,
            jd_skills_lower,
        ),
        reverse=True,
    )

    return TailoredResume(
        target_role=role,
        personal=profile.get("personal", {}),
        summary=summary,
        skills=ordered_skills,
        education=profile.get("education", []),
        experience_and_training=exp_list[:2],
        projects=proj_list[:3],
        certifications=profile.get("certifications", []),
    )
