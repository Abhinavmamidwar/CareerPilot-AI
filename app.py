"""CareerPilot AI — Professional Multi-User ATS Resume & Job Application Assistant."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from src.ats_analyzer import (
    analyze_ats_match,
    check_ats_rejection_risk,
    extract_text_from_resume_bytes,
)
from src.form_filler import launch_autofill_background
from src.google_ai import (
    draft_cover_letter,
    generate_ai_interview_prep,
    run_ai_prompt,
    verify_resume_offline,
    verify_resume_with_ai,
)
from src.interview_prep import generate_interview_prep
from src.jd_extractor import extract_jd
from src.question_bank import build_jd_study_plan
from src.resume_customizer import TailoredResume, customize_resume
from src.resume_exporter import (
    FONT_PRESETS,
    TEMPLATE_STYLES,
    export_docx,
    export_pdf,
    get_pdf_page_count,
    render_resume_html_preview,
)
from src.tracker import ApplicationTracker
from src.user_manager import PROFILES_DIR, create_user, list_users, load_user_profile, sanitize_username, save_user_profile

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

ROLE_OPTIONS = [
    "Auto-detect",
    "Manual QA Tester",
    "API Tester",
    "SQL Developer",
    "Automation Tester",
    "Data Analyst",
    "Data Engineer",
    "Software Engineer",
    "Technical Support",
]

NAV_PAGES = [
    "🏠 Home",
    "🎯 Check ATS",
    "📄 Create Resume",
    "👤 User Workspace",
    "✏️ Resume Editing",
]

st.set_page_config(page_title="CareerPilot AI", page_icon="🚀", layout="wide")

# --- Dark Glassmorphism & Architectural UI CSS (inspired by Atlas & ContentArchitecture) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

    #MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }

    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #132338 50%, #0d1b2a 100%) !important;
        background-image:
            radial-gradient(circle at 15% 15%, rgba(6, 182, 212, 0.18), transparent 40%),
            radial-gradient(circle at 85% 20%, rgba(16, 185, 129, 0.14), transparent 40%),
            linear-gradient(135deg, #0f172a 0%, #132338 50%, #0d1b2a 100%) !important;
        color: #f1f5f9 !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        perspective: 1200px;
    }
    section[data-testid="stSidebar"] {
        background: rgba(15, 23, 42, 0.92) !important;
        backdrop-filter: blur(16px);
        border-right: 1px solid rgba(56, 189, 248, 0.18) !important;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1220px;
    }

    @keyframes card3DIn {
        from { opacity: 0.2; transform: perspective(1000px) rotateX(6deg) translateY(14px); }
        to { opacity: 1; transform: perspective(1000px) rotateX(0deg) translateY(0px); }
    }

    h1, h2, h3 {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
        color: #f8fafc !important;
    }

    .top-header, .hero-banner, .nav-card,
    div[data-testid="stMetric"],
    div[data-testid="stExpander"] {
        background: rgba(30, 41, 59, 0.68) !important;
        backdrop-filter: blur(14px) !important;
        border: 1px solid rgba(56, 189, 248, 0.2) !important;
        border-top: 1px solid rgba(103, 232, 249, 0.35) !important;
        border-radius: 14px !important;
        box-shadow: 0 10px 28px rgba(2, 6, 23, 0.4) !important;
        transform-style: preserve-3d;
        animation: card3DIn 0.45s cubic-bezier(0.16, 1, 0.3, 1);
        transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.25s ease, box-shadow 0.25s ease !important;
    }
    .nav-card:hover, .hero-banner:hover, div[data-testid="stMetric"]:hover, div[data-testid="stExpander"]:hover {
        border-color: #22d3ee !important;
        box-shadow: 0 18px 36px rgba(2, 6, 23, 0.5), 0 0 22px rgba(6, 182, 212, 0.22) !important;
        transform: perspective(900px) rotateX(2deg) translateY(-4px) scale(1.01) !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div,
    div[data-baseweb="select"] > div,
    section[data-testid="stFileUploaderDropzone"] {
        background-color: rgba(15, 23, 42, 0.8) !important;
        border: 1px solid rgba(56, 189, 248, 0.25) !important;
        border-radius: 10px !important;
        color: #f1f5f9 !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease !important;
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="textarea"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within {
        border-color: #22d3ee !important;
        box-shadow: 0 0 0 3px rgba(6, 182, 212, 0.25) !important;
        transform: translateY(-1px);
    }
    input, textarea { color: #f1f5f9 !important; }

    div[data-testid="stTabs"] > div[role="tablist"] {
        background: rgba(15, 23, 42, 0.75) !important;
        border: 1px solid rgba(56, 189, 248, 0.22) !important;
        border-radius: 12px !important;
        padding: 5px !important;
        gap: 5px;
        margin-bottom: 1rem;
    }
    button[data-baseweb="tab"] {
        border-radius: 8px !important;
        color: #94a3b8 !important;
        font-weight: 500 !important;
        padding: 0.45rem 0.9rem !important;
        transition: all 0.2s ease !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, rgba(6, 182, 212, 0.25), rgba(16, 185, 129, 0.2)) !important;
        color: #ffffff !important;
        border: 1px solid rgba(34, 211, 238, 0.4) !important;
        transform: translateY(-1px);
    }

    .stButton > button, .stDownloadButton > button {
        background: rgba(30, 41, 59, 0.85) !important;
        border: 1px solid rgba(56, 189, 248, 0.28) !important;
        color: #f1f5f9 !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
        box-shadow: 0 4px 12px rgba(2, 6, 23, 0.3) !important;
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: #22d3ee !important;
        background: rgba(6, 182, 212, 0.2) !important;
        box-shadow: 0 10px 22px rgba(2, 6, 23, 0.4), 0 0 16px rgba(6, 182, 212, 0.3) !important;
        transform: perspective(700px) translateY(-2.5px) scale(1.02) !important;
    }
    .stButton > button:active {
        transform: translateY(1px) scale(0.98) !important;
    }
    button[kind="primary"] {
        background: linear-gradient(135deg, #06b6d4, #10b981) !important;
        border: 1px solid #67e8f9 !important;
        color: #042f2e !important;
        font-weight: 700 !important;
    }
    button[kind="primary"]:hover {
        background: linear-gradient(135deg, #22d3ee, #34d399) !important;
    }

    .top-header { display: flex; justify-content: space-between; align-items: center; padding: 0.85rem 1.3rem; margin-bottom: 1rem; }
    .brand-pill { display: inline-flex; align-items: center; gap: 10px; font-weight: 600; font-size: 1rem; }
    .brand-dot { width: 8px; height: 8px; border-radius: 50%; background: #6366f1; }
    .mono-tag { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #818cf8; letter-spacing: 0.06em; text-transform: uppercase; display: block; margin-bottom: 0.35rem; }
    .hero-banner {
        padding: 2.1rem 2.3rem;
        margin-bottom: 1.4rem;
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, #282838 0%, #20202b 55%, #23283d 100%) !important;
    }
    .hero-banner::after {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: linear-gradient(90deg, #6366f1, #38bdf8, #34d399);
    }
    .nav-card {
        padding: 1.4rem;
        margin-bottom: 0.75rem;
        position: relative;
        overflow: hidden;
    }
    .nav-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: linear-gradient(90deg, rgba(129, 140, 248, 0.7), rgba(56, 189, 248, 0.35), transparent);
    }
    .icon-badge { width: 38px; height: 38px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; margin-bottom: 0.65rem; border: 1px solid #27272a; }
    .badge-purple { background: rgba(99, 102, 241, 0.14); color: #818cf8; }
    .badge-green  { background: rgba(16, 185, 129, 0.14); color: #34d399; }
    .badge-amber  { background: rgba(245, 158, 11, 0.14); color: #fbbf24; }
    .chip { display: inline-block; background: #18181b; border: 1px solid #27272a; color: #e4e4e7; padding: 3px 10px; border-radius: 999px; font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; margin: 2px 4px 2px 0; }
    .vvi-badge { background: #dc2626; color: #fff; padding: 2px 7px; border-radius: 5px; font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 600; margin-right: 6px; }
    .prac-badge { background: #4f46e5; color: #fff; padding: 2px 7px; border-radius: 5px; font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 600; margin-right: 6px; }
    .app-footer { margin-top: 3rem; padding: 1rem 0; border-top: 1px solid #27272a; display: flex; justify-content: space-between; color: #71717a; font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_3d_geometric_background(mode: str = "home") -> None:
    """Clean minimal SaaS background (no distracting 3D overlay)."""
    return None

tracker = ApplicationTracker()
users = list_users()
if "active_user" not in st.session_state or st.session_state["active_user"] not in users:
    st.session_state["active_user"] = users[0]
if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = NAV_PAGES[0]
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

# ==============================================================================
# LOGIN / REGISTER GATE
# ==============================================================================
def render_kinetic_orbital_portal(height: int = 340) -> None:
    """Clean feature showcase card for Login & Home."""
    st.markdown(
        """
        <div class="nav-card" style="padding:1.8rem;">
            <span class="mono-tag">PLATFORM CAPABILITIES</span>
            <h3 style="margin-top:0.2rem;margin-bottom:1rem;font-size:1.35rem;">Everything you need to land interviews</h3>
            <p style="color:#a1a1aa;font-size:0.92rem;line-height:1.7;margin:0;">
                <b>1. ATS Compatibility Check</b> — Test your PDF/DOCX against any JD with mandatory vs. optional skill detection.<br><br>
                <b>2. 1-Page ATS Resume Builder</b> — Jake's Resume &amp; FlowCV-style customization with live preview and DOCX/PDF/HTML export.<br><br>
                <b>3. 1,000-Question Interview Bank</b> — Role-specific VVI &amp; practice questions saved per job application.<br><br>
                <b>4. Browser Form Autofill</b> — Playwright-assisted portal filling with human review before submission.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


