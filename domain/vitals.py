"""Pure logic for vitals validation, range-flagging, and weekly rollups.

No Streamlit, no sqlite — everything here is unit-testable in isolation.
"""

from __future__ import annotations

from datetime import date, datetime
from statistics import mean
from typing import Any

# Clinically-oriented reference bands. These are general-population guides used
# for UI flagging only — not medical advice and not patient-specific targets.
VITAL_RANGES: dict[str, tuple[float, float]] = {
    "systolic": (90, 130),
    "diastolic": (60, 85),
    "heart_rate": (60, 100),
    "temperature": (97.0, 99.5),   # Fahrenheit
    "glucose": (70, 140),          # mg/dL
}

# A fever is an early infection signal and especially important post-transplant.
FEVER_THRESHOLD_F = 100.4


def flag_value(metric: str, value: float | None) -> str:
    """Return 'low' | 'normal' | 'high' | 'unknown' for a single metric."""
    if value is None or metric not in VITAL_RANGES:
        return "unknown"
    low, high = VITAL_RANGES[metric]
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "normal"


def flag_reading(reading: dict[str, Any]) -> dict[str, str]:
    """Flag every known metric present in a vitals reading."""
    return {
        metric: flag_value(metric, reading.get(metric))
        for metric in VITAL_RANGES
        if reading.get(metric) is not None
    }


def has_fever(temperature: float | None) -> bool:
    return temperature is not None and temperature >= FEVER_THRESHOLD_F


def validate_reading(reading: dict[str, Any]) -> list[str]:
    """Return a list of human-readable validation errors (empty if valid)."""
    errors: list[str] = []
    systolic = reading.get("systolic")
    diastolic = reading.get("diastolic")

    if systolic is not None and diastolic is not None and systolic <= diastolic:
        errors.append("Systolic must be greater than diastolic.")

    bounds = {
        "systolic": (50, 250),
        "diastolic": (30, 150),
        "heart_rate": (30, 220),
        "temperature": (90.0, 110.0),
        "weight": (1, 700),
        "glucose": (20, 600),
    }
    for metric, (lo, hi) in bounds.items():
        value = reading.get(metric)
        if value is not None and not (lo <= value <= hi):
            errors.append(f"{metric.replace('_', ' ').title()} of {value} is out of plausible range.")
    return errors


def _iso_week(d: date) -> str:
    iso = d.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def weekly_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group vitals rows by ISO week and average each numeric metric."""
    buckets: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        d = _parse_date(row["recorded_on"])
        buckets.setdefault(_iso_week(d), []).append(row)

    summary: list[dict[str, Any]] = []
    for week in sorted(buckets):
        group = buckets[week]
        entry: dict[str, Any] = {"week": week, "readings": len(group)}
        for metric in ("systolic", "diastolic", "heart_rate", "temperature", "weight", "glucose"):
            values = [r[metric] for r in group if r.get(metric) is not None]
            entry[metric] = round(mean(values), 1) if values else None
        summary.append(entry)
    return summary


def _parse_date(value: str) -> date:
    return datetime.fromisoformat(value).date() if "T" in value else date.fromisoformat(value)
