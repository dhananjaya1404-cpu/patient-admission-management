
import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Use a separate temporary database for every test.
    test_db = tmp_path / "test_patients.db"
    monkeypatch.setattr(main, "DB_PATH", str(test_db))
    main.initialize_db()

    with TestClient(main.app) as test_client:
        yield test_client


def patient_data(**changes):
    data = {
        "name": "Rahul Kumar",
        "age": 30,
        "gender": "Male",
        "ward": "General",
        "department": "Cardiology",
        "doctor": "Dr. Sharma",
        "admission_date": "2025-01-15",
        "status": "Admitted",
    }
    data.update(changes)
    return data


def add_patient(client, **changes):
    return client.post("/patients", json=patient_data(**changes))


def test_home_api(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Patient Admission Management API is running"


def test_options_api(client):
    response = client.get("/options")
    assert response.status_code == 200
    options = response.json()
    assert "Male" in options["genders"]
    assert "General" in options["wards"]
    assert "Cardiology" in options["departments"]
    assert "Dr. Sharma" in options["doctors"]


def test_add_and_view_patient(client):
    created = add_patient(client)
    assert created.status_code == 201
    assert created.json()["name"] == "Rahul Kumar"

    patient_id = created.json()["id"]
    response = client.get("/patients")
    assert response.status_code == 200
    assert any(p["id"] == patient_id for p in response.json())


def test_search_patient(client):
    add_patient(client, name="Rahul Kumar")
    add_patient(client, name="Anita Sharma")

    response = client.get("/patients", params={"search": "Rahul"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Rahul Kumar"


def test_filter_patients(client):
    add_patient(client, ward="General", department="Cardiology")
    add_patient(client, ward="ICU", department="Neurology")

    response = client.get(
        "/patients",
        params={"ward": "General", "department": "Cardiology"},
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["ward"] == "General"


def test_edit_patient(client):
    created = add_patient(client)
    patient_id = created.json()["id"]

    response = client.put(
        f"/patients/{patient_id}",
        json=patient_data(name="Rahul Updated", age=35),
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Rahul Updated"
    assert response.json()["age"] == 35


def test_discharge_patient(client):
    created = add_patient(client)
    patient_id = created.json()["id"]

    response = client.patch(f"/patients/{patient_id}/discharge")
    assert response.status_code == 200
    assert response.json()["status"] == "Discharged"


def test_delete_patient(client):
    created = add_patient(client)
    patient_id = created.json()["id"]

    response = client.delete(f"/patients/{patient_id}")
    assert response.status_code == 200

    patients = client.get("/patients").json()
    assert all(p["id"] != patient_id for p in patients)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "Rahul123"},
        {"age": -1},
        {"age": 121},
        {"gender": "Invalid"},
        {"ward": "Invalid"},
        {"department": "Invalid"},
        {"doctor": "Invalid"},
        {"admission_date": "2099-01-01"},
        {"status": "Invalid"},
    ],
)
def test_invalid_patient_data_is_rejected(client, changes):
    response = add_patient(client, **changes)
    assert response.status_code == 422


def test_edit_missing_patient_returns_404(client):
    response = client.put("/patients/99999", json=patient_data())
    assert response.status_code == 404


def test_discharge_missing_patient_returns_404(client):
    response = client.patch("/patients/99999/discharge")
    assert response.status_code == 404


def test_delete_missing_patient_returns_404(client):
    response = client.delete("/patients/99999")
    assert response.status_code == 404
