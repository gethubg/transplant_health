"""Data access for the transplant health tracker.

All SQL lives here. Functions take an open connection and return plain dicts
(or lists of dicts) so the domain and UI layers never see sqlite.Row objects.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

Row = dict[str, Any]


def _rows(cursor: sqlite3.Cursor) -> list[Row]:
    return [dict(r) for r in cursor.fetchall()]


# --------------------------------------------------------------------------- #
# Vitals
# --------------------------------------------------------------------------- #
def add_vitals(conn: sqlite3.Connection, **fields: Any) -> int:
    cols = ["recorded_on", "systolic", "diastolic", "heart_rate",
            "temperature", "weight", "glucose", "notes"]
    values = [fields.get(c) for c in cols]
    placeholders = ", ".join("?" for _ in cols)
    cur = conn.execute(
        f"INSERT INTO vitals ({', '.join(cols)}) VALUES ({placeholders})",
        values,
    )
    conn.commit()
    return int(cur.lastrowid)


def list_vitals(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM vitals ORDER BY recorded_on")
    return _rows(cur)


def latest_vitals(conn: sqlite3.Connection) -> Row | None:
    cur = conn.execute("SELECT * FROM vitals ORDER BY recorded_on DESC, id DESC LIMIT 1")
    row = cur.fetchone()
    return dict(row) if row else None


# --------------------------------------------------------------------------- #
# Symptoms
# --------------------------------------------------------------------------- #
def add_symptom(conn: sqlite3.Connection, recorded_on: str, description: str,
                severity: int) -> int:
    cur = conn.execute(
        "INSERT INTO symptoms (recorded_on, description, severity) VALUES (?, ?, ?)",
        (recorded_on, description, severity),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_symptoms(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM symptoms ORDER BY recorded_on DESC, id DESC")
    return _rows(cur)


# --------------------------------------------------------------------------- #
# Medications
# --------------------------------------------------------------------------- #
def add_medication(conn: sqlite3.Connection, name: str, dose: str,
                   schedule_times: list[str], pills_remaining: int,
                   refill_threshold_days: int = 7,
                   is_immunosuppressant: bool = False) -> int:
    cur = conn.execute(
        """INSERT INTO medications
           (name, dose, schedule_times, doses_per_day, pills_remaining,
            refill_threshold_days, is_immunosuppressant)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (name, dose, json.dumps(schedule_times), len(schedule_times),
         pills_remaining, refill_threshold_days, int(is_immunosuppressant)),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_medications(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM medications ORDER BY name")
    meds = _rows(cur)
    for m in meds:
        m["schedule_times"] = json.loads(m["schedule_times"])
        m["is_immunosuppressant"] = bool(m["is_immunosuppressant"])
    return meds


def adjust_pills(conn: sqlite3.Connection, medication_id: int, delta: int) -> None:
    conn.execute(
        "UPDATE medications SET pills_remaining = MAX(0, pills_remaining + ?) WHERE id = ?",
        (delta, medication_id),
    )
    conn.commit()


def delete_medication(conn: sqlite3.Connection, medication_id: int) -> None:
    conn.execute("DELETE FROM medications WHERE id = ?", (medication_id,))
    conn.commit()


# --------------------------------------------------------------------------- #
# Dose log (acknowledgements)
# --------------------------------------------------------------------------- #
def acknowledge_dose(conn: sqlite3.Connection, medication_id: int,
                     scheduled_for: str, acknowledged_at: str) -> None:
    conn.execute(
        """INSERT INTO dose_log (medication_id, scheduled_for, acknowledged_at)
           VALUES (?, ?, ?)
           ON CONFLICT(medication_id, scheduled_for)
           DO UPDATE SET acknowledged_at = excluded.acknowledged_at""",
        (medication_id, scheduled_for, acknowledged_at),
    )
    conn.commit()


def list_acknowledgements(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM dose_log WHERE acknowledged_at IS NOT NULL")
    return _rows(cur)


# --------------------------------------------------------------------------- #
# Labs
# --------------------------------------------------------------------------- #
def add_lab(conn: sqlite3.Connection, test_name: str, recorded_on: str,
            value: float, unit: str, reference_low: float | None = None,
            reference_high: float | None = None) -> int:
    cur = conn.execute(
        """INSERT INTO labs
           (test_name, recorded_on, value, unit, reference_low, reference_high)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (test_name, recorded_on, value, unit, reference_low, reference_high),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_labs(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM labs ORDER BY recorded_on")
    return _rows(cur)


# --------------------------------------------------------------------------- #
# Appointments
# --------------------------------------------------------------------------- #
def add_appointment(conn: sqlite3.Connection, title: str, starts_at: str,
                    kind: str = "doctor", provider: str | None = None,
                    location: str | None = None, notes: str | None = None) -> int:
    cur = conn.execute(
        """INSERT INTO appointments (title, provider, kind, starts_at, location, notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (title, provider, kind, starts_at, location, notes),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_appointments(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM appointments ORDER BY starts_at")
    return _rows(cur)


# --------------------------------------------------------------------------- #
# Documents
# --------------------------------------------------------------------------- #
def add_document(conn: sqlite3.Connection, title: str, filename: str,
                 category: str, uploaded_at: str) -> int:
    cur = conn.execute(
        """INSERT INTO documents (title, filename, category, uploaded_at)
           VALUES (?, ?, ?, ?)""",
        (title, filename, category, uploaded_at),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_documents(conn: sqlite3.Connection) -> list[Row]:
    cur = conn.execute("SELECT * FROM documents ORDER BY uploaded_at DESC")
    return _rows(cur)


def count_all(conn: sqlite3.Connection) -> dict[str, int]:
    """Used to decide whether demo seeding is needed."""
    tables = ["vitals", "medications", "labs", "appointments"]
    return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
