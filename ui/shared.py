"""Shared UI helpers: cached DB connection, styling, and content loading."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from domain import medications as meds
from store import db
from store import seed

ROOT = Path(__file__).resolve().parent.parent
RECOVERY_PATH = ROOT / "data" / "recovery_library.json"

# Visual treatment for each reminder lifecycle state.
STATE_STYLE: dict[str, dict[str, str]] = {
    meds.TAKEN: {"icon": "✅", "label": "Taken", "color": "#16a34a"},
    meds.UPCOMING: {"icon": "🕒", "label": "Upcoming", "color": "#64748b"},
    meds.DUE: {"icon": "🔔", "label": "Due now", "color": "#2563eb"},
    meds.OVERDUE: {"icon": "⚠️", "label": "Overdue", "color": "#d97706"},
    meds.ESCALATED: {"icon": "🚨", "label": "Escalated", "color": "#dc2626"},
}

FLAG_COLOR = {"low": "#2563eb", "high": "#dc2626", "normal": "#16a34a", "unknown": "#94a3b8"}

DISCLAIMER = (
    "This app is an educational self-tracking tool, not medical advice. "
    "Always follow your transplant team's instructions and contact them with concerns."
)


@st.cache_resource(show_spinner=False)
def get_conn():
    """One shared SQLite connection for the app session, seeded on first use."""
    conn = db.connect()
    db.init_db(conn)
    seed.seed_if_empty(conn)
    return conn


def load_recovery_library() -> list[dict[str, Any]]:
    with open(RECOVERY_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def page_header(title: str, subtitle: str, icon: str = "") -> None:
    st.title(f"{icon} {title}".strip())
    st.caption(subtitle)


def disclaimer() -> None:
    st.caption(f"ℹ️ {DISCLAIMER}")


def now() -> datetime:
    return datetime.now()


def state_badge(state: str) -> str:
    style = STATE_STYLE.get(state, STATE_STYLE[meds.UPCOMING])
    return f"{style['icon']} {style['label']}"
