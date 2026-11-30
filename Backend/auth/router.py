"""
Auth router — mounts at /auth.

Endpoints:
    POST /auth/signup  – Register a new user
    POST /auth/login   – Obtain a JWT token
    POST /auth/logout  – Stateless logout (client discards token)
    GET  /auth/me      – Return the authenticated user's profile
"""
from datetime import datetime, timedelta, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse

from Backend.auth.dependencies import get_current_user
from Backend.auth.email_verification import (
    create_email_verification_token,
    is_email_verification_required,
    send_verification_email,
    verify_email_verification_token,
)
from Backend.auth.password_reset import (
    create_password_reset_token,
    send_password_reset_email,
    send_unregistered_email_notice,
    verify_password_reset_token,
)
from Backend.auth.otp import generate_otp, save_otp, send_otp_email, verify_otp
from Backend.auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    NotificationPreferences,
    NotificationPreferencesUpdate,
    OTPRequest,
    OTPResponse,
    OTPVerifyRequest,
    ResetPasswordRequest,
    ResendVerificationRequest,
    SignupRequest,
    TokenResponse,
    UserOut,
    VerifyEmailRequest,
    validate_new_password,
)
from Backend.auth.security import create_access_token, hash_password, verify_password
from Backend.persistence import (
    create_user,
    replace_password_hash,
    reset_user_password,
    get_user,
    get_user_by_email,
    update_user,
    DatabaseError,
    DuplicateEmailError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _extract_request_origins(request: Request | None) -> tuple[str | None, str | None]:
    if request is None or not hasattr(request, "headers"):
        return None, None
    origin_header = request.headers.get("origin") or request.headers.get("referer")
    frontend_base_url = (
        origin_header.split("/login")[0].split("/signup")[0].rstrip("/")
        if origin_header
        else None
    )
    backend_base_url = None
    if hasattr(request, "base_url"):
        raw_base = str(request.base_url).rstrip("/")
        forwarded_proto = request.headers.get("x-forwarded-proto")
        if forwarded_proto == "https" and raw_base.startswith("http://"):
            raw_base = "https://" + raw_base[len("http://"):]
        backend_base_url = raw_base
    return frontend_base_url, backend_base_url


def _build_user_out(user: dict) -> UserOut:
    return UserOut(
        id=user["_id"],
        name=user["name"],
        email=user["email"],
        role=user.get("role", "member"),
        created_at=user.get("createdAt", ""),
        email_verified=user.get("email_verified"),
    )


# ---------------------------------------------------------------------------
# POST /auth/signup
# ---------------------------------------------------------------------------

@router.post(
    "/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def signup(payload: SignupRequest, request: Request = None):
    """
    Create a new user account.

    - **name**: Full name of the user
    - **email**: Must be unique
    - **password**: Plain-text (hashed before storage; never stored in plain text)
    """
    # Reject duplicate emails
    try:
        existing = get_user_by_email(payload.email)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    verification_required = is_email_verification_required()
    now = datetime.now(timezone.utc).isoformat()
    user_doc = {
        "name": payload.name,
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "role": "developer",
        "email_verified": not verification_required,
        "createdAt": now,
        "updatedAt": now,
    }

    try:
        user_id = create_user(user_doc)
    except DuplicateEmailError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    user_doc["_id"] = user_id  # add id for the response

    if verification_required:
        frontend_base_url, backend_base_url = _extract_request_origins(request)

        verification_token = create_email_verification_token(str(user_id), payload.email)
        try:
            send_verification_email(
                to_email=payload.email,
                token=verification_token,
                user_name=payload.name,
                frontend_base_url=frontend_base_url,
                backend_base_url=backend_base_url,
            )
        except Exception as exc:
            logger.error("Failed to send verification email to %s: %s", payload.email, exc)

        return TokenResponse(
            access_token="",
            user=_build_user_out(user_doc),
            message="A verification link has been sent to your email. Please check your inbox and verify your email before logging in.",
        )

    access_token = create_access_token({"sub": user_id, "role": user_doc["role"]})
    return TokenResponse(
        access_token=access_token,
        user=_build_user_out(user_doc),
    )


# ---------------------------------------------------------------------------
# POST /auth/login
# ---------------------------------------------------------------------------

MAX_LOGIN_ATTEMPTS: int = 5
LOCKOUT_DURATION_MINUTES: int = 15


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in and receive a JWT token",
)
def login(payload: LoginRequest):
    """
    Authenticate with email + password.

    Returns a Bearer token on success.
    Enforces brute-force protection:
      - Tracks failed login attempts per account.
      - Temporarily locks account for 15 minutes after 5 consecutive failures (HTTP 423).
      - Resets failed attempt counter upon successful login.
    """
    invalid_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        user = get_user_by_email(payload.email)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    if not user:
        raise invalid_exc

    if user.get("is_active") is False:
        raise invalid_exc

    now = datetime.now(timezone.utc)

    # Check if account is temporarily locked out
    locked_until_raw = user.get("locked_until")
    if locked_until_raw:
        if isinstance(locked_until_raw, str):
            try:
                locked_until = datetime.fromisoformat(locked_until_raw)
            except (ValueError, TypeError):
                locked_until = None
        elif isinstance(locked_until_raw, datetime):
            locked_until = locked_until_raw
        else:
            locked_until = None

        if locked_until:
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            if now < locked_until:
                remaining_seconds = int((locked_until - now).total_seconds())
                remaining_minutes = max(1, (remaining_seconds + 59) // 60)
                raise HTTPException(
                    status_code=status.HTTP_423_LOCKED,
                    detail=f"Account is temporarily locked due to multiple failed login attempts. Please try again in {remaining_minutes} minute(s).",
                )
            else:
                try:
                    update_user(user["_id"], {"failed_login_attempts": 0, "locked_until": None})
                except DatabaseError:
                    pass

    # Validate password
    if not verify_password(payload.password, user.get("password_hash", "")):
        failed_attempts = int(user.get("failed_login_attempts", 0)) + 1
        update_fields: dict = {"failed_login_attempts": failed_attempts}

        if failed_attempts >= MAX_LOGIN_ATTEMPTS:
            lock_time = now + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
            update_fields["locked_until"] = lock_time.isoformat()
            try:
                update_user(user["_id"], update_fields)
            except Exception as exc:
                logger.warning("Could not persist lockout state for user %s: %s", user.get("_id"), exc)
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account has been temporarily locked for {LOCKOUT_DURATION_MINUTES} minutes due to too many failed login attempts.",
            )
        else:
            try:
                update_user(user["_id"], update_fields)
            except Exception as exc:
                logger.warning("Could not persist failed login attempts for user %s: %s", user.get("_id"), exc)
            remaining = MAX_LOGIN_ATTEMPTS - failed_attempts
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid email or password. {remaining} attempt(s) remaining before account lockout.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    # Successful login: reset failed attempts if any
    if user.get("failed_login_attempts", 0) > 0 or user.get("locked_until"):
        try:
            update_user(user["_id"], {"failed_login_attempts": 0, "locked_until": None})
        except Exception:
            pass

    # Enforce email verification if required
    if is_email_verification_required() and user.get("email_verified") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your email address has not been verified yet. Please check your inbox for the verification link before signing in.",
        )

    access_token = create_access_token({"sub": user["_id"], "role": user.get("role", "developer")})

    return TokenResponse(
        access_token=access_token,
        user=_build_user_out(user),
    )


