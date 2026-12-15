# CareerPilot AI

Local Python Job Application Assistant built with **Streamlit**, **BeautifulSoup**, **python-docx**, **ReportLab**, **SQLite**, **Playwright**, and **Pytest**.

## Project Structure

- `app.py` — Streamlit web interface
- `data/master_profile.json` — Your verified master profile (education, skills, training, projects, certifications)
- `src/jd_extractor.py` — Extracts JD from pasted text or URL + checks 2024 batch & Electrical Engineering eligibility
- `src/ats_analyzer.py` — Computes skill match, missing skills, and estimated ATS compatibility
- `src/resume_customizer.py` — Role-aware resume tailoring using only verified profile data
- `src/resume_exporter.py` — Exports one-page ATS-friendly `.docx` and `.pdf` resumes
- `src/tracker.py` — SQLite job application tracker (`data/applications.db`)
- `src/form_filler.py` — Playwright browser autofill with human-in-the-loop review before submission
- `tests/test_careerpilot.py` — Pytest automated test suite

## Quick Start

```powershell
cd d:\CareerPilot-AI
python -m pip install -r requirements.txt
python -m pytest -v
python -m streamlit run app.py
```

For Playwright form autofill (Phase 5):

```powershell
playwright install chromium
```
