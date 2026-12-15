"""AI integration supporting both Google Gemini and OpenAI ChatGPT."""

from __future__ import annotations

import os
import random
import time
from typing import Optional

import requests

DEFAULT_GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
    "gemini-2.5-flash",
]
OPENAI_ENDPOINT = "https://api.openai.com/v1/chat/completions"


def _discover_gemini_models(key: str, timeout: int = 5) -> list[str]:
    """Query Google Gemini ListModels to find active non-deprecated text models."""
    excluded = ("tts", "image", "audio", "embedding", "aqa", "robotics", "computer-use", "latest", "2.5-pro", "1.5-pro")
    try:
        resp = requests.get(
            f"https://generativelanguage.googleapis.com/v1beta/models?key={key}",
            timeout=timeout,
        )
        if resp.ok:
            models = []
            for m in resp.json().get("models", []):
                if "generateContent" in m.get("supportedGenerationMethods", []):
                    name = m.get("name", "").replace("models/", "")
                    low = name.lower()
                    if any(bad in low for bad in excluded):
                        continue
                    if any(tag in low for tag in ("flash", "hydrogen", "neon", "carbon", "pro")):
                        models.append(name)
            preferred = [m for m in DEFAULT_GEMINI_MODELS if m in models]
            others = [m for m in models if m not in preferred]
            combined = preferred + others
            if combined:
                return combined[:4]
    except Exception:
        pass
    return DEFAULT_GEMINI_MODELS


def call_gemini(prompt: str, api_key: Optional[str] = None, timeout: int = 18) -> str:
    """Call Google Gemini REST API with fast fallback."""
    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if not key:
        raise ValueError("No Google Gemini API key provided.")

    candidates_models = _discover_gemini_models(key)
    last_err_msg = ""
    for model in candidates_models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(2):
            try:
                resp = requests.post(
                    f"{url}?key={key}",
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=timeout,
                )
                if resp.status_code == 404:
                    last_err_msg = f"Model {model} returned 404 Not Found."
                    break
                if resp.status_code == 503:
                    last_err_msg = f"HTTP 503 UNAVAILABLE on {model} (server overloaded)."
                    if attempt == 0:
                        time.sleep(1.0 + random.uniform(0, 0.5))
                        continue
                    break
                if not resp.ok:
                    err_detail = resp.text[:300]
                    last_err_msg = f"HTTP {resp.status_code} on {model}: {err_detail}"
                    break
                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    raise RuntimeError("Gemini returned no candidates.")
                parts = candidates[0].get("content", {}).get("parts", [])
                return "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
            except Exception as exc:
                last_err_msg = str(exc).replace(key, "***")
                break

    raise RuntimeError(last_err_msg or "All Gemini model endpoints failed.")


def call_chatgpt(
    prompt: str,
    api_key: Optional[str] = None,
    model: str = "gpt-4o-mini",
    timeout: int = 25,
) -> str:
    """Call OpenAI ChatGPT API if an API key is provided."""
    key = (api_key or os.getenv("OPENAI_API_KEY", "")).strip()
    if not key:
        raise ValueError("No OpenAI ChatGPT API key provided.")

    resp = requests.post(
        OPENAI_ENDPOINT,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        },
        timeout=timeout,
    )
    if resp.status_code == 401:
        raise RuntimeError(
            "OpenAI ChatGPT returned 401 Unauthorized. Check that your full secret key "
            "(starting with 'sk-' or 'sk-proj-') is pasted correctly and not revoked."
        )
    if resp.status_code == 429:
        raise RuntimeError(
            "OpenAI ChatGPT returned 429 (Quota/Rate Limit exceeded). "
            "Check billing/credits on your OpenAI account, or switch to Google Gemini / Offline Audit."
        )
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError("ChatGPT returned no choices.")
    return choices[0].get("message", {}).get("content", "").strip()


def run_ai_prompt(prompt: str, provider: str = "Google Gemini", api_key: str = "") -> str:
    """Dispatch an AI prompt to either Google Gemini or OpenAI ChatGPT."""
    if provider == "OpenAI ChatGPT":
        return call_chatgpt(prompt, api_key=api_key)
    return call_gemini(prompt, api_key=api_key)


def generate_ai_interview_prep(
    jd_text: str,
    role: str,
    company: str,
    api_key: str,
    provider: str = "Google Gemini",
) -> str:
    """Use Google Gemini or ChatGPT to generate role-specific interview prep from a saved JD."""
    prompt = (
        f"You are a technical interview coach. Based strictly on this job description for "
        f"{role} at {company}, generate:\n"
        "1. Top 5 technical topics to revise\n"
        "2. 8 likely interview questions with brief hints\n"
        "3. 2 smart questions the candidate can ask the interviewer.\n\n"
        f"Job Description:\n{jd_text[:6000]}"
    )
    return run_ai_prompt(prompt, provider=provider, api_key=api_key)


