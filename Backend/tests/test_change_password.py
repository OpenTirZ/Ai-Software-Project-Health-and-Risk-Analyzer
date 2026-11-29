import mongomock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from Backend import persistence
from Backend.auth.router import router
from Backend.auth.security import hash_password


@pytest.fixture
def account(monkeypatch):
    users = mongomock.MongoClient().db.users
    monkeypatch.setattr(persistence, "users_collection", users)
    email = "profile@example.com"
    password = "Legacy password"
    persistence.create_user({"email": email, "name": "Profile", "password_hash": hash_password(password)})
    app = FastAPI()
    app.include_router(router, prefix="/api")
    with TestClient(app) as client:
        credentials = {"email": email, "password": password}
        login = client.post("/api/auth/login", json=credentials)
        assert login.status_code == 200
        yield client, {"Authorization": "Bearer " + login.json()["access_token"]}, credentials


def test_change_password_and_sign_in(account):
    client, headers, credentials = account
    new_password = "Replacement123"
    body = {"current_password": credentials["password"], "new_password": new_password}
    assert client.post("/api/auth/me/password", json=body).status_code in (401, 403)
    assert client.post("/api/auth/me/password", headers=headers, json=body).status_code == 200
    assert client.post("/api/auth/login", json=credentials).status_code == 401
    assert client.post("/api/auth/login", json={**credentials, "password": new_password}).status_code == 200


@pytest.mark.parametrize(("current", "replacement", "status"), [
    ("Wrong123", "Replacement123", 400),
    ("Legacy password", "short", 422),
    ("Legacy password", "With space", 422),
    ("Legacy password", "é" * 37, 422),
])
def test_rejected_change_preserves_password(account, current, replacement, status):
    client, headers, credentials = account
    response = client.post("/api/auth/me/password", headers=headers, json={
        "current_password": current, "new_password": replacement,
    })
    assert response.status_code == status
    assert client.post("/api/auth/login", json=credentials).status_code == 200
