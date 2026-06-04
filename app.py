"""Transplant Health Tracker — Dashboard (landing page).

Run with:  uv run streamlit run app.py
"""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import streamlit as st

from domain import medications as meds
from domain import vitals as vitals_domain
from store import repository as repo
from ui import shared

st.set_page_config(page_title="Transplant Health Tracker", page_icon="🫀", layout="wide")

conn = shared.get_conn()
shared.page_header(
    "Transplant Health Tracker",
    "Your daily post-transplant overview — vitals, medications, and appointments.",
    "🫀",
)

# --------------------------------------------------------------------------- #
# Today's medication reminders (most urgent first)
# --------------------------------------------------------------------------- #
now = shared.now()
ack_keys = {f"{a['medication_id']}|{a['scheduled_for']}" for a in repo.list_acknowledgements(conn)}
all_reminders = [
    r for m in repo.list_medications(conn)
    for r in meds.build_reminders(m, now, ack_keys)
]
escalated = [r for r in all_reminders if r["state"] == meds.ESCALATED]
overdue = [r for r in all_reminders if r["state"] == meds.OVERDUE]
due = [r for r in all_reminders if r["state"] == meds.DUE]

if escalated:
    names = ", ".join(f"{r['name']} ({r['scheduled_for'].strftime('%H:%M')})" for r in escalated)
    st.error(f"🚨 **Escalated — anti-rejection dose missed:** {names}. "
             "Take it now if appropriate and contact your team if you are unsure.", icon="🚨")
if overdue:
    names = ", ".join(f"{r['name']} ({r['scheduled_for'].strftime('%H:%M')})" for r in overdue)
    st.warning(f"⚠️ **Overdue doses:** {names}.")
if due:
    names = ", ".join(f"{r['name']} ({r['scheduled_for'].strftime('%H:%M')})" for r in due)
    st.info(f"🔔 **Due now:** {names}.")
if not (escalated or overdue or due):
    st.success("✅ No medication doses are due or overdue right now.")

# Refill warnings.
refills = [meds.refill_status(m) for m in repo.list_medications(conn)]
low = [r for r in refills if r["needs_refill"]]
if low:
    items = ", ".join(f"{r['name']} (~{r['days_of_supply']:.0f} days left)" for r in low)
    st.warning(f"💊 **Refill soon:** {items}. Order before you run out.")

st.divider()

# --------------------------------------------------------------------------- #
# Latest vitals snapshot
# --------------------------------------------------------------------------- #
st.subheader("Latest vitals")
latest = repo.latest_vitals(conn)
if latest:
    flags = vitals_domain.flag_reading(latest)
    cols = st.columns(5)
    metrics = [
        ("Blood Pressure", f"{latest['systolic']}/{latest['diastolic']}", "systolic"),
        ("Heart Rate", f"{latest['heart_rate']} bpm", "heart_rate"),
        ("Temperature", f"{latest['temperature']} °F", "temperature"),
        ("Weight", f"{latest['weight']} lb", None),
        ("Glucose", f"{latest['glucose']} mg/dL", "glucose"),
    ]
    for col, (label, value, metric) in zip(cols, metrics):
        flag = flags.get(metric, "unknown") if metric else "unknown"
        delta = None if flag in ("normal", "unknown") else flag.upper()
        col.metric(label, value, delta=delta,
                   delta_color="inverse" if flag in ("low", "high") else "off")
    st.caption(f"Recorded on {latest['recorded_on']}"
               + ("  •  🌡️ Fever detected" if vitals_domain.has_fever(latest["temperature"]) else ""))
else:
    st.info("No vitals logged yet. Add your first reading below.")

# --------------------------------------------------------------------------- #
# Quick entry + appointment agenda
# --------------------------------------------------------------------------- #
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Quick vitals entry")
    with st.form("quick_vitals", clear_on_submit=True):
        d = st.date_input("Date", value=date.today())
        c1, c2 = st.columns(2)
        systolic = c1.number_input("Systolic", 50, 250, 120)
        diastolic = c2.number_input("Diastolic", 30, 150, 80)
        c3, c4 = st.columns(2)
        heart_rate = c3.number_input("Heart rate (bpm)", 30, 220, 72)
        temperature = c4.number_input("Temperature (°F)", 90.0, 110.0, 98.4, step=0.1)
        c5, c6 = st.columns(2)
        weight = c5.number_input("Weight (lb)", 1.0, 700.0, 178.0, step=0.1)
        glucose = c6.number_input("Glucose (mg/dL)", 20, 600, 110)
        notes = st.text_input("Notes (optional)")
        submitted = st.form_submit_button("Save reading", type="primary")

    if submitted:
        reading = {"systolic": systolic, "diastolic": diastolic, "heart_rate": heart_rate,
                   "temperature": temperature, "weight": weight, "glucose": glucose}
        errors = vitals_domain.validate_reading(reading)
        if errors:
            for e in errors:
                st.error(e)
        else:
            repo.add_vitals(conn, recorded_on=d.isoformat(), notes=notes, **reading)
            st.success("Reading saved.")
            st.rerun()

with right:
    st.subheader("Upcoming appointments")
    appts = [a for a in repo.list_appointments(conn)
             if datetime.fromisoformat(a["starts_at"]) >= now.replace(hour=0, minute=0)]
    if not appts:
        st.info("No upcoming appointments. Add them on the Education & Documents page.")
    else:
        current_day = None
        for a in appts[:8]:
            start = datetime.fromisoformat(a["starts_at"])
            day_label = start.strftime("%A, %b %d")
            if day_label != current_day:
                st.markdown(f"**{day_label}**")
                current_day = day_label
            icon = "🩺" if a["kind"] == "doctor" else "🏃"
            provider = f" — {a['provider']}" if a["provider"] else ""
            location = f"  \n📍 {a['location']}" if a["location"] else ""
            st.markdown(f"{icon} `{start.strftime('%H:%M')}` **{a['title']}**{provider}{location}")

st.divider()

# --------------------------------------------------------------------------- #
# 14-day trend
# --------------------------------------------------------------------------- #
st.subheader("Recent trends (14 days)")
rows = repo.list_vitals(conn)
if rows:
    df = pd.DataFrame(rows).tail(14)
    df["recorded_on"] = pd.to_datetime(df["recorded_on"])
    df = df.set_index("recorded_on")
    t1, t2, t3 = st.tabs(["Blood pressure", "Heart rate", "Weight & glucose"])
    t1.line_chart(df[["systolic", "diastolic"]])
    t2.line_chart(df[["heart_rate"]])
    t3.line_chart(df[["weight", "glucose"]])
else:
    st.caption("Trends appear once you have logged a few readings.")

shared.disclaimer()
