from datetime import date

import pytest

from store import db, repository as repo, seed


@pytest.fixture
def conn():
    connection = db.connect(":memory:")
    db.init_db(connection)
    yield connection
    connection.close()


def test_seed_populates_when_empty(conn):
    assert seed.seed_if_empty(conn, today=date(2026, 6, 4)) is True
    counts = repo.count_all(conn)
    assert counts["vitals"] == 14
    assert counts["medications"] == 4
    assert counts["labs"] == 15      # 3 tests x 5 weeks
    assert counts["appointments"] == 4


def test_seed_is_idempotent(conn):
    seed.seed_if_empty(conn, today=date(2026, 6, 4))
    assert seed.seed_if_empty(conn, today=date(2026, 6, 4)) is False
    assert repo.count_all(conn)["vitals"] == 14


def test_seed_includes_upcoming_appointments(conn):
    seed.seed_if_empty(conn, today=date(2026, 6, 4))
    appts = repo.list_appointments(conn)
    assert any(a["kind"] == "pt" for a in appts)
    assert any(a["kind"] == "doctor" for a in appts)
