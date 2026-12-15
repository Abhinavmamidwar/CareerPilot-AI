"""Job Description extraction and eligibility parsing."""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

COMMON_SKILLS = [
    "Manual Testing",
    "Automation Testing",
    "API Testing",
    "Database Testing",
    "Regression Testing",
    "Functional Testing",
    "Test Case Design",
    "Test Plans",
    "Test Strategies",
    "Bug Reporting",
    "SDLC",
    "STLC",
    "Postman",
    "REST API",
    "JSON",
    "Selenium",
    "Playwright",
    "Pytest",
    "Python",
    "Java",
    "C++",
    "C#",
    "Perl",
    "Data Structures",
    "Algorithms",
    "Operating Systems",
    "OOP",
    "SQL",
    "MySQL",
    "Oracle",
    "Joins",
    "Subqueries",
    "JIRA",
    "Git",
    "GitHub",
    "Excel",
    "Power BI",
    "ETL",
    "Jenkins",
    "CI/CD",
    "HTML",
    "CSS",
    "JavaScript",
    "Linux",
    "Agile",
    "Scrum",
    "OpenMRS",
    "Troubleshooting",
    "Application Support",
]

ROLE_PATTERNS: Dict[str, List[str]] = {
    "Manual QA Tester": ["manual qa", "manual test", "qa tester", "quality assurance", "test engineer", "qa analyst"],
    "API Tester": ["api test", "postman", "rest api", "api qa"],
    "Automation Tester": ["automation", "selenium", "playwright", "sdet"],
    "SQL Developer": ["sql developer", "database developer", "pl/sql", "oracle sql"],
    "Data Analyst": ["data analyst", "power bi", "business analyst", "reporting analyst"],
    "Data Engineer": ["data engineer", "etl", "data pipeline"],
    "Software Engineer": ["software engineer", "software developer", "backend developer", "python developer"],
    "Technical Support": ["technical support", "application support", "support engineer", "service desk"],
}


@dataclass
class ExtractedJD:
    """Structured representation of an extracted job description."""

    raw_text: str
    source_url: Optional[str] = None
    job_title: str = "Unknown Role"
    company: str = "Unknown Company"
    detected_role_category: str = "Manual QA Tester"
    skills: List[str] = field(default_factory=list)
    alternative_skill_groups: List[List[str]] = field(default_factory=list)
    responsibilities: List[str] = field(default_factory=list)
    eligibility_notes: List[str] = field(default_factory=list)
    accepts_2024_grad: Optional[bool] = None
    accepts_electrical_eng: Optional[bool] = None
    experience_required: str = "Not specified"


def _fetch_with_playwright_subprocess(url: str, timeout: int = 35) -> str:
    """Render a JS-heavy job URL in headless Chromium via a clean subprocess."""
    script = (
        "import sys; from playwright.sync_api import sync_playwright; "
        "url = sys.argv[1]; "
        "p = sync_playwright().start(); "
        "b = p.chromium.launch(headless=True); "
        "page = b.new_page(); "
        "page.goto(url, wait_until='domcontentloaded', timeout=25000); "
        "page.wait_for_timeout(3500); "
        "txt = page.inner_text('body'); "
        "b.close(); p.stop(); "
        "print(txt)"
    )
    proc = subprocess.run(
        [sys.executable, "-c", script, url],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=timeout,
    )
    return "\n".join(line.strip() for line in proc.stdout.splitlines() if line.strip())


def fetch_text_from_url(url: str, timeout: int = 15) -> str:
    """Fetch visible text from a job posting URL, with Playwright JS-rendering fallback."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Invalid URL. Please provide a valid http:// or https:// job link.")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
    }
    cleaned = ""
    try:
        response = requests.get(url.strip(), headers=headers, timeout=timeout)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
            tag.decompose()
        lines = [line.strip() for line in soup.get_text(separator="\n").splitlines()]
        cleaned = "\n".join(line for line in lines if line)
    except Exception:
        cleaned = ""

    # Fallback to headless Chromium for JS-rendered portals (Workday, Amazon, React SPAs)
    if len(cleaned) < 120:
        try:
            pw_text = _fetch_with_playwright_subprocess(url.strip())
            if len(pw_text) > len(cleaned):
                cleaned = pw_text
        except Exception:
            pass

    if len(cleaned) < 50:
        raise ValueError(
            "Could not extract enough job description text from this URL "
            "(the page may require login or block automated browsers). Please paste the JD text directly."
        )
    return cleaned


def _extract_skills(text: str) -> List[str]:
    """Find known technical skills mentioned in the JD text."""
    found: List[str] = []
    for skill in COMMON_SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(skill)
    return found


def _detect_role_category(text: str, title: str) -> str:
    """Map the JD title and body to one of CareerPilot's resume focus roles."""
    combined = f"{title}\n{text}".lower()
    best_role = "Manual QA Tester"
    best_hits = 0
    for role, keywords in ROLE_PATTERNS.items():
        hits = sum(1 for kw in keywords if kw in combined)
        if hits > best_hits:
            best_hits = hits
            best_role = role
    return best_role


