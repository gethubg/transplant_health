"""Medication & Immunosuppressant Management.

- Reminders with escalating states and one-tap acknowledgement.
- Refill warnings based on remaining supply.
- Drug/food interaction checker against the bundled database.
"""

from __future__ import annotations

import streamlit as st

from domain import interactions as inter
from domain import medications as meds
from ui import shared
from store import repository as repo

st.set_page_config(page_title="Medications", page_icon="💊", layout="wide")
conn = shared.get_conn()
shared.page_header("Medication & Immunosuppressant Management",
                   "Strict adherence to anti-rejection medication is critical.", "💊")

tab_today, tab_manage, tab_interactions = st.tabs(
    ["🔔 Today's doses", "💊 My medications", "⚠️ Interaction checker"]
)

now = shared.now()
medications = repo.list_medications(conn)

# --------------------------------------------------------------------------- #
# Today's doses with acknowledgement
# --------------------------------------------------------------------------- #
with tab_today:
    ack_keys = {f"{a['medication_id']}|{a['scheduled_for']}"
                for a in repo.list_acknowledgements(conn)}
    reminders = sorted(
        (r for m in medications for r in meds.build_reminders(m, now, ack_keys)),
        key=lambda r: r["scheduled_for"],
    )
    if not reminders:
        st.info("No medications scheduled. Add one under 'My medications'.")
    else:
        st.caption("Reminders escalate the longer a dose stays unacknowledged: "
                   "🕒 upcoming → 🔔 due → ⚠️ overdue → 🚨 escalated.")
        for r in reminders:
            style = shared.STATE_STYLE[r["state"]]
            c1, c2, c3 = st.columns([3, 2, 1])
            c1.markdown(f"**{r['name']}** · {r['dose']}")
            c2.markdown(
                f"<span style='color:{style['color']};font-weight:600'>"
                f"{style['icon']} {style['label']}</span> · {r['scheduled_for'].strftime('%H:%M')}",
                unsafe_allow_html=True,
            )
            if r["state"] == meds.TAKEN:
                c3.markdown("✅")
            else:
                key = f"ack_{r['medication_id']}_{r['scheduled_for'].isoformat()}"
                if c3.button("Take", key=key, type="primary"):
                    repo.acknowledge_dose(conn, r["medication_id"],
                                          r["scheduled_for"].isoformat(), now.isoformat())
                    repo.adjust_pills(conn, r["medication_id"], -1)
                    st.rerun()

# --------------------------------------------------------------------------- #
# Manage medications + refills
# --------------------------------------------------------------------------- #
with tab_manage:
    st.subheader("Refill status")
    for m in medications:
        status = meds.refill_status(m)
        supply = status["days_of_supply"]
        col1, col2, col3 = st.columns([3, 2, 2])
        tag = "🟢 immunosuppressant" if m["is_immunosuppressant"] else ""
        col1.markdown(f"**{m['name']}** · {m['dose']} {tag}")
        col2.markdown(f"{m['pills_remaining']} pills · ~{supply:.0f} days")
        if status["needs_refill"]:
            col3.markdown(f"⚠️ **Refill by {status['runout_date']}**")
        else:
            col3.markdown("✅ Stocked")

    st.divider()
    st.subheader("Add a medication")
    with st.form("add_med", clear_on_submit=True):
        name = st.text_input("Name")
        dose = st.text_input("Dose", placeholder="e.g. 1 mg")
        times = st.text_input("Daily times (comma-separated, 24h)", value="08:00, 20:00")
        c1, c2, c3 = st.columns(3)
        pills = c1.number_input("Pills remaining", 0, 1000, 60)
        threshold = c2.number_input("Refill alert (days)", 1, 60, 7)
        immuno = c3.checkbox("Immunosuppressant")
        add = st.form_submit_button("Add medication", type="primary")
    if add:
        schedule = [t.strip() for t in times.split(",") if t.strip()]
        if name.strip() and dose.strip() and schedule:
            repo.add_medication(conn, name=name.strip(), dose=dose.strip(),
                                schedule_times=schedule, pills_remaining=int(pills),
                                refill_threshold_days=int(threshold),
                                is_immunosuppressant=immuno)
            st.success(f"Added {name}.")
            st.rerun()
        else:
            st.error("Name, dose, and at least one time are required.")

    if medications:
        remove = st.selectbox("Remove a medication", ["—"] + [m["name"] for m in medications])
        if remove != "—" and st.button("Delete", type="secondary"):
            mid = next(m["id"] for m in medications if m["name"] == remove)
            repo.delete_medication(conn, mid)
            st.rerun()

# --------------------------------------------------------------------------- #
# Interaction checker
# --------------------------------------------------------------------------- #
with tab_interactions:
    st.subheader("Check a new drug or food")
    st.caption("Checks an OTC drug, supplement, or food against your current medications "
               "using a curated offline database focused on transplant immunosuppressants.")
    database = inter.load_interactions()
    current_names = [m["name"] for m in medications]

    query = st.text_input("Substance to check",
                          placeholder="e.g. grapefruit, ibuprofen, St. John's Wort")
    if query:
        result = inter.check_interaction(query, current_names, database)
        if not result["found"]:
            st.info(f"'{query}' is not in the database. Always confirm with your pharmacist "
                    "or transplant team before taking anything new.")
        elif result["has_conflict"]:
            sev = result["severity"]
            box = st.error if sev == "high" else st.warning
            box(f"**{result['substance']}** ({result['type']}, {sev} severity) interacts with: "
                f"**{', '.join(result['conflicts_with'])}**.\n\n{result['note']}")
        else:
            st.success(f"**{result['substance']}**: no interaction with your current medications. "
                       f"{result['note']}")

    st.divider()
    st.subheader("Known interactions with your current regimen")
    matches = inter.interactions_for_medications(current_names, database)
    if not matches:
        st.caption("No flagged interactions for your current medication list.")
    for m in matches:
        sev_icon = {"high": "🔴", "moderate": "🟠", "low": "🟡"}.get(m["severity"], "⚪")
        with st.expander(f"{sev_icon} {m['substance']} ({m['type']}) — affects "
                         f"{', '.join(m['conflicts_with'])}"):
            st.write(m["note"])

shared.disclaimer()
