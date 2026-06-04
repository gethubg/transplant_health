"""Build the datasets that back the weekly vitals reports (PDF / spreadsheet)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from statistics import mean
from typing import Any

from domain import vitals

REPORT_METRICS = ("systolic", "diastolic", "heart_rate", "temperature", "weight", "glucose")


def _parse_date(value: str) -> date:
    return datetime.fromisoformat(value).date() if "T" in value else date.fromisoformat(value)


def weekly_report(rows: list[dict[str, Any]], end_date: date | None = None,
                  days: int = 7) -> dict[str, Any]:
    """Assemble a report for the ``days``-day window ending on ``end_date``."""
    end = end_date or date.today()
    start = end - timedelta(days=days - 1)

    window = [r for r in rows if start <= _parse_date(r["recorded_on"]) <= end]
    window.sort(key=lambda r: r["recorded_on"])

    averages: dict[str, float | None] = {}
    for metric in REPORT_METRICS:
        values = [r[metric] for r in window if r.get(metric) is not None]
        averages[metric] = round(mean(values), 1) if values else None

    flagged = []
    for r in window:
        flags = vitals.flag_reading(r)
        abnormal = {m: s for m, s in flags.items() if s in ("low", "high")}
        if abnormal:
            flagged.append({"recorded_on": r["recorded_on"], "flags": abnormal})

    return {
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "readings": window,
        "averages": averages,
        "flagged_days": flagged,
        "reading_count": len(window),
    }