# ---------------------------------------------------------------------------
# Email Verification Endpoints
# ---------------------------------------------------------------------------

def _process_email_verification(token: str) -> MessageResponse:
    token_data = verify_email_verification_token(token)
    user_id = token_data["user_id"]
    email = token_data["email"]

    user = None
    try:
        user = get_user(user_id)
    except Exception:
        pass

    if not user:
        try:
            user = get_user_by_email(email)
        except Exception:
            pass

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account associated with this verification link was not found.",
        )

    if user.get("email_verified") is True:
        return MessageResponse(
            message="Your email address is already verified. You can now log in to your account."
        )

    try:
        now = datetime.now(timezone.utc).isoformat()
        update_user(user["_id"], {"email_verified": True, "updatedAt": now})
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    logger.info("Successfully verified email for user %s (%s)", user["_id"], email)
    return MessageResponse(
        message="Email verified successfully! You can now log in to your account."
    )


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    summary="Verify user email address using token payload",
)
def verify_email_post(payload: VerifyEmailRequest):
    """Verify email address with JSON token payload."""
    return _process_email_verification(payload.token)


@router.get(
    "/verify-email",
    response_model=MessageResponse,
    summary="Verify user email address via link query parameter",
)
def verify_email_get(
    token: str = Query(..., description="Verification token"),
    redirect_url: str | None = Query(None, description="Optional frontend URL to redirect after verification"),
):
    """Verify email address with query parameter token."""
    if not redirect_url:
        return _process_email_verification(token)

    from urllib.parse import quote
    try:
        res = _process_email_verification(token)
        sep = "&" if "?" in redirect_url else "?"
        return RedirectResponse(
            url=f"{redirect_url}{sep}verified=true&message={quote(res.message)}",
            status_code=status.HTTP_302_FOUND,
        )
    except HTTPException as exc:
        sep = "&" if "?" in redirect_url else "?"
        return RedirectResponse(
            url=f"{redirect_url}{sep}verify_error={quote(str(exc.detail))}",
            status_code=status.HTTP_302_FOUND,
        )


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    summary="Resend email verification link",
)
def resend_verification(payload: ResendVerificationRequest, request: Request = None):
    """Resend a new email verification link to the given email address."""
    try:
        user = get_user_by_email(payload.email)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    generic_msg = MessageResponse(
        message="If an account is associated with this email, a verification link has been sent."
    )

    if not user or user.get("is_active") is False:
        return generic_msg

    if user.get("email_verified") is True:
        return MessageResponse(
            message="Your email address is already verified. You can sign in to your account."
        )

    frontend_base_url, backend_base_url = _extract_request_origins(request)

    token = create_email_verification_token(str(user["_id"]), payload.email)
    try:
        send_verification_email(
            to_email=payload.email,
            token=token,
            user_name=user.get("name", ""),
            frontend_base_url=frontend_base_url,
            backend_base_url=backend_base_url,
        )
    except Exception as exc:
        logger.error("Failed to resend verification email to %s: %s", payload.email, exc)

    return MessageResponse(
        message="A new verification link has been sent to your email address."
    )


