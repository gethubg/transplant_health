"""Idempotent demo-data seeding for a single demo transplant patient.

Only runs when the database is empty so real entries are never overwritten.
"""

from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta

from store import repository as repo


def seed_if_empty(conn: sqlite3.Connection, today: date | None = None) -> bool:
    """Populate demo data if no core records exist. Returns True if seeded."""
    counts = repo.count_all(conn)
    if any(counts.values()):
        return False
    _seed(conn, today or date.today())
    return True


def _seed(conn: sqlite3.Connection, today: date) -> None:
    rng = random.Random(42)

    # 14 days of vitals with a couple of deliberately abnormal readings.
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        spike = offset in (9, 3)  # two flagged days for demonstrable trends
        repo.add_vitals(
            conn,
            recorded_on=day.isoformat(),
            systolic=rng.randint(150, 162) if spike else rng.randint(112, 128),
            diastolic=rng.randint(88, 96) if spike else rng.randint(70, 84),
            heart_rate=rng.randint(64, 88),
            temperature=round(rng.uniform(97.4, 98.8), 1),
            weight=round(178 + rng.uniform(-1.5, 1.5), 1),
            glucose=rng.randint(95, 135),
            notes="Felt a bit tired." if spike else "",
        )

    repo.add_symptom(conn, (today - timedelta(days=3)).isoformat(),
                     "Mild headache and fatigue in the afternoon.", 2)
    repo.add_symptom(conn, (today - timedelta(days=9)).isoformat(),
                     "Slight swelling at incision site, no drainage.", 1)

    # Core immunosuppressant regimen.
    repo.add_medication(conn, name="Tacrolimus", dose="1 mg",
                        schedule_times=["08:00", "20:00"], pills_remaining=9,
                        refill_threshold_days=7, is_immunosuppressant=True)
    repo.add_medication(conn, name="Mycophenolate", dose="500 mg",
                        schedule_times=["08:00", "20:00"], pills_remaining=44,
                        refill_threshold_days=7, is_immunosuppressant=True)
    repo.add_medication(conn, name="Prednisone", dose="5 mg",
                        schedule_times=["08:00"], pills_remaining=20,
                        refill_threshold_days=7, is_immunosuppressant=True)
    repo.add_medication(conn, name="Valganciclovir", dose="450 mg",
                        schedule_times=["09:00"], pills_remaining=30,
                        refill_threshold_days=10, is_immunosuppressant=False)

    # Weekly labs over the past 5 weeks (tacrolimus trough trending high).
    tac_levels = [6.8, 7.5, 8.4, 9.6, 11.2]
    creatinine = [1.4, 1.3, 1.2, 1.2, 1.1]
    wbc = [5.2, 4.8, 4.1, 3.9, 4.4]
    for i, weeks_ago in enumerate(range(4, -1, -1)):
        day = (today - timedelta(weeks=weeks_ago)).isoformat()
        repo.add_lab(conn, "Tacrolimus", day, tac_levels[i], "ng/mL", 5.0, 10.0)
        repo.add_lab(conn, "Creatinine", day, creatinine[i], "mg/dL", 0.6, 1.3)
        repo.add_lab(conn, "WBC", day, wbc[i], "x10^9/L", 4.0, 11.0)

    # Upcoming appointments (doctor + PT).
    repo.add_appointment(conn, "Nephrology Transplant Clinic",
                         _at(today + timedelta(days=3), 9, 30),
                         kind="doctor", provider="Dr. Alvarez",
                         location="Transplant Center, Bldg C",
                         notes="Bring medication list and morning labs.")
    repo.add_appointment(conn, "Physical Therapy Session",
                         _at(today + timedelta(days=5), 14, 0),
                         kind="pt", provider="J. Whitfield, DPT",
                         location="Rehab Wing, Room 210",
                         notes="Gentle strength + mobility.")
    repo.add_appointment(conn, "Lab Draw (weekly trough)",
                         _at(today + timedelta(days=7), 8, 0),
                         kind="doctor", provider="Outpatient Lab",
                         location="Ground floor lab",
                         notes="Fasting not required; draw before AM dose.")
    repo.add_appointment(conn, "Physical Therapy Session",
                         _at(today + timedelta(days=12), 14, 0),
                         kind="pt", provider="J. Whitfield, DPT",
                         location="Rehab Wing, Room 210")


def _at(day: date, hour: int, minute: int) -> str:
    return datetime(day.year, day.month, day.day, hour, minute).isoformat()
