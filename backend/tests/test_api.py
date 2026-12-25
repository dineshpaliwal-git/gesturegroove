import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def make_landmarks(count=21):
    return [{"x": 0.5, "y": 0.5, "z": 0.0} for _ in range(count)]


def test_root_is_ok(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_rejects_wrong_landmark_count(client):
    response = client.post("/predict", json={"landmarks": make_landmarks(3)})
    assert response.status_code == 422


def test_predict_returns_a_gesture(client):
    response = client.post("/predict", json={"landmarks": make_landmarks()})
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["gesture"], str)
    assert 0.0 <= body["confidence"] <= 1.0
    assert body["metadata"]["num_landmarks"] == 21


def test_collect_rejects_unknown_label(client):
    response = client.post(
        "/collect",
        json={"label": "banana", "take_id": "test", "landmarks": make_landmarks()},
    )
    assert response.status_code == 400


def test_control_rejects_unknown_action(client):
    response = client.post("/control", json={"gesture": "test", "action": "banana"})
    assert response.status_code == 400