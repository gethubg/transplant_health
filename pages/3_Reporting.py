"""Reporting — automated weekly vitals exports as PDF and spreadsheet."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from domain import reporting
from store import repository as repo
from ui import exports, shared

st.set_page_config(page_title="Reporting", page_icon="📤", layout="wide")
conn = shared.get_conn()
shared.page_header("Reporting",
                   "Generate a shareable weekly vitals summary for your care team.", "📤")

rows = repo.list_vitals(conn)
if not rows:
    st.info("Log some vitals first — reports are built from your readings.")
    st.stop()

c1, c2 = st.columns(2)
end = c1.date_input("Report end date", value=date.today())
days = c2.selectbox("Window", [7, 14, 30], index=0, format_func=lambda d: f"Last {d} days")

report = reporting.weekly_report(rows, end_date=end, days=int(days))

st.subheader(f"Summary · {report['period_start']} → {report['period_end']}")
if report["reading_count"] == 0:
    st.warning("No readings fall within this window.")
    st.stop()

# Averages as metrics.
avg = report["averages"]
cols = st.columns(6)
labels = [("systolic", "Avg Sys"), ("diastolic", "Avg Dia"), ("heart_rate", "Avg HR"),
          ("temperature", "Avg Temp"), ("weight", "Avg Weight"), ("glucose", "Avg Glucose")]
for col, (key, label) in zip(cols, labels):
    val = avg.get(key)
    col.metric(label, "—" if val is None else val)

st.dataframe(pd.DataFrame(report["readings"]), width="stretch", hide_index=True)

if report["flagged_days"]:
    st.warning(f"{len(report['flagged_days'])} reading(s) outside reference range in this period.")

st.divider()
st.subheader("Export")
st.caption(f"{report['reading_count']} readings included.")
d1, d2 = st.columns(2)
d1.download_button(
    "⬇️ Download PDF",
    data=exports.report_to_pdf(report),
    file_name=f"vitals_{report['period_start']}_{report['period_end']}.pdf",
    mime="application/pdf",
    type="primary",
    width="stretch",
)
d2.download_button(
    "⬇️ Download spreadsheet (.xlsx)",
    data=exports.report_to_xlsx(report),
    file_name=f"vitals_{report['period_start']}_{report['period_end']}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    width="stretch",
)

shared.disclaimer()
