"""
Security & Penetration Test Suite.

Verifies:
  1. Secret Masking Verification:
     - Application logging filter masks GITHUB_TOKEN, JWT_SECRET_KEY, MONGO_URI,
       passwords, and Authorization headers with <REDACTED>.
  2. JWT Security Testing:
     - Expired tokens, tampered signatures, wrong signing keys, alg=none bypass
       attempts, and missing/malformed Authorization headers are rejected.
  3. RBAC Privilege Escalation Testing:
     - Developer and Project Manager roles cannot access Admin endpoints
       (/api/admin/users, /api/admin/audit-logs, role/activation mutations) -> 403.
     - Forged JWT role claims cannot override DB role -> 403.
     - Signup payload cannot self-assign admin role.
     - Unauthorized cross-project access is blocked -> 403.
"""
from datetime import datetime, timedelta, timezone
import logging

from bson import ObjectId
from fastapi.testclient import TestClient
from jose import jwt
import mongomock
import pytest

from Backend import persistence
from Backend.auth.security import _ALGORITHM, _SECRET_KEY, create_access_token, hash_password
from Backend.main import _SecretMaskingFilter, app

client = TestClient(app)


@pytest.fixture
def mock_db(monkeypatch):
    """Provide an isolated mongomock database for security penetration tests."""
    db = mongomock.MongoClient().security_penetration
    monkeypatch.setattr(persistence, "users_collection", db.users)
    monkeypatch.setattr(persistence, "projects_collection", db.projects)
    monkeypatch.setattr(persistence, "audit_logs_collection", db.audit_logs)
    monkeypatch.setattr(app, "dependency_overrides", {})
    return db