# ---------------------------------------------------------------------------
# POST /auth/forgot-password
# ---------------------------------------------------------------------------

@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    summary="Request a password reset link via email",
)
def forgot_password(payload: ForgotPasswordRequest, request: Request = None):
    """
    Generate and dispatch a password reset link to the user's email address.
    """
    try:
        user = get_user_by_email(payload.email)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    frontend_base_url, _ = _extract_request_origins(request)
    generic_msg = MessageResponse(
        message="If an account with that email exists, a password reset link has been sent to your inbox."
    )

    if not user or user.get("is_active") is False:
        try:
            send_unregistered_email_notice(
                to_email=payload.email,
                frontend_base_url=frontend_base_url,
            )
        except Exception as exc:
            logger.error("Failed to send unregistered notice email to %s: %s", payload.email, exc)
        return generic_msg

    token = create_password_reset_token(str(user["_id"]), payload.email)
    try:
        send_password_reset_email(
            to_email=payload.email,
            token=token,
            user_name=user.get("name", ""),
            frontend_base_url=frontend_base_url,
        )
    except Exception as exc:
        logger.error("Failed to send password reset email to %s: %s", payload.email, exc)

    return generic_msg


# ---------------------------------------------------------------------------
# POST /auth/reset-password
# ---------------------------------------------------------------------------

@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Reset user password using token",
)
def reset_password(payload: ResetPasswordRequest):
    """
    Reset a user's password using a valid, unexpired reset token.
    """
    token_data = verify_password_reset_token(payload.token)
    user_id = token_data["user_id"]

    try:
        user = get_user(user_id)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    if not user or user.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account not found or inactive. Please request a new password reset link.",
        )

    try:
        validate_new_password(payload.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    hashed = hash_password(payload.new_password)
    try:
        updated = reset_user_password(user_id, hashed)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update password. Please try again.",
        )

    return MessageResponse(
        message="Your password has been reset successfully. You can now log in with your new password."
    )


# ---------------------------------------------------------------------------
# GET /auth/verify-reset-token
# ---------------------------------------------------------------------------

@router.get(
    "/verify-reset-token",
    response_model=MessageResponse,
    summary="Verify if a password reset token is valid and unexpired",
)
def verify_reset_token_endpoint(token: str = Query(..., description="Password reset token")):
    """Verify validity of password reset token for UI display."""
    token_data = verify_password_reset_token(token)
    try:
        user = get_user(token_data["user_id"])
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    if not user or user.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account not found or inactive.",
        )
    return MessageResponse(message="Token is valid.")


# ---------------------------------------------------------------------------
# POST /auth/request-otp
# ---------------------------------------------------------------------------

