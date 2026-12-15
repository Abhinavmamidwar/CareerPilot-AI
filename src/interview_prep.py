"""Generate targeted interview preparation from a saved job description."""

from __future__ import annotations

from typing import Dict, List

from src.jd_extractor import extract_jd

TOPIC_QUESTIONS: Dict[str, List[str]] = {
    "Manual Testing": [
        "Explain the difference between SDLC and STLC, and walk through your bug life cycle.",
        "How do you write effective test cases from incomplete requirements? What is a Requirement Traceability Matrix (RTM)?",
        "Differentiate between Severity and Priority with real examples.",
    ],
    "API Testing": [
        "How do you validate a REST API in Postman (status codes, headers, JSON schema, response time)?",
        "Explain the difference between PUT vs PATCH and 401 vs 403 status codes.",
        "How do you pass data from one API response into the next request in Postman?",
    ],
    "Postman": [
        "How do you use Postman environments, variables, and pre-request/test scripts?",
    ],
    "SQL": [
        "Explain INNER JOIN, LEFT JOIN, and RIGHT JOIN with an example.",
        "Write a SQL query to find the second highest salary or duplicate records in a table.",
        "What is the difference between WHERE and HAVING, and DELETE vs TRUNCATE?",
    ],
    "Python": [
        "Explain list vs tuple vs dictionary vs set in Python and when to use each.",
        "How do you handle exceptions and file I/O in Python?",
    ],
    "Selenium": [
        "Explain implicit wait, explicit wait, and fluent wait in Selenium WebDriver.",
        "How do you handle dynamic elements, dropdowns, alerts, and iframes in Selenium?",
    ],
    "Pytest": [
        "How do fixtures and parametrize work in Pytest?",
    ],
    "JIRA": [
        "What fields do you include in a high-quality bug report in JIRA?",
    ],
}


def generate_interview_prep(jd_text: str, role: str = "", company: str = "") -> str:
    """Create a structured study & interview prep guide from a saved job description."""
    if not jd_text or not jd_text.strip():
        return "No JD text was saved for this application. Paste the JD in Tab 1 or edit notes."

    jd = extract_jd(jd_text)
    lines: List[str] = [
        f"### Interview Prep: {role or jd.job_title} at {company or jd.company}",
        f"**Detected Focus:** {jd.detected_role_category}",
        "",
        "**Key Skills Mentioned in JD:**",
        ", ".join(jd.skills) if jd.skills else "General software/QA fundamentals",
        "",
    ]

    if jd.responsibilities:
        lines.append("**Core Responsibilities to Prepare For:**")
        for r in jd.responsibilities[:5]:
            lines.append(f"- {r}")
        lines.append("")

    lines.append("**Likely Technical Interview Questions:**")
    added_q = 0
    for skill in jd.skills:
        for topic, qs in TOPIC_QUESTIONS.items():
            if topic.lower() == skill.lower():
                for q in qs:
                    lines.append(f"- **[{topic}]** {q}")
                    added_q += 1

    if added_q == 0:
        lines.append("- Walk me through your main project, your role, and one challenging bug or problem you solved.")
        lines.append("- Why are you transitioning from Electrical Engineering into this role, and how have you prepared?")

    lines.extend(
        [
            "",
            "**Behavioral & HR Checklist:**",
            "- 60-second self-introduction tailored to this role.",
            "- Explain 1–2 verified projects from your resume clearly (problem, tools, your exact contribution, result).",
            "- Prepare 2 smart questions to ask the interviewer about the team's tech stack or QA/engineering workflow.",
        ]
    )
    return "\n".join(lines)
