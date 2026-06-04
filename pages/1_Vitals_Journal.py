"""Vitals & Symptom Journaling — full history and symptom log."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from domain import vitals as vitals_domain
from store import repository as repo
from ui import shared

st.set_page_config(page_title="Vitals Journal", page_icon="📓", layout="wide")
conn = shared.get_conn()
shared.page_header("Vitals & Symptom Journal",
                   "A complete daily log of your biometrics and how you feel.", "📓")

tab_vitals, tab_symptoms = st.tabs(["📈 Vitals history", "📝 Symptom journal"])

# --------------------------------------------------------------------------- #
# Vitals history
# --------------------------------------------------------------------------- #
with tab_vitals:
    rows = repo.list_vitals(conn)
    if not rows:
        st.info("No vitals recorded yet. Use the dashboard to add your first reading.")
    else:
        df = pd.DataFrame(rows)[
            ["recorded_on", "systolic", "diastolic", "heart_rate",
             "temperature", "weight", "glucose", "notes"]
        ].sort_values("recorded_on", ascending=False)

        def _flag_row(r: pd.Series) -> str:
            flags = vitals_domain.flag_reading(r.to_dict())
            abnormal = [m for m, s in flags.items() if s in ("low", "high")]
            if vitals_domain.has_fever(r["temperature"]):
                abnormal.append("fever")
            return ", ".join(abnormal) if abnormal else "—"

        df["flags"] = df.apply(_flag_row, axis=1)
        st.dataframe(
            df,
            width="stretch",
            hide_index=True,
            column_config={
                "recorded_on": "Date",
                "systolic": "Sys",
                "diastolic": "Dia",
                "heart_rate": "HR",
                "temperature": "Temp °F",
                "weight": "Weight",
                "glucose": "Glucose",
                "flags": "Out of range",
            },
        )
        st.caption(f"{len(df)} readings logged. Reference flags are general guides, not targets.")

# --------------------------------------------------------------------------- #
# Symptom journal
# --------------------------------------------------------------------------- #
with tab_symptoms:
    with st.form("symptom_form", clear_on_submit=True):
        d = st.date_input("Date", value=date.today())
        description = st.text_area("What are you experiencing?",
                                   placeholder="e.g. mild headache, swelling at incision site")
        severity = st.slider("Severity", 1, 5, 2,
                             help="1 = barely noticeable, 5 = severe")
        saved = st.form_submit_button("Add to journal", type="primary")
    if saved:
        if description.strip():
            repo.add_symptom(conn, d.isoformat(), description.strip(), severity)
            st.success("Symptom logged.")
            st.rerun()
        else:
            st.error("Please describe the symptom before saving.")

    symptoms = repo.list_symptoms(conn)
    if symptoms:
        st.subheader("Journal entries")
        for s in symptoms:
            dots = "🔴" * s["severity"] + "⚪" * (5 - s["severity"])
            st.markdown(f"**{s['recorded_on']}** &nbsp; {dots}  \n{s['description']}")
    else:
        st.caption("No symptoms logged yet.")

shared.disclaimer()
