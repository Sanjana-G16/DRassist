import io
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
os.environ["MONGODB_URI"] = "mongomock://localhost"
os.environ["MONGODB_DATABASE"] = "drassist_test"
os.environ["UPLOAD_DIR"] = str(ROOT / "uploads_test")
os.environ["REPORT_DIR"] = str(ROOT / "generated_reports_test")
os.environ["SEED_DEMO_USERS"] = "true"

from app.config import get_settings

get_settings.cache_clear()

from app.database import get_db
from app.main import app
from app.ml import predictor as predictor_mod


@pytest.fixture(scope="session", autouse=True)
def _reset_db_dirs():
    get_settings().upload_path.mkdir(parents=True, exist_ok=True)
    get_settings().report_path.mkdir(parents=True, exist_ok=True)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        login = c.post("/api/auth/login", json={"healthcare_worker_id": "worker", "password": "worker123"})
        assert login.status_code == 200
        c.headers.update({"Authorization": f"Bearer {login.json()['token']}"})
        yield c


def _gray_image_bytes(size=300):
    buf = io.BytesIO()
    Image.new("RGB", (size, size), (128, 128, 128)).save(buf, format="PNG")
    return buf.getvalue()


def _dataset_sample() -> Path | None:
    train0 = ROOT / "dataset" / "train" / "0"
    if not train0.is_dir():
        return None
    for p in train0.iterdir():
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            return p
    return None


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert "status" in body
    assert "mongodb" in body
    assert "model_loaded" in body


