"""
Unit and integration test suite for email verification flow.
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from jose import jwt

from Backend.auth.email_verification import (
    create_email_verification_token,
    is_email_verification_required,
    send_verification_email,
    verify_email_verification_token,
)
from Backend.auth.schemas import (
    LoginRequest,
    ResendVerificationRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from Backend.auth.security import _ALGORITHM, _SECRET_KEY
from Backend.main import app

client = TestClient(app)

_TEST_USERS = {}


class MockInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class MockUsersCollection:
    def insert_one(self, doc):
        from bson import ObjectId
        doc_copy = dict(doc)
        doc_id = doc_copy.get("_id", ObjectId())
        doc_copy["_id"] = doc_id
        _TEST_USERS[str(doc_id)] = doc_copy
        return MockInsertResult(doc_id)

    def find_one(self, query):
        if "_id" in query:
            target_id = str(query["_id"])
            return _TEST_USERS.get(target_id)
        if "email" in query:
            email_q = query["email"]
            if isinstance(email_q, dict) and "$regex" in email_q:
                import re
                flags = re.IGNORECASE if "i" in email_q.get("$options", "") else 0
                pattern = re.compile(email_q["$regex"], flags)
                for doc in _TEST_USERS.values():
                    if pattern.search(doc.get("email", "")):
                        return doc
            else:
                target = str(email_q).strip().lower()
                for doc in _TEST_USERS.values():
                    if doc.get("email", "").strip().lower() == target:
                        return doc
        return None

    def update_one(self, query, update_dict, upsert=False):
        set_fields = update_dict.get("$set", {})
        doc = self.find_one(query)
        if doc:
            doc.update(set_fields)
            return MagicMock(matched_count=1, modified_count=1)
        return MagicMock(matched_count=0, modified_count=0)

    def delete_many(self, query):
        _TEST_USERS.clear()


@pytest.fixture(autouse=True)
def setup_mock_db(monkeypatch):
    _TEST_USERS.clear()
    monkeypatch.setattr("Backend.persistence.users_collection", MockUsersCollection())


class TestEmailVerificationTokens:
    def test_token_creation_and_validation(self):
        token = create_email_verification_token("user123", "test@example.com")
        assert isinstance(token, str)

        payload = verify_email_verification_token(token)
        assert payload["user_id"] == "user123"
        assert payload["email"] == "test@example.com"

    def test_token_expired(self):
        past = datetime.now(timezone.utc) - timedelta(hours=1)
        token = jwt.encode(
            {"sub": "user123", "email": "test@example.com", "type": "email_verification", "exp": past},
            _SECRET_KEY,
            algorithm=_ALGORITHM,
        )
        with pytest.raises(HTTPException) as exc_info:
            verify_email_verification_token(token)
        assert exc_info.value.status_code == 400

    def test_token_invalid_type(self):
        token = jwt.encode(
            {"sub": "user123", "email": "test@example.com", "type": "access_token"},
            _SECRET_KEY,
            algorithm=_ALGORITHM,
        )
        with pytest.raises(HTTPException) as exc_info:
            verify_email_verification_token(token)
        assert exc_info.value.status_code == 400

    def test_token_tampered(self):
        token = create_email_verification_token("user123", "test@example.com")
        tampered = token[:-4] + "abcd"
        with pytest.raises(HTTPException) as exc_info:
            verify_email_verification_token(tampered)
        assert exc_info.value.status_code == 400


class TestEmailVerificationWorkflow:
    def test_full_signup_verify_and_login_lifecycle(self, monkeypatch):
        # Enforce email verification
        monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
        # Mock send_verification_email
        dispatched_tokens = []

        def mock_send(to_email, token, user_name="", **kwargs):
            dispatched_tokens.append({"email": to_email, "token": token})
            return True

        monkeypatch.setattr("Backend.auth.router.send_verification_email", mock_send)

        email = "developer@kavach.ai"
        password = "SecurePassword123!"

        # 1. Signup
        signup_payload = {"name": "Test Developer", "email": email, "password": password}
        res_signup = client.post("/auth/signup", json=signup_payload)
        assert res_signup.status_code == 201
        data_signup = res_signup.json()
        assert data_signup["access_token"] == ""  # No usable access token returned
        assert "verification link" in data_signup["message"].lower()
        assert len(dispatched_tokens) == 1
        assert dispatched_tokens[0]["email"] == email

        # 2. Attempt login BEFORE verification — MUST FAIL with 403 Forbidden
        login_payload = {"email": email, "password": password}
        res_login_blocked = client.post("/auth/login", json=login_payload)
        assert res_login_blocked.status_code == 403
        assert "not been verified" in res_login_blocked.json()["detail"].lower()

        # 3. Verify email with token (POST)
        token = dispatched_tokens[0]["token"]
        res_verify = client.post("/auth/verify-email", json={"token": token})
        assert res_verify.status_code == 200
        assert "verified successfully" in res_verify.json()["message"].lower()

        # 4. Attempt login AFTER verification — MUST SUCCEED with 200 OK
        res_login_success = client.post("/auth/login", json=login_payload)
        assert res_login_success.status_code == 200
        assert "access_token" in res_login_success.json()
        assert len(res_login_success.json()["access_token"]) > 20

    def test_verify_email_via_get_endpoint(self, monkeypatch):
        monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
        dispatched = []
        monkeypatch.setattr(
            "Backend.auth.router.send_verification_email",
            lambda to_email, token, **kwargs: dispatched.append(token) or True,
        )

        email = "getverify@kavach.ai"
        password = "SecurePassword123!"
        res_signup = client.post("/auth/signup", json={"name": "Get User", "email": email, "password": password})
        assert res_signup.status_code == 201

        token = dispatched[0]
        res_verify_get = client.get(f"/auth/verify-email?token={token}")
        assert res_verify_get.status_code == 200
        assert "verified successfully" in res_verify_get.json()["message"].lower()

        # Re-verify returns friendly already verified message
        res_reverify = client.get(f"/auth/verify-email?token={token}")
        assert res_reverify.status_code == 200
        assert "already verified" in res_reverify.json()["message"].lower()

    def test_verify_email_via_get_endpoint_with_redirect(self, monkeypatch):
        monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
        dispatched = []
        monkeypatch.setattr(
            "Backend.auth.router.send_verification_email",
            lambda to_email, token, **kwargs: dispatched.append(token) or True,
        )

        email = "redirectverify@kavach.ai"
        password = "SecurePassword123!"
        client.post("/auth/signup", json={"name": "Redirect User", "email": email, "password": password})
        token = dispatched[0]

        res = client.get(
            f"/auth/verify-email?token={token}&redirect_url=https://kavach-frontend-61js.onrender.com/login",
            follow_redirects=False,
        )
        assert res.status_code == 302
        location = res.headers["location"]
        assert location.startswith("https://kavach-frontend-61js.onrender.com/login?verified=true")

        # Confirm user can now log in
        login_res = client.post("/auth/login", json={"email": email, "password": password})
        assert login_res.status_code == 200

    def test_resend_verification_endpoint(self, monkeypatch):
        monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
        dispatched = []
        monkeypatch.setattr(
            "Backend.auth.router.send_verification_email",
            lambda to_email, token, **kwargs: dispatched.append(token) or True,
        )

        email = "resend@kavach.ai"
        password = "SecurePassword123!"
        client.post("/auth/signup", json={"name": "Resend User", "email": email, "password": password})
        assert len(dispatched) == 1

        # Request resend
        res_resend = client.post("/auth/resend-verification", json={"email": email})
        assert res_resend.status_code == 200
        assert len(dispatched) == 2

        # Verify with second token
        token2 = dispatched[1]
        res_verify = client.post("/auth/verify-email", json={"token": token2})
        assert res_verify.status_code == 200

        # Resend for already verified user informs user
        res_resend_verified = client.post("/auth/resend-verification", json={"email": email})
        assert res_resend_verified.status_code == 200
        assert "already verified" in res_resend_verified.json()["message"].lower()