if not st.session_state["logged_in"]:
    render_3d_geometric_background(mode="login")
    auth_col, _, portal_col = st.columns([1.05, 0.18, 1.15])
    with portal_col:
        st.markdown("<div style='margin-top:2.2rem;'></div>", unsafe_allow_html=True)
        render_kinetic_orbital_portal(height=470)
    with auth_col:
        st.markdown(
            """
            <div class="hero-banner" style="text-align:center;margin-top:2rem;">
                <span class="mono-tag">// CAREERPILOT_AI :: ACCESS PORTAL</span>
                <h1 style="margin:0;font-size:2rem;">Welcome to CareerPilot AI</h1>
                <p style="margin:0.4rem 0 0;color:#94a3b8;font-size:0.95rem;">
                    Sign in to your workspace or register a new profile.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        tab_login, tab_reg = st.tabs(["🔐 Login", "📝 Register"])
        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                login_user = st.text_input("Username *", placeholder="Enter your username", key="login_user_input")
                login_pw = st.text_input("Password *", type="password", placeholder="Enter your password", key="login_pw")
                submitted_login = st.form_submit_button("Login to Workspace", type="primary", use_container_width=True)
            if submitted_login:
                clean_user = sanitize_username(login_user) if login_user.strip() else ""
                if not clean_user or not login_pw.strip():
                    st.error("Both Username and Password are required.")
                elif clean_user not in users:
                    st.error("Invalid username or password.")
                elif tracker.verify_user_auth(clean_user, login_pw):
                    st.session_state["active_user"] = clean_user
                    st.session_state["logged_in"] = True
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
        with tab_reg:
            with st.form("register_form", clear_on_submit=False):
                reg_name = st.text_input("Full Name / Username *", placeholder="e.g. Abhinav")
                reg_pw = st.text_input("Create Password *", type="password", key="reg_pw")
                submitted_reg = st.form_submit_button("Register Account", type="primary", use_container_width=True)
            if submitted_reg:
                if not reg_name.strip() or not reg_pw.strip():
                    st.error("Both Name and Password are required.")
                else:
                    slug = create_user(reg_name.strip())
                    tracker.register_user_auth(slug, reg_name.strip(), reg_pw)
                    st.session_state["active_user"] = slug
                    st.success(f"Registered '{slug}'! Open the 🔐 Login tab, enter '{slug}' and your password, and press Enter.")
    st.stop()

# --- Top Header & Horizontal Navigation Menu ---
active_user = st.session_state["active_user"]
profile = load_user_profile(active_user)
st.markdown(
    f"""
    <div class="top-header">
        <div class="brand-pill">
            <span class="brand-dot"></span>
            <span>CareerPilot AI</span>
            <span style="color:#52525b;font-weight:400;">/</span>
            <span style="font-size:0.85rem;font-weight:500;color:#a1a1aa;">ATS Architecture &amp; Career Studio</span>
        </div>
        <div style="display:inline-flex;align-items:center;font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#c4b5fd;
                    background:rgba(167,139,250,0.12);border:1px solid rgba(167,139,250,0.28);
                    padding:4px 12px;border-radius:999px;">
            <span class="ping-wrap"><span class="ping-ring"></span><span class="ping-core"></span></span>
            {active_user.upper()} · ONLINE
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
nav_cols = st.columns([1, 1.3, 1.3, 1.1, 1.2, 0.7])
for i, nav_label in enumerate(NAV_PAGES):
    btn_type = "primary" if st.session_state["nav_page"] == nav_label else "secondary"
    if nav_cols[i].button(nav_label, key=f"topnav_{i}", type=btn_type, use_container_width=True):
        st.session_state["nav_page"] = nav_label
        st.rerun()
if nav_cols[5].button("🚪 Logout", key="btn_logout", use_container_width=True):
    st.session_state["logged_in"] = False
    st.rerun()

# --- Sidebar: Admin Controls & AI Assistant ---
is_admin = st.session_state["active_user"] == "abhinav"
admin_settings = tracker.get_user_settings("abhinav")

with st.sidebar:
    if is_admin:
        st.markdown("### 👤 Switch User (Admin)")
        selected_user = st.selectbox("Select Saved User", users, index=users.index(st.session_state["active_user"]))
        if selected_user != st.session_state["active_user"]:
            st.session_state["active_user"] = selected_user
            st.rerun()

    active_user = st.session_state["active_user"]
    profile = load_user_profile(active_user)

    if is_admin:
        st.divider()
        st.subheader("AI Integration (Admin Only)")
        provider_list = ["Google Gemini", "OpenAI ChatGPT"]
        def_prov_idx = provider_list.index(admin_settings["ai_provider"]) if admin_settings["ai_provider"] in provider_list else 0

        ai_provider = st.selectbox("AI Provider", provider_list, index=def_prov_idx)
        current_saved_key = (
            admin_settings.get("gemini_key", "")
            if ai_provider == "Google Gemini"
            else admin_settings.get("openai_key", "")
        )
        ai_key_input = st.text_input(
            f"{ai_provider} API Key",
            value=current_saved_key,
            type="password",
            key=f"api_key_input_{ai_provider}",
        )
        if st.button("Save / Connect AI Key"):
            tracker.save_user_settings("abhinav", ai_provider, ai_key_input.strip())
            st.success(f"Saved & connected {ai_provider}!")
            st.rerun()

        ai_api_key = ai_key_input.strip() or current_saved_key
        st.caption(f"Status: {'Connected (' + ai_provider + ')' if ai_api_key else 'Offline mode'}")
    else:
        ai_provider = admin_settings.get("ai_provider", "Google Gemini")
        ai_api_key = (
            admin_settings.get("gemini_key", "")
            if ai_provider == "Google Gemini"
            else admin_settings.get("openai_key", "")
        )
        st.markdown(f"### 👤 {active_user.title()}")
        st.caption("Standard User Workspace")

    with st.expander(f"Ask {ai_provider} Anything"):
        ask_prompt = st.text_area("Your Question", placeholder="e.g. Improve this QA bullet...", height=80, key="sidebar_ask_prompt")
        if st.button(f"Ask {ai_provider}", key="btn_sidebar_ask"):
            if not ai_api_key:
                st.warning("AI is currently in offline mode (Admin has not connected an API key).")
            elif not ask_prompt.strip():
                st.warning("Type a question first.")
            else:
                try:
                    ctx_parts = [f"Active User Profile ({active_user}):\n{json.dumps(profile, indent=2)[:4500]}"]
                    if "tailored" in st.session_state:
                        t_res = st.session_state["tailored"]
                        ctx_parts.append(f"Current Tailored Resume:\nRole: {t_res.target_role}\nSkills: {t_res.skills}\nProjects: {t_res.projects}")
                    if "jd" in st.session_state:
                        cur_jd = st.session_state["jd"]
                        ctx_parts.append(f"Target JD ({cur_jd.job_title} at {cur_jd.company}):\n{cur_jd.raw_text[:4000]}")
                    full_prompt = (
                        "You are CareerPilot AI. Answer using the candidate's verified profile/resume and target JD.\n\n"
                        + "\n\n".join(ctx_parts)
                        + f"\n\nUser Question: {ask_prompt.strip()}"
                    )
                    with st.spinner(f"Asking {ai_provider}..."):
                        ans = run_ai_prompt(full_prompt, provider=ai_provider, api_key=ai_api_key)
                    st.session_state["sidebar_ai_answer"] = ans
                except Exception as exc:
                    st.error(f"{ai_provider} error: {exc}")
        if st.session_state.get("sidebar_ai_answer"):
            st.markdown(st.session_state["sidebar_ai_answer"])

page = st.session_state["nav_page"]
components.html(
    f"""
    <script>
    (function() {{
        const doc = window.parent.document;
        const container = doc.querySelector('.block-container');
        if (container && container.dataset.lastPage !== {json.dumps(page)}) {{
            container.dataset.lastPage = {json.dumps(page)};
            container.style.animation = 'none';
            void container.offsetWidth;
            container.style.animation = 'page3DEnter 0.45s cubic-bezier(0.16, 1, 0.3, 1) forwards';
        }}
    }})();
    </script>
    """,
    height=0,
)

# ==============================================================================
# PAGE 0: HOME
# ==============================================================================
if page == "🏠 Home":
    render_3d_geometric_background(mode="home")
    first_name = (profile.get("personal", {}).get("full_name") or active_user).split()[0].title()
    stats = tracker.get_stats(user_id=active_user)
    total_skills = sum(len(v) for v in profile.get("skills", {}).values())
    edu0 = (profile.get("education") or [{}])[0]

    # Asymmetric Top Split: Hero + Metrics (Left 1.25) | Kinetic 3D Orbital Portal (Right 1.0)
    hero_col, portal_col = st.columns([1.25, 1.0])
    with hero_col:
        st.markdown(
            f"""
            <div class="hero-banner" style="margin-bottom:0.9rem;">
                <span class="mono-tag">// CAREERPILOT_AI :: WORKSPACE [{active_user.upper()}]</span>
                <h1 style="margin:0;font-size:2.45rem;letter-spacing:-0.015em;">Welcome to {first_name}'s Apps</h1>
                <p style="margin:0.55rem 0 0;font-size:0.95rem;color:#a1a1aa;">
                    Editorial ATS Resume Architecture · JD Gap Diagnostics · 1,000-Question Interview Bank
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        r1c1, r1c2, r1c3, r1c4 = st.columns(4)
        r1c1.metric("Jobs Saved", stats["total"])
        r1c2.metric("Applied", stats["applied"])
        r1c3.metric("Interviews", stats["interview"])
        r1c4.metric("Projects", len(profile.get("projects", [])))
    with portal_col:
        render_kinetic_orbital_portal(height=330)

    # Asymmetric 3-Column Bento Grid (1.35 : 1 : 1)
    b1, b2, b3 = st.columns([1.35, 1.0, 1.0])
    with b1:
        st.markdown(
            f"<div class='nav-card'>"
            f"<div class='icon-badge badge-purple'>👤</div>"
            f"<span class='mono-tag'>// IDENTITY &amp; DEGREE</span>"
            f"<h3>{profile.get('personal', {}).get('full_name', active_user)}</h3>"
            f"<p style='color:#a1a1aa;font-size:0.9rem;margin:0;'>"
            f"{profile.get('personal', {}).get('email', '')}<br>"
            f"{profile.get('personal', {}).get('location', '')}<br>"
            f"{edu0.get('degree', 'Add degree in Resume Editing')}</p></div>",
            unsafe_allow_html=True,
        )
    with b2:
        st.markdown(
            f"<div class='nav-card'>"
            f"<div class='icon-badge badge-green'>⚡</div>"
            f"<span class='mono-tag'>// VERIFIED ASSETS</span>"
            f"<h3>{total_skills} Skills</h3>"
            f"<p style='color:#a1a1aa;font-size:0.9rem;margin:0;'>"
            f"<b>Projects:</b> {len(profile.get('projects', []))}<br>"
            f"<b>Experience:</b> {len(profile.get('experience_and_training', []))}<br>"
            f"<b>Certifications:</b> {len(profile.get('certifications', []))}</p></div>",
            unsafe_allow_html=True,
        )
    with b3:
        st.markdown(
            f"<div class='nav-card'>"
            f"<div class='icon-badge badge-amber'>🚀</div>"
            f"<span class='mono-tag'>// ENGINE STATUS</span>"
            f"<h3>ATS Ready</h3>"
            f"<p style='color:#a1a1aa;font-size:0.9rem;margin:0;'>"
            f"<b>Question Bank:</b> 1,000 Qs<br>"
            f"<b>Default Layout:</b> Jake's ATS<br>"
            f"<b>Storage:</b> SQLite Synced</p></div>",
            unsafe_allow_html=True,
        )

# ==============================================================================
# PAGE 1: CHECK ATS ACCORDING TO JD
# ==============================================================================
elif page == "🎯 Check ATS":
    st.title("🎯 Check ATS According to JD")
    st.caption("Upload your resume, paste a job link or JD text, verify ATS parsing & score, and view improvements needed.")

    c_up, c_jd = st.columns([1, 2])
    with c_up:
        ats_resume_file = st.file_uploader("Upload Resume (.pdf or .docx)", type=["pdf", "docx"], key="ats_page_upload")
    with c_jd:
        ats_jd_input = st.text_area(
            "Paste Job Link (URL) or Job Description Text",
            height=160,
            placeholder="https://company.com/careers/job... OR paste full JD text here",
            key="ats_page_jd",
        )

    if st.button("Verify ATS Result", type="primary"):
        if ats_resume_file is None:
            st.error("Please upload your `.pdf` or `.docx` resume first.")
        elif not ats_jd_input.strip():
            st.error("Please paste a job link or job description text.")
        else:
            try:
                up_text = extract_text_from_resume_bytes(ats_resume_file.getvalue(), ats_resume_file.name)
                jd_obj = extract_jd(ats_jd_input)
                ats_res = analyze_ats_match(jd_obj, profile, raw_resume_text=up_text)
                rej_rep = check_ats_rejection_risk(jd_obj, ats_res, profile, resume_text=up_text)
                st.session_state["ats_check_data"] = (ats_resume_file.name, jd_obj, ats_res, rej_rep, up_text)
            except Exception as exc:
                st.error(f"Error analyzing ATS: {exc}")

    if "ats_check_data" in st.session_state:
        fname, jd_obj, ats_res, rej_rep, up_text = st.session_state["ats_check_data"]
        st.divider()
        st.subheader(f"Verify Result — {fname}")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Skill Match", f"{ats_res.estimated_skill_match}%")
        k2.metric("Resume Match", f"{ats_res.estimated_resume_match}%")
        k3.metric("ATS Pass Likelihood", f"{rej_rep.estimated_pass_likelihood}%")
        k4.metric("Rejection Risk", rej_rep.risk_level)

        if rej_rep.risk_level == "Low Risk":
            st.success(f"**Verdict:** {rej_rep.verdict}")
        elif rej_rep.risk_level == "Medium Risk":
            st.warning(f"**Verdict:** {rej_rep.verdict}")
        else:
            st.error(f"**Verdict:** {rej_rep.verdict}")

        st.info(f"**Eligibility:** {ats_res.eligibility_summary}")

        col_ok, col_imp = st.columns(2)
        with col_ok:
            st.markdown("### ✅ Passed Checks & Matched Skills")
            for chk in rej_rep.passed_checks:
                st.write(f"- ✅ {chk}")
            st.write("**Matched Skills:**", ", ".join(ats_res.matched_skills) if ats_res.matched_skills else "None detected")

        with col_imp:
            st.markdown("### 🛠️ Improvements Needed")
            if rej_rep.warnings:
                for w in rej_rep.warnings:
                    st.write(f"- ⚠️ {w}")
            if rej_rep.actionable_fixes:
                for fix in rej_rep.actionable_fixes:
                    st.write(f"- **Fix:** {fix}")
            st.write(
                "**Mandatory Missing Skills, Tools & Methodologies:**",
                ", ".join(ats_res.missing_skills) if ats_res.missing_skills else "None — all mandatory skills covered!",
            )
            if getattr(ats_res, "optional_missing_skills", []):
                st.write(
                    "**Optional / Alternative Skills (Not Mandatory):**",
                    ", ".join(ats_res.optional_missing_skills),
                )

        with st.expander("Extracted Resume Text Preview"):
            st.text_area("Parsed Text", value=up_text[:4000], height=180, disabled=True)

# ==============================================================================
# PAGE 2: CREATE RESUME ACCORDING TO JD
# ==============================================================================
elif page == "📄 Create Resume":
    st.title("📄 Create Resume According to JD")
    st.caption("Paste a job link or JD, tailor your resume, verify details, edit inline, preview, and print in 3 formats.")

    col_in, col_opt = st.columns([3, 1])
    with col_in:
        jd_input = st.text_area(
            "Paste Job Link (URL) or Full Job Description",
            height=160,
            placeholder="https://company.com/careers/job... OR paste full JD text here",
        )
    with col_opt:
        selected_role = st.selectbox("Target Role Focus", ROLE_OPTIONS)
        template_style = st.selectbox("Resume Template", list(TEMPLATE_STYLES.keys()))
        template_file = st.file_uploader("Optional Custom .docx Template", type=["docx"])

    if st.button("Create Tailored Resume", type="primary"):
        try:
            jd = extract_jd(jd_input)
            role_override = None if selected_role == "Auto-detect" else selected_role
            analysis = analyze_ats_match(jd, profile)
            rejection = check_ats_rejection_risk(jd, analysis, profile)
            tailored = customize_resume(profile, jd, target_role=role_override)
            if template_style == "Jake's Resume ATS":
                tailored.summary = ""

            st.session_state["jd"] = jd
            st.session_state["analysis"] = analysis
            st.session_state["rejection"] = rejection
            st.session_state["tailored"] = tailored
            st.session_state["template_style"] = template_style

            safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in f"{jd.company}_{jd.job_title}")[:60]
            docx_out = OUTPUT_DIR / f"Resume_{active_user}_{safe_name}.docx"
            pdf_out = OUTPUT_DIR / f"Resume_{active_user}_{safe_name}.pdf"

            tpl_path = None
            if template_file is not None:
                tpl_path = OUTPUT_DIR / f"uploaded_{template_file.name}"
                tpl_path.parent.mkdir(parents=True, exist_ok=True)
                tpl_path.write_bytes(template_file.getvalue())
            st.session_state["custom_tpl_path"] = str(tpl_path) if tpl_path else None

            export_docx(tailored, docx_out, template_style=template_style, template_path=tpl_path)
            export_pdf(tailored, pdf_out, template_style=template_style)
            st.session_state["docx_out"] = str(docx_out)
            st.session_state["pdf_out"] = str(pdf_out)
        except Exception as exc:
            st.error(f"Error: {exc}")

    if "analysis" in st.session_state:
        jd = st.session_state["jd"]
        analysis = st.session_state["analysis"]
        rejection = st.session_state["rejection"]
        tailored: TailoredResume = st.session_state["tailored"]

        st.divider()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Skill Match", f"{analysis.estimated_skill_match}%")
        c2.metric("Resume Match", f"{analysis.estimated_resume_match}%")
        c3.metric("ATS Pass Likelihood", f"{rejection.estimated_pass_likelihood}%")
        c4.metric("Rejection Risk", rejection.risk_level)

        col_m, col_g = st.columns(2)
        with col_m:
            st.subheader("Matched Skills")
            st.write(", ".join(analysis.matched_skills) if analysis.matched_skills else "None detected")
        with col_g:
            st.subheader("Mandatory Skills, Tools & Methodologies Needed")
            added_missing_skills = []
            if analysis.missing_skills:
                st.caption("Check any skills, tools, or methodologies you already know and want to add:")
                ms_cols = st.columns(3)
                for idx, m_skill in enumerate(analysis.missing_skills):
                    if ms_cols[idx % 3].checkbox(m_skill, key=f"add_missing_{m_skill}"):
                        added_missing_skills.append(m_skill)
                if added_missing_skills and st.button("Save Checked Skills to Profile"):
                    profile.setdefault("skills", {}).setdefault("Additional JD Skills", [])
                    for sk in added_missing_skills:
                        if sk not in profile["skills"]["Additional JD Skills"]:
                            profile["skills"]["Additional JD Skills"].append(sk)
                    save_user_profile(active_user, profile)
                    st.success("Saved to profile!")
            else:
                st.write("None — all mandatory skills covered!")
            if getattr(analysis, "optional_missing_skills", []):
                st.caption(
                    f"**Optional / Alternative Skills (Not Mandatory):** {', '.join(analysis.optional_missing_skills)}"
                )

        # Editing the Resume
        st.divider()
        st.subheader("Editing the Resume (Headings, Order, Skills, Projects)")
        sec_c1, sec_c2, sec_c3, sec_c4, sec_c5, sec_c6 = st.columns(6)
        default_summary_on = st.session_state.get("template_style") != "Jake's Resume ATS"
        inc_summary = sec_c1.checkbox("Summary", value=default_summary_on, key="inc_summary")
        inc_edu = sec_c2.checkbox("Education", value=True, key="inc_edu")
        inc_exp = sec_c3.checkbox("Experience", value=True, key="inc_exp")
        inc_proj = sec_c4.checkbox("Projects", value=True, key="inc_proj")
        inc_skills = sec_c5.checkbox("Skills", value=True, key="inc_skills")
        inc_certs = sec_c6.checkbox("Certifications", value=True, key="inc_certs")

        with st.expander("Customize Section Headings & Position Order (1–6)", expanded=False):
            hc1, hc2, hc3 = st.columns(3)
            h_summary = hc1.text_input("Summary Heading", value="Professional Summary")
            o_summary = hc1.number_input("Summary Position", min_value=1, max_value=6, value=1, step=1)
            h_edu = hc2.text_input("Education Heading", value="Education")
            o_edu = hc2.number_input("Education Position", min_value=1, max_value=6, value=2, step=1)
            h_exp = hc3.text_input("Experience Heading", value="Experience")
            o_exp = hc3.number_input("Experience Position", min_value=1, max_value=6, value=3, step=1)
            hc4, hc5, hc6 = st.columns(3)
            h_proj = hc4.text_input("Projects Heading", value="Projects")
            o_proj = hc4.number_input("Projects Position", min_value=1, max_value=6, value=4, step=1)
            h_skills = hc5.text_input("Skills Heading", value="Technical Skills")
            o_skills = hc5.number_input("Skills Position", min_value=1, max_value=6, value=5, step=1)
            h_certs = hc6.text_input("Certifications Heading", value="Training & Certifications")
            o_certs = hc6.number_input("Certifications Position", min_value=1, max_value=6, value=6, step=1)
            ordered_sections = [
                k for _, k in sorted(
                    [(o_summary, "summary"), (o_edu, "education"), (o_exp, "experience"), (o_proj, "projects"), (o_skills, "skills"), (o_certs, "certifications")],
                    key=lambda x: x[0],
                )
            ]

        edited_summary = st.text_area("Professional Summary", value=tailored.summary, height=70) if inc_summary else ""

        selected_edu = []
        if inc_edu:
            with st.expander("Education (✏️ add/edit & save for next time)", expanded=False):
                with st.popover("➕ Add New Education ✏️"):
                    ne_inst = st.text_input("Institution", key="pop_einst")
                    ne_deg = st.text_input("Degree / Branch", key="pop_edeg")
                    ne_loc = st.text_input("Location", key="pop_eloc")
                    ne_yr = st.text_input("Year / Duration", key="pop_eyr")
                    ne_cgpa = st.text_input("GPA / CGPA", key="pop_ecgpa")
                    if st.button("Save New Education", key="btn_pop_edu") and (ne_inst.strip() or ne_deg.strip()):
                        profile.setdefault("education", []).append({
                            "institution": ne_inst.strip(),
                            "degree": ne_deg.strip(),
                            "location": ne_loc.strip(),
                            "graduation_year": ne_yr.strip(),
                            "cgpa": ne_cgpa.strip(),
                        })
                        save_user_profile(active_user, profile)
                        st.rerun()
                for idx, edu in enumerate(profile.get("education", [])):
                    c_chk, c_pen = st.columns([10, 1])
                    gpa_disp = edu.get("cgpa") or edu.get("cgpa_or_percentage") or ""
                    yr_disp = edu.get("graduation_year", "")
                    lbl = f"{edu.get('degree', '')} — {edu.get('institution', '')} | Year: {yr_disp}" + (f" | GPA: {gpa_disp}" if gpa_disp and gpa_disp != yr_disp else "")
                    if c_chk.checkbox(lbl, value=True, key=f"chk_edu_{idx}"):
                        selected_edu.append(edu)
                    with c_pen.popover("✏️"):
                        e_inst = st.text_input("Institution", value=edu.get("institution", ""), key=f"ep_inst_{idx}")
                        e_deg = st.text_input("Degree", value=edu.get("degree", ""), key=f"ep_deg_{idx}")
                        e_loc = st.text_input("Location", value=edu.get("location", ""), key=f"ep_loc_{idx}")
                        e_yr = st.text_input("Year / Duration", value=str(yr_disp), key=f"ep_yr_{idx}")
                        e_cgpa = st.text_input("GPA / CGPA", value=str(gpa_disp if gpa_disp != yr_disp else ""), key=f"ep_cgpa_{idx}")
                        if st.button("Save", key=f"save_edu_{idx}"):
                            profile["education"][idx].update({"institution": e_inst.strip(), "degree": e_deg.strip(), "location": e_loc.strip(), "graduation_year": e_yr.strip(), "cgpa": e_cgpa.strip()})
                            save_user_profile(active_user, profile)
                            st.rerun()

        selected_exp = []
        if inc_exp:
            with st.expander("Experience (✏️ add/edit & save for next time)", expanded=False):
                with st.popover("➕ Add New Experience / Internship ✏️"):
                    nx_t = st.text_input("Role Title", key="pop_xt")
                    nx_o = st.text_input("Organization / Company", key="pop_xo")
                    nx_d = st.text_input("Duration (e.g. Jun 2024 – Aug 2024)", key="pop_xd")
                    nx_b = st.text_area("Bullets (one per line)", height=75, key="pop_xb")
                    if st.button("Save New Experience", key="btn_pop_exp") and (nx_t.strip() or nx_o.strip()):
                        profile.setdefault("experience_and_training", []).append({
                            "title": nx_t.strip(),
                            "organization": nx_o.strip(),
                            "duration": nx_d.strip(),
                            "bullets": [b.strip() for b in nx_b.splitlines() if b.strip()],
                        })
                        save_user_profile(active_user, profile)
                        st.rerun()
                for idx, exp in enumerate(profile.get("experience_and_training", [])):
                    c_chk, c_pen = st.columns([10, 1])
                    checked = c_chk.checkbox(f"**{exp.get('title', '')}** — *{exp.get('organization', '')}* ({exp.get('duration', '')})", value=True, key=f"chk_exp_{idx}")
                    with c_pen.popover("✏️"):
                        ex_t = st.text_input("Role Title", value=exp.get("title", ""), key=f"ep_xt_{idx}")
                        ex_o = st.text_input("Organization", value=exp.get("organization", ""), key=f"ep_xo_{idx}")
                        ex_d = st.text_input("Duration", value=exp.get("duration", ""), key=f"ep_xd_{idx}")
                        ex_b = st.text_area("Bullets", value="\n".join(exp.get("bullets", [])), height=80, key=f"ep_xb_{idx}")
                        if st.button("Save", key=f"save_exp_{idx}"):
                            profile["experience_and_training"][idx].update({"title": ex_t.strip(), "organization": ex_o.strip(), "duration": ex_d.strip(), "bullets": [b.strip() for b in ex_b.splitlines() if b.strip()]})
                            save_user_profile(active_user, profile)
                            st.rerun()
                    if checked:
                        selected_exp.append(exp)

        selected_skills = {}
        if inc_skills:
            with st.expander("Technical Skills (✏️ add/edit & save for next time)", expanded=True):
                with st.popover("➕ Add New Skill Subheading ✏️"):
                    ns_cat = st.text_input("New Subheading", key="ns_cat")
                    ns_vals = st.text_input("Skills (comma-separated)", key="ns_vals")
                    if st.button("Save New Skill Heading", key="btn_ns") and ns_cat.strip() and ns_vals.strip():
                        profile.setdefault("skills", {})[ns_cat.strip()] = [s.strip() for s in ns_vals.split(",") if s.strip()]
                        save_user_profile(active_user, profile)
                        st.rerun()
                jd_skills_low = {s.lower() for s in jd.skills}
                for cat, items in list(profile.get("skills", {}).items()):
                    if not items:
                        continue
                    h_col, pen_col = st.columns([10, 1])
                    h_col.markdown(f"**{cat}**")
                    with pen_col.popover("✏️"):
                        new_cat = st.text_input("Subheading", value=cat, key=f"ren_cat_{cat}")
                        add_sk = st.text_input("Add Skills (comma-separated)", key=f"add_sk_{cat}")
                        full_sk = st.text_area("Full List", value=", ".join(items), height=70, key=f"full_sk_{cat}")
                        if st.button("Save Skills", key=f"save_sk_{cat}"):
                            upd = [s.strip() for s in full_sk.split(",") if s.strip()]
                            for s in add_sk.split(","):
                                if s.strip() and s.strip() not in upd:
                                    upd.append(s.strip())
                            t_cat = new_cat.strip() or cat
                            if t_cat != cat:
                                profile["skills"].pop(cat, None)
                            profile["skills"][t_cat] = upd
                            save_user_profile(active_user, profile)
                            st.rerun()
                    sk_cols = st.columns(4)
                    chosen = [sk for i, sk in enumerate(items) if sk_cols[i % 4].checkbox(sk, value=(sk.lower() in jd_skills_low) or (i < 6), key=f"chk_sk_{cat}_{sk}")]
                    if chosen:
                        selected_skills[cat] = chosen
                if added_missing_skills:
                    selected_skills.setdefault("Additional Position Skills", []).extend(added_missing_skills)

        selected_projects = []
        if inc_proj:
            with st.expander("Projects (✏️ add/edit & save for next time)", expanded=True):
                with st.popover("➕ Add New Project ✏️"):
                    qp_name = st.text_input("Project Heading", key="pop_pname")
                    qp_tech = st.text_input("Tech Subheading (comma-separated)", key="pop_ptech")
                    qp_bul = st.text_area("Bullets (one per line)", height=75, key="pop_pbul")
                    if st.button("Save New Project", key="btn_pop_proj") and qp_name.strip():
                        profile.setdefault("projects", []).append({"name": qp_name.strip(), "role_tags": [tailored.target_role], "tech_stack": [s.strip() for s in qp_tech.split(",") if s.strip()], "bullets": [b.strip() for b in qp_bul.splitlines() if b.strip()]})
                        save_user_profile(active_user, profile)
                        st.rerun()
                top_proj_names = {p.get("name") for p in tailored.projects}
                for idx, proj in enumerate(profile.get("projects", [])):
                    pname = proj.get("name", f"Project {idx + 1}")
                    ptech = ", ".join(proj.get("tech_stack", []))
                    c_chk, c_pen = st.columns([10, 1])
                    p_checked = c_chk.checkbox(f"**{pname}** — *{ptech}*", value=(pname in top_proj_names), key=f"chk_proj_{idx}")
                    with c_pen.popover("✏️"):
                        ep_n = st.text_input("Heading", value=pname, key=f"ep_pn_{idx}")
                        ep_t = st.text_input("Subheading", value=ptech, key=f"ep_pt_{idx}")
                        ep_b = st.text_area("Bullets", value="\n".join(proj.get("bullets", [])), height=80, key=f"ep_pb_{idx}")
                        if st.button("Save Project", key=f"save_proj_{idx}"):
                            profile["projects"][idx].update({"name": ep_n.strip() or pname, "tech_stack": [s.strip() for s in ep_t.split(",") if s.strip()], "bullets": [b.strip() for b in ep_b.splitlines() if b.strip()]})
                            save_user_profile(active_user, profile)
                            st.rerun()
                    if p_checked:
                        selected_projects.append(proj)

        selected_certs = []
        if inc_certs:
            with st.expander("Training & Certifications (✏️ add & save for next time)", expanded=False):
                with st.popover("➕ Add New Certification ✏️"):
                    nc_val = st.text_input("Certification / Training", key="pop_cert")
                    if st.button("Save New Certification", key="btn_pop_cert") and nc_val.strip():
                        profile.setdefault("certifications", []).append(nc_val.strip())
                        save_user_profile(active_user, profile)
                        st.rerun()
                for idx, cert in enumerate(profile.get("certifications", [])):
                    if st.checkbox(str(cert), value=True, key=f"chk_cert_{idx}"):
                        selected_certs.append(str(cert))

        preview_resume = TailoredResume(
            target_role=tailored.target_role,
            personal=tailored.personal,
            summary=edited_summary.strip() if inc_summary else "",
            skills=selected_skills,
            education=selected_edu,
            experience_and_training=selected_exp,
            projects=selected_projects,
            certifications=selected_certs,
            section_titles={
                "summary": h_summary.strip() or "Professional Summary",
                "education": h_edu.strip() or "Education",
                "experience": h_exp.strip() or "Experience",
                "projects": h_proj.strip() or "Projects",
                "skills": h_skills.strip() or "Technical Skills",
                "certifications": h_certs.strip() or "Training & Certifications",
            },
            section_order=ordered_sections,
        )

        with st.expander("Design & Layout Studio (Optional — Auto-set from Template)", expanded=False):
            d_c1, d_c2, d_c3 = st.columns(3)
            cur_tpl = st.session_state.get("template_style", "Jake's Resume ATS")
            font_preset = d_c1.selectbox("Font Family", list(FONT_PRESETS.keys()), index=0 if cur_tpl == "Jake's Resume ATS" else 1)
            layout_mode = d_c2.selectbox("Column Layout", ["One-Column ATS", "Two-Column Modern"])
            header_align = d_c3.selectbox("Header Alignment", ["Center", "Left"], index=0 if cur_tpl == "Jake's Resume ATS" else 1)
            d_c4, d_c5, d_c6 = st.columns(3)
            accent_hex = d_c4.color_picker("Accent Color", value=TEMPLATE_STYLES.get(cur_tpl, {}).get("accent_hex", "#000000"))
            page_size = d_c5.selectbox("Page Format", ["LETTER", "A4"])
            heading_caps = d_c6.selectbox("Heading Capitalization", ["UPPERCASE", "Capitalize"])
            d_c7, d_c8, d_c9 = st.columns(3)
            margin_in = d_c7.slider("Margin (in)", 0.30, 0.60, 0.42, 0.02)
            resume_scale = d_c8.slider("Font & Spacing Scale", 0.85, 1.15, 1.0, 0.05)
            line_height = d_c9.slider("Line Height", 1.10, 1.50, 1.25, 0.05)
            d_c10, d_c11, d_c12 = st.columns(3)
            contact_sep = d_c10.selectbox("Contact Separator", [" | ", " • "])
            show_dividers = d_c11.checkbox("Show Section Dividers", value=True)
            show_role_subtitle = d_c12.checkbox("Show Target Role Subtitle", value=False)

        design_options = {
            "font_preset": font_preset,
            "layout_mode": layout_mode,
            "header_align": header_align,
            "accent_hex": accent_hex,
            "page_size": page_size,
            "heading_caps": heading_caps,
            "margin_in": margin_in,
            "line_height": line_height,
            "contact_sep": contact_sep,
            "show_dividers": show_dividers,
            "show_role_subtitle": show_role_subtitle,
        }

        if st.button("Update Preview & Re-Generate Printing Formats", type="primary"):
            st.session_state["tailored"] = preview_resume
            export_docx(preview_resume, st.session_state["docx_out"], template_style=cur_tpl, template_path=st.session_state.get("custom_tpl_path"), scale=resume_scale, design_options=design_options)
            export_pdf(preview_resume, st.session_state["pdf_out"], template_style=cur_tpl, scale=resume_scale, design_options=design_options)
            st.success("Preview and all 3 printing formats updated!")

        # Preview
        st.divider()
        st.subheader("Resume Preview")
        pdf_path = Path(st.session_state["pdf_out"])
        docx_path = Path(st.session_state["docx_out"])
        if pdf_path.exists():
            pages = get_pdf_page_count(pdf_path)
            if pages == 1:
                st.success("PDF Page Check: **1 page** (ATS 1-page standard)")
            else:
                st.warning(f"PDF Page Check: **{pages} pages**")

        html_prev = render_resume_html_preview(preview_resume, template_style=cur_tpl, scale=resume_scale, design_options=design_options)
        pv_mode = st.radio("Preview Layout", ["Hidden", "Full-Page Review", "Split Page"], horizontal=True, index=1 if st.session_state.get("show_review", False) else 0)
        if pv_mode == "Hidden":
            if st.button("Show the Review"):
                st.session_state["show_review"] = True
                st.rerun()
        elif pv_mode == "Full-Page Review":
            st.session_state["show_review"] = True
            components.html(html_prev, height=1120, scrolling=True)
        else:
            st.session_state["show_review"] = True
            sp_l, sp_r = st.columns([1, 2])
            with sp_l:
                st.markdown(verify_resume_offline(preview_resume.personal, preview_resume.education, preview_resume.projects, preview_resume.skills, jd.skills))
            with sp_r:
                components.html(html_prev, height=1120, scrolling=True)

        # Verify by Gemini / Offline
        v_col1, v_col2 = st.columns(2)
        with v_col1:
            if st.button(f"Verify by {ai_provider} / Offline Audit"):
                if ai_api_key.strip():
                    full_resume_text = (
                        f"Name: {preview_resume.personal.get('full_name')}\n"
                        f"Email: {preview_resume.personal.get('email')} | Phone: {preview_resume.personal.get('phone')}\n"
                        f"Summary: {preview_resume.summary}\n"
                        f"Education: {json.dumps(preview_resume.education)}\n"
                        f"Experience: {json.dumps(preview_resume.experience_and_training)}\n"
                        f"Projects: {json.dumps(preview_resume.projects)}\n"
                        f"Skills: {json.dumps(preview_resume.skills)}\n"
                        f"Certifications: {json.dumps(preview_resume.certifications)}"
                    )
                    try:
                        with st.spinner(f"Verifying via {ai_provider}..."):
                            st.markdown(
                                verify_resume_with_ai(
                                    full_resume_text,
                                    json.dumps(profile, indent=2),
                                    jd.raw_text,
                                    ai_api_key.strip(),
                                    provider=ai_provider,
                                )
                            )
                    except Exception as exc:
                        st.warning(f"{ai_provider} unavailable ({exc}). Showing offline verification:")
                        st.markdown(verify_resume_offline(preview_resume.personal, preview_resume.education, preview_resume.projects, preview_resume.skills, jd.skills))
                else:
                    st.markdown(verify_resume_offline(preview_resume.personal, preview_resume.education, preview_resume.projects, preview_resume.skills, jd.skills))
        with v_col2:
            if st.button("Draft Tailored Cover Letter"):
                st.session_state["cover_letter"] = draft_cover_letter(preview_resume.personal, jd.job_title, jd.company, jd.raw_text, analysis.matched_skills)
        if st.session_state.get("cover_letter"):
            st.text_area("Cover Letter", value=st.session_state["cover_letter"], height=160)

        # 3 Printing Formats + Save to Jobs Applied
        st.subheader("3 Printing Formats & Save")
        p1, p2, p3, p4 = st.columns(4)
        p1.download_button("1. Print Format: PDF", data=pdf_path.read_bytes(), file_name=pdf_path.name, mime="application/pdf")
        p2.download_button("2. Print Format: DOCX", data=docx_path.read_bytes(), file_name=docx_path.name, mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        p3.download_button("3. Print Format: HTML", data=f"<!DOCTYPE html><html><body>{html_prev}</body></html>", file_name=pdf_path.with_suffix(".html").name, mime="text/html")
        if p4.button("Save to Jobs Applied"):
            app_id = tracker.add_application(
                user_id=active_user,
                company=jd.company,
                role=jd.job_title,
                job_url=jd.source_url or "",
                jd_text=jd.raw_text,
                match_score=analysis.estimated_resume_match,
                status="Applied",
                docx_path=str(docx_path),
                pdf_path=str(pdf_path),
            )
            st.success(f"Saved Job ID #{app_id} to {active_user}'s Jobs Applied!")

# ==============================================================================
# PAGE 3: USER WORKSPACE (SAVED USERS, JOBS APPLIED, 1000-QUESTION PREP, RESUMES, SKILLS, PROJECTS)
# ==============================================================================
elif page == "👤 User Workspace":
    st.title(f"👤 User Workspace — {active_user}")
    u_tab_jobs, u_tab_resumes, u_tab_skills, u_tab_projects, u_tab_other = st.tabs(
        [
            "3.1.1 Jobs Applied",
            "3.1.2 Resumes Saved",
            "3.1.3 Skills Saved",
            "3.1.4 Projects Saved",
            "3.1.5 Education, Experience & Certs",
        ]
    )

    with u_tab_jobs:
        apps = tracker.list_applications(user_id=active_user)
        f1, f2 = st.columns([2, 1])
        search_q = f1.text_input("Filter by Job ID, Job Name, Company, or Position", placeholder="e.g. Amazon or QA or #1")
        status_f = f2.selectbox("Filter by Status", ["All", "Prepared", "Applied", "Interview", "Rejected", "Offer"])

        filtered = []
        for a in apps:
            if status_f != "All" and a["status"] != status_f:
                continue
            blob = f"#{a['id']} {a['role']} {a['company']} {a['status']}".lower()
            if search_q.strip() and search_q.strip().lower() not in blob:
                continue
            filtered.append(a)

        if filtered:
            for a in filtered:
                jc1, jc2, jc3, jc4, jc5 = st.columns([1, 3, 2, 1.5, 2.5])
                jc1.write(f"**#{a['id']}**")
                jc2.write(f"**{a['role']}**")
                jc3.write(f"{a['company']} ({a['status']})")
                jc4.write(f"Match: **{a['match_score']}%**")
                with jc5:
                    b_open, b_edit, b_del = st.columns(3)
                    if b_open.button("Open", key=f"open_job_{a['id']}"):
                        st.session_state["opened_job_id"] = a["id"]
                    with b_edit.popover("✏️"):
                        ej_role = st.text_input("Job Name / Role", value=a["role"], key=f"ej_r_{a['id']}")
                        ej_comp = st.text_input("Company", value=a["company"], key=f"ej_c_{a['id']}")
                        ej_stat = st.selectbox(
                            "Status",
                            ["Prepared", "Applied", "Interview", "Rejected", "Offer"],
                            index=["Prepared", "Applied", "Interview", "Rejected", "Offer"].index(a["status"])
                            if a["status"] in ["Prepared", "Applied", "Interview", "Rejected", "Offer"]
                            else 0,
                            key=f"ej_s_{a['id']}",
                        )
                        if st.button("Save", key=f"ej_save_{a['id']}"):
                            tracker.update_application_details(a["id"], ej_comp.strip(), ej_role.strip(), ej_stat)
                            st.success("Updated!")
                            st.rerun()
                    if b_del.button("🗑️", key=f"del_job_{a['id']}"):
                        tracker.delete_application(a["id"])
                        if st.session_state.get("opened_job_id") == a["id"]:
                            st.session_state.pop("opened_job_id", None)
                        st.rerun()

            opened_id = st.session_state.get("opened_job_id")
            sel_job = next((a for a in filtered if a["id"] == opened_id), None)
            if sel_job is not None:
                st.divider()
                st.markdown(f"## 📌 Job ID #{sel_job['id']}: {sel_job['role']} at {sel_job['company']}")
                plan = build_jd_study_plan(sel_job.get("jd_text") or "")

                st.markdown("### 1. Skills Needed")
                chips_html = "".join(f"<span class='chip'>{s}</span>" for s in plan["skills_needed"])
                st.markdown(chips_html, unsafe_allow_html=True)

                st.markdown("### 2. Topics Need to Be Covered")
                for t in plan["topics"]:
                    st.write(f"- **{t}**")

                st.markdown("### 3. Subtopics Need to Be Covered")
                for topic_name, subs in plan["subtopics"].items():
                    st.write(f"**{topic_name}:** " + " • ".join(subs))

                st.markdown("### 4. Interview Questions (1,000 Questions — First 100 Very Very Important)")
                q_filter_skill = st.selectbox("Filter Questions by Skill / Topic", ["All Skills"] + plan["topics"])
                all_qs = plan["questions"]
                if q_filter_skill != "All Skills":
                    all_qs = [q for q in all_qs if q["skill"].lower() == q_filter_skill.lower()]

                page_size = 20
                total_qs = len(all_qs)
                total_pages = max(1, (total_qs + page_size - 1) // page_size)
                q_page_key = f"q_page_{sel_job['id']}_{q_filter_skill}"
                if q_page_key not in st.session_state:
                    st.session_state[q_page_key] = 1

                cur_p = min(st.session_state[q_page_key], total_pages)
                start_i = (cur_p - 1) * page_size
                end_i = min(start_i + page_size, total_qs)

                st.caption(f"Showing questions **{start_i + 1}–{end_i}** of **{total_qs}** (First 100 are **VVI — Very Very Important**)")
                for idx_q in range(start_i, end_i):
                    item = all_qs[idx_q]
                    badge = "<span class='vvi-badge'>VVI</span>" if item["priority"] == "VVI" else "<span class='prac-badge'>Practice</span>"
                    st.markdown(f"{badge} **Q{idx_q + 1} [{item['skill']}]:** {item['question']}", unsafe_allow_html=True)

                nav_p1, nav_p2, nav_p3 = st.columns([1, 2, 1])
                with nav_p1:
                    if st.button("⬅ Previous", disabled=(cur_p <= 1), key=f"prev_{q_page_key}"):
                        st.session_state[q_page_key] = cur_p - 1
                        st.rerun()
                with nav_p2:
                    st.markdown(f"<div style='text-align:center;'>Page <b>{cur_p}</b> of <b>{total_pages}</b></div>", unsafe_allow_html=True)
                with nav_p3:
                    if st.button("Next ➡", disabled=(cur_p >= total_pages), key=f"next_{q_page_key}"):
                        st.session_state[q_page_key] = cur_p + 1
                        st.rerun()
        else:
            st.info("No saved jobs match your filter yet. Create a resume in Section 2 and click 'Save to Jobs Applied'.")

    with u_tab_resumes:
        st.subheader(f"Saved Resumes for {active_user}")
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        files = sorted(
            [f for f in OUTPUT_DIR.iterdir() if f.is_file() and f.suffix.lower() in {".pdf", ".docx"} and active_user in f.name.lower()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if files:
            for f in files:
                rc1, rc2, rc3 = st.columns([4, 1, 1])
                rc1.write(f"📄 **{f.name}** ({round(f.stat().st_size / 1024, 1)} KB)")
                rc2.download_button("Download", data=f.read_bytes(), file_name=f.name, key=f"dl_saved_{f.name}")
                if rc3.button("🗑️ Delete", key=f"del_saved_{f.name}"):
                    f.unlink(missing_ok=True)
                    st.rerun()
        else:
            st.info("No saved resumes found yet for this user.")

    with u_tab_skills:
        st.subheader(f"Saved Skills for {active_user}")
        with st.popover("➕ Add New Skill Category ✏️"):
            uw_scat = st.text_input("Category / Subheading", key="uw_scat")
            uw_svals = st.text_input("Skills (comma-separated)", key="uw_svals")
            if st.button("Save Skill Category", key="uw_btn_add_sk") and uw_scat.strip():
                profile.setdefault("skills", {})[uw_scat.strip()] = [s.strip() for s in uw_svals.split(",") if s.strip()]
                save_user_profile(active_user, profile)
                st.success("Skill category saved!")
                st.rerun()
        for cat, items in list(profile.get("skills", {}).items()):
            sc1, sc2, sc3 = st.columns([8, 1, 1])
            sc1.markdown(f"**{cat}:** {', '.join(items) if items else '*(empty)*'}")
            with sc2.popover("✏️"):
                ed_sk = st.text_area(f"Skills in {cat} (comma-separated)", value=", ".join(items), height=70, key=f"uw_ed_sk_{cat}")
                if st.button("Save", key=f"uw_save_sk_{cat}"):
                    profile["skills"][cat] = [s.strip() for s in ed_sk.split(",") if s.strip()]
                    save_user_profile(active_user, profile)
                    st.rerun()
            if sc3.button("🗑️", key=f"uw_del_sk_{cat}"):
                profile["skills"].pop(cat, None)
                save_user_profile(active_user, profile)
                st.rerun()

    with u_tab_projects:
        st.subheader(f"Saved Projects for {active_user}")
        with st.popover("➕ Add New Project ✏️"):
            uw_pn = st.text_input("Project Name", key="uw_pn")
            uw_pt = st.text_input("Tech Stack (comma-separated)", key="uw_pt")
            uw_pb = st.text_area("Bullets (one per line)", height=80, key="uw_pb")
            if st.button("Save Project", key="uw_btn_add_proj") and uw_pn.strip():
                profile.setdefault("projects", []).append({
                    "name": uw_pn.strip(),
                    "tech_stack": [s.strip() for s in uw_pt.split(",") if s.strip()],
                    "bullets": [b.strip() for b in uw_pb.splitlines() if b.strip()],
                })
                save_user_profile(active_user, profile)
                st.success("Project saved!")
                st.rerun()
        if not profile.get("projects"):
            st.info("No saved projects yet. Click '➕ Add New Project ✏️' above to add one.")
        for idx, proj in enumerate(profile.get("projects", [])):
            pc1, pc2, pc3 = st.columns([8, 1, 1])
            pc1.markdown(f"**{idx + 1}. {proj.get('name', '')}** | *{', '.join(proj.get('tech_stack', []))}*")
            for b in proj.get("bullets", []):
                pc1.write(f"- {b}")
            with pc2.popover("✏️"):
                ep_n = st.text_input("Project Name", value=proj.get("name", ""), key=f"uw_epn_{idx}")
                ep_t = st.text_input("Tech Stack", value=", ".join(proj.get("tech_stack", [])), key=f"uw_ept_{idx}")
                ep_b = st.text_area("Bullets", value="\n".join(proj.get("bullets", [])), height=80, key=f"uw_epb_{idx}")
                if st.button("Save", key=f"uw_save_p_{idx}"):
                    profile["projects"][idx].update({
                        "name": ep_n.strip() or proj.get("name", ""),
                        "tech_stack": [s.strip() for s in ep_t.split(",") if s.strip()],
                        "bullets": [b.strip() for b in ep_b.splitlines() if b.strip()],
                    })
                    save_user_profile(active_user, profile)
                    st.rerun()
            if pc3.button("🗑️", key=f"uw_del_p_{idx}"):
                profile["projects"].pop(idx)
                save_user_profile(active_user, profile)
                st.rerun()

    with u_tab_other:
        st.subheader("Education, Experience & Certifications Saved")
        add_c1, add_c2, add_c3 = st.columns(3)
        with add_c1.popover("➕ Add Education ✏️"):
            uw_ei = st.text_input("Institution", key="uw_ei")
            uw_ed = st.text_input("Degree / Branch", key="uw_ed")
            uw_el = st.text_input("Location", key="uw_el")
            uw_ey = st.text_input("Year / Duration", key="uw_ey")
            uw_eg = st.text_input("GPA / CGPA", key="uw_eg")
            if st.button("Save Education", key="uw_btn_add_edu") and (uw_ei.strip() or uw_ed.strip()):
                profile.setdefault("education", []).append({
                    "institution": uw_ei.strip(),
                    "degree": uw_ed.strip(),
                    "location": uw_el.strip(),
                    "graduation_year": uw_ey.strip(),
                    "cgpa": uw_eg.strip(),
                })
                save_user_profile(active_user, profile)
                st.rerun()
        with add_c2.popover("➕ Add Experience ✏️"):
            uw_xt = st.text_input("Role Title", key="uw_xt")
            uw_xo = st.text_input("Organization / Company", key="uw_xo")
            uw_xd = st.text_input("Duration", key="uw_xd")
            uw_xb = st.text_area("Bullets (one per line)", height=80, key="uw_xb")
            if st.button("Save Experience", key="uw_btn_add_exp") and (uw_xt.strip() or uw_xo.strip()):
                profile.setdefault("experience_and_training", []).append({
                    "title": uw_xt.strip(),
                    "organization": uw_xo.strip(),
                    "duration": uw_xd.strip(),
                    "bullets": [b.strip() for b in uw_xb.splitlines() if b.strip()],
                })
                save_user_profile(active_user, profile)
                st.rerun()
        with add_c3.popover("➕ Add Certification ✏️"):
            uw_ct = st.text_input("Certification / Training", key="uw_ct")
            if st.button("Save Certification", key="uw_btn_add_cert") and uw_ct.strip():
                profile.setdefault("certifications", []).append(uw_ct.strip())
                save_user_profile(active_user, profile)
                st.rerun()

        st.markdown("#### 🎓 Education")
        for idx, edu in enumerate(profile.get("education", [])):
            ec1, ec2, ec3 = st.columns([8, 1, 1])
            gpa_disp = edu.get("cgpa") or edu.get("cgpa_or_percentage") or ""
            yr_disp = edu.get("graduation_year", "")
            ec1.write(f"🎓 **{edu.get('degree', '')}** — {edu.get('institution', '')} ({yr_disp})" + (f" | GPA: {gpa_disp}" if gpa_disp and gpa_disp != yr_disp else ""))
            with ec2.popover("✏️"):
                ee_i = st.text_input("Institution", value=edu.get("institution", ""), key=f"uw_eei_{idx}")
                ee_d = st.text_input("Degree / Branch", value=edu.get("degree", ""), key=f"uw_eed_{idx}")
                ee_l = st.text_input("Location", value=edu.get("location", ""), key=f"uw_eel_{idx}")
                ee_y = st.text_input("Year / Duration", value=str(yr_disp), key=f"uw_eey_{idx}")
                ee_g = st.text_input("GPA / CGPA", value=str(gpa_disp if gpa_disp != yr_disp else ""), key=f"uw_eeg_{idx}")
                if st.button("Save", key=f"uw_save_edu_{idx}"):
                    profile["education"][idx].update({"institution": ee_i.strip(), "degree": ee_d.strip(), "location": ee_l.strip(), "graduation_year": ee_y.strip(), "cgpa": ee_g.strip()})
                    save_user_profile(active_user, profile)
                    st.rerun()
            if ec3.button("🗑️", key=f"uw_del_edu_{idx}"):
                profile["education"].pop(idx)
                save_user_profile(active_user, profile)
                st.rerun()

        st.markdown("#### 💼 Experience & Internships")
        if not profile.get("experience_and_training"):
            st.info("No saved experience yet. Click '➕ Add Experience ✏️' above to add one.")
        for idx, exp in enumerate(profile.get("experience_and_training", [])):
            xc1, xc2, xc3 = st.columns([8, 1, 1])
            xc1.write(f"💼 **{exp.get('title', '')}** — {exp.get('organization', '')} ({exp.get('duration', '')})")
            with xc2.popover("✏️"):
                ex_t = st.text_input("Role Title", value=exp.get("title", ""), key=f"uw_ext_{idx}")
                ex_o = st.text_input("Organization", value=exp.get("organization", ""), key=f"uw_exo_{idx}")
                ex_d = st.text_input("Duration", value=exp.get("duration", ""), key=f"uw_exd_{idx}")
                ex_b = st.text_area("Bullets", value="\n".join(exp.get("bullets", [])), height=80, key=f"uw_exb_{idx}")
                if st.button("Save", key=f"uw_save_exp_{idx}"):
                    profile["experience_and_training"][idx].update({"title": ex_t.strip(), "organization": ex_o.strip(), "duration": ex_d.strip(), "bullets": [b.strip() for b in ex_b.splitlines() if b.strip()]})
                    save_user_profile(active_user, profile)
                    st.rerun()
            if xc3.button("🗑️", key=f"uw_del_exp_{idx}"):
                profile["experience_and_training"].pop(idx)
                save_user_profile(active_user, profile)
                st.rerun()

        st.markdown("#### 🏅 Certifications & Training")
        for idx, cert in enumerate(profile.get("certifications", [])):
            cc1, cc2, cc3 = st.columns([8, 1, 1])
            cc1.write(f"🏅 {cert}")
            with cc2.popover("✏️"):
                ec_v = st.text_input("Certification", value=str(cert), key=f"uw_ecv_{idx}")
                if st.button("Save", key=f"uw_save_cert_{idx}"):
                    profile["certifications"][idx] = ec_v.strip()
                    save_user_profile(active_user, profile)
                    st.rerun()
            if cc3.button("🗑️", key=f"uw_del_cert_{idx}"):
                profile["certifications"].pop(idx)
                save_user_profile(active_user, profile)
                st.rerun()

# ==============================================================================
# PAGE 4: RESUME EDITING & AUTOFILL
# ==============================================================================
elif page == "✏️ Resume Editing":
    st.title(f"✏️ Resume Editing & Autofill — {active_user}")
    ed_tab, af_tab = st.tabs(["Edit Master Profile & Resume Data", "Playwright Browser Autofill"])

    with ed_tab:
        with st.expander("Personal & Contact Info", expanded=True):
            p = profile.setdefault("personal", {})
            p["full_name"] = st.text_input("Full Name", value=p.get("full_name", ""))
            c_e, c_ph = st.columns(2)
            p["email"] = c_e.text_input("Email", value=p.get("email", ""))
            p["phone"] = c_ph.text_input("Phone", value=p.get("phone", ""))
            c_loc, c_li = st.columns(2)
            p["location"] = c_loc.text_input("Location", value=p.get("location", ""))
            p["linkedin"] = c_li.text_input("LinkedIn", value=p.get("linkedin", ""))
            p["github"] = st.text_input("GitHub", value=p.get("github", ""))
            if st.button("Save Personal Info"):
                save_user_profile(active_user, profile)
                st.success("Saved!")

        with st.expander("Education (Add / Edit / Delete)", expanded=False):
            edus = profile.setdefault("education", [])
            for idx, edu in enumerate(edus):
                e1, e2 = st.columns(2)
                edu["institution"] = e1.text_input("Institution", value=edu.get("institution", ""), key=f"p4_edu_i_{idx}")
                edu["degree"] = e2.text_input("Degree", value=edu.get("degree", ""), key=f"p4_edu_d_{idx}")
                e3, e4, e5 = st.columns(3)
                edu["location"] = e3.text_input("Location", value=edu.get("location", ""), key=f"p4_edu_l_{idx}")
                edu["graduation_year"] = e4.text_input("Graduation Year / Duration", value=str(edu.get("graduation_year", "")), key=f"p4_edu_y_{idx}")
                edu["cgpa"] = e5.text_input("GPA / CGPA / %", value=str(edu.get("cgpa") or edu.get("cgpa_or_percentage") or ""), key=f"p4_edu_g_{idx}")
                if st.button(f"🗑️ Delete Education {idx + 1}", key=f"p4_del_edu_{idx}"):
                    edus.pop(idx)
                    save_user_profile(active_user, profile)
                    st.rerun()
                st.divider()
            if edus and st.button("Save All Education"):
                save_user_profile(active_user, profile)
                st.success("Saved!")
            st.markdown("#### ➕ Add New Education")
            ne1, ne2 = st.columns(2)
            p4_ne_inst = ne1.text_input("New Institution", key="p4_ne_inst")
            p4_ne_deg = ne2.text_input("New Degree", key="p4_ne_deg")
            ne3, ne4, ne5 = st.columns(3)
            p4_ne_loc = ne3.text_input("New Location", key="p4_ne_loc")
            p4_ne_yr = ne4.text_input("New Year / Duration", placeholder="2021 - 2024", key="p4_ne_yr")
            p4_ne_gpa = ne5.text_input("New GPA / CGPA", placeholder="7.8 CGPA", key="p4_ne_gpa")
            if st.button("Add Education"):
                if p4_ne_inst.strip() and p4_ne_deg.strip():
                    edus.append({"institution": p4_ne_inst.strip(), "degree": p4_ne_deg.strip(), "location": p4_ne_loc.strip(), "graduation_year": p4_ne_yr.strip(), "cgpa": p4_ne_gpa.strip()})
                    save_user_profile(active_user, profile)
                    st.success("Added Education!")
                    st.rerun()

        with st.expander("Experience & Internships (Add / Edit / Delete)", expanded=False):
            exps = profile.setdefault("experience_and_training", [])
            for idx, exp in enumerate(exps):
                x1, x2, x3 = st.columns(3)
                exp["title"] = x1.text_input("Role Title", value=exp.get("title", ""), key=f"p4_ex_t_{idx}")
                exp["organization"] = x2.text_input("Organization", value=exp.get("organization", ""), key=f"p4_ex_o_{idx}")
                exp["duration"] = x3.text_input("Duration", value=exp.get("duration", ""), key=f"p4_ex_d_{idx}")
                xb = st.text_area("Bullets (one per line)", value="\n".join(exp.get("bullets", [])), height=75, key=f"p4_ex_b_{idx}")
                exp["bullets"] = [b.strip() for b in xb.splitlines() if b.strip()]
                if st.button(f"🗑️ Delete Experience {idx + 1}", key=f"p4_del_ex_{idx}"):
                    exps.pop(idx)
                    save_user_profile(active_user, profile)
                    st.rerun()
                st.divider()
            if exps and st.button("Save All Experience"):
                save_user_profile(active_user, profile)
                st.success("Saved!")
            st.markdown("#### ➕ Add New Experience / Internship")
            nx1, nx2, nx3 = st.columns(3)
            p4_nx_t = nx1.text_input("Role Title", placeholder="e.g. QA Intern", key="p4_nx_t")
            p4_nx_o = nx2.text_input("Organization", placeholder="e.g. TechCorp", key="p4_nx_o")
            p4_nx_d = nx3.text_input("Duration", placeholder="e.g. Jan 2025 - Mar 2025", key="p4_nx_d")
            p4_nx_b = st.text_area("Bullets (one per line)", height=75, key="p4_nx_b")
            if st.button("Add Experience"):
                if p4_nx_t.strip():
                    exps.append({"title": p4_nx_t.strip(), "organization": p4_nx_o.strip(), "duration": p4_nx_d.strip(), "role_tags": [], "bullets": [b.strip() for b in p4_nx_b.splitlines() if b.strip()]})
                    save_user_profile(active_user, profile)
                    st.success("Added Experience!")
                    st.rerun()

        with st.expander("Skills & Tools Editor (Add / Edit)", expanded=False):
            sk_dict = profile.setdefault("skills", {})
            for cat in list(sk_dict.keys()):
                val = st.text_input(f"{cat}", value=", ".join(sk_dict[cat]), key=f"ed_sk_{cat}")
                sk_dict[cat] = [s.strip() for s in val.split(",") if s.strip()]
            if st.button("Save Skills"):
                save_user_profile(active_user, profile)
                st.success("Saved!")
            st.markdown("#### ➕ Add New Skill Category")
            sc1, sc2 = st.columns(2)
            p4_sk_cat = sc1.text_input("Category Name", placeholder="e.g. Cloud & DevOps", key="p4_sk_cat")
            p4_sk_vals = sc2.text_input("Skills (comma-separated)", placeholder="Docker, Jenkins", key="p4_sk_vals")
            if st.button("Add Skill Category"):
                if p4_sk_cat.strip() and p4_sk_vals.strip():
                    sk_dict[p4_sk_cat.strip()] = [s.strip() for s in p4_sk_vals.split(",") if s.strip()]
                    save_user_profile(active_user, profile)
                    st.success("Added Skill Category!")
                    st.rerun()

        with st.expander("Projects (Add / Edit / Delete)", expanded=False):
            projects = profile.setdefault("projects", [])
            for idx, proj in enumerate(projects):
                proj["name"] = st.text_input("Project Name", value=proj.get("name", ""), key=f"ed_pn_{idx}")
                ts = st.text_input("Tech Stack", value=", ".join(proj.get("tech_stack", [])), key=f"ed_pt_{idx}")
                proj["tech_stack"] = [s.strip() for s in ts.split(",") if s.strip()]
                bl = st.text_area("Bullets", value="\n".join(proj.get("bullets", [])), height=70, key=f"ed_pb_{idx}")
                proj["bullets"] = [b.strip() for b in bl.splitlines() if b.strip()]
                if st.button(f"🗑️ Delete Project {idx + 1}", key=f"p4_del_pr_{idx}"):
                    projects.pop(idx)
                    save_user_profile(active_user, profile)
                    st.rerun()
                st.divider()
            if projects and st.button("Save All Projects"):
                save_user_profile(active_user, profile)
                st.success("Saved!")
            st.markdown("#### ➕ Add New Project")
            p4_np_n = st.text_input("New Project Name", key="p4_np_n")
            p4_np_t = st.text_input("New Tech Stack (comma-separated)", key="p4_np_t")
            p4_np_b = st.text_area("New Project Bullets (one per line)", height=70, key="p4_np_b")
            if st.button("Add Project"):
                if p4_np_n.strip():
                    projects.append({"name": p4_np_n.strip(), "role_tags": [], "tech_stack": [s.strip() for s in p4_np_t.split(",") if s.strip()], "bullets": [b.strip() for b in p4_np_b.splitlines() if b.strip()]})
                    save_user_profile(active_user, profile)
                    st.success("Added Project!")
                    st.rerun()

        with st.expander("Training & Certifications (Add / Edit)", expanded=False):
            certs = profile.setdefault("certifications", [])
            certs_txt = st.text_area("Certifications (one per line)", value="\n".join(str(c) for c in certs), height=100, key="p4_certs")
            if st.button("Save Certifications"):
                profile["certifications"] = [c.strip() for c in certs_txt.splitlines() if c.strip()]
                save_user_profile(active_user, profile)
                st.success("Saved Certifications!")

        with st.expander("Advanced: Raw JSON Editor", expanded=False):
            raw_json = st.text_area("Profile JSON", value=json.dumps(profile, indent=2), height=300)
            if st.button("Save Raw JSON"):
                try:
                    save_user_profile(active_user, json.loads(raw_json))
                    st.success("Saved!")
                    st.rerun()
                except json.JSONDecodeError as exc:
                    st.error(f"Invalid JSON: {exc}")

    with af_tab:
        st.subheader("Playwright Form Autofill (Human Review Required)")
        portal_url = st.text_input("Application Form URL", placeholder="https://company.com/careers/apply")
        resume_file_path = st.text_input("Resume File Path to Upload", value=st.session_state.get("pdf_out", ""))
        if st.button("Launch Browser Autofill"):
            if not portal_url.strip():
                st.error("Enter a valid URL.")
            else:
                pid = launch_autofill_background(portal_url.strip(), PROFILES_DIR / f"{active_user}.json", resume_file_path.strip() or None)
                st.success(f"Launched Chromium Autofill window (PID: {pid}). Check your Windows taskbar!")
        log_path = OUTPUT_DIR / "autofill_log.txt"
        if st.button("Refresh Autofill Status Log") or log_path.exists():
            if log_path.exists():
                st.text_area("Autofill Status Log", value=log_path.read_text(encoding="utf-8"), height=140, disabled=True)

# --- Footer ---
st.markdown(
    """
    <div class="app-footer">
        <span>// CAREERPILOT_AI · ATS RESUME &amp; INTERVIEW ARCHITECTURE</span>
        <span>LOCAL SQLITE WORKSPACE · ALL DATA SAVED</span>
    </div>
    """,
    unsafe_allow_html=True,
)