def test_location_registration_and_login(client):
    states = client.get("/api/locations/states")
    assert states.status_code == 200
    assert len(states.json()) == 36
    state_by_name = {item["name"]: item for item in states.json()}
    assert {
        "Andhra Pradesh",
        "Karnataka",
        "Kerala",
        "Maharashtra",
        "Telangana",
        "Dadra and Nagar Haveli and Daman and Diu",
        "Lakshadweep",
    }.issubset(state_by_name)
    assert len(client.get(f"/api/locations/districts/{state_by_name['Andhra Pradesh']['state_id']}").json()) == 28
    assert len(client.get(f"/api/locations/districts/{state_by_name['Maharashtra']['state_id']}").json()) == 36
    state = state_by_name["Karnataka"]

    districts = client.get(f"/api/locations/districts/{state['state_id']}")
    assert districts.status_code == 200
    district_by_name = {item["name"]: item for item in districts.json()}
    assert len(districts.json()) == 31
    assert {"Bengaluru Urban", "Bengaluru South", "Vijayanagara", "Belagavi"}.issubset(district_by_name)
    district = district_by_name["Bengaluru Urban"]

    taluks = client.get(f"/api/locations/taluks/{district['district_id']}")
    assert taluks.status_code == 200
    assert {item["name"] for item in taluks.json()} == {
        "Anekal",
        "Bengaluru East",
        "Bengaluru North",
        "Bengaluru South",
        "Yelahanka",
    }

    mysuru = district_by_name["Mysuru"]
    mysuru_taluks = client.get(f"/api/locations/taluks/{mysuru['district_id']}")
    assert mysuru_taluks.status_code == 200
    assert mysuru_taluks.json()
    assert {item["name"] for item in mysuru_taluks.json()} != {
        item["name"] for item in taluks.json()
    }

    mumbai = client.get(
        f"/api/locations/districts/{state_by_name['Maharashtra']['state_id']}"
    )
    mumbai_district = next(item for item in mumbai.json() if item["name"] == "Mumbai")
    assert client.get(f"/api/locations/taluks/{mumbai_district['district_id']}").json() == []

    registration = {
        "state_id": state["state_id"],
        "district_id": district["district_id"],
        "taluk_id": taluks.json()[0]["taluk_id"],
        "healthcare_worker_id": "KA-BLR-0123",
        "password": "strongpass123",
        "confirm_password": "strongpass123",
    }
    mismatch = client.post(
        "/api/auth/register",
        json=registration | {"confirm_password": "different123"},
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["detail"] == "Passwords do not match."

    invalid_id = client.post(
        "/api/auth/register",
        json=registration | {"healthcare_worker_id": "123"},
    )
    assert invalid_id.status_code == 422
    assert "STATE_CODE-DISTRICT_CODE-4_DIGITS" in invalid_id.json()["detail"][0]["msg"]

    created = client.post("/api/auth/register", json=registration)
    assert created.status_code == 200

    wrong_parent = client.post(
        "/api/auth/register",
        json=registration | {"district_id": mysuru["district_id"]},
    )
    assert wrong_parent.status_code == 400

    duplicate = client.post(
        "/api/auth/register",
        json=registration | {"healthcare_worker_id": "ka-blr-0123"},
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["detail"] == "Healthcare Worker ID already exists. Please log in."
    logged_in = client.post(
        "/api/auth/login",
        json={"healthcare_worker_id": "ka-blr-0123", "password": "strongpass123"},
    )
    assert logged_in.status_code == 200


def test_existing_five_digit_worker_id_returns_duplicate_error(client):
    states = {item["name"]: item for item in client.get("/api/locations/states").json()}
    state = states["Karnataka"]
    districts = client.get(f"/api/locations/districts/{state['state_id']}").json()
    district = next(item for item in districts if item["name"] == "Bengaluru Urban")
    worker_id = "KA-BLR-00123"
    db = get_db()
    existing = db.users.find_one({"healthcare_worker_id_normalized": worker_id})
    if existing is None:
        db.users.insert_one({
            "username": worker_id,
            "healthcare_worker_id": worker_id,
            "healthcare_worker_id_normalized": worker_id,
            "role": "healthcare_worker",
            "status": "active",
        })

    before_count = db.users.count_documents(
        {"healthcare_worker_id_normalized": worker_id}
    )
    response = client.post(
        "/api/auth/register",
        json={
            "state_id": state["state_id"],
            "district_id": district["district_id"],
            "healthcare_worker_id": worker_id,
            "password": "strongpass123",
            "confirm_password": "strongpass123",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Healthcare Worker ID already exists. Please log in."
    assert db.users.count_documents(
        {"healthcare_worker_id_normalized": worker_id}
    ) == before_count


def test_healthcare_worker_id_authorization_uses_location_codes(client):
    states = {item["name"]: item for item in client.get("/api/locations/states").json()}

    def registration_for(state_name, district_name, worker_id):
        state = states[state_name]
        districts = client.get(f"/api/locations/districts/{state['state_id']}").json()
        district = next(
            item for item in districts
            if item["name"].casefold() == district_name.casefold()
        )
        taluks = client.get(f"/api/locations/taluks/{district['district_id']}").json()
        taluk = (
            next(
                (item for item in taluks if item["name"].casefold().startswith("vijayawada")),
                taluks[0],
            )
            if taluks
            else None
        )
        return {
            "state_id": state["state_id"],
            "district_id": district["district_id"],
            "taluk_id": taluk["taluk_id"] if taluk else None,
            "healthcare_worker_id": worker_id,
            "password": "strongpass123",
            "confirm_password": "strongpass123",
        }

    cases = (
        ("Karnataka", "Bengaluru Urban", "KA-BLR-0001"),
        ("Karnataka", "Bengaluru Urban", "KA-BLR-1234"),
        ("Karnataka", "Mysuru", "KA-MYS-5678"),
        ("Telangana", "Hyderabad", "TS-HYD-1234"),
        ("Andhra Pradesh", "Ntr", "AP-VJA-4567"),
        ("Tamil Nadu", "Chennai", "TN-CHN-7890"),
    )
    for state_name, district_name, worker_id in cases:
        response = client.post(
            "/api/auth/register",
            json=registration_for(state_name, district_name, worker_id),
        )
        assert response.status_code == 200, response.json()

    blr_registration = registration_for("Karnataka", "Bengaluru Urban", "KA-BLR-2345")
    mismatched_location = client.post(
        "/api/auth/register",
        json=blr_registration | {"healthcare_worker_id": "KA-MYS-2345"},
    )
    assert mismatched_location.status_code == 400
    assert mismatched_location.json()["detail"] == "Healthcare Worker ID is not authorized."

    unknown_location_code = client.post(
        "/api/auth/register",
        json=blr_registration | {"healthcare_worker_id": "ZZ-XXX-2345"},
    )
    assert unknown_location_code.status_code == 400
    assert unknown_location_code.json()["detail"] == "Healthcare Worker ID is not authorized."

    five_digit_suffix = client.post(
        "/api/auth/register",
        json=blr_registration | {"healthcare_worker_id": "KA-BLR-00123"},
    )
    assert five_digit_suffix.status_code == 422


def test_patient_create_and_get(client):
    res = client.post(
        "/api/patients",
        json={"name": "Test Patient", "age": 54, "gender": "female", "location": "Test PHC"},
    )
    assert res.status_code == 200
    patient = res.json()
    assert patient["patient_id"]
    got = client.get(f"/api/patients/{patient['patient_id']}")
    assert got.status_code == 200
    assert got.json()["name"] == "Test Patient"


def test_invalid_image_upload(client):
    patient = client.post("/api/patients", json={"name": "Img Patient", "age": 40, "gender": "male"}).json()
    res = client.post(
        "/api/screenings/upload",
        data={"patient_id": patient["patient_id"]},
        files={"file": ("notes.txt", b"not-an-image", "text/plain")},
    )
    assert res.status_code == 400


def test_valid_upload_and_quality_reject(client):
    patient = client.post("/api/patients", json={"name": "Quality Patient", "age": 60, "gender": "male"}).json()
    res = client.post(
        "/api/screenings/upload",
        data={"patient_id": patient["patient_id"]},
        files={"file": ("flat.png", _gray_image_bytes(), "image/png")},
    )
    assert res.status_code == 200
    screening_id = res.json()["screening_id"]
    analyzed = client.post(f"/api/screenings/{screening_id}/analyze")
    assert analyzed.status_code == 200
    body = analyzed.json()
    assert body["status"] == "QUALITY_REJECTED"
    assert body["prediction"] is None
    assert "insufficient" in (body.get("message") or "").lower()


def test_history_empty_then_filled(client):
    patient = client.post("/api/patients", json={"name": "Hist Patient", "age": 33, "gender": "other"}).json()
    hist = client.get(f"/api/patients/{patient['patient_id']}/history")
    assert hist.status_code == 200
    assert hist.json()["history"] == []
    client.post(
        "/api/screenings/upload",
        data={"patient_id": patient["patient_id"]},
        files={"file": ("flat.png", _gray_image_bytes(), "image/png")},
    )
    hist2 = client.get(f"/api/patients/{patient['patient_id']}/history")
    assert len(hist2.json()["history"]) == 1


def test_valid_image_screening_if_model_present(client, monkeypatch):
    sample = _dataset_sample()
    if sample is None:
        pytest.skip("dataset image not available")

    model_file = get_settings().model_file
    if not model_file.exists():
        pytest.skip("trained model not available yet")

    predictor_mod._model = None
    patient = client.post("/api/patients", json={"name": "Screen Patient", "age": 58, "gender": "female"}).json()
    data = sample.read_bytes()
    mime = "image/png" if sample.suffix.lower() == ".png" else "image/jpeg"
    uploaded = client.post(
        "/api/screenings/upload",
        data={"patient_id": patient["patient_id"]},
        files={"file": (sample.name, data, mime)},
    )
    assert uploaded.status_code == 200
    sid = uploaded.json()["screening_id"]
    analyzed = client.post(f"/api/screenings/{sid}/analyze")
    assert analyzed.status_code == 200
    body = analyzed.json()
    pred = body.get("prediction")
    if body["status"] == "QUALITY_REJECTED":
        pytest.skip("sample image rejected by quality gate")
    assert pred is not None
    assert pred["predicted_grade"] in range(5)
    assert 0 <= pred["confidence"] <= 1
    assert set(pred["class_probabilities"]) == {"0", "1", "2", "3", "4"}
    got = client.get(f"/api/screenings/{sid}")
    assert got.status_code == 200

    doctor_login = client.post(
        "/api/auth/login",
        json={"healthcare_worker_id": "doctor", "password": "doctor123"},
    )
    assert doctor_login.status_code == 200
    client.headers.update({"Authorization": f"Bearer {doctor_login.json()['token']}"})
    review = client.post(
        f"/api/screenings/{sid}/doctor-review",
        json={"reviewer": "Dr Test", "reviewed_grade": 1, "comments": "Prototype review", "status": "REVIEWED"},
    )
    assert review.status_code == 200
    assert review.json()["doctor_review"]["reviewed_grade"] == 1
    # AI prediction must remain
    assert review.json()["prediction"]["predicted_grade"] == pred["predicted_grade"]

    report = client.get(f"/api/screenings/{sid}/report")
    assert report.status_code == 200
    assert report.headers["content-type"].startswith("application/pdf")
    assert report.content[:4] == b"%PDF"
