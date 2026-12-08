import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

PASSWORD = "SecurePass123!"


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _auth_headers(client: TestClient) -> dict:
    suffix = uuid.uuid4().hex[:10]
    user = {
        "username": f"stats_{suffix}",
        "email": f"stats_{suffix}@example.com",
        "first_name": "Stats",
        "last_name": "User",
        "password": PASSWORD,
        "confirm_password": PASSWORD,
    }
    assert client.post("/auth/register", json=user).status_code == 201
    login = client.post(
        "/auth/login", json={"username": user["username"], "password": PASSWORD}
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _add(client, headers, calc_type, inputs):
    resp = client.post(
        "/calculations", json={"type": calc_type, "inputs": inputs}, headers=headers
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_stats_requires_authentication(client):
    assert client.get("/calculations/stats").status_code == 401


def test_stats_for_new_user_is_empty(client):
    headers = _auth_headers(client)
    resp = client.get("/calculations/stats", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == {
        "total": 0,
        "by_type": {},
        "average_operands": 0.0,
        "average_result": 0.0,
        "most_used_type": None,
    }


def test_stats_reflect_saved_calculations(client):
    headers = _auth_headers(client)
    _add(client, headers, "addition", [1, 2])
    _add(client, headers, "addition", [1, 2, 3])
    _add(client, headers, "division", [20, 4])

    data = client.get("/calculations/stats", headers=headers).json()
    assert data["total"] == 3
    assert data["by_type"] == {"addition": 2, "division": 1}
    assert data["average_operands"] == 2.33
    assert data["average_result"] == 4.67
    assert data["most_used_type"] == "addition"


def test_stats_update_after_delete(client):
    headers = _auth_headers(client)
    first = _add(client, headers, "addition", [1, 2])
    _add(client, headers, "multiplication", [3, 4])

    assert client.delete(f"/calculations/{first['id']}", headers=headers).status_code == 204
    data = client.get("/calculations/stats", headers=headers).json()
    assert data["total"] == 1
    assert data["by_type"] == {"multiplication": 1}


def test_stats_only_count_own_calculations(client):
    headers_a = _auth_headers(client)
    headers_b = _auth_headers(client)
    _add(client, headers_a, "addition", [1, 2])
    _add(client, headers_a, "addition", [3, 4])

    assert client.get("/calculations/stats", headers=headers_a).json()["total"] == 2
    assert client.get("/calculations/stats", headers=headers_b).json()["total"] == 0
