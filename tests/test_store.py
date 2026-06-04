import pytest

from store import db, repository as repo


@pytest.fixture
def conn():
    connection = db.connect(":memory:")
    db.init_db(connection)
    yield connection
    connection.close()


def test_vitals_roundtrip_and_latest(conn):
    repo.add_vitals(conn, recorded_on="2026-06-01", systolic=120, diastolic=80,
                    heart_rate=70, temperature=98.0, weight=180, glucose=100, notes="ok")
    repo.add_vitals(conn, recorded_on="2026-06-02", systolic=122, diastolic=82,
                    heart_rate=72, temperature=98.1, weight=181, glucose=101, notes="")
    assert len(repo.list_vitals(conn)) == 2
    assert repo.latest_vitals(conn)["recorded_on"] == "2026-06-02"


def test_medication_schedule_times_serialized(conn):
    repo.add_medication(conn, name="Tacrolimus", dose="1mg",
                        schedule_times=["08:00", "20:00"], pills_remaining=60,
                        is_immunosuppressant=True)
    meds = repo.list_medications(conn)
    assert meds[0]["schedule_times"] == ["08:00", "20:00"]
    assert meds[0]["doses_per_day"] == 2
    assert meds[0]["is_immunosuppressant"] is True


def test_adjust_pills_floors_at_zero(conn):
    mid = repo.add_medication(conn, name="Tac", dose="1mg",
                              schedule_times=["08:00"], pills_remaining=3)
    repo.adjust_pills(conn, mid, -10)
    assert repo.list_medications(conn)[0]["pills_remaining"] == 0


def test_acknowledge_dose_is_idempotent(conn):
    mid = repo.add_medication(conn, name="Tac", dose="1mg",
                              schedule_times=["08:00"], pills_remaining=30)
    repo.acknowledge_dose(conn, mid, "2026-06-04T08:00:00", "2026-06-04T08:05:00")
    repo.acknowledge_dose(conn, mid, "2026-06-04T08:00:00", "2026-06-04T08:10:00")
    acks = repo.list_acknowledgements(conn)
    assert len(acks) == 1
    assert acks[0]["acknowledged_at"] == "2026-06-04T08:10:00"


def test_labs_and_appointments_and_documents(conn):
    repo.add_lab(conn, "Tacrolimus", "2026-06-01", 8.0, "ng/mL", 5.0, 10.0)
    repo.add_appointment(conn, "Nephrology follow-up", "2026-06-10T09:00:00", kind="doctor")
    repo.add_document(conn, "May labs", "may_labs.pdf", "lab", "2026-06-01T10:00:00")
    assert len(repo.list_labs(conn)) == 1
    assert len(repo.list_appointments(conn)) == 1
    assert len(repo.list_documents(conn)) == 1


def test_count_all(conn):
    counts = repo.count_all(conn)
    assert counts == {"vitals": 0, "medications": 0, "labs": 0, "appointments": 0}
