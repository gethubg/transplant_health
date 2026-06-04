"""Pure logic for lab-result classification and trends over time."""

from __future__ import annotations

from typing import Any


def classify(value: float, reference_low: float | None,
             reference_high: float | None) -> str:
    """Classify a lab value against its reference range."""
    if reference_low is not None and value < reference_low:
        return "low"
    if reference_high is not None and value > reference_high:
        return "high"
    return "normal"


def _direction(values: list[float]) -> str:
    if len(values) < 2:
        return "flat"
    delta = values[-1] - values[-2]
    if abs(delta) < 1e-9:
        return "flat"
    return "up" if delta > 0 else "down"


def trend_for_test(rows: list[dict[str, Any]], test_name: str) -> dict[str, Any]:
    """Build a chronological series for one test plus latest status/direction."""
    series = sorted(
        (r for r in rows if r["test_name"] == test_name),
        key=lambda r: r["recorded_on"],
    )
    if not series:
        return {"test_name": test_name, "points": [], "latest": None, "direction": "flat"}

    points = [{"recorded_on": r["recorded_on"], "value": r["value"]} for r in series]
    latest = series[-1]
    return {
        "test_name": test_name,
        "unit": latest["unit"],
        "points": points,
        "latest": latest["value"],
        "latest_status": classify(latest["value"], latest["reference_low"], latest["reference_high"]),
        "direction": _direction([r["value"] for r in series]),
        "reference_low": latest["reference_low"],
        "reference_high": latest["reference_high"],
    }


def distinct_tests(rows: list[dict[str, Any]]) -> list[str]:
    return sorted({r["test_name"] for r in rows})
