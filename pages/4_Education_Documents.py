"""Education & Secure Document Storage.

- Lab Results Tracker: weekly labs (e.g. immunosuppressant levels) over time.
- Recovery Library: pre-approved Q&A on diet, wound care, and activity.
- Document storage: keep lab PDFs and letters in one place.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from domain import labs as labs_domain
from store import repository as repo
from ui import shared

UPLOAD_DIR = shared.ROOT / "uploads"

st.set_page_config(page_title="Education & Documents", page_icon="📚", layout="wide")
conn = shared.get_conn()
shared.page_header("Education & Secure Document Storage",
                   "Track your labs, learn from pre-approved guidance, and store key documents.", "📚")

tab_labs, tab_library, tab_docs = st.tabs(
    ["🧪 Lab results tracker", "📖 Recovery library", "🔒 Documents"]
)

# --------------------------------------------------------------------------- #
# Lab results tracker
# --------------------------------------------------------------------------- #
with tab_labs:
    lab_rows = repo.list_labs(conn)
    tests = labs_domain.distinct_tests(lab_rows)

    if tests:
        selected = st.selectbox("Test", tests)
        trend = labs_domain.trend_for_test(lab_rows, selected)

        m1, m2, m3 = st.columns(3)
        status = trend["latest_status"]
        status_icon = {"low": "🔵 Low", "high": "🔴 High", "normal": "🟢 In range"}.get(status, status)
        m1.metric(f"Latest {selected}", f"{trend['latest']} {trend['unit']}")
        m2.metric("Status", status_icon)
        arrow = {"up": "↑ rising", "down": "↓ falling", "flat": "→ stable"}[trend["direction"]]
        m3.metric("Direction", arrow)

        df = pd.DataFrame(trend["points"])
        df["recorded_on"] = pd.to_datetime(df["recorded_on"])
        base = alt.Chart(df).encode(x=alt.X("recorded_on:T", title="Date"))
        line = base.mark_line(point=True, color="#0f766e").encode(
            y=alt.Y("value:Q", title=f"{selected} ({trend['unit']})")
        )
        layers = [line]
        if trend["reference_low"] is not None and trend["reference_high"] is not None:
            band = alt.Chart(pd.DataFrame({
                "low": [trend["reference_low"]], "high": [trend["reference_high"]]
            })).mark_rect(opacity=0.12, color="#16a34a").encode(y="low:Q", y2="high:Q")
            layers.insert(0, band)
        st.altair_chart(alt.layer(*layers).properties(height=320), width="stretch")
        if trend["reference_low"] is not None:
            st.caption(f"Shaded band = reference range "
                       f"{trend['reference_low']}–{trend['reference_high']} {trend['unit']}.")
    else:
        st.info("No lab results yet. Add your first below.")

    st.divider()
    st.subheader("Add a lab result")
    with st.form("add_lab", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        test_name = c1.text_input("Test name", placeholder="e.g. Tacrolimus")
        value = c2.number_input("Value", value=0.0, step=0.1, format="%.2f")
        unit = c3.text_input("Unit", value="ng/mL")
        c4, c5, c6 = st.columns(3)
        recorded_on = c4.date_input("Date", value=date.today())
        ref_low = c5.number_input("Reference low", value=0.0, step=0.1, format="%.2f")
        ref_high = c6.number_input("Reference high", value=0.0, step=0.1, format="%.2f")
        add = st.form_submit_button("Add result", type="primary")
    if add:
        if test_name.strip():
            repo.add_lab(conn, test_name.strip(), recorded_on.isoformat(), float(value),
                         unit.strip() or "—",
                         ref_low if ref_low else None, ref_high if ref_high else None)
            st.success("Lab result added.")
            st.rerun()
        else:
            st.error("Test name is required.")

# --------------------------------------------------------------------------- #
# Recovery library
# --------------------------------------------------------------------------- #
with tab_library:
    library = shared.load_recovery_library()
    categories = sorted({item["category"] for item in library})
    chosen = st.radio("Topic", ["All"] + categories, horizontal=True)
    query = st.text_input("Search", placeholder="search questions and answers")

    shown = 0
    for item in library:
        if chosen != "All" and item["category"] != chosen:
            continue
        haystack = (item["question"] + item["answer"]).lower()
        if query and query.lower() not in haystack:
            continue
        with st.expander(f"**{item['question']}**  ·  _{item['category']}_"):
            st.write(item["answer"])
        shown += 1
    if shown == 0:
        st.caption("No matching entries.")
    st.caption("Pre-approved general guidance. Your team's specific instructions always take priority.")

# --------------------------------------------------------------------------- #
# Document storage
# --------------------------------------------------------------------------- #
with tab_docs:
    st.subheader("Stored documents")
    st.caption("Files are stored locally on this device for personal record-keeping.")
    docs = repo.list_documents(conn)
    if docs:
        for d in docs:
            path = UPLOAD_DIR / d["filename"]
            cols = st.columns([4, 2, 2])
            cols[0].markdown(f"📄 **{d['title']}**  \n_{d['category']}_")
            cols[1].caption(d["uploaded_at"][:16].replace("T", " "))
            if path.exists():
                cols[2].download_button("Download", data=path.read_bytes(),
                                        file_name=path.name, key=f"dl_{d['id']}")
            else:
                cols[2].caption("file missing")
    else:
        st.info("No documents stored yet.")

    st.divider()
    st.subheader("Upload a document")
    with st.form("upload_doc", clear_on_submit=True):
        title = st.text_input("Title", placeholder="e.g. May lab report")
        category = st.selectbox("Category", ["lab", "imaging", "letter", "discharge", "other"])
        uploaded = st.file_uploader("File", type=["pdf", "png", "jpg", "jpeg", "csv", "xlsx", "txt"])
        save = st.form_submit_button("Save document", type="primary")
    if save:
        if uploaded and title.strip():
            UPLOAD_DIR.mkdir(exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d%H%M%S")
            safe_name = f"{stamp}_{Path(uploaded.name).name}"
            (UPLOAD_DIR / safe_name).write_bytes(uploaded.getbuffer())
            repo.add_document(conn, title.strip(), safe_name, category, datetime.now().isoformat())
            st.success("Document saved.")
            st.rerun()
        else:
            st.error("A title and a file are both required.")

shared.disclaimer()
