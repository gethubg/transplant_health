from domain import interactions

DB = [
    {"substance": "Grapefruit", "aliases": ["grapefruit juice"], "type": "food",
     "severity": "high", "interacts_with": ["Tacrolimus", "Cyclosporine"],
     "note": "Raises immunosuppressant levels."},
    {"substance": "Ibuprofen", "aliases": ["advil"], "type": "drug",
     "severity": "moderate", "interacts_with": ["Tacrolimus"],
     "note": "May worsen kidney function."},
    {"substance": "Acetaminophen", "aliases": [], "type": "drug",
     "severity": "low", "interacts_with": [],
     "note": "Generally considered safe."},
]


def test_check_interaction_detects_conflict():
    result = interactions.check_interaction("grapefruit", ["Tacrolimus"], DB)
    assert result["found"] is True
    assert result["has_conflict"] is True
    assert result["conflicts_with"] == ["Tacrolimus"]
    assert result["severity"] == "high"


def test_check_interaction_matches_alias_case_insensitive():
    result = interactions.check_interaction("ADVIL", ["Tacrolimus"], DB)
    assert result["found"] is True
    assert result["conflicts_with"] == ["Tacrolimus"]


def test_check_interaction_found_but_no_current_conflict():
    result = interactions.check_interaction("grapefruit", ["Sirolimus"], DB)
    assert result["found"] is True
    assert result["has_conflict"] is False


def test_check_interaction_not_in_database():
    result = interactions.check_interaction("kale", ["Tacrolimus"], DB)
    assert result["found"] is False
    assert result["has_conflict"] is False


def test_interactions_for_medications_sorted_by_severity():
    matches = interactions.interactions_for_medications(["Tacrolimus", "Cyclosporine"], DB)
    assert [m["substance"] for m in matches] == ["Grapefruit", "Ibuprofen"]


def test_bundled_database_loads():
    db = interactions.load_interactions()
    assert isinstance(db, list) and len(db) > 0
    assert all("substance" in e and "interacts_with" in e for e in db)
