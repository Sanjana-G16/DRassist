from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.constants import DISCLAIMER, GRADE_NAMES

NAVY = colors.HexColor("#0f3d4c")
TEAL = colors.HexColor("#1b6b7a")
AMBER = colors.HexColor("#c47b2b")


def _p(text: str, style) -> Paragraph:
    return Paragraph(str(text).replace("\n", "<br/>"), style)


def build_screening_pdf(screening: dict, patient: dict, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    buffer_path = Path(output_path)

    styles = getSampleStyleSheet()
    title = ParagraphStyle("TitleCustom", parent=styles["Title"], textColor=NAVY, fontSize=18, spaceAfter=6)
    h2 = ParagraphStyle("H2Custom", parent=styles["Heading2"], textColor=TEAL, fontSize=13, spaceBefore=10)
    body = ParagraphStyle("BodyCustom", parent=styles["BodyText"], fontSize=10, leading=13)
    small = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=8, leading=11, textColor=colors.HexColor("#444"))
    warn = ParagraphStyle("Warn", parent=styles["BodyText"], fontSize=9, leading=12, textColor=colors.HexColor("#7a3b00"))

    doc = SimpleDocTemplate(
        str(buffer_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="DRassist Screening Report",
    )
    story = []
    story.append(_p("DRassist", title))
    story.append(_p("AI-assisted diabetic retinopathy screening report", body))
    story.append(Spacer(1, 6))
    story.append(_p(DISCLAIMER, warn))
    story.append(Spacer(1, 8))

    pred = screening.get("prediction") or {}
    quality = screening.get("quality") or {}
    review = screening.get("doctor_review") or {}

    story.append(_p("Patient information", h2))
    patient_rows = [
        ["Patient ID", patient.get("patient_id", "")],
        ["Name", patient.get("name", "")],
        ["Age", str(patient.get("age", ""))],
        ["Gender", str(patient.get("gender", ""))],
        ["Location", patient.get("location") or "—"],
        ["Diabetes type", patient.get("diabetes_type") or "—"],
        ["Diabetes duration (years)", str(patient.get("diabetes_duration_years") or "—")],
        ["Phone", patient.get("phone") or "—"],
    ]
    t = Table(patient_rows, colWidths=[55 * mm, 115 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8f3f5")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c5dce0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)

    created = screening.get("created_at")
    if isinstance(created, datetime):
        created_s = created.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    else:
        created_s = str(created or "")

    story.append(_p("Screening", h2))
    grade = pred.get("predicted_grade")
    grade_name = pred.get("grade_name") or (GRADE_NAMES.get(grade, "—") if grade is not None else "—")
    probs = pred.get("class_probabilities") or {}
    prob_txt = ", ".join(f"G{k}: {float(v):.1%}" for k, v in sorted(probs.items(), key=lambda x: int(x[0])))
    screen_rows = [
        ["Screening ID", screening.get("screening_id", "")],
        ["Screening date", created_s],
        ["Status", screening.get("status", "")],
        ["AI grade", f"{grade if grade is not None else '—'} ({grade_name})"],
        ["Confidence", f"{float(pred.get('confidence') or 0):.1%}" if pred else "—"],
        ["Class probabilities", prob_txt or "—"],
        ["Quality score", str(quality.get("score", "—"))],
        ["Quality passed", str(quality.get("passed", "—"))],
        ["Quality notes", "; ".join(quality.get("reasons") or []) or "None"],
    ]
    t2 = Table(screen_rows, colWidths=[55 * mm, 115 * mm])
    t2.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8f3f5")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c5dce0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t2)

    story.append(_p("Doctor review", h2))
    if review:
        reviewed = review.get("reviewed_grade")
        story.append(
            _p(
                f"Reviewer: {review.get('reviewer', '—')}<br/>"
                f"Reviewed grade: {reviewed} ({GRADE_NAMES.get(reviewed, '')})<br/>"
                f"Status: {review.get('status', '')}<br/>"
                f"Comments: {review.get('comments') or '—'}",
                body,
            )
        )
    else:
        story.append(_p("No doctor review recorded yet. Specialist review is recommended.", body))

    orig = screening.get("original_path")
    cam = screening.get("gradcam_path")
    story.append(_p("Images", h2))
    story.append(_p("Highlighted regions represent image areas that contributed to the model prediction.", small))
    imgs = []
    for label, p in (("Original retinal image", orig), ("Grad-CAM visualization", cam)):
        if p and Path(p).exists():
            imgs.append([_p(label, small), RLImage(str(p), width=75 * mm, height=75 * mm, kind="proportional")])
    if imgs:
        img_table = Table(imgs, colWidths=[85 * mm, 85 * mm])
        img_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        # Better: two columns of stacked caption+image
        cells = []
        row = []
        for caption, image in imgs:
            row.append([caption, image])
        # flatten as two columns
        col0 = imgs[0][0]
        img0 = imgs[0][1]
        if len(imgs) > 1:
            data = [[imgs[0][0], imgs[1][0]], [imgs[0][1], imgs[1][1]]]
        else:
            data = [[imgs[0][0]], [imgs[0][1]]]
        it = Table(data, colWidths=[85 * mm] * len(data[0]))
        story.append(it)
    else:
        story.append(_p("Images were not available on disk when this report was generated.", body))

    story.append(Spacer(1, 12))
    story.append(
        _p(
            "This report is generated as part of an AI-assisted screening workflow and is not a "
            "definitive medical diagnosis. Clinical interpretation by a qualified healthcare "
            "professional is recommended.",
            warn,
        )
    )
    doc.build(story)
    return buffer_path
