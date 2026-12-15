"""ATS-friendly DOCX and PDF resume exporters with multiple template styles."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.resume_customizer import TailoredResume

TEMPLATE_STYLES: Dict[str, Dict] = {
    "Jake's Resume ATS": {
        "accent_rgb": (0, 0, 0),
        "accent_hex": "#000000",
        "font_pdf": "Times-Roman",
        "font_pdf_bold": "Times-Bold",
        "font_pdf_italic": "Times-Italic",
        "font_docx": "Times New Roman",
        "name_pt": 20,
        "heading_pt": 11.4,
        "body_pt": 10.4,
        "margin_in": 0.42,
        "divider": True,
        "centered_header": True,
        "jakes_layout": True,
    },
    "Modern Navy ATS": {
        "accent_rgb": (20, 40, 80),
        "accent_hex": "#142850",
        "font_pdf": "Helvetica",
        "font_pdf_bold": "Helvetica-Bold",
        "font_pdf_italic": "Helvetica-Oblique",
        "font_docx": "Calibri",
        "name_pt": 18,
        "heading_pt": 11.5,
        "body_pt": 10.5,
        "margin_in": 0.48,
        "divider": True,
        "centered_header": False,
        "jakes_layout": False,
    },
    "Classic Black & White ATS": {
        "accent_rgb": (0, 0, 0),
        "accent_hex": "#000000",
        "font_pdf": "Helvetica",
        "font_pdf_bold": "Helvetica-Bold",
        "font_pdf_italic": "Helvetica-Oblique",
        "font_docx": "Arial",
        "name_pt": 17,
        "heading_pt": 11.5,
        "body_pt": 10.5,
        "margin_in": 0.5,
        "divider": True,
        "centered_header": False,
        "jakes_layout": False,
    },
    "Compact Technical ATS": {
        "accent_rgb": (30, 64, 110),
        "accent_hex": "#1E406E",
        "font_pdf": "Helvetica",
        "font_pdf_bold": "Helvetica-Bold",
        "font_pdf_italic": "Helvetica-Oblique",
        "font_docx": "Calibri",
        "name_pt": 16,
        "heading_pt": 11,
        "body_pt": 10,
        "margin_in": 0.38,
        "divider": False,
        "centered_header": False,
        "jakes_layout": False,
    },
}


FONT_PRESETS: Dict[str, Dict[str, str]] = {
    "Serif (Times / Classic)": {
        "pdf": "Times-Roman",
        "pdf_bold": "Times-Bold",
        "pdf_italic": "Times-Italic",
        "docx": "Times New Roman",
        "css": "'Times New Roman', Times, serif",
    },
    "Sans-Serif (Helvetica / Clean)": {
        "pdf": "Helvetica",
        "pdf_bold": "Helvetica-Bold",
        "pdf_italic": "Helvetica-Oblique",
        "docx": "Calibri",
        "css": "Arial, Helvetica, sans-serif",
    },
    "Monospace (Courier / Tech)": {
        "pdf": "Courier",
        "pdf_bold": "Courier-Bold",
        "pdf_italic": "Courier-Oblique",
        "docx": "Consolas",
        "css": "'Courier New', Courier, monospace",
    },
}


def _resolve_style(template_style: str, design_options: Optional[Dict] = None) -> Dict:
    """Merge base template style with FlowCV-style custom design options."""
    base = dict(TEMPLATE_STYLES.get(template_style, TEMPLATE_STYLES["Jake's Resume ATS"]))
    opts = design_options or {}

    if "font_preset" in opts and opts["font_preset"] in FONT_PRESETS:
        fp = FONT_PRESETS[opts["font_preset"]]
        base["font_pdf"] = fp["pdf"]
        base["font_pdf_bold"] = fp["pdf_bold"]
        base["font_pdf_italic"] = fp["pdf_italic"]
        base["font_docx"] = fp["docx"]
        base["font_css"] = fp["css"]
    else:
        base["font_css"] = "'Times New Roman', Times, serif" if base.get("jakes_layout") else "Arial, Helvetica, sans-serif"

    if opts.get("accent_hex"):
        hex_col = opts["accent_hex"].lstrip("#")
        if len(hex_col) == 6:
            base["accent_hex"] = f"#{hex_col}"
            base["accent_rgb"] = (int(hex_col[0:2], 16), int(hex_col[2:4], 16), int(hex_col[4:6], 16))

    if "header_align" in opts:
        base["centered_header"] = opts["header_align"] == "Center"
    if "show_dividers" in opts:
        base["divider"] = bool(opts["show_dividers"])
    if "margin_in" in opts:
        base["margin_in"] = float(opts["margin_in"])
    base["page_size"] = opts.get("page_size", "LETTER")
    base["heading_caps"] = opts.get("heading_caps", "UPPERCASE")
    base["contact_sep"] = opts.get("contact_sep", " | ")
    base["line_height"] = float(opts.get("line_height", 1.25))
    base["name_pt"] = float(opts.get("name_pt", base["name_pt"]))
    base["heading_pt"] = float(opts.get("heading_pt", base["heading_pt"]))
    base["body_pt"] = float(opts.get("body_pt", base["body_pt"]))
    base["show_role_subtitle"] = bool(opts.get("show_role_subtitle", False))
    base["two_column"] = opts.get("layout_mode", "One-Column ATS") == "Two-Column Modern"
    return base


def _contact_line(personal: dict, sep: str = " | ") -> str:
    parts = [
        personal.get("phone", ""),
        personal.get("email", ""),
        personal.get("linkedin", "").replace("https://", ""),
        personal.get("github", "").replace("https://", ""),
        personal.get("location", ""),
    ]
    return sep.join(p.strip() for p in parts if p and p.strip())


def _add_docx_bottom_border(paragraph) -> None:
    """Add a crisp bottom border line to a DOCX section heading paragraph."""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)


def get_pdf_page_count(pdf_path: str | Path) -> int:
    """Return the number of pages in a generated PDF."""
    reader = PdfReader(str(pdf_path))
    return len(reader.pages)


def render_resume_html_preview(
    resume: TailoredResume,
    template_style: str = "Jake's Resume ATS",
    scale: float = 1.0,
    design_options: Optional[Dict] = None,
) -> str:
    """Render an accurate HTML preview of the tailored resume before downloading."""
    cfg = _resolve_style(template_style, design_options)
    font_family = cfg["font_css"]
    accent = cfg["accent_hex"]
    align = "center" if cfg.get("centered_header") else "left"
    border_css = f"1px solid {accent}" if cfg["divider"] else "none"
    h_pt = round(cfg["heading_pt"] * scale, 1)
    b_pt = round(cfg["body_pt"] * scale, 1)
    n_pt = round(cfg["name_pt"] * scale, 1)
    lh = cfg.get("line_height", 1.25)
    caps = cfg.get("heading_caps", "UPPERCASE") == "UPPERCASE"

    sections_html = []

    def sec_header(title: str) -> str:
        t = title.upper() if caps else title
        return (
            f"<div style='font-size:{h_pt}pt;font-weight:bold;color:{accent};"
            f"border-bottom:{border_css};margin-top:{round(12 * scale)}px;margin-bottom:{round(5 * scale)}px;letter-spacing:0.4px;'>"
            f"{t}</div>"
        )

    titles = resume.section_titles or {}
    order = resume.section_order or ["summary", "education", "experience", "projects", "skills", "certifications"]

    def render_html_section(sec_key: str) -> None:
        if sec_key == "summary" and resume.summary:
            sections_html.append(sec_header(titles.get("summary", "Professional Summary")))
            sections_html.append(f"<div style='font-size:10.5pt;line-height:1.32;'>{resume.summary}</div>")
        elif sec_key == "education" and resume.education:
            sections_html.append(sec_header(titles.get("education", "Education")))
            for edu in resume.education:
                gpa = edu.get("cgpa") or edu.get("cgpa_or_percentage") or ""
                yr = str(edu.get("graduation_year", ""))
                deg_str = edu.get("degree", "") + (f" ({gpa})" if gpa and gpa != yr else "")
                sections_html.append(
                    f"<div style='display:flex;justify-content:space-between;font-size:10.5pt;'>"
                    f"<span><b>{edu.get('institution', '')}</b></span>"
                    f"<span>{edu.get('location', '')}</span></div>"
                    f"<div style='display:flex;justify-content:space-between;font-size:10pt;font-style:italic;margin-bottom:3px;'>"
                    f"<span>{deg_str}</span>"
                    f"<span>{yr}</span></div>"
                )
        elif sec_key == "experience" and resume.experience_and_training:
            sections_html.append(sec_header(titles.get("experience", "Experience")))
            for exp in resume.experience_and_training:
                bullets = "".join(f"<li style='margin-bottom:1.5px;'>{b}</li>" for b in exp.get("bullets", []))
                sections_html.append(
                    f"<div style='display:flex;justify-content:space-between;font-size:10.5pt;'>"
                    f"<span><b>{exp.get('title', '')}</b></span>"
                    f"<span>{exp.get('duration', '')}</span></div>"
                    f"<div style='font-size:10pt;font-style:italic;'>{exp.get('organization', '')}</div>"
                    f"<ul style='margin:2px 0 4px 18px;padding:0;font-size:10pt;line-height:1.3;'>{bullets}</ul>"
                )
        elif sec_key == "projects" and resume.projects:
            sections_html.append(sec_header(titles.get("projects", "Projects")))
            for proj in resume.projects:
                tech = ", ".join(proj.get("tech_stack", []))
                bullets = "".join(f"<li style='margin-bottom:1.5px;'>{b}</li>" for b in proj.get("bullets", []))
                tech_html = f" | <i>{tech}</i>" if tech else ""
                sections_html.append(
                    f"<div style='font-size:10.5pt;'><b>{proj.get('name', '')}</b>{tech_html}</div>"
                    f"<ul style='margin:2px 0 4px 18px;padding:0;font-size:10pt;line-height:1.3;'>{bullets}</ul>"
                )
        elif sec_key == "skills" and resume.skills:
            sections_html.append(sec_header(titles.get("skills", "Technical Skills")))
            for cat, items in resume.skills.items():
                if items:
                    sections_html.append(
                        f"<div style='font-size:10pt;line-height:1.32;'><b>{cat}:</b> {', '.join(items)}</div>"
                    )
        elif sec_key == "certifications" and resume.certifications:
            sections_html.append(sec_header(titles.get("certifications", "Training & Certifications")))
            bullets = "".join(f"<li style='margin-bottom:1.5px;'>{c}</li>" for c in resume.certifications)
            sections_html.append(f"<ul style='margin:2px 0 4px 18px;padding:0;font-size:10pt;line-height:1.3;'>{bullets}</ul>")

    for key in order:
        render_html_section(key)

    for c_sec in (resume.custom_sections or []):
        c_title = c_sec.get("heading", "").strip()
        c_items = c_sec.get("items", [])
        if c_title and c_items:
            sections_html.append(sec_header(c_title))
            bullets = "".join(f"<li style='margin-bottom:1.5px;'>{it}</li>" for it in c_items)
            sections_html.append(f"<ul style='margin:2px 0 4px 18px;padding:0;font-size:{b_pt}pt;line-height:{lh};'>{bullets}</ul>")

    subtitle_html = ""
    if cfg.get("show_role_subtitle") and resume.target_role:
        subtitle_html = (
            f"<div style='text-align:{align};font-size:{round(b_pt, 1)}pt;font-weight:bold;"
            f"color:{accent};margin-bottom:2px;'>{resume.target_role}</div>"
        )

    body_content = "".join(sections_html)
    if cfg.get("two_column"):
        left_keys = {"skills", "education", "certifications"}
        left_parts, right_parts = [], []
        sections_html.clear()
        for key in order:
            before = len(sections_html)
            render_html_section(key)
            chunk = "".join(sections_html[before:])
            if key in left_keys:
                left_parts.append(chunk)
            else:
                right_parts.append(chunk)
        for c_sec in (resume.custom_sections or []):
            c_title = c_sec.get("heading", "").strip()
            c_items = c_sec.get("items", [])
            if c_title and c_items:
                bullets = "".join(f"<li style='margin-bottom:1.5px;'>{it}</li>" for it in c_items)
                left_parts.append(
                    sec_header(c_title)
                    + f"<ul style='margin:2px 0 4px 18px;padding:0;font-size:{b_pt}pt;line-height:{lh};'>{bullets}</ul>"
                )
        body_content = (
            "<div style='display:grid;grid-template-columns:34% 64%;gap:2%;align-items:start;'>"
            f"<div>{''.join(left_parts)}</div>"
            f"<div>{''.join(right_parts)}</div>"
            "</div>"
        )

    return f"""
    <div style="background:#ffffff;color:#111111;font-family:{font_family};
                max-width:780px;margin:0 auto;padding:34px 42px;border:1px solid #d0d7de;
                box-shadow:0 2px 8px rgba(0,0,0,0.08);line-height:{lh};">
        <div style="text-align:{align};font-size:{n_pt}pt;font-weight:bold;color:{accent};margin-bottom:3px;">
            {resume.personal.get('full_name', 'Candidate Name')}
        </div>
        {subtitle_html}
        <div style="text-align:{align};font-size:9.5pt;margin-bottom:10px;">
            {_contact_line(resume.personal, cfg.get('contact_sep', ' | '))}
        </div>
        {body_content}
    </div>
    """


def export_docx(
    resume: TailoredResume,
    output_path: str | Path,
    template_style: str = "Jake's Resume ATS",
    template_path: Optional[str | Path] = None,
    scale: float = 1.0,
    design_options: Optional[Dict] = None,
) -> Path:
    """Export tailored resume to an ATS-friendly .docx file."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if template_path and Path(template_path).exists():
        doc = Document(str(template_path))
        replacements = {
            "{{FULL_NAME}}": resume.personal.get("full_name", ""),
            "{{CONTACT}}": _contact_line(resume.personal),
            "{{SUMMARY}}": resume.summary,
            "{{TARGET_ROLE}}": resume.target_role,
        }
        for para in doc.paragraphs:
            for key, val in replacements.items():
                if key in para.text:
                    para.text = para.text.replace(key, val)
        doc.save(str(out))
        return out

    cfg = _resolve_style(template_style, design_options)
    r_col, g_col, b_col = cfg["accent_rgb"]
    margin = cfg["margin_in"]
    font_name = cfg["font_docx"]
    body_pt = round(cfg["body_pt"] * scale, 1)
    heading_pt = round(cfg["heading_pt"] * scale, 1)
    name_pt = round(cfg["name_pt"] * scale, 1)
    right_tab_pos = Inches(8.5 - 2 * (margin + 0.05))

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(margin)
        section.bottom_margin = Inches(margin)
        section.left_margin = Inches(margin + 0.05)
        section.right_margin = Inches(margin + 0.05)

    name_p = doc.add_paragraph()
    name_p.paragraph_format.space_after = Pt(1)
    if cfg.get("centered_header"):
        name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_run = name_p.add_run(resume.personal.get("full_name", "Candidate Name"))
    name_run.bold = True
    name_run.font.name = font_name
    name_run.font.size = Pt(cfg["name_pt"])
    name_run.font.color.rgb = RGBColor(r_col, g_col, b_col)

    contact_p = doc.add_paragraph(_contact_line(resume.personal))
    contact_p.paragraph_format.space_after = Pt(4)
    if cfg.get("centered_header"):
        contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in contact_p.runs:
        r.font.name = font_name
        r.font.size = Pt(cfg["body_pt"] - 0.5)

    def add_heading(title: str) -> None:
        hp = doc.add_paragraph()
        hp.paragraph_format.space_before = Pt(5)
        hp.paragraph_format.space_after = Pt(2)
        hr = hp.add_run(title.upper())
        hr.bold = True
        hr.font.name = font_name
        hr.font.size = Pt(cfg["heading_pt"])
        hr.font.color.rgb = RGBColor(r_col, g_col, b_col)
        if cfg["divider"]:
            _add_docx_bottom_border(hp)

    def add_two_col_line(left_text: str, right_text: str, bold_left: bool = True, italic: bool = False) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.tab_stops.add_tab_stop(right_tab_pos, WD_TAB_ALIGNMENT.RIGHT)
        rl = p.add_run(left_text)
        rl.bold = bold_left
        rl.italic = italic
        rl.font.name = font_name
        rl.font.size = Pt(cfg["body_pt"])
        if right_text:
            rr = p.add_run(f"\t{right_text}")
            rr.italic = italic
            rr.font.name = font_name
            rr.font.size = Pt(cfg["body_pt"] - 0.3)

    titles = resume.section_titles or {}
    order = resume.section_order or ["summary", "education", "experience", "projects", "skills", "certifications"]

    def render_docx_section(sec_key: str) -> None:
        if sec_key == "summary" and resume.summary:
            add_heading(titles.get("summary", "Professional Summary"))
            sp = doc.add_paragraph(resume.summary)
            sp.paragraph_format.space_after = Pt(3)
            for r in sp.runs:
                r.font.name = font_name
                r.font.size = Pt(cfg["body_pt"])
        elif sec_key == "education" and resume.education:
            add_heading(titles.get("education", "Education"))
            for edu in resume.education:
                gpa = edu.get("cgpa") or edu.get("cgpa_or_percentage") or ""
                yr = str(edu.get("graduation_year", ""))
                deg_str = edu.get("degree", "") + (f" ({gpa})" if gpa and gpa != yr else "")
                add_two_col_line(edu.get("institution", ""), edu.get("location", ""), bold_left=True)
                add_two_col_line(deg_str, yr, bold_left=False, italic=True)
        elif sec_key == "experience" and resume.experience_and_training:
            add_heading(titles.get("experience", "Experience"))
            for exp in resume.experience_and_training:
                add_two_col_line(exp.get("title", ""), exp.get("duration", ""), bold_left=True)
                if exp.get("organization"):
                    add_two_col_line(exp.get("organization", ""), "", bold_left=False, italic=True)
                for b in exp.get("bullets", []):
                    bp = doc.add_paragraph(b, style="List Bullet")
                    bp.paragraph_format.space_after = Pt(1)
                    for br in bp.runs:
                        br.font.name = font_name
                        br.font.size = Pt(cfg["body_pt"] - 0.3)
        elif sec_key == "projects" and resume.projects:
            add_heading(titles.get("projects", "Projects"))
            for proj in resume.projects:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(1)
                r1 = p.add_run(proj.get("name", ""))
                r1.bold = True
                r1.font.name = font_name
                r1.font.size = Pt(cfg["body_pt"])
                tech = ", ".join(proj.get("tech_stack", []))
                if tech:
                    r2 = p.add_run(f" | {tech}")
                    r2.italic = True
                    r2.font.name = font_name
                    r2.font.size = Pt(cfg["body_pt"] - 0.3)
                for b in proj.get("bullets", []):
                    bp = doc.add_paragraph(b, style="List Bullet")
                    bp.paragraph_format.space_after = Pt(1)
                    for br in bp.runs:
                        br.font.name = font_name
                        br.font.size = Pt(cfg["body_pt"] - 0.3)
        elif sec_key == "skills" and resume.skills:
            add_heading(titles.get("skills", "Technical Skills"))
            for cat, items in resume.skills.items():
                if items:
                    p = doc.add_paragraph()
                    p.paragraph_format.space_after = Pt(1)
                    r1 = p.add_run(f"{cat}: ")
                    r1.bold = True
                    r1.font.name = font_name
                    r1.font.size = Pt(cfg["body_pt"])
                    r2 = p.add_run(", ".join(items))
                    r2.font.name = font_name
                    r2.font.size = Pt(cfg["body_pt"])
        elif sec_key == "certifications" and resume.certifications:
            add_heading(titles.get("certifications", "Training & Certifications"))
            for cert in resume.certifications:
                cp = doc.add_paragraph(str(cert), style="List Bullet")
                cp.paragraph_format.space_after = Pt(1)
                for cr in cp.runs:
                    cr.font.name = font_name
                    cr.font.size = Pt(cfg["body_pt"] - 0.3)

    for key in order:
        render_docx_section(key)

    doc.save(str(out))
    return out


