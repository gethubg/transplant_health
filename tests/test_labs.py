from domain import labs

ROWS = [
    {"test_name": "Tacrolimus", "recorded_on": "2026-05-20", "value": 8.0,
     "unit": "ng/mL", "reference_low": 5.0, "reference_high": 10.0},
    {"test_name": "Tacrolimus", "recorded_on": "2026-05-27", "value": 11.5,
     "unit": "ng/mL", "reference_low": 5.0, "reference_high": 10.0},
    {"test_name": "Creatinine", "recorded_on": "2026-05-27", "value": 1.1,
     "unit": "mg/dL", "reference_low": 0.6, "reference_high": 1.3},
]


def test_classify_low_normal_high():
    assert labs.classify(4.0, 5.0, 10.0) == "low"
    assert labs.classify(8.0, 5.0, 10.0) == "normal"
    assert labs.classify(12.0, 5.0, 10.0) == "high"


def test_classify_with_missing_bounds():
    assert labs.classify(100, None, None) == "normal"


def test_trend_for_test_builds_series_and_status():
    trend = labs.trend_for_test(ROWS, "Tacrolimus")
    assert len(trend["points"]) == 2
    assert trend["latest"] == 11.5
    assert trend["latest_status"] == "high"
    assert trend["direction"] == "up"


def test_trend_for_missing_test_is_empty():
    trend = labs.trend_for_test(ROWS, "Nonexistent")
    assert trend["points"] == []
    assert trend["latest"] is None


def test_distinct_tests_sorted():
    assert labs.distinct_tests(ROWS) == ["Creatinine", "Tacrolimus"]
