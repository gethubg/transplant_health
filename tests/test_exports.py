from datetime import date

from domain import reporting
from ui import exports

ROWS = [
    {"recorded_on": "2026-06-01", "systolic": 120, "diastolic": 80,
     "heart_rate": 70, "temperature": 98.0, "weight": 180, "glucose": 100},
    {"recorded_on": "2026-06-02", "systolic": 160, "diastolic": 95,
     "heart_rate": 80, "temperature": 98.4, "weight": 181, "glucose": 110},
]


def _report():
    return reporting.weekly_report(ROWS, end_date=date(2026, 6, 4), days=7)


def test_report_to_pdf_returns_pdf_bytes():
    data = exports.report_to_pdf(_report())
    assert isinstance(data, bytes) and len(data) > 0
    assert data[:4] == b"%PDF"


def test_report_to_xlsx_returns_xlsx_bytes():
    data = exports.report_to_xlsx(_report())
    assert isinstance(data, bytes) and len(data) > 0
    # XLSX files are zip archives.
    assert data[:2] == b"PK"
