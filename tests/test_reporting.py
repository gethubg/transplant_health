from datetime import date

from domain import reporting

ROWS = [
    {"recorded_on": "2026-06-01", "systolic": 120, "diastolic": 80,
     "heart_rate": 70, "temperature": 98.0, "weight": 180, "glucose": 100},
    {"recorded_on": "2026-06-02", "systolic": 160, "diastolic": 95,
     "heart_rate": 80, "temperature": 98.4, "weight": 181, "glucose": 110},
    {"recorded_on": "2026-05-01", "systolic": 118, "diastolic": 78,
     "heart_rate": 68, "temperature": 98.1, "weight": 179, "glucose": 99},
]


def test_weekly_report_filters_to_window():
    report = reporting.weekly_report(ROWS, end_date=date(2026, 6, 4), days=7)
    assert report["reading_count"] == 2
    assert report["period_start"] == "2026-05-29"
    assert report["period_end"] == "2026-06-04"


def test_weekly_report_averages():
    report = reporting.weekly_report(ROWS, end_date=date(2026, 6, 4), days=7)
    assert report["averages"]["systolic"] == 140.0


def test_weekly_report_flags_abnormal_days():
    report = reporting.weekly_report(ROWS, end_date=date(2026, 6, 4), days=7)
    flagged_dates = {f["recorded_on"] for f in report["flagged_days"]}
    assert "2026-06-02" in flagged_dates


def test_weekly_report_empty_window():
    report = reporting.weekly_report(ROWS, end_date=date(2026, 1, 1), days=7)
    assert report["reading_count"] == 0
    assert report["averages"]["systolic"] is None
