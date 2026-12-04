"""End-to-end Flask API integration tests covering auth, ML prediction, and history."""

import os
import tempfile
import pytest

from backend.app import create_app


@pytest.fixture
def client():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "api_test.db")
        app = create_app(
            {
                "TESTING": True,
                "DATABASE_PATH": db_path,
                "SECRET_KEY": "test-secret-key",
            }
        )
        with app.test_client() as test_client:
            yield test_client


def test_web_frontend_and_static_assets(client):
    home = client.get("/")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert "Crop Yield Prediction Form" in html
    assert 'id="predictionForm"' in html
    assert 'id="predictBtn"' in html

    css = client.get("/static/css/styles.css")
    assert css.status_code == 200
    js = client.get("/static/js/app.js")
    assert js.status_code == 200


def test_health_and_reference_endpoints(client):
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    health_data = health_res.get_json()
    assert health_data["status"] == "ok"
    assert health_data["database"] == "connected"
    assert health_data["model_loaded"] is True

    crops_res = client.get("/api/crops")
    assert crops_res.status_code == 200
    crops_data = crops_res.get_json()
    assert "Rice" in crops_data["crops"]
    assert "Ragi" in crops_data["crops"]

    loc_res = client.get("/api/locations?state=Karnataka")
    assert loc_res.status_code == 200
    loc_data = loc_res.get_json()
    assert "MANDYA" in loc_data["districts"]


def test_full_farmer_workflow_and_validation(client):
    # 1. Protected endpoints reject unauthenticated requests
    assert client.get("/api/history").status_code == 401
    assert client.post("/api/predict", json={}).status_code == 401

    # 2. Validation errors on register
    bad_reg = client.post(
        "/api/register",
        json={"name": "A", "email": "not-an-email", "password": "123"},
    )
    assert bad_reg.status_code == 400

    # 3. Register farmer
    reg_res = client.post(
        "/api/register",
        json={
            "name": "Basavaraj Patil",
            "email": "basavaraj@farm.in",
            "password": "password123",
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.get_json()["user"]["email"] == "basavaraj@farm.in"

    # 4. Duplicate registration blocked
    dup_res = client.post(
        "/api/register",
        json={
            "name": "Basavaraj Patil",
            "email": "basavaraj@farm.in",
            "password": "password123",
        },
    )
    assert dup_res.status_code == 409

    # 5. Wrong password fails login
    bad_login = client.post(
        "/api/login",
        json={"email": "basavaraj@farm.in", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # 6. Login succeeds and returns bearer token
    login_res = client.post(
        "/api/login",
        json={"email": "basavaraj@farm.in", "password": "password123"},
    )
    assert login_res.status_code == 200
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 7. Profile check
    prof_res = client.get("/api/profile", headers=headers)
    assert prof_res.status_code == 200
    assert prof_res.get_json()["user"]["name"] == "Basavaraj Patil"

    # 8. Invalid prediction input returns 400
    bad_pred = client.post(
        "/api/predict",
        headers=headers,
        json={
            "crop": "NonExistentCrop",
            "state": "Karnataka",
            "district": "MANDYA",
            "season": "Kharif",
            "area": 2.0,
            "area_unit": "acres",
        },
    )
    assert bad_pred.status_code == 400

    # 9. Valid prediction using acres
    pred_res = client.post(
        "/api/predict",
        headers=headers,
        json={
            "crop": "Rice",
            "state": "Karnataka",
            "district": "Mandya",
            "season": "Kharif",
            "area": 2.5,
            "area_unit": "acres",
            "rainfall_mm": 520.0,
            "year": 2014,
        },
    )
    assert pred_res.status_code == 201
    pred_data = pred_res.get_json()
    pred_id = pred_data["prediction_id"]
    assert pred_data["predicted_yield"] > 0
    assert pred_data["area_hectares"] == pytest.approx(2.5 * 0.404686, rel=1e-4)
    assert pred_data["expected_production"] == pytest.approx(
        pred_data["predicted_yield"] * pred_data["area_hectares"], rel=1e-3
    )

    # 10. History list & detail
    hist_res = client.get("/api/history", headers=headers)
    assert hist_res.status_code == 200
    assert hist_res.get_json()["count"] == 1

    detail_res = client.get(f"/api/history/{pred_id}", headers=headers)
    assert detail_res.status_code == 200
    assert detail_res.get_json()["prediction"]["crop"] == "Rice"

    # 11. Delete prediction & confirm removal
    del_res = client.delete(f"/api/history/{pred_id}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/history/{pred_id}", headers=headers).status_code == 404
