"""
Shared Gmail REST API email dispatch helper (OAuth2 over HTTPS port 443).

Supports either:
  1. `GMAIL_TOKEN_JSON` (JSON output from google-auth `credentials.to_json()`)
  2. Individual `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`

Uses standard library modules only so it works on Render Free Tier without
outbound SMTP ports (25, 465, 587) or extra dependencies.
"""
from __future__ import annotations

import base64
from email.message import EmailMessage
import json
import logging
import os
from typing import Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

_DEFAULT_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


def _load_gmail_oauth_config() -> Optional[Tuple[str, str, str, str]]:
    """
    Resolve (client_id, client_secret, refresh_token, token_uri) from environment.
    Prefers `GMAIL_TOKEN_JSON` when set, falling back to individual env vars.
    """
    token_json_raw = os.environ.get("GMAIL_TOKEN_JSON", "").strip()
    if token_json_raw:
        try:
            data = json.loads(token_json_raw)
            client_id = str(data.get("client_id", "")).strip()
            client_secret = str(data.get("client_secret", "")).strip()
            refresh_token = str(data.get("refresh_token", "")).strip()
            token_uri = str(data.get("token_uri") or _DEFAULT_TOKEN_URL).strip()
            if client_id and client_secret and refresh_token:
                return client_id, client_secret, refresh_token, token_uri
            logger.warning("GMAIL_TOKEN_JSON is missing client_id, client_secret, or refresh_token.")
        except json.JSONDecodeError as exc:
            logger.error("Invalid GMAIL_TOKEN_JSON format: %s", exc)

    client_id = os.environ.get("GMAIL_CLIENT_ID", "").strip()
    client_secret = os.environ.get("GMAIL_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("GMAIL_REFRESH_TOKEN", "").strip()
    if client_id and client_secret and refresh_token:
        return client_id, client_secret, refresh_token, _DEFAULT_TOKEN_URL

    return None


def is_gmail_api_configured() -> bool:
    """Return True if Gmail OAuth2 credentials are configured."""
    return _load_gmail_oauth_config() is not None


def _fetch_gmail_access_token(
    client_id: str,
    client_secret: str,
    refresh_token: str,
    token_uri: str = _DEFAULT_TOKEN_URL,
) -> str:
    """Exchange a Gmail OAuth2 refresh token for a short-lived access token."""
    body = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        token_uri,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        token = data.get("access_token")
        if not token:
            raise RuntimeError(f"Google OAuth2 token response missing access_token: {data}")
        return token


def send_gmail_api_email(
    to_email: str,
    subject: str,
    plain_content: str,
    html_content: str,
) -> bool:
    """
    Send an email via the Gmail REST API (HTTPS port 443).

    If Gmail OAuth2 credentials are not configured, logs a mock dispatch and
    returns True so local/CI environments without credentials are not blocked.
    """
    oauth_cfg = _load_gmail_oauth_config()
    sender_email = (
        os.environ.get("GMAIL_SENDER_EMAIL")
        or os.environ.get("SMTP_FROM")
        or "kavachofficial18@gmail.com"
    ).strip()

    if not oauth_cfg:
        logger.info(
            "Gmail API credentials not set (GMAIL_TOKEN_JSON or GMAIL_CLIENT_ID/SECRET/REFRESH_TOKEN). "
            "Mock dispatch for [%s] with subject [%s].",
            to_email,
            subject,
        )
        return True

    client_id, client_secret, refresh_token, token_uri = oauth_cfg

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"KAVACH Security <{sender_email}>" if "<" not in sender_email else sender_email
    msg["To"] = to_email
    msg.set_content(plain_content)
    msg.add_alternative(html_content, subtype="html")

    raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")

    try:
        access_token = _fetch_gmail_access_token(client_id, client_secret, refresh_token, token_uri)
        req = urllib.request.Request(
            _GMAIL_SEND_URL,
            data=json.dumps({"raw": raw_message}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            if resp.status in (200, 201, 202):
                logger.info("Successfully dispatched email via Gmail API to %s", to_email)
                return True
            logger.error("Gmail API returned unexpected status %s for %s", resp.status, to_email)
            return False
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        logger.error("Gmail API HTTP %s error sending to %s: %s", exc.code, to_email, err_body)
        return False
    except Exception as exc:
        logger.error("Failed to send email via Gmail API to %s: %s", to_email, exc)
        return False
