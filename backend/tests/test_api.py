"""Automated API, validation, DB persistence, and ML integration tests."""

from __future__ import annotations

import uuid
from typing import Any

import pytest


def test_health_endpoint_healthy(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["database_connected"] is True
    assert data["model_version"] == "1.0.0"


def test_health_endpoint_degraded_when_model_unloaded(client):
    original_ml_service = client.app.state.ml_service
    client.app.state.ml_service = None
    try:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["model_loaded"] is False
        assert data["model_version"] is None
    finally:
        client.app.state.ml_service = original_ml_service


def test_health_endpoint_degraded_when_db_fails(client):
    from app.database.session import get_db

    def broken_db():
        class BrokenSession:
            def execute(self, *_args, **_kwargs):
                raise RuntimeError("Simulated DB failure")

        yield BrokenSession()

    original_override = client.app.dependency_overrides[get_db]
    client.app.dependency_overrides[get_db] = broken_db
    try:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["database_connected"] is False
    finally:
        client.app.dependency_overrides[get_db] = original_override


def test_model_info_endpoint_returns_metadata(client):
    response = client.get("/model/info")
    assert response.status_code == 200
    data = response.json()
    assert data["model_version"] == "1.0.0"
    assert data["algorithm"] == "GradientBoostingRegressor"
    assert data["target"] == "G3"
    assert data["excluded_features"] == ["G1", "G2"]
    assert len(data["features"]) == 30
    assert "G1" not in data["features"]
    assert "G2" not in data["features"]
    assert {"mae", "mse", "rmse", "r2"}.issubset(data["test_metrics"].keys())
    assert "not guaranteed academic outcomes" in data["limitations_note"]


def test_model_info_returns_503_when_model_unloaded(client):
    original_ml_service = client.app.state.ml_service
    client.app.state.ml_service = None
    try:
        response = client.get("/model/info")
        assert response.status_code == 503
        assert response.json()["detail"] == "ML model is not loaded."
    finally:
        client.app.state.ml_service = original_ml_service


def test_predict_valid_input_persists_and_returns_bounded_score(
    client, valid_student_payload: dict[str, Any]
):
    response = client.post("/predict", json=valid_student_payload)
    assert response.status_code == 201
    data = response.json()

    # Validate UUID, score range, model version, and persisted feature snapshot
    parsed_uuid = uuid.UUID(data["id"])
    assert str(parsed_uuid) == data["id"]
    assert 0.0 <= data["predicted_score"] <= 20.0
    assert data["model_version"] == "1.0.0"
    assert data["student_features"] == valid_student_payload
    assert "created_at" in data

    # Reproducibility check for identical input
    response_2 = client.post("/predict", json=valid_student_payload)
    assert response_2.status_code == 201
    assert response_2.json()["predicted_score"] == data["predicted_score"]


@pytest.mark.parametrize(
    "mutator",
    [
        lambda p: p.pop("age"),  # missing required field
        lambda p: p.update({"age": 10}),  # below min age (15)
        lambda p: p.update({"age": 30}),  # above max age (22)
        lambda p: p.update({"absences": -1}),  # negative absences
        lambda p: p.update({"studytime": 5}),  # out-of-range studytime
        lambda p: p.update({"failures": 9}),  # out-of-range failures
        lambda p: p.update({"school": "XYZ"}),  # invalid category
        lambda p: p.update({"higher": "maybe"}),  # invalid yes/no
        lambda p: p.update({"G1": 15}),  # forbidden extra grade feature
        lambda p: p.update({"G2": 14}),  # forbidden extra grade feature
    ],
)
def test_predict_invalid_inputs_return_422(
    client, valid_student_payload: dict[str, Any], mutator
):
    payload = dict(valid_student_payload)
    mutator(payload)

    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_predict_returns_503_when_model_unloaded(
    client, valid_student_payload: dict[str, Any]
):
    original_ml_service = client.app.state.ml_service
    client.app.state.ml_service = None
    try:
        response = client.post("/predict", json=valid_student_payload)
        assert response.status_code == 503
    finally:
        client.app.state.ml_service = original_ml_service


def test_predictions_list_empty_and_paginated(
    client, valid_student_payload: dict[str, Any]
):
    # Empty state
    empty_res = client.get("/predictions")
    assert empty_res.status_code == 200
    assert empty_res.json() == {"items": [], "total": 0, "limit": 50, "offset": 0}

    # Create 3 predictions
    created_ids = []
    for absences in (2, 5, 12):
        payload = dict(valid_student_payload, absences=absences)
        res = client.post("/predict", json=payload)
        assert res.status_code == 201
        created_ids.append(res.json()["id"])

    # Paginated list
    page_1 = client.get("/predictions?limit=2&offset=0&sort_order=asc")
    assert page_1.status_code == 200
    p1_data = page_1.json()
    assert p1_data["total"] == 3
    assert len(p1_data["items"]) == 2
    assert p1_data["items"][0]["id"] == created_ids[0]

    page_2 = client.get("/predictions?limit=2&offset=2&sort_order=asc")
    assert page_2.status_code == 200
    assert len(page_2.json()["items"]) == 1
    assert page_2.json()["items"][0]["id"] == created_ids[2]


def test_predictions_list_invalid_query_params_return_422(client):
    assert client.get("/predictions?limit=0").status_code == 422
    assert client.get("/predictions?sort_order=random").status_code == 422


def test_get_prediction_by_id_and_not_found(
    client, valid_student_payload: dict[str, Any]
):
    create_res = client.post("/predict", json=valid_student_payload)
    prediction_id = create_res.json()["id"]

    get_res = client.get(f"/predictions/{prediction_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == prediction_id

    missing_id = uuid.uuid4()
    not_found_res = client.get(f"/predictions/{missing_id}")
    assert not_found_res.status_code == 404

    invalid_res = client.get("/predictions/not-a-uuid")
    assert invalid_res.status_code == 422


def test_delete_prediction_and_not_found(
    client, valid_student_payload: dict[str, Any]
):
    create_res = client.post("/predict", json=valid_student_payload)
    prediction_id = create_res.json()["id"]

    del_res = client.delete(f"/predictions/{prediction_id}")
    assert del_res.status_code == 200
    assert del_res.json() == {"deleted": True, "id": prediction_id}

    # Verify deletion in DB
    assert client.get(f"/predictions/{prediction_id}").status_code == 404
    # Deleting again returns 404
    assert client.delete(f"/predictions/{prediction_id}").status_code == 404
    # Invalid UUID returns 422
    assert client.delete("/predictions/invalid-uuid").status_code == 422