def verify_resume_with_ai(
    resume_summary_text: str,
    master_profile_json: str,
    jd_text: str,
    api_key: str,
    provider: str = "Google Gemini",
) -> str:
    """Re-verify tailored resume details against the verified master profile and JD."""
    prompt = (
        "You are an ATS & Resume Verification Auditor. Compare the candidate's Tailored Resume "
        "against their Verified Master Profile and the Target Job Description.\n"
        "Provide a concise report with:\n"
        "1. **Accuracy & Fact Check**: Confirm contact info, degree, dates, and projects match the Master Profile (flag any mismatch).\n"
        "2. **ATS & JD Alignment**: Note strong keyword matches and any important JD keywords still missing.\n"
        "3. **Readability & Grammar**: Flag any typos or weak bullet points.\n\n"
        f"--- TAILORED RESUME ---\n{resume_summary_text[:5000]}\n\n"
        f"--- VERIFIED MASTER PROFILE ---\n{master_profile_json[:5000]}\n\n"
        f"--- TARGET JD ---\n{jd_text[:4000]}"
    )
    return run_ai_prompt(prompt, provider=provider, api_key=api_key)


def draft_cover_letter(
    personal: dict,
    role: str,
    company: str,
    jd_text: str,
    matched_skills: list[str],
    api_key: str = "",
    provider: str = "Google Gemini",
) -> str:
    """Draft a tailored cover letter using AI or an offline verified template."""
    name = personal.get("full_name", "Candidate")
    if api_key.strip():
        prompt = (
            f"Write a concise, professional 3-paragraph cover letter for {name} applying for "
            f"{role} at {company}. Highlight only these verified skills: {', '.join(matched_skills[:8])}.\n\n"
            f"Target JD:\n{jd_text[:3000]}"
        )
        return run_ai_prompt(prompt, provider=provider, api_key=api_key)

    skills_str = ", ".join(matched_skills[:6]) if matched_skills else "Python, SQL, and Software Testing"
    return (
        f"Dear Hiring Manager at {company},\n\n"
        f"I am writing to express my interest in the {role} position at {company}. "
        f"As a 2024 B.Tech graduate with hands-on experience in {skills_str}, "
        "I am eager to contribute to your engineering and quality assurance team.\n\n"
        "Through my internship at PrepInsta Technologies and my hands-on projects in API testing, "
        "SQL database validation, and test automation, I have built a strong foundation in writing "
        "reliable test cases, validating backend data, and collaborating in Agile environments.\n\n"
        f"Thank you for considering my application. I look forward to discussing how I can add value to {company}.\n\n"
        f"Sincerely,\n{name}\n{personal.get('email', '')} | {personal.get('phone', '')}"
    )


TOOL_AND_METHODOLOGY_KEYWORDS = {
    "agile", "scrum", "sdlc", "stlc", "ci/cd", "jenkins", "jira", "git", "github",
    "postman", "selenium", "playwright", "jmeter", "testng", "cucumber", "maven",
    "pytest", "power bi", "excel", "linux", "vs code", "docker", "curl", "powershell",
}


def verify_resume_offline(
    personal: dict,
    education: list,
    projects: list,
    skills: dict,
    jd_skills: list[str],
) -> str:
    """Deterministic offline resume verification against Master Profile & JD."""
    lines = ["### Built-in Offline Verification Report"]
    if personal.get("email") and personal.get("phone"):
        lines.append("- ✅ **Contact Info:** Verified email and phone number are present.")
    else:
        lines.append("- ⚠️ **Contact Info:** Email or phone is missing.")

    if education:
        ed = education[0]
        lines.append(
            f"- ✅ **Education:** {ed.get('degree', '')} | {ed.get('institution', '')} ({ed.get('graduation_year', '')})"
        )
    else:
        lines.append("- ⚠️ **Education:** No education entry selected.")

    flat_skills = {s.lower() for vals in skills.values() for s in vals}
    matched = [s for s in jd_skills if s.lower() in flat_skills]
    missing_core = [
        s for s in jd_skills if s.lower() not in flat_skills and s.lower() not in TOOL_AND_METHODOLOGY_KEYWORDS
    ]
    missing_tools_meth = [
        s for s in jd_skills if s.lower() not in flat_skills and s.lower() in TOOL_AND_METHODOLOGY_KEYWORDS
    ]
    lines.append(f"- **JD Alignment:** {len(matched)}/{len(jd_skills)} JD requirements included ({', '.join(matched) if matched else 'None'}).")
    if missing_core:
        lines.append(f"- ⚠️ **Missing Core Skills:** {', '.join(missing_core)}")
    if missing_tools_meth:
        lines.append(f"- ⚠️ **Missing Tools & Methodologies:** {', '.join(missing_tools_meth)}")

    lines.append(f"- ✅ **Projects Selected:** {len(projects)} project(s) included.")
    return "\n".join(lines)


def verify_resume_with_gemini(
    resume_summary_text: str,
    master_profile_json: str,
    jd_text: str,
    api_key: str,
) -> str:
    """Backward-compatible wrapper for Google Gemini resume verification."""
    return verify_resume_with_ai(
        resume_summary_text, master_profile_json, jd_text, api_key, provider="Google Gemini"
    )