@router.post(
    "/request-otp",
    response_model=OTPResponse,
    summary="Request a one-time password (OTP) via email",
)
def request_otp(payload: OTPRequest):
    """
    Generate and dispatch a 6-digit numeric OTP to the user's email address.

    - Verifies the user exists and is active.
    - Generates a cryptographically random 6-digit code.
    - Stores salted SHA-256 hash with 5-minute TTL in database.
    - Sends the OTP code to the user via SMTP email.
    """
    try:
        user = get_user_by_email(payload.email)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    if user.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    code = generate_otp()
    try:
        save_otp(payload.email, code)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to process OTP request: {exc}",
        )

    send_otp_email(payload.email, code)

    return OTPResponse(
        message="OTP sent successfully to your email.",
        email=payload.email,
    )


# ---------------------------------------------------------------------------
# POST /auth/verify-otp
# ---------------------------------------------------------------------------

@router.post(
    "/verify-otp",
    response_model=TokenResponse,
    summary="Verify an OTP code and receive a JWT token",
)
def verify_otp_endpoint(payload: OTPVerifyRequest):
    """
    Validate an OTP code sent via email.

    - Verifies user exists and is active.
    - Validates matching OTP code, 5-minute TTL, and max 3 attempts limit.
    - Immediately consumes / invalidates the OTP upon successful verification.
    - Issues a standard JWT access token on success.
    """
    try:
        user = get_user_by_email(payload.email)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email address.",
        )

    if user.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    try:
        valid, err_msg = verify_otp(payload.email, payload.code)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to verify OTP: {exc}",
        )

    if not valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg,
        )

    access_token = create_access_token(
        {"sub": user["_id"], "role": user.get("role", "developer")}
    )

    return TokenResponse(
        access_token=access_token,
        user=_build_user_out(user),
    )


# ---------------------------------------------------------------------------
# POST /auth/logout
# ---------------------------------------------------------------------------

@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Sign out (stateless)",
)
def logout(_: dict = Depends(get_current_user)):
    """
    Stateless logout — the client must discard the token.

    For token revocation, a server-side denylist (e.g. Redis) can be added
    later without changing this interface.
    """
    return MessageResponse(message="Logged out successfully.")


# ---------------------------------------------------------------------------
# GET /auth/me
# ---------------------------------------------------------------------------

@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the current user's profile",
)
def me(current_user: dict = Depends(get_current_user)):
    """
    Returns the authenticated user's profile.

    Requires: `Authorization: Bearer <token>` header.
    """
    return _build_user_out(current_user)


@router.post("/me/password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
):
    current = payload.current_password.get_secret_value()
    replacement = payload.new_password.get_secret_value()
    try:
        validate_new_password(replacement)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    previous_hash = current_user.get("password_hash", "")
    if not verify_password(current, previous_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if current == replacement:
        raise HTTPException(status_code=400, detail="Choose a different new password.")

    try:
        updated = replace_password_hash(current_user["_id"], previous_hash, hash_password(replacement))
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=409, detail="Password changed since this request began. Try again.")
    return MessageResponse(message="Password changed successfully.")


# ---------------------------------------------------------------------------
# Notification preferences: GET & PATCH /auth/me/settings
# ---------------------------------------------------------------------------

@router.get(
    "/me/settings",
    response_model=NotificationPreferences,
    summary="Get the authenticated user's notification preferences",
)
def get_settings(current_user: dict = Depends(get_current_user)):
    """
    Returns the current user's notification preferences.
    If preferences have not been explicitly saved yet, returns default preferences.
    """
    raw_prefs = current_user.get("notification_preferences")
    if not isinstance(raw_prefs, dict):
        return NotificationPreferences()
    return NotificationPreferences(**raw_prefs)


@router.patch(
    "/me/settings",
    response_model=NotificationPreferences,
    summary="Update the authenticated user's notification preferences",
)
def update_settings(
    payload: NotificationPreferencesUpdate,
    current_user: dict = Depends(get_current_user),
):
    """
    Partially or fully update notification preferences.
    Preserves existing preference values when omitted in the request.
    Validates extra fields via extra='forbid'.
    """
    user_id = str(current_user["_id"])
    existing_raw = current_user.get("notification_preferences")
    existing_prefs = existing_raw if isinstance(existing_raw, dict) else {}

    # Defaults baseline
    merged = {
        "high_risk_threshold": existing_prefs.get("high_risk_threshold", True),
        "weekly_digest": existing_prefs.get("weekly_digest", True),
    }

    # Apply provided partial updates
    update_data = payload.model_dump(exclude_unset=True)
    merged.update(update_data)

    try:
        update_user(user_id, {"notification_preferences": merged})
        fresh_user = get_user(user_id)
    except DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    stored_raw = (fresh_user or {}).get("notification_preferences", merged)
    return NotificationPreferences(**stored_raw)