def _create_user_and_headers(db, role: str, name: str = "Test User", email: str | None = None):
    user_id = db.users.insert_one(
        {
            "name": name,
            "email": email or f"{role}.{ObjectId()}@example.com",
            "password_hash": hash_password("StrongPass123!"),
            "role": role,
            "is_active": True,
            "email_verified": True,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
    ).inserted_id
    token = create_access_token({"sub": str(user_id), "role": role})
    return str(user_id), {"Authorization": f"Bearer {token}"}


# ===========================================================================
# 1. Secret Masking Verification
# ===========================================================================


class TestSecretMaskingVerification:
    def test_root_logger_has_secret_masking_filter(self):
        root_logger = logging.getLogger()
        assert any(isinstance(f, _SecretMaskingFilter) for f in root_logger.filters)

    @pytest.mark.parametrize(
        "secret_name, secret_value",
        [
            ("GITHUB_TOKEN", "ghp_SuperSecretGitHubToken987654321"),
            ("JWT_SECRET_KEY", "jwt-super-secret-signing-key-9999"),
            ("MONGO_URI", "mongodb+srv://admin:SuperSecretPass@cluster0.mongodb.net/project_health"),
        ],
    )
    def test_sensitive_env_credentials_masked_in_logs(self, secret_name, secret_value):
        filt = _SecretMaskingFilter()
        record = logging.LogRecord(
            name="kavach.security.audit",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg=f"Loaded configuration {secret_name}={secret_value} for service",
            args=(),
            exc_info=None,
        )
        assert filt.filter(record) is True
        assert secret_value not in record.msg
        assert f"{secret_name}=<REDACTED>" in record.msg

    def test_secret_masking_in_log_format_args(self):
        filt = _SecretMaskingFilter()
        raw_mongo = "MONGO_URI=mongodb://user:pass123@localhost:27017/db"
        raw_github = "GITHUB_TOKEN: ghp_ArgSecretToken12345"
        raw_jwt = "JWT_SECRET_KEY=my-jwt-signing-secret"

        record = logging.LogRecord(
            name="kavach.security.audit",
            level=logging.WARNING,
            pathname=__file__,
            lineno=1,
            msg="Config dump: %s | %s | %s",
            args=(raw_mongo, raw_github, raw_jwt),
            exc_info=None,
        )
        assert filt.filter(record) is True
        rendered = record.getMessage()
        assert "pass123" not in rendered
        assert "ghp_ArgSecretToken12345" not in rendered
        assert "my-jwt-signing-secret" not in rendered
        assert rendered.count("<REDACTED>") >= 2

    def test_authorization_header_and_password_masked(self):
        filt = _SecretMaskingFilter()
        record = logging.LogRecord(
            name="kavach.http",
            level=logging.DEBUG,
            pathname=__file__,
            lineno=1,
            msg="Header Authorization: Bearer_SecretTokenXYZ and password=MyPlainPassword!",
            args=(),
            exc_info=None,
        )
        assert filt.filter(record) is True
        assert "Bearer_SecretTokenXYZ" not in record.msg
        assert "MyPlainPassword!" not in record.msg
        assert "<REDACTED>" in record.msg

    def test_non_secret_log_messages_preserved(self):
        filt = _SecretMaskingFilter()
        original = "Health check succeeded for project_id=64bf459f1c9d8a0012345678 in 12ms"
        record = logging.LogRecord(
            name="kavach.health",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg=original,
            args=(),
            exc_info=None,
        )
        assert filt.filter(record) is True
        assert record.msg == original


# ===========================================================================
# 2. JWT Security Testing
# ===========================================================================


class TestJWTSecurityPenetration:
    @pytest.mark.parametrize(
        "endpoint",
        [
            "/auth/me",
            "/api/projects",
            "/api/admin/users",
            "/api/admin/audit-logs",
        ],
    )
    def test_expired_jwt_rejected_with_401(self, mock_db, endpoint):
        user_id, _ = _create_user_and_headers(mock_db, "admin")
        expired_token = create_access_token(
            {"sub": user_id, "role": "admin"},
            expires_delta=timedelta(minutes=-5),
        )
        resp = client.get(endpoint, headers={"Authorization": f"Bearer {expired_token}"})
        assert resp.status_code == 401

    @pytest.mark.parametrize(
        "endpoint",
        [
            "/auth/me",
            "/api/projects",
            "/api/admin/users",
            "/api/admin/audit-logs",
        ],
    )
    def test_tampered_jwt_signature_rejected_with_401(self, mock_db, endpoint):
        user_id, _ = _create_user_and_headers(mock_db, "admin")
        valid_token = create_access_token({"sub": user_id, "role": "admin"})
        header, payload, signature = valid_token.split(".")
        tampered_sig = ("A" if signature[0] != "A" else "B") + signature[1:]
        tampered_token = f"{header}.{payload}.{tampered_sig}"

        resp = client.get(endpoint, headers={"Authorization": f"Bearer {tampered_token}"})
        assert resp.status_code == 401

    def test_jwt_signed_with_wrong_secret_rejected_with_401(self, mock_db):
        user_id, _ = _create_user_and_headers(mock_db, "admin")
        forged_token = jwt.encode(
            {
                "sub": user_id,
                "role": "admin",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
            },
            "attacker-forged-secret-key",
            algorithm=_ALGORITHM,
        )
        resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {forged_token}"})
        assert resp.status_code == 401

    def test_jwt_alg_none_bypass_rejected_with_401(self, mock_db):
        import base64
        import json

        user_id, _ = _create_user_and_headers(mock_db, "admin")
        hdr = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        pld = base64.urlsafe_b64encode(
            json.dumps({"sub": user_id, "role": "admin", "exp": 9999999999}).encode()
        ).rstrip(b"=").decode()
        unsigned_token = f"{hdr}.{pld}."

        resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {unsigned_token}"})
        assert resp.status_code == 401

    @pytest.mark.parametrize(
        "endpoint",
        [
            "/auth/me",
            "/api/projects",
            "/api/admin/users",
            "/api/admin/audit-logs",
        ],
    )
    def test_missing_or_malformed_auth_header_rejected(self, mock_db, endpoint):
        resp_missing = client.get(endpoint)
        assert resp_missing.status_code in (401, 403)

        resp_malformed = client.get(endpoint, headers={"Authorization": "Basic dXNlcjpwYXNz"})
        assert resp_malformed.status_code in (401, 403)


# ===========================================================================
# 3. RBAC Privilege Escalation Testing
# ===========================================================================


class TestRBACPrivilegeEscalation:
    @pytest.mark.parametrize("low_role", ["developer", "project_manager"])
    def test_non_admin_blocked_from_admin_users_list(self, mock_db, low_role):
        _, headers = _create_user_and_headers(mock_db, low_role)
        resp = client.get("/api/admin/users", headers=headers)
        assert resp.status_code == 403

    @pytest.mark.parametrize("low_role", ["developer", "project_manager"])
    def test_non_admin_blocked_from_admin_audit_logs(self, mock_db, low_role):
        _, headers = _create_user_and_headers(mock_db, low_role)
        resp = client.get("/api/admin/audit-logs", headers=headers)
        assert resp.status_code == 403

    def test_developer_cannot_self_escalate_role_via_admin_endpoint(self, mock_db):
        dev_id, dev_headers = _create_user_and_headers(mock_db, "developer")
        resp = client.patch(
            f"/api/admin/users/{dev_id}/role",
            headers=dev_headers,
            json={"role": "admin"},
        )
        assert resp.status_code == 403
        # Confirm DB role remains developer
        stored = mock_db.users.find_one({"_id": ObjectId(dev_id)})
        assert stored["role"] == "developer"

    def test_developer_cannot_activate_or_deactivate_users(self, mock_db):
        _, dev_headers = _create_user_and_headers(mock_db, "developer")
        target_id, _ = _create_user_and_headers(mock_db, "developer")

        resp_deactivate = client.post(f"/api/admin/users/{target_id}/deactivate", headers=dev_headers)
        resp_activate = client.post(f"/api/admin/users/{target_id}/activate", headers=dev_headers)
        assert resp_deactivate.status_code == 403
        assert resp_activate.status_code == 403

    def test_forged_admin_role_claim_in_jwt_cannot_bypass_db_role(self, mock_db):
        """Even with a validly signed JWT claiming role='admin', DB role='developer' enforces 403."""
        dev_id, _ = _create_user_and_headers(mock_db, "developer")
        escalated_claim_token = create_access_token({"sub": dev_id, "role": "admin"})
        headers = {"Authorization": f"Bearer {escalated_claim_token}"}

        resp_users = client.get("/api/admin/users", headers=headers)
        resp_logs = client.get("/api/admin/audit-logs", headers=headers)
        assert resp_users.status_code == 403
        assert resp_logs.status_code == 403

    def test_signup_ignores_admin_role_mass_assignment(self, mock_db, monkeypatch):
        monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "false")
        resp = client.post(
            "/auth/signup",
            json={
                "name": "Attacker",
                "email": "attacker@example.com",
                "password": "StrongPassword123!",
                "role": "admin",
            },
        )
        assert resp.status_code == 201
        assert resp.json()["user"]["role"] == "developer"

    def test_developer_cannot_access_or_modify_unowned_project(self, mock_db):
        owner_id, _ = _create_user_and_headers(mock_db, "project_manager")
        _, outsider_headers = _create_user_and_headers(mock_db, "developer")

        project_id = mock_db.projects.insert_one(
            {
                "name": "Confidential Project",
                "description": "Internal repo",
                "ownerId": owner_id,
                "members": [],
                "createdAt": datetime.now(timezone.utc).isoformat(),
            }
        ).inserted_id

        resp_get = client.get(f"/api/projects/{project_id}", headers=outsider_headers)
        resp_patch = client.patch(
            f"/api/projects/{project_id}",
            headers=outsider_headers,
            json={"name": "Hijacked Name"},
        )
        assert resp_get.status_code == 403
        assert resp_patch.status_code == 403

    def test_admin_can_access_admin_endpoints(self, mock_db):
        _, admin_headers = _create_user_and_headers(mock_db, "admin")
        resp_users = client.get("/api/admin/users", headers=admin_headers)
        resp_logs = client.get("/api/admin/audit-logs", headers=admin_headers)
        assert resp_users.status_code == 200
        assert resp_logs.status_code == 200
