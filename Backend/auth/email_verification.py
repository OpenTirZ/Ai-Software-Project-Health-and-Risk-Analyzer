"""
Email verification token generation, verification, and custom SMTP dispatch service.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import logging
import os
import smtplib
from typing import Optional, Tuple

from dotenv import load_dotenv
from fastapi import HTTPException, status
from jose import JWTError, jwt

load_dotenv()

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


def _dispatch_via_resend(
    api_key: str,
    from_addr: str,
    to_addr: str,
    subject: str,
    plain_content: str,
    html_content: str,
) -> bool:
    import json
    import urllib.request
    import urllib.error

    url = "https://api.resend.com/emails"
    payload = {
        "from": from_addr,
        "to": [to_addr],
        "subject": subject,
        "text": plain_content,
        "html": html_content,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
            "User-Agent": "KAVACH-App",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            if resp.status in (200, 201, 202):
                logger.info("Successfully dispatched email via Resend API (HTTPS 443) to %s", to_addr)
                return True
            logger.error("Resend API returned unexpected status %s for %s", resp.status, to_addr)
            return False
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        logger.error("Resend API HTTP %s error sending to %s: %s", exc.code, to_addr, err_body)
        return False
    except Exception as exc:
        logger.error("Failed to send email via Resend API to %s: %s", to_addr, exc)
        return False


def send_verification_email(
    to_email: str,
    token: str,
    user_name: str = "",
    frontend_base_url: Optional[str] = None,
) -> bool:
    """
    Dispatch an email verification link to the user using Resend API (HTTPS 443) or custom SMTP.
    """
    clean_email = normalize_email(to_email)

    frontend_url = (
        frontend_base_url
        or os.environ.get("FRONTEND_URL")
        or os.environ.get("APP_URL")
        or "http://localhost:3000"
    ).rstrip("/")
    verification_url = f"{frontend_url}/verify-email?token={token}"

    display_name = user_name.strip() if user_name else "there"

    # Always log the verification link for easy diagnosis in cloud deployment logs (e.g. Render)
    logger.warning("[KAVACH VERIFICATION LINK] Recipient: %s | URL: %s", clean_email, verification_url)

    plain_content = (
        f"KAVACH — Software Project Health & Risk Intelligence\n\n"
        f"Hello {display_name},\n\n"
        f"Thank you for registering with KAVACH. To activate your account and start analyzing your repositories, "
        f"please verify your email address by visiting the following link:\n\n"
        f"{verification_url}\n\n"
        f"This verification link will expire in {DEFAULT_VERIFICATION_EXPIRE_HOURS} hours.\n\n"
        f"If you did not register for a KAVACH account, please disregard this email.\n\n"
        f"— KAVACH Security Team"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Verify Your Email Address</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 520px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05); overflow: hidden;">
    <tr>
      <td style="padding: 28px 28px 20px 28px; background: linear-gradient(135deg, #0F4C47 0%, #0B6B63 100%);">
        <span style="font-size: 24px; font-weight: 800; letter-spacing: 2px; color: #ffffff;">क<span style="color: #FF8A95;">Va</span>च</span>
        <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #CDEFE6; margin-top: 4px;">Software Project Health &amp; Risk Intelligence</div>
      </td>
    </tr>
    <tr>
      <td style="padding: 32px 28px;">
        <h2 style="font-size: 20px; font-weight: 700; color: #0E2A2A; margin: 0 0 16px 0;">Verify your email address</h2>
        <p style="font-size: 15px; color: #334155; margin: 0 0 16px 0; line-height: 1.6;">Hello <strong>{display_name}</strong>,</p>
        <p style="font-size: 14px; color: #475569; margin: 0 0 24px 0; line-height: 1.6;">
          Thank you for signing up with KAVACH. To ensure the security of your account and activate your access to software health telemetry and risk analysis, please verify your email address.
        </p>
        
        <div style="text-align: center; margin: 30px 0;">
          <a href="{verification_url}" target="_blank" style="display: inline-block; background-color: #0F4C47; color: #ffffff; font-size: 15px; font-weight: 600; text-decoration: none; padding: 14px 32px; border-radius: 8px; box-shadow: 0 2px 4px rgba(15, 76, 71, 0.3);">
            Verify Email Address
          </a>
        </div>

        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0 0 8px 0;">
          Or copy and paste this link into your browser:
        </p>
        <p style="font-size: 12px; color: #0B6B63; word-break: break-all; background-color: #f1f5f9; padding: 10px 12px; border-radius: 6px; margin: 0 0 24px 0;">
          {verification_url}
        </p>

        <hr style="border: 0; border-top: 1px solid #e2e8f0; margin: 24px 0;" />
        
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0 0 8px 0;">
          This link will expire in <strong>{DEFAULT_VERIFICATION_EXPIRE_HOURS} hours</strong>. If you did not create an account on KAVACH, no further action is required and you can safely disregard this email.
        </p>
      </td>
    </tr>
    <tr>
      <td style="padding: 18px 28px; background-color: #f8fafc; border-top: 1px solid #e2e8f0;">
        <p style="font-size: 11px; color: #94a3b8; margin: 0; line-height: 1.4;">
          &copy; KAVACH Security &bull; Project Health &amp; Risk Analyzer<br>
          Automated system notification &mdash; please do not reply directly to this email.
        </p>
      </td>
    </tr>
  </table>
</body>
</html>
"""

    # 1. Resend API (HTTPS Port 443 — works seamlessly on Render without SMTP port blocks)
    resend_api_key = os.environ.get("RESEND_API_KEY")
    if resend_api_key and resend_api_key.strip():
        resend_from = os.environ.get("RESEND_FROM") or "KAVACH Security <onboarding@resend.dev>"
        return _dispatch_via_resend(
            api_key=resend_api_key.strip(),
            from_addr=resend_from,
            to_addr=clean_email,
            subject="Verify Your KAVACH Account Email Address",
            plain_content=plain_content,
            html_content=html_content,
        )

    # 2. Custom SMTP fallback (Gmail / Custom Host)
    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS") or os.environ.get("SMTP_PASSWORD")
    if smtp_user:
        smtp_user = smtp_user.strip()
    if smtp_pass:
        smtp_pass = smtp_pass.replace(" ", "").strip()

    smtp_from = (
        os.environ.get("SMTP_FROM")
        or os.environ.get("SMTP_USER")
        or os.environ.get("MAIL_FROM")
        or "kavachofficial18@gmail.com"
    )

    if not smtp_host:
        logger.info(
            "SMTP_HOST not set. Mock dispatch: verification link [%s] for [%s]",
            verification_url,
            clean_email,
        )
        return True

    msg = EmailMessage()
    msg["Subject"] = "Verify Your KAVACH Account Email Address"
    msg["From"] = f"KAVACH Security <{smtp_from}>" if "<" not in smtp_from else smtp_from
    msg["To"] = clean_email

    plain_content = (
        f"KAVACH — Software Project Health & Risk Intelligence\n\n"
        f"Hello {display_name},\n\n"
        f"Thank you for registering with KAVACH. To activate your account and start analyzing your repositories, "
        f"please verify your email address by visiting the following link:\n\n"
        f"{verification_url}\n\n"
        f"This verification link will expire in {DEFAULT_VERIFICATION_EXPIRE_HOURS} hours.\n\n"
        f"If you did not register for a KAVACH account, please disregard this email.\n\n"
        f"— KAVACH Security Team"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Verify Your Email Address</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f8fafc; margin: 0; padding: 24px; color: #1e293b;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 520px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05); overflow: hidden;">
    <tr>
      <td style="padding: 28px 28px 20px 28px; background: linear-gradient(135deg, #0F4C47 0%, #0B6B63 100%);">
        <span style="font-size: 24px; font-weight: 800; letter-spacing: 2px; color: #ffffff;">क<span style="color: #FF8A95;">Va</span>च</span>
        <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #CDEFE6; margin-top: 4px;">Software Project Health &amp; Risk Intelligence</div>
      </td>
    </tr>
    <tr>
      <td style="padding: 32px 28px;">
        <h2 style="font-size: 20px; font-weight: 700; color: #0E2A2A; margin: 0 0 16px 0;">Verify your email address</h2>
        <p style="font-size: 15px; color: #334155; margin: 0 0 16px 0; line-height: 1.6;">Hello <strong>{display_name}</strong>,</p>
        <p style="font-size: 14px; color: #475569; margin: 0 0 24px 0; line-height: 1.6;">
          Thank you for signing up with KAVACH. To ensure the security of your account and activate your access to software health telemetry and risk analysis, please verify your email address.
        </p>
        
        <div style="text-align: center; margin: 30px 0;">
          <a href="{verification_url}" target="_blank" style="display: inline-block; background-color: #0F4C47; color: #ffffff; font-size: 15px; font-weight: 600; text-decoration: none; padding: 14px 32px; border-radius: 8px; box-shadow: 0 2px 4px rgba(15, 76, 71, 0.3);">
            Verify Email Address
          </a>
        </div>

        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0 0 8px 0;">
          Or copy and paste this link into your browser:
        </p>
        <p style="font-size: 12px; color: #0B6B63; word-break: break-all; background-color: #f1f5f9; padding: 10px 12px; border-radius: 6px; margin: 0 0 24px 0;">
          {verification_url}
        </p>

        <hr style="border: 0; border-top: 1px solid #e2e8f0; margin: 24px 0;" />
        
        <p style="font-size: 13px; color: #64748b; line-height: 1.5; margin: 0 0 8px 0;">
          This link will expire in <strong>{DEFAULT_VERIFICATION_EXPIRE_HOURS} hours</strong>. If you did not create an account on KAVACH, no further action is required and you can safely disregard this email.
        </p>
      </td>
    </tr>
    <tr>
      <td style="padding: 18px 28px; background-color: #f8fafc; border-top: 1px solid #e2e8f0;">
        <p style="font-size: 11px; color: #94a3b8; margin: 0; line-height: 1.4;">
          &copy; KAVACH Security &bull; Project Health &amp; Risk Analyzer<br>
          Automated system notification &mdash; please do not reply directly to this email.
        </p>
      </td>
    </tr>
  </table>
</body>
</html>
"""
    msg.set_content(plain_content)
    msg.add_alternative(html_content, subtype="html")

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=12) as server:
                server.ehlo()
                if smtp_user and smtp_pass:
                    server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=12) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                if smtp_user and smtp_pass:
                    server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        logger.info("Successfully dispatched email verification link to %s via SMTP", clean_email)
        return True
    except Exception as exc:
        logger.error(
            "Failed to dispatch email verification link to %s via SMTP (%s:%s): %s. "
            "Note: Render Free Tier blocks outbound SMTP ports 25, 465, and 587. "
            "Verification link has been recorded in the logs above.",
            clean_email,
            smtp_host,
            smtp_port,
            exc,
        )
        return False
