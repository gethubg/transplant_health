"""Drug/food interaction lookups against the bundled interaction database.

The database is a curated, offline JSON file focused on common transplant
immunosuppressants. This is a safety-awareness aid, not medical advice.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "interactions.json"

SEVERITY_ORDER = {"high": 0, "moderate": 1, "low": 2}


def load_interactions(db_path: Path = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    with open(db_path, encoding="utf-8") as fh:
        return json.load(fh)


def _normalize(name: str) -> str:
    return name.strip().lower()


def check_interaction(query: str, current_med_names: list[str],
                      database: list[dict[str, Any]]) -> dict[str, Any]:
    """Check a queried substance against the patient's current medications.

    Returns the matched database entry (if any) plus the subset of the
    patient's medications that the substance is known to interact with.
    """
    q = _normalize(query)
    current = {_normalize(n) for n in current_med_names}

    for entry in database:
        names = {_normalize(entry["substance"]), *(_normalize(a) for a in entry.get("aliases", []))}
        if q not in names:
            continue
        conflicts = sorted(
            med for med in entry["interacts_with"] if _normalize(med) in current
        )
        return {
            "found": True,
            "substance": entry["substance"],
            "type": entry["type"],
            "severity": entry["severity"],
            "note": entry["note"],
            "conflicts_with": conflicts,
            "has_conflict": bool(conflicts),
        }

    return {"found": False, "substance": query, "has_conflict": False, "conflicts_with": []}


def interactions_for_medications(current_med_names: list[str],
                                 database: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """List every database entry that touches one of the current medications."""
    current = {_normalize(n) for n in current_med_names}
    matches: list[dict[str, Any]] = []
    for entry in database:
        conflicts = sorted(m for m in entry["interacts_with"] if _normalize(m) in current)
        if conflicts:
            matches.append({
                "substance": entry["substance"],
                "type": entry["type"],
                "severity": entry["severity"],
                "note": entry["note"],
                "conflicts_with": conflicts,
            })
    matches.sort(key=lambda m: SEVERITY_ORDER.get(m["severity"], 99))
    return matches
