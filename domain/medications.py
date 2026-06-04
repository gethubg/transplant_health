"""Pure logic for dose reminders, escalation states, and refill warnings.

Streamlit cannot run true background alarms, so the reminder model is
state-based: given a scheduled dose time and the current time, we compute
whether the dose is upcoming, due, overdue, escalated, or taken. The UI
renders these states prominently.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

# Minutes after the scheduled time before each state kicks in.
GRACE_MINUTES = 30          # within grace: simply "due"
ESCALATE_MINUTES = 120      # past this: "escalated" (urgent, anti-rejection risk)

# Reminder lifecycle states.
UPCOMING = "upcoming"
DUE = "due"
OVERDUE = "overdue"
ESCALATED = "escalated"
TAKEN = "taken"


def dose_state(scheduled_for: datetime, now: datetime, acknowledged: bool) -> str:
    """Classify a single scheduled dose into a reminder lifecycle state."""
    if acknowledged:
        return TAKEN
    if now < scheduled_for:
        return UPCOMING

    overdue_minutes = (now - scheduled_for).total_seconds() / 60
    if overdue_minutes <= GRACE_MINUTES:
        return DUE
    if overdue_minutes <= ESCALATE_MINUTES:
        return OVERDUE
    return ESCALATED


def todays_schedule(schedule_times: list[str], on_day: date) -> list[datetime]:
    """Expand a medication's daily ``HH:MM`` times into datetimes for a day."""
    result: list[datetime] = []
    for hhmm in schedule_times:
        hour, minute = (int(part) for part in hhmm.split(":"))
        result.append(datetime(on_day.year, on_day.month, on_day.day, hour, minute))
    return sorted(result)


def build_reminders(medication: dict[str, Any], now: datetime,
                    acknowledged_keys: set[str]) -> list[dict[str, Any]]:
    """Build today's reminder rows for one medication.

    ``acknowledged_keys`` holds ``"{med_id}|{iso_datetime}"`` strings for doses
    already marked taken.
    """
    reminders: list[dict[str, Any]] = []
    for scheduled in todays_schedule(medication["schedule_times"], now.date()):
        key = f"{medication['id']}|{scheduled.isoformat()}"
        state = dose_state(scheduled, now, key in acknowledged_keys)
        reminders.append({
            "medication_id": medication["id"],
            "name": medication["name"],
            "dose": medication["dose"],
            "scheduled_for": scheduled,
            "state": state,
        })
    return reminders


def days_of_supply(pills_remaining: int, doses_per_day: int) -> float:
    """How many days the current supply lasts at the prescribed cadence."""
    if doses_per_day <= 0:
        return float("inf")
    return pills_remaining / doses_per_day


def refill_status(medication: dict[str, Any]) -> dict[str, Any]:
    """Compute supply runway and whether a refill is needed soon."""
    supply = days_of_supply(medication["pills_remaining"], medication["doses_per_day"])
    threshold = medication["refill_threshold_days"]
    runout = None
    if supply != float("inf"):
        runout = (date.today() + timedelta(days=int(supply))).isoformat()
    return {
        "medication_id": medication["id"],
        "name": medication["name"],
        "days_of_supply": supply,
        "needs_refill": supply <= threshold,
        "runout_date": runout,
    }
