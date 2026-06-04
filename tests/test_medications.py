from datetime import date, datetime

from domain import medications as meds


def test_dose_state_taken_when_acknowledged():
    sched = datetime(2026, 6, 4, 8, 0)
    assert meds.dose_state(sched, datetime(2026, 6, 4, 9, 0), True) == meds.TAKEN


def test_dose_state_upcoming_before_scheduled():
    sched = datetime(2026, 6, 4, 8, 0)
    assert meds.dose_state(sched, datetime(2026, 6, 4, 7, 0), False) == meds.UPCOMING


def test_dose_state_due_within_grace():
    sched = datetime(2026, 6, 4, 8, 0)
    assert meds.dose_state(sched, datetime(2026, 6, 4, 8, 20), False) == meds.DUE


def test_dose_state_overdue_past_grace():
    sched = datetime(2026, 6, 4, 8, 0)
    assert meds.dose_state(sched, datetime(2026, 6, 4, 9, 0), False) == meds.OVERDUE


def test_dose_state_escalated_past_threshold():
    sched = datetime(2026, 6, 4, 8, 0)
    assert meds.dose_state(sched, datetime(2026, 6, 4, 11, 0), False) == meds.ESCALATED


def test_todays_schedule_expands_and_sorts():
    times = meds.todays_schedule(["20:00", "08:00"], date(2026, 6, 4))
    assert times[0].hour == 8 and times[1].hour == 20


def test_build_reminders_marks_acknowledged():
    med = {"id": 1, "name": "Tacrolimus", "dose": "1mg", "schedule_times": ["08:00", "20:00"]}
    now = datetime(2026, 6, 4, 9, 0)
    ack = {"1|" + datetime(2026, 6, 4, 8, 0).isoformat()}
    reminders = meds.build_reminders(med, now, ack)
    states = {r["scheduled_for"].hour: r["state"] for r in reminders}
    assert states[8] == meds.TAKEN
    assert states[20] == meds.UPCOMING


def test_days_of_supply():
    assert meds.days_of_supply(60, 2) == 30
    assert meds.days_of_supply(10, 0) == float("inf")


def test_refill_status_needs_refill_when_low():
    med = {"id": 1, "name": "Tac", "pills_remaining": 6, "doses_per_day": 2,
           "refill_threshold_days": 7}
    status = meds.refill_status(med)
    assert status["needs_refill"] is True
    assert status["days_of_supply"] == 3


def test_refill_status_ok_when_stocked():
    med = {"id": 1, "name": "Tac", "pills_remaining": 60, "doses_per_day": 2,
           "refill_threshold_days": 7}
    assert meds.refill_status(med)["needs_refill"] is False