def export_pdf(
    resume: TailoredResume,
    output_path: str | Path,
    template_style: str = "Jake's Resume ATS",
    scale: float = 1.0,
    design_options: Optional[Dict] = None,
) -> Path:
    """Export tailored resume to a clean one-page ATS-friendly PDF using ReportLab."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    cfg = _resolve_style(template_style, design_options)
    margin = cfg["margin_in"] * inch
    from reportlab.lib.pagesizes import A4, LETTER as RL_LETTER
    page_sz = A4 if cfg.get("page_size") == "A4" else RL_LETTER
    usable_width = page_sz[0] - 2 * (margin + 0.05 * inch)
    accent = colors.HexColor(cfg["accent_hex"])
    f_reg = cfg["font_pdf"]
    f_bold = cfg["font_pdf_bold"]
    f_ital = cfg["font_pdf_italic"]
    s_name = cfg["name_pt"] * scale
    s_head = cfg["heading_pt"] * scale
    s_body = cfg["body_pt"] * scale

    doc = SimpleDocTemplate(
        str(out),
        pagesize=page_sz,
        topMargin=margin,
        bottomMargin=margin,
        leftMargin=margin + 0.05 * inch,
        rightMargin=margin + 0.05 * inch,
    )
    styles = getSampleStyleSheet()
    header_align = TA_CENTER if cfg.get("centered_header") else 0
    name_style = ParagraphStyle(
        "Name", parent=styles["Heading1"], fontName=f_bold, fontSize=s_name,
        leading=s_name + 2, spaceAfter=1, textColor=accent, alignment=header_align,
    )
    contact_style = ParagraphStyle(
        "Contact", parent=styles["Normal"], fontName=f_reg, fontSize=s_body - 0.5,
        spaceAfter=4 * scale, alignment=header_align,
    )
    sec_style = ParagraphStyle(
        "Sec", parent=styles["Heading2"], fontName=f_bold, fontSize=s_head,
        spaceBefore=7 * scale, spaceAfter=1.8 * scale, textColor=accent,
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontName=f_reg, fontSize=s_body,
        leading=s_body + 2.4 * scale, spaceAfter=2.0 * scale,
    )
    right_style = ParagraphStyle(
        "Right", parent=body_style, alignment=TA_RIGHT, fontSize=s_body - 0.2,
    )
    bullet_style = ParagraphStyle(
        "Bullet", parent=styles["Normal"], fontName=f_reg, fontSize=s_body - 0.2,
        leading=s_body + 2.2 * scale, leftIndent=12, spaceAfter=1.6 * scale,
    )

    def add_section_heading(title: str) -> None:
        story.append(Paragraph(title.upper(), sec_style))
        if cfg["divider"]:
            story.append(HRFlowable(width="100%", thickness=0.7, color=accent, spaceAfter=2))

    def two_col_row(left_html: str, right_html: str) -> Table:
        tbl = Table(
            [[Paragraph(left_html, body_style), Paragraph(right_html, right_style)]],
            colWidths=[usable_width * 0.72, usable_width * 0.28],
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return tbl

    story = [
        Paragraph(resume.personal.get("full_name", "Candidate Name"), name_style),
        Paragraph(_contact_line(resume.personal), contact_style),
    ]

    titles = resume.section_titles or {}
    order = resume.section_order or ["summary", "education", "experience", "projects", "skills", "certifications"]

    def render_pdf_section(sec_key: str) -> None:
        if sec_key == "summary" and resume.summary:
            add_section_heading(titles.get("summary", "Professional Summary"))
            story.append(Paragraph(resume.summary, body_style))
        elif sec_key == "education" and resume.education:
            add_section_heading(titles.get("education", "Education"))
            for edu in resume.education:
                gpa = edu.get("cgpa") or edu.get("cgpa_or_percentage") or ""
                yr = str(edu.get("graduation_year", ""))
                deg_str = edu.get("degree", "") + (f" ({gpa})" if gpa and gpa != yr else "")
                story.append(two_col_row(f"<font name='{f_bold}'>{edu.get('institution', '')}</font>", edu.get("location", "")))
                story.append(
                    two_col_row(
                        f"<font name='{f_ital}'>{deg_str}</font>",
                        f"<font name='{f_ital}'>{yr}</font>",
                    )
                )
        elif sec_key == "experience" and resume.experience_and_training:
            add_section_heading(titles.get("experience", "Experience"))
            for exp in resume.experience_and_training:
                story.append(two_col_row(f"<font name='{f_bold}'>{exp.get('title', '')}</font>", exp.get("duration", "")))
                if exp.get("organization"):
                    story.append(Paragraph(f"<font name='{f_ital}'>{exp.get('organization', '')}</font>", body_style))
                for b in exp.get("bullets", []):
                    story.append(Paragraph(f"• {b}", bullet_style))
        elif sec_key == "projects" and resume.projects:
            add_section_heading(titles.get("projects", "Projects"))
            for proj in resume.projects:
                tech = ", ".join(proj.get("tech_stack", []))
                title_line = f"<font name='{f_bold}'>{proj.get('name', '')}</font>" + (
                    f" | <font name='{f_ital}'>{tech}</font>" if tech else ""
                )
                story.append(Paragraph(title_line, body_style))
                for b in proj.get("bullets", []):
                    story.append(Paragraph(f"• {b}", bullet_style))
        elif sec_key == "skills" and resume.skills:
            add_section_heading(titles.get("skills", "Technical Skills"))
            for cat, items in resume.skills.items():
                if items:
                    story.append(Paragraph(f"<font name='{f_bold}'>{cat}:</font> {', '.join(items)}", body_style))
        elif sec_key == "certifications" and resume.certifications:
            add_section_heading(titles.get("certifications", "Training & Certifications"))
            for cert in resume.certifications:
                story.append(Paragraph(f"• {cert}", bullet_style))

    for key in order:
        render_pdf_section(key)

    for c_sec in (resume.custom_sections or []):
        c_title = c_sec.get("heading", "").strip()
        c_items = c_sec.get("items", [])
        if c_title and c_items:
            add_section_heading(c_title)
            for it in c_items:
                story.append(Paragraph(f"• {it}", bullet_style))

    doc.build(story)
    return out
