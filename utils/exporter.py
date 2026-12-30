"""Safe CSV, Markdown, PDF, and ZIP report export helpers."""
from __future__ import annotations

import csv
import io
import re
import zipfile

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas


def _csv_safe(value: object) -> str:
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR)."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _pdf_text(text: object) -> str:
    """Convert Unicode text to Latin-1-safe string for standard ReportLab Type1 fonts."""
    s = "" if text is None else str(text)
    replacements = {
        "—": "-",
        "–": "-",
        "≥": ">=",
        "≤": "<=",
        "✓": "[PASS]",
        "✗": "[MISS]",
        "•": "*",
        "→": "->",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s.encode("latin-1", "replace").decode("latin-1")


def _safe_filename(name: str, fallback: str = "candidate") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", (name or "").strip()).strip("._")
    return cleaned[:48] or fallback


def results_to_csv(results: list[dict], min_ats: int = 50, min_match: int = 60) -> bytes:
    """Serialize screened candidate results to UTF-8-BOM CSV bytes."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Rank",
        "Candidate",
        "Filename",
        "Match Score (%)",
        "ATS Score",
        "Skill Overlap (%)",
        "TF-IDF Similarity (%)",
        "Experience (Years)",
        "Mode",
        "Shortlist Status",
        "Must-Have Status",
        "Matched Skills",
        "Missing Skills",
    ])

    for idx, c in enumerate(results, start=1):
        match_score = c.get("match_score", 0)
        ats_score = c.get("ats_score", 0)
        must_ok = c.get("must_have_pass", True)
        status = (
            "Shortlisted"
            if (match_score >= min_match and ats_score >= min_ats and must_ok)
            else "Review / Hold"
        )
        mode = "Fresher" if c.get("fresher_mode") else "Experienced"
        mh_label = (
            "N/A"
            if not c.get("must_have_required")
            else ("Pass" if must_ok else f"Missing: {', '.join(c.get('must_have_missing', []))}")
        )
        writer.writerow([
            idx,
            _csv_safe(c.get("name", "")),
            _csv_safe(c.get("filename", "")),
            match_score,
            ats_score,
            c.get("skill_score", 0),
            c.get("sim", 0),
            c.get("exp_years", 0),
            mode,
            status,
            _csv_safe(mh_label),
            _csv_safe(", ".join(c.get("matched_skills", []))),
            _csv_safe(", ".join(c.get("missing_skills", []))),
        ])

    return buf.getvalue().encode("utf-8-sig")


def candidate_report_markdown(candidate: dict, coach: dict) -> bytes:
    """Generate a structured Markdown feedback report for a single candidate."""
    lines = [
        f"# Candidate Screening & Coaching Report — {candidate.get('name', 'Candidate')}",
        "",
        f"- **File:** {candidate.get('filename', '')}",
        f"- **Mode:** {'Fresher' if candidate.get('fresher_mode') else 'Experienced'}",
        f"- **Match Score:** {candidate.get('match_score', 0)}%",
        f"- **ATS Score:** {candidate.get('ats_score', 0)} / 100",
        f"- **Skill Overlap:** {candidate.get('skill_score', 0)}%",
        f"- **TF-IDF Similarity:** {candidate.get('sim', 0)}%",
        f"- **Detected Experience:** {candidate.get('exp_years', 0)} year(s)",
        "",
        "## ATS Criteria Breakdown",
    ]
    for crit in candidate.get("criteria", []):
        mark = "PASS" if crit.get("pass") else "MISSING"
        lines.append(f"- [{mark}] {crit.get('label', '')}")

    lines.extend([
        "",
        "## Skills Summary",
        f"- **Matched ({len(candidate.get('matched_skills', []))}):** {', '.join(candidate.get('matched_skills', [])) or 'None'}",
        f"- **Missing ({len(candidate.get('missing_skills', []))}):** {', '.join(candidate.get('missing_skills', [])) or 'None'}",
        "",
        "## Resume Quality Signals",
        f"- Word Count: {coach.get('word_count', 0)}",
        f"- Action Verbs Detected ({len(coach.get('found_verbs', []))}): {', '.join(coach.get('found_verbs', [])) or 'None'}",
        f"- Quantified Impact Metrics Found: {coach.get('metrics_count', 0)}",
        "",
        "## Improvement Recommendations",
    ])
    for tip in coach.get("tips", []):
        lines.append(f"- {tip}")

    lines.extend(["", "## Suggested Interview Questions"])
    for q in coach.get("verify_questions", []):
        lines.append(f"- **[{q['topic']}]** {q['question']}")
    for q in coach.get("prep_questions", []):
        lines.append(f"- **[Gap Prep: {q['topic']}]** {q['question']}")
    for q in coach.get("behavioral_questions", []):
        lines.append(f"- **[Behavioral]** {q}")

    return "\n".join(lines).encode("utf-8")


def candidate_report_pdf(candidate: dict, coach: dict) -> bytes:
    """Render a printable A4 PDF screening & coaching report for one candidate."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    margin = 48
    max_width = width - 2 * margin
    y = height - margin

    def ensure_space(needed: int = 18) -> None:
        nonlocal y
        if y < margin + needed:
            c.showPage()
            y = height - margin

    def draw_heading(title: str) -> None:
        nonlocal y
        ensure_space(28)
        y -= 6
        c.setFont("Helvetica-Bold", 12)
        c.setFillColorRGB(0.11, 0.16, 0.35)
        c.drawString(margin, y, _pdf_text(title))
        y -= 6
        c.setStrokeColorRGB(0.82, 0.85, 0.90)
        c.line(margin, y, width - margin, y)
        y -= 14

    def draw_lines(text: str, font: str = "Helvetica", size: int = 10, indent: int = 0) -> None:
        nonlocal y
        c.setFont(font, size)
        c.setFillColorRGB(0.15, 0.19, 0.27)
        wrapped = simpleSplit(_pdf_text(text), font, size, max_width - indent) or [""]
        for line in wrapped:
            ensure_space(16)
            c.drawString(margin + indent, y, line)
            y -= size + 4

    # Header banner
    c.setFont("Helvetica-Bold", 16)
    c.setFillColorRGB(0.31, 0.27, 0.90)
    c.drawString(margin, y, _pdf_text("ResumeIQ - Candidate Screening & Coaching Report"))
    y -= 20
    draw_lines(f"Candidate: {candidate.get('name', 'Candidate')}   |   File: {candidate.get('filename', '')}", font="Helvetica-Bold", size=11)
    draw_lines(
        f"Mode: {'Fresher' if candidate.get('fresher_mode') else 'Experienced'}   |   "
        f"Match Score: {candidate.get('match_score', 0)}%   |   "
        f"ATS Score: {candidate.get('ats_score', 0)}/100   |   "
        f"Skill Overlap: {candidate.get('skill_score', 0)}%   |   "
        f"TF-IDF Sim: {candidate.get('sim', 0)}%"
    )
    draw_lines(f"Detected Experience: {candidate.get('exp_years', 0)} year(s)   |   Word Count: {coach.get('word_count', 0)}")

    draw_heading("ATS Breakdown")
    for crit in candidate.get("criteria", []):
        mark = "[PASS]" if crit.get("pass") else "[MISS]"
        draw_lines(f"{mark} {crit.get('label', '')}", indent=8)

    draw_heading("Skills Analysis")
    draw_lines(f"Matched ({len(candidate.get('matched_skills', []))}): {', '.join(candidate.get('matched_skills', [])) or 'None'}", indent=8)
    draw_lines(f"Missing ({len(candidate.get('missing_skills', []))}): {', '.join(candidate.get('missing_skills', [])) or 'None'}", indent=8)
    if candidate.get("must_have_required"):
        mh = "PASS" if candidate.get("must_have_pass", True) else f"MISSING: {', '.join(candidate.get('must_have_missing', []))}"
        draw_lines(f"Must-Have Check: {mh}", indent=8)

    draw_heading("Resume Quality & Coaching Recommendations")
    draw_lines(
        f"Action Verbs ({len(coach.get('found_verbs', []))}): {', '.join(coach.get('found_verbs', [])) or 'None'}   |   "
        f"Quantified Metrics: {coach.get('metrics_count', 0)}",
        indent=8,
    )
    for tip in coach.get("tips", []):
        draw_lines(f"* {tip}", indent=8)

    draw_heading("Tailored Interview Questions")
    for q in coach.get("verify_questions", []):
        draw_lines(f"[{q['topic']}] {q['question']}", indent=8)
    for q in coach.get("prep_questions", []):
        draw_lines(f"[Gap Prep: {q['topic']}] {q['question']}", indent=8)
    for q in coach.get("behavioral_questions", []):
        draw_lines(f"[Behavioral] {q}", indent=8)

    c.save()
    return buf.getvalue()


def batch_reports_zip(
    results: list[dict],
    jd_skills: list[str],
    min_ats: int = 50,
    min_match: int = 60,
) -> bytes:
    """Create a ZIP containing the shortlist CSV and a PDF report per candidate."""
    from utils.resume_coach import analyze_resume_coach

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("resumeiq_shortlist.csv", results_to_csv(results, min_ats=min_ats, min_match=min_match))
        for idx, cand in enumerate(results, start=1):
            coach = analyze_resume_coach(cand, jd_skills)
            safe_name = _safe_filename(cand.get("name", f"candidate_{idx}"))
            zf.writestr(f"reports/{idx:02d}_{safe_name}_report.pdf", candidate_report_pdf(cand, coach))
    return buf.getvalue()


def sample_students_csv() -> bytes:
    """Return a valid CSV template for bulk importing students."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "roll_no", "name", "email", "department", "cgpa", "backlogs",
        "skills_count", "certifications", "projects", "internships",
        "placed", "placed_company", "package_lpa",
    ])
    writer.writerow([
        "23CS101", "Sample Student", "sample@campus.edu", "CSE", 8.4, 0,
        9, 2, 3, 1, 0, "", 0.0,
    ])
    return buf.getvalue().encode("utf-8-sig")
