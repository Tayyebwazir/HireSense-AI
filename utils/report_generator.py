"""
IntelliHire - Candidate Evaluation Report Generator
Builds a downloadable PDF report combining resume screening score and
interview evaluation, saved to the reports directory for HR to review.
"""
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)

from config import REPORT_DIR


def _bullet_list(items):
    return "<br/>".join(f"&bull; {i}" for i in items) if items else "None noted."


def generate_candidate_report(candidate_row, resume_data, score_data, interview_eval) -> str:
    """
    candidate_row: sqlite Row with name, email, job info
    resume_data, score_data, interview_eval: dicts
    Returns the path to the generated PDF.
    """
    filename = f"candidate_{candidate_row['id']}_report.pdf"
    filepath = str(REPORT_DIR / filename)

    doc = SimpleDocTemplate(filepath, pagesize=letter,
                             topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], textColor=colors.HexColor("#6C3CE9"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=colors.HexColor("#3d2b70"))
    normal = styles["Normal"]

    story = []
    story.append(Paragraph("IntelliHire — Candidate Evaluation Report", title_style))
    story.append(Spacer(1, 12))

    info_table = Table([
        ["Candidate Name", candidate_row["name"] or "N/A"],
        ["Email", candidate_row["email"] or "N/A"],
        ["Position Applied", candidate_row["job_title"] if "job_title" in candidate_row.keys() else ""],
        ["Resume Score", f"{score_data.get('overall_score', 'N/A')} / 100"],
        ["Interview Score", f"{interview_eval.get('overall_score', 'N/A') if interview_eval else 'N/A'} / 100"],
    ], colWidths=[2 * inch, 4 * inch])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f2eefe")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#ccc")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))

    # --- Resume Screening Section ---
    story.append(Paragraph("1. Resume Screening Result", h2))
    story.append(Paragraph(f"<b>Overall Score:</b> {score_data.get('overall_score')}/100 "
                            f"({score_data.get('recommendation', '')})", normal))
    story.append(Paragraph(f"<b>Skills Match:</b> {score_data.get('skills_score')}/100", normal))
    story.append(Paragraph(f"<b>Experience Match:</b> {score_data.get('experience_score')}/100", normal))
    story.append(Paragraph(f"<b>Education Match:</b> {score_data.get('education_score')}/100", normal))
    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>Matched Skills:</b>", normal))
    story.append(Paragraph(_bullet_list(score_data.get("matched_skills", [])), normal))
    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Missing Skills:</b>", normal))
    story.append(Paragraph(_bullet_list(score_data.get("missing_skills", [])), normal))
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"<b>Explanation:</b> {score_data.get('reason', '')}", normal))
    story.append(Spacer(1, 16))

    # --- Interview Section ---
    story.append(Paragraph("2. AI Interview Evaluation", h2))
    if interview_eval:
        story.append(Paragraph(f"<b>Technical Score:</b> {interview_eval.get('technical_score')}/100", normal))
        story.append(Paragraph(f"<b>Communication Score:</b> {interview_eval.get('communication_score')}/100", normal))
        story.append(Paragraph(f"<b>Overall Interview Score:</b> {interview_eval.get('overall_score')}/100", normal))
        story.append(Spacer(1, 8))
        story.append(Paragraph("<b>Strengths:</b>", normal))
        story.append(Paragraph(_bullet_list(interview_eval.get("strengths", [])), normal))
        story.append(Spacer(1, 6))
        story.append(Paragraph("<b>Weaknesses:</b>", normal))
        story.append(Paragraph(_bullet_list(interview_eval.get("weaknesses", [])), normal))
        story.append(Spacer(1, 8))
        story.append(Paragraph(f"<b>Summary:</b> {interview_eval.get('summary', '')}", normal))
        story.append(Spacer(1, 8))
        story.append(Paragraph(f"<b>Final Recommendation:</b> {interview_eval.get('recommendation', '')}", h2))
    else:
        story.append(Paragraph("Interview not yet completed.", normal))

    doc.build(story)
    return filepath
