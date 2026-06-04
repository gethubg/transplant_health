"""Generate weekly vitals reports as PDF (ReportLab) and spreadsheet (openpyxl).

Both functions return raw ``bytes`` so Streamlit can serve them via download
buttons without writing to disk.
"""

from __future__ import annotations

import io
from typing import Any

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

_COLUMNS = [
    ("recorded_on", "Date"),
    ("systolic", "Sys"),
    ("diastolic", "Dia"),
    ("heart_rate", "HR"),
    ("temperature", "Temp °F"),
    ("weight", "Weight"),
    ("glucose", "Glucose"),
]


def _cell(value: Any) -> str:
    return "" if value is None else str(value)


def report_to_pdf(report: dict[str, Any], patient: str = "Demo Patient") -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title="Weekly Vitals Report")
    styles = getSampleStyleSheet()
    story: list[Any] = []

    story.append(Paragraph("Weekly Vitals Report", styles["Title"]))
    story.append(Paragraph(
        f"Patient: {patient} &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"Period: {report['period_start']} to {report['period_end']} &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"Readings: {report['reading_count']}",
        styles["Normal"],
    ))
    story.append(Spacer(1, 0.2 * inch))

    header = [label for _, label in _COLUMNS]
    rows = [header]
    for r in report["readings"]:
        rows.append([_cell(r.get(key)) for key, _ in _COLUMNS])

    avg = report["averages"]
    rows.append(["Average"] + [_cell(avg.get(key)) for key, _ in _COLUMNS[1:]])

    table = Table(rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e2e8f0")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f1f5f9")]),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    story.append(table)

    if report["flagged_days"]:
        story.append(Spacer(1, 0.25 * inch))
        story.append(Paragraph("Flagged readings (outside reference range):", styles["Heading4"]))
        for f in report["flagged_days"]:
            flags = ", ".join(f"{m} {s}" for m, s in f["flags"].items())
            story.append(Paragraph(f"• {f['recorded_on']}: {flags}", styles["Normal"]))

    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph(
        "<i>Educational self-tracking summary — not medical advice.</i>",
        styles["Normal"],
    ))

    doc.build(story)
    return buffer.getvalue()


def report_to_xlsx(report: dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Weekly Vitals"

    ws.append(["Weekly Vitals Report"])
    ws.append([f"Period: {report['period_start']} to {report['period_end']}"])
    ws.append([f"Readings: {report['reading_count']}"])
    ws.append([])

    header = [label for _, label in _COLUMNS]
    ws.append(header)
    for r in report["readings"]:
        ws.append([r.get(key) for key, _ in _COLUMNS])

    avg = report["averages"]
    ws.append(["Average"] + [avg.get(key) for key, _ in _COLUMNS[1:]])

    for column_cells in ws.columns:
        width = max((len(str(c.value)) for c in column_cells if c.value is not None), default=8)
        ws.column_dimensions[column_cells[0].column_letter].width = max(10, width + 2)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
