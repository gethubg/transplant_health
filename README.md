# 🫀 Transplant Health Tracker

A daily health-tracking app for post-transplant patients, built with **Streamlit** and managed with **uv**. It covers the routines that matter most after a transplant: biometric journaling, strict immunosuppressant adherence, weekly reporting for the care team, and lab/education tracking.

> ⚠️ **Educational self-tracking tool — not medical advice.** Always follow your transplant team's instructions.

## Features

- **Dashboard (landing)** — latest vitals snapshot, urgent medication alerts, refill warnings, an upcoming-appointment agenda (doctor + PT), and 14-day trend charts.
- **Vitals & Symptom Journal** — daily blood pressure, heart rate, temperature, weight, and glucose with out-of-range flagging and fever detection, plus a severity-rated symptom log.
- **Medication & Immunosuppressant Management**
  - *Smart reminders* that escalate the longer a dose is unacknowledged: 🕒 upcoming → 🔔 due → ⚠️ overdue → 🚨 escalated.
  - *Refill warnings* based on remaining supply vs. daily cadence.
  - *Drug/food interaction checker* against a curated offline database focused on common immunosuppressants (tacrolimus, cyclosporine, sirolimus, mycophenolate).
- **Reporting** — generate weekly vitals summaries as **PDF** (ReportLab) or **spreadsheet** (openpyxl).
- **Education & Secure Document Storage** — lab-results tracker with reference-range bands and trends, a pre-approved recovery Q&A library (diet, wound care, activity), and local document storage.

> **On reminders:** Streamlit is a server-rendered web app and cannot run true background alarms or push notifications when the tab is closed. Reminders here are *state-based* — computed from acknowledgement timestamps and shown prominently while the app is open.

## Architecture

A thin UI over pure, testable logic:

```
UI (Streamlit pages)  →  Domain (pure logic)  →  Store (SQLite repository)
```

```
transplant_health/
├── app.py                      # Dashboard (landing page)
├── pages/                      # Vitals, Medications, Reporting, Education & Documents
├── domain/                     # Pure logic — no Streamlit/sqlite (fully unit-tested)
│   ├── vitals.py  medications.py  interactions.py  labs.py  reporting.py
├── store/                      # SQLite schema, repository, demo seeding
│   ├── db.py  repository.py  seed.py
├── ui/                         # Shared helpers + PDF/xlsx exports
│   ├── shared.py  exports.py
├── data/                       # interactions.json, recovery_library.json
└── tests/                      # pytest suite (domain + store + exports)
```

## Getting started

```bash
uv sync                          # install dependencies
uv run streamlit run app.py      # launch the app
```

The database (`transplant_health.db`) is created and seeded with a demo patient on first run. Delete the file to reset.

## Testing

```bash
uv run pytest                                    # run all tests
uv run pytest --cov=domain --cov=store           # with coverage (~97%)
```
