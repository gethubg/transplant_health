"""SQLite connection management and schema bootstrap.

A single module owns the database file path and schema so the rest of the
app never touches sqlite directly outside the repository layer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "transplant_health.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS vitals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_on TEXT NOT NULL,
    systolic INTEGER,
    diastolic INTEGER,
    heart_rate INTEGER,
    temperature REAL,
    weight REAL,
    glucose INTEGER,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS symptoms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_on TEXT NOT NULL,
    description TEXT NOT NULL,
    severity INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS medications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    dose TEXT NOT NULL,
    schedule_times TEXT NOT NULL,        -- JSON list of "HH:MM"
    doses_per_day INTEGER NOT NULL,
    pills_remaining INTEGER NOT NULL,
    refill_threshold_days INTEGER NOT NULL DEFAULT 7,
    is_immunosuppressant INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS dose_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medication_id INTEGER NOT NULL,
    scheduled_for TEXT NOT NULL,         -- ISO datetime
    acknowledged_at TEXT,                -- ISO datetime or NULL
    UNIQUE(medication_id, scheduled_for),
    FOREIGN KEY (medication_id) REFERENCES medications(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS labs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_name TEXT NOT NULL,
    recorded_on TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    reference_low REAL,
    reference_high REAL
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    provider TEXT,
    kind TEXT NOT NULL DEFAULT 'doctor', -- doctor | pt
    starts_at TEXT NOT NULL,             -- ISO datetime
    location TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'lab',
    uploaded_at TEXT NOT NULL
);
"""


def connect(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a connection with row access by name and FK enforcement."""
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create all tables if they do not yet exist."""
    conn.executescript(SCHEMA)
    conn.commit()
