"""
Password reset token generation, verification, and Gmail API dispatch service.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import HTTPException, status
from jose import JWTError, jwt

load_dotenv()

from Backend.auth.gmail_service import send_gmail_api_email
from Backend.auth.normalization import normalize_email
from Backend.auth.security import _ALGORITHM, _SECRET_KEY

logger = logging.getLogger(__name__)

DEFAULT_RESET_EXPIRE_MINUTES = 60


def create_password_reset_token(
    user_id: str,
    email: str,
    expire_minutes: int = DEFAULT_RESET_EXPIRE_MINUTES,
) -> str:
    """Generate a signed JWT token for password reset."""
    clean_email = normalize_email(email)
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    payload = {
        "sub": str(user_id),
        "email": clean_email,
        "type": "password_reset",
        "exp": expire,
    }
    return jwt.encode(payload, _SECRET_KEY, algorithm=_ALGORITHM)


def verify_password_reset_token(token: str) -> dict:
    """
    Validate and decode a password reset token.
    Returns dict with {"user_id": ..., "email": ...}.
    Raises HTTPException(400) if invalid or expired.
    """
    invalid_exc = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="The password reset link is invalid or has expired. Please request a new link.",
    )
    if not token or not isinstance(token, str):
        raise invalid_exc

    try:
        payload = jwt.decode(token, _SECRET_KEY, algorithms=[_ALGORITHM])
    except JWTError:
        raise invalid_exc

    if payload.get("type") != "password_reset":
        raise invalid_exc

    user_id = payload.get("sub")
    email = payload.get("email")
    if not user_id or not email:
        raise invalid_exc

    return {"user_id": str(user_id), "email": normalize_email(email)}


def send_password_reset_email(
    to_email: str,
    token: str,
    user_name: str = "",
    frontend_base_url: Optional[str] = None,
) -> bool:
    """
    Dispatch a password reset link to the user using the Gmail REST API (HTTPS 443).
    """
    clean_email = normalize_email(to_email)

    frontend_url = (
        frontend_base_url
        or os.environ.get("FRONTEND_URL")
        or os.environ.get("APP_URL")
        or "http://localhost:3000"
    ).rstrip("/")

    reset_url = f"{frontend_url}/reset-password?token={token}"
    display_name = user_name.strip() if user_name else "there"

    # Always log reset link for easy diagnosis in cloud/dev deployment logs
    logger.warning("[KAVACH PASSWORD RESET LINK] Recipient: %s | URL: %s", clean_email, reset_url)

    plain_content = (
        f"Hi {display_name},\n\n"
        f"We received a request to reset your password for your KAVACH account. Click the link below to choose a new password:\n\n"
        f"{reset_url}\n\n"
        f"This link is valid for {DEFAULT_RESET_EXPIRE_MINUTES} minutes.\n"
        f"If you did not request a password reset, you can safely ignore this email. Your password will remain unchanged.\n\n"
        f"Best,\n"
        f"KAVACH Team"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Reset your password</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 480px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0;">
    <tr>
      <td style="padding: 24px 24px 16px 24px; border-bottom: 2px solid #0F4C47;">
        <span style="font-size: 20px; font-weight: 700; letter-spacing: 1px; color: #0F4C47;">KAVACH</span>
        <div style="font-size: 12px; color: #64748b; margin-top: 2px;">Software Project Health &amp; Risk Analyzer</div>
      </td>
    </tr>
    <tr>
      <td style="padding: 24px;">
        <p style="font-size: 15px; color: #334155; margin: 0 0 14px 0; line-height: 1.5;">Hi {display_name},</p>
        <p style="font-size: 14px; color: #475569; margin: 0 0 22px 0; line-height: 1.6;">
          We received a request to reset your password. Click the button below to choose a new password for your account.
        </p>
        <div style="margin: 24px 0;">
          <a href="{reset_url}" target="_blank" style="display: inline-block; background-color: #0F4C47; color: #ffffff; font-size: 14px; font-weight: 600; text-decoration: none; padding: 12px 24px; border-radius: 6px;">
            Reset Password
          </a>
        </div>
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0 0 10px 0;">
          This link will expire in {DEFAULT_RESET_EXPIRE_MINUTES} minutes.
        </p>
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0;">
          If you did not request a password reset, you can safely ignore this email. Your password will remain unchanged.
        </p>
      </td>
    </tr>
    <tr>
      <td style="padding: 14px 24px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; border-radius: 0 0 8px 8px;">
        <p style="font-size: 12px; color: #94a3b8; margin: 0;">KAVACH &bull; Project Health &amp; Risk Intelligence</p>
      </td>
    </tr>
  </table>
</body>
</html>
"""

    return send_gmail_api_email(
        to_email=clean_email,
        subject="Reset your KAVACH password",
        plain_content=plain_content,
        html_content=html_content,
    )


def send_unregistered_email_notice(
    to_email: str,
    frontend_base_url: Optional[str] = None,
) -> bool:
    """
    If a password reset is requested for an unregistered email, send a helpful notification
    inviting them to sign up instead.
    """
    clean_email = normalize_email(to_email)

    frontend_url = (
        frontend_base_url
        or os.environ.get("FRONTEND_URL")
        or os.environ.get("APP_URL")
        or "http://localhost:3000"
    ).rstrip("/")

    signup_url = f"{frontend_url}/signup"

    plain_content = (
        f"Hi there,\n\n"
        f"We received a request to reset the password for {clean_email} on KAVACH, but no account exists with this email address.\n\n"
        f"If you'd like to create a new account, you can sign up here:\n"
        f"{signup_url}\n\n"
        f"If you didn't make this request, you can safely ignore this email.\n\n"
        f"Best,\n"
        f"KAVACH Team"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>No account found</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 480px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0;">
    <tr>
      <td style="padding: 24px 24px 16px 24px; border-bottom: 2px solid #0F4C47;">
        <span style="font-size: 20px; font-weight: 700; letter-spacing: 1px; color: #0F4C47;">KAVACH</span>
        <div style="font-size: 12px; color: #64748b; margin-top: 2px;">Software Project Health &amp; Risk Analyzer</div>
      </td>
    </tr>
    <tr>
      <td style="padding: 24px;">
        <p style="font-size: 15px; color: #334155; margin: 0 0 14px 0; line-height: 1.5;">Hi there,</p>
        <p style="font-size: 14px; color: #475569; margin: 0 0 22px 0; line-height: 1.6;">
          We received a request to reset the password for <strong>{clean_email}</strong> on KAVACH, but no account currently exists with this email address.
        </p>
        <p style="font-size: 14px; color: #475569; margin: 0 0 22px 0; line-height: 1.6;">
          If you would like to get started with KAVACH, you can create a new account using the button below:
        </p>
        <div style="margin: 24px 0;">
          <a href="{signup_url}" target="_blank" style="display: inline-block; background-color: #0F4C47; color: #ffffff; font-size: 14px; font-weight: 600; text-decoration: none; padding: 12px 24px; border-radius: 6px;">
            Create an Account
          </a>
        </div>
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0;">
          If you did not request this, you can safely disregard this email.
        </p>
      </td>
    </tr>
    <tr>
      <td style="padding: 14px 24px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; border-radius: 0 0 8px 8px;">
        <p style="font-size: 12px; color: #94a3b8; margin: 0;">KAVACH &bull; Project Health &amp; Risk Intelligence</p>
      </td>
    </tr>
  </table>
</body>
</html>
"""

    return send_gmail_api_email(
        to_email=clean_email,
        subject="KAVACH account not found",
        plain_content=plain_content,
        html_content=html_content,
    )
