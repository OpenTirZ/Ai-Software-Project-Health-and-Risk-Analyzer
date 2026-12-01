"""
Tests for forgot password and password reset functionality.
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from bson import ObjectId
from fastapi.testclient import TestClient
from jose import jwt
import pytest

from Backend.auth.password_reset import (
    create_password_reset_token,
    send_password_reset_email,
    send_unregistered_email_notice,
    verify_password_reset_token,
)
from Backend.auth.security import _ALGORITHM, _SECRET_KEY, hash_password, verify_password
from Backend.main import app

client = TestClient(app)

TEST_USER_ID = str(ObjectId())
TEST_EMAIL = "resetuser@example.com"


class TestPasswordResetTokens:
    def test_create_and_verify_token(self):
        token = create_password_reset_token(TEST_USER_ID, TEST_EMAIL, expire_minutes=30)
        data = verify_password_reset_token(token)
        assert data["user_id"] == TEST_USER_ID
        assert data["email"] == TEST_EMAIL

    def test_verify_expired_token(self):
        past = datetime.now(timezone.utc) - timedelta(minutes=5)
        payload = {
            "sub": TEST_USER_ID,
            "email": TEST_EMAIL,
            "type": "password_reset",
            "exp": past,
        }
        expired_token = jwt.encode(payload, _SECRET_KEY, algorithm=_ALGORITHM)
        with pytest.raises(Exception) as exc_info:
            verify_password_reset_token(expired_token)
        assert exc_info.value.status_code == 400
        assert "invalid or has expired" in exc_info.value.detail

    def test_verify_wrong_token_type(self):
        payload = {
            "sub": TEST_USER_ID,
            "email": TEST_EMAIL,
            "type": "email_verification",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
        token = jwt.encode(payload, _SECRET_KEY, algorithm=_ALGORITHM)
        with pytest.raises(Exception) as exc_info:
            verify_password_reset_token(token)
        assert exc_info.value.status_code == 400

    def test_verify_malformed_token(self):
        with pytest.raises(Exception) as exc_info:
            verify_password_reset_token("invalid.token.here")
        assert exc_info.value.status_code == 400


class TestPasswordResetEmails:
    @patch("Backend.auth.password_reset.send_gmail_api_email", return_value=True)
    def test_send_password_reset_email(self, mock_send):
        token = create_password_reset_token(TEST_USER_ID, TEST_EMAIL)
        success = send_password_reset_email(
            to_email=TEST_EMAIL,
            token=token,
            user_name="Alice",
            frontend_base_url="https://kavach.app",
        )
        assert success is True
        mock_send.assert_called_once()
        call_kwargs = mock_send.call_args[1]
        assert call_kwargs["to_email"] == TEST_EMAIL
        assert "Reset your KAVACH password" in call_kwargs["subject"]
        assert f"https://kavach.app/reset-password?token={token}" in call_kwargs["plain_content"]

    @patch("Backend.auth.password_reset.send_gmail_api_email", return_value=True)
    def test_send_unregistered_email_notice(self, mock_send):
        success = send_unregistered_email_notice(
            to_email="nonexistent@example.com",
            frontend_base_url="https://kavach.app",
        )
        assert success is True
        mock_send.assert_called_once()
        call_kwargs = mock_send.call_args[1]
        assert "https://kavach.app/signup" in call_kwargs["plain_content"]


class TestForgotPasswordEndpoints:
    @patch("Backend.auth.router.get_user_by_email")
    @patch("Backend.auth.router.send_password_reset_email", return_value=True)
    def test_forgot_password_existing_user(self, mock_send_email, mock_get_user):
        mock_get_user.return_value = {
            "_id": ObjectId(TEST_USER_ID),
            "email": TEST_EMAIL,
            "name": "Alice Developer",
            "is_active": True,
        }
        res = client.post("/api/auth/forgot-password", json={"email": TEST_EMAIL})
        assert res.status_code == 200
        assert "password reset link has been sent" in res.json()["message"]
        mock_send_email.assert_called_once()

    @patch("Backend.auth.router.get_user_by_email", return_value=None)
    @patch("Backend.auth.router.send_unregistered_email_notice", return_value=True)
    def test_forgot_password_nonexistent_user(self, mock_send_notice, mock_get_user):
        res = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
        assert res.status_code == 200
        assert "password reset link has been sent" in res.json()["message"]
        mock_send_notice.assert_called_once()

    def test_forgot_password_invalid_email(self):
        res = client.post("/api/auth/forgot-password", json={"email": "not-an-email"})
        assert res.status_code == 422


class TestResetPasswordEndpoints:
    @patch("Backend.auth.router.get_user")
    @patch("Backend.auth.router.reset_user_password", return_value=True)
    def test_reset_password_success(self, mock_reset_pw, mock_get_user):
        mock_get_user.return_value = {
            "_id": ObjectId(TEST_USER_ID),
            "email": TEST_EMAIL,
            "is_active": True,
        }
        token = create_password_reset_token(TEST_USER_ID, TEST_EMAIL)
        res = client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "BrandNewPassword123!"},
        )
        assert res.status_code == 200
        assert "reset successfully" in res.json()["message"]
        mock_reset_pw.assert_called_once()

    def test_reset_password_invalid_password_too_short(self):
        token = create_password_reset_token(TEST_USER_ID, TEST_EMAIL)
        res = client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "short"},
        )
        assert res.status_code == 422

    def test_reset_password_invalid_password_with_whitespace(self):
        token = create_password_reset_token(TEST_USER_ID, TEST_EMAIL)
        res = client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "password with spaces"},
        )
        assert res.status_code == 422

    def test_reset_password_invalid_token(self):
        res = client.post(
            "/api/auth/reset-password",
            json={"token": "bad.token", "new_password": "ValidNewPassword123!"},
        )
        assert res.status_code == 400

    @patch("Backend.auth.router.get_user")
    def test_verify_reset_token_endpoint_valid(self, mock_get_user):
        mock_get_user.return_value = {
            "_id": ObjectId(TEST_USER_ID),
            "email": TEST_EMAIL,
            "is_active": True,
        }
        token = create_password_reset_token(TEST_USER_ID, TEST_EMAIL)
        res = client.get(f"/api/auth/verify-reset-token?token={token}")
        assert res.status_code == 200
        assert res.json()["message"] == "Token is valid."

    def test_verify_reset_token_endpoint_invalid(self):
        res = client.get("/api/auth/verify-reset-token?token=badtoken")
        assert res.status_code == 400
