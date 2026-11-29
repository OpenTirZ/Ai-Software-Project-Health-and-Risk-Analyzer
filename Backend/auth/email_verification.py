"""
Email verification token generation, verification, and Gmail API dispatch service.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
import os
from typing import Optional
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import HTTPException, status
from jose import JWTError, jwt

load_dotenv()

from Backend.auth.gmail_service import send_gmail_api_email
from Backend.auth.normalization import normalize_email
from Backend.auth.security import _ALGORITHM, _SECRET_KEY

logger = logging.getLogger(__name__)

DEFAULT_VERIFICATION_EXPIRE_HOURS = 24


def is_email_verification_required() -> bool:
    """Return True if email verification is enforced before login."""
    return os.environ.get("REQUIRE_EMAIL_VERIFICATION", "true").strip().lower() in ("true", "1", "yes")


def create_email_verification_token(user_id: str, email: str, expire_hours: int = DEFAULT_VERIFICATION_EXPIRE_HOURS) -> str:
    """Generate a signed JWT token containing user id and email for email verification."""
    clean_email = normalize_email(email)
    expire = datetime.now(timezone.utc) + timedelta(hours=expire_hours)
    payload = {
        "sub": str(user_id),
        "email": clean_email,
        "type": "email_verification",
        "exp": expire,
    }
    return jwt.encode(payload, _SECRET_KEY, algorithm=_ALGORITHM)


def verify_email_verification_token(token: str) -> dict:
    """
    Validate and decode an email verification token.
    Returns dict with {"user_id": ..., "email": ...}.
    Raises HTTPException(400) if invalid or expired.
    """
    invalid_exc = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="The verification link is invalid or has expired. Please request a new verification link.",
    )
    if not token or not isinstance(token, str):
        raise invalid_exc

    try:
        payload = jwt.decode(token, _SECRET_KEY, algorithms=[_ALGORITHM])
    except JWTError:
        raise invalid_exc

    if payload.get("type") != "email_verification":
        raise invalid_exc

    user_id = payload.get("sub")
    email = payload.get("email")
    if not user_id or not email:
        raise invalid_exc

    return {"user_id": str(user_id), "email": normalize_email(email)}


def send_verification_email(
    to_email: str,
    token: str,
    user_name: str = "",
    frontend_base_url: Optional[str] = None,
    backend_base_url: Optional[str] = None,
) -> bool:
    """
    Dispatch an email verification link to the user using the Gmail REST API (HTTPS 443).
    """
    clean_email = normalize_email(to_email)

    frontend_url = (
        frontend_base_url
        or os.environ.get("FRONTEND_URL")
        or os.environ.get("APP_URL")
        or "http://localhost:3000"
    ).rstrip("/")

    backend_url = (
        backend_base_url
        or os.environ.get("BACKEND_URL")
        or os.environ.get("RENDER_EXTERNAL_URL")
        or ""
    ).rstrip("/")

    if backend_url:
        redirect_target = quote(f"{frontend_url}/login", safe="")
        verification_url = f"{backend_url}/api/auth/verify-email?token={token}&redirect_url={redirect_target}"
    else:
        verification_url = f"{frontend_url}/verify-email?token={token}"

    display_name = user_name.strip() if user_name else "there"

    # Always log the verification link for easy diagnosis in cloud deployment logs (e.g. Render)
    logger.warning("[KAVACH VERIFICATION LINK] Recipient: %s | URL: %s", clean_email, verification_url)

    plain_content = (
        f"Hi {display_name},\n\n"
        f"Thanks for signing up for KAVACH. Please confirm your email address to activate your account:\n\n"
        f"{verification_url}\n\n"
        f"This link is valid for {DEFAULT_VERIFICATION_EXPIRE_HOURS} hours.\n"
        f"If you did not create this account, you can ignore this email.\n\n"
        f"Best,\n"
        f"KAVACH Team"
    )

    # Clean, minimalist HTML optimized for Primary inbox deliverability
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Confirm your email</title>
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
          Thanks for creating a KAVACH account. Please click the button below to confirm your email address and sign in.
        </p>
        <div style="margin: 24px 0;">
          <a href="{verification_url}" target="_blank" style="display: inline-block; background-color: #0F4C47; color: #ffffff; font-size: 14px; font-weight: 600; text-decoration: none; padding: 12px 24px; border-radius: 6px;">
            Verify Email Address
          </a>
        </div>
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0;">
          This link expires in {DEFAULT_VERIFICATION_EXPIRE_HOURS} hours. If you did not sign up for KAVACH, you can safely ignore this message.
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
        subject="Confirm your KAVACH email address",
        plain_content=plain_content,
        html_content=html_content,
    )