def _extract_title_and_company(text: str) -> tuple[str, str]:
    """Best-effort extraction of job title and company from pasted JD text."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = "Unknown Role"
    company = "Unknown Company"

    for line in lines[:12]:
        m_title = re.match(r"^(?:job\s*title|role|position)\s*[:\-]\s*(.+)$", line, re.I)
        if m_title and title == "Unknown Role":
            title = m_title.group(1).strip()
            continue
        m_comp = re.match(r"^(?:company|organization|employer)\s*[:\-]\s*(.+)$", line, re.I)
        if m_comp and company == "Unknown Company":
            company = m_comp.group(1).strip()
            continue

    if title == "Unknown Role" and lines:
        first = lines[0]
        if len(first) <= 80:
            title = first
    return title, company


def _extract_responsibilities(text: str) -> List[str]:
    """Extract bullet-like responsibility lines from JD text."""
    bullets: List[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"^[-*•\u2022]\s+.{10,}", stripped):
            bullets.append(re.sub(r"^[-*•\u2022]\s+", "", stripped))
    return bullets[:10]


def _check_eligibility(text: str) -> tuple[Optional[bool], Optional[bool], str, List[str]]:
    """Check 2024 graduate, Electrical Engineering, and experience eligibility."""
    lower = text.lower()
    notes: List[str] = []

    # Graduation year check
    years = re.findall(r"\b(202[0-7])\b", lower)
    accepts_2024: Optional[bool] = None
    if years:
        if "2024" in years:
            accepts_2024 = True
            notes.append("2024 batch is explicitly mentioned as eligible.")
        else:
            accepts_2024 = False
            notes.append(f"Only batch year(s) {', '.join(sorted(set(years)))} mentioned; verify if 2024 is allowed.")
    elif any(w in lower for w in ["fresher", "freshers", "entry level", "entry-level", "graduate"]):
        accepts_2024 = True
        notes.append("Mentions freshers / entry-level / graduates (likely open to 2024 batch).")
    else:
        notes.append("Graduation year not explicitly stated.")

    # Degree / branch check
    accepts_ee: Optional[bool] = None
    if any(k in lower for k in ["electrical", "eee", "all branches", "any graduate", "any degree", "b.e", "b.tech", "engineering graduate"]):
        accepts_ee = True
        if "electrical" in lower or "eee" in lower:
            notes.append("Electrical Engineering / EEE is explicitly accepted.")
        else:
            notes.append("B.E./B.Tech or Any Graduate mentioned (compatible with Electrical Engineering).")
    elif any(k in lower for k in ["only cs", "cs/it only", "computer science only"]):
        accepts_ee = False
        notes.append("Restricted to CS/IT branches; verify Electrical Engineering eligibility.")
    else:
        notes.append("Degree branch not explicitly restricted.")

    # Experience check
    exp_match = re.search(r"(\d+\s*[-to]+\s*\d+\s*years?|\d+\+?\s*years?|fresher[s]?)", lower)
    experience = exp_match.group(0) if exp_match else "Not specified"
    if re.search(r"\b([3-9]|1\d)\+?\s*years?\b", lower):
        notes.append(f"Experience requirement ({experience}) may be above entry-level.")

    return accepts_2024, accepts_ee, experience, notes


def _extract_alternative_skill_groups(text: str) -> List[List[str]]:
    """Detect 'such as X, Y, or Z' / 'X/Y/Z' optional alternative skill groups."""
    groups: List[List[str]] = []
    for line in text.splitlines():
        if re.search(r"\b(such as|including|e\.g\.|either|or)\b", line, re.I) or "/" in line:
            # Check clauses containing 'or' or 'such as'
            for clause in re.split(r"[.;]", line):
                if re.search(r"\b(such as|or)\b", clause, re.I):
                    found = _extract_skills(clause)
                    if len(found) >= 2:
                        groups.append(found)
    return groups


def extract_jd(input_text_or_url: str) -> ExtractedJD:
    """Extract structured JD data from either a URL or raw job description text."""
    raw = input_text_or_url.strip()
    if not raw:
        raise ValueError("Please paste a job description or enter a job URL.")

    source_url: Optional[str] = None
    if raw.lower().startswith(("http://", "https://")) and "\n" not in raw:
        source_url = raw
        raw_text = fetch_text_from_url(raw)
    else:
        raw_text = raw

    title, company = _extract_title_and_company(raw_text)
    skills = _extract_skills(raw_text)
    alt_groups = _extract_alternative_skill_groups(raw_text)
    role_category = _detect_role_category(raw_text, title)
    responsibilities = _extract_responsibilities(raw_text)
    accepts_2024, accepts_ee, exp_req, notes = _check_eligibility(raw_text)

    return ExtractedJD(
        raw_text=raw_text,
        source_url=source_url,
        job_title=title,
        company=company,
        detected_role_category=role_category,
        skills=skills,
        alternative_skill_groups=alt_groups,
        responsibilities=responsibilities,
        eligibility_notes=notes,
        accepts_2024_grad=accepts_2024,
        accepts_electrical_eng=accepts_ee,
        experience_required=exp_req,
    )
