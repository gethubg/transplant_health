from domain import vitals


def test_flag_value_classifies_low_normal_high():
    assert vitals.flag_value("systolic", 80) == "low"
    assert vitals.flag_value("systolic", 110) == "normal"
    assert vitals.flag_value("systolic", 160) == "high"


def test_flag_value_unknown_metric_or_missing():
    assert vitals.flag_value("weight", 180) == "unknown"
    assert vitals.flag_value("systolic", None) == "unknown"


def test_flag_reading_only_includes_present_metrics():
    flags = vitals.flag_reading({"systolic": 120, "heart_rate": 200})
    assert flags == {"systolic": "normal", "heart_rate": "high"}


def test_has_fever_at_threshold():
    assert vitals.has_fever(100.4) is True
    assert vitals.has_fever(99.0) is False
    assert vitals.has_fever(None) is False


def test_validate_reading_rejects_systolic_not_above_diastolic():
    errors = vitals.validate_reading({"systolic": 80, "diastolic": 90})
    assert any("Systolic" in e for e in errors)


def test_validate_reading_flags_implausible_values():
    errors = vitals.validate_reading({"heart_rate": 400})
    assert any("Heart Rate" in e for e in errors)


def test_validate_reading_accepts_valid():
    assert vitals.validate_reading({"systolic": 120, "diastolic": 80, "heart_rate": 70}) == []


def test_weekly_summary_groups_and_averages():
    rows = [
        {"recorded_on": "2026-06-01", "systolic": 120, "diastolic": 80,
         "heart_rate": 70, "temperature": 98.0, "weight": 180, "glucose": 100},
        {"recorded_on": "2026-06-02", "systolic": 130, "diastolic": 90,
         "heart_rate": 80, "temperature": 99.0, "weight": 181, "glucose": 110},
    ]
    summary = vitals.weekly_summary(rows)
    assert len(summary) == 1
    assert summary[0]["systolic"] == 125.0
    assert summary[0]["readings"] == 2
