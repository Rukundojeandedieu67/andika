"""Registration, login, refresh tokens, and account recovery."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_supabase_access_token,
    dummy_password_hash,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    validate_new_password,
    verify_password,
)
from app.database.types import ensure_utc
from app.models.auth_session import AuthSession
from app.models.auth_token import EmailVerificationToken, PasswordResetToken
from app.models.user import User, UserRole
from app.repositories.auth_session_repository import (
    AuthSessionRepository,
    EmailVerificationRepository,
    PasswordResetRepository,
)
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest
from app.services.email_service import EmailService
from app.services.exceptions import ConflictError, ServiceError, UnauthorizedError
from app.services.supabase_auth import (
    SupabaseAuthError,
    get_supabase_auth_client,
)

logger = logging.getLogger(__name__)

_INVALID_CREDENTIALS = "Invalid email or password."
_INVALID_REFRESH = "Authentication is invalid."
_INVALID_RESET = "The reset token is invalid or expired."
_INVALID_VERIFICATION = "The verification token is invalid or expired."


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    refresh_token: str
    expires_in: int
    user: User


def register_user(
    session: Session, payload: RegisterRequest, mail: EmailService
) -> User:
    """Create a reader account and issue an email-verification token."""

    if get_settings().auth_provider == "supabase_hybrid":
        return _register_supabase_user(session, payload)

    users = UserRepository(session)
    if users.get_by_username_key(payload.username) is not None:
        raise ConflictError("That username is already in use.")
    if users.get_by_email(str(payload.email)) is not None:
        raise ConflictError("That email address is already in use.")

    user = User(
        username=payload.username,
        username_key=payload.username.casefold(),
        email=str(payload.email).casefold(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=UserRole.READER,
        is_active=True,
        is_verified=False,
    )
    try:
        users.add(user)
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError(
            "That username or email address is already in use."
        ) from exc

    _issue_verification_token(session, user, mail)
    logger.info("Registered user %s", user.id)
    return user


def authenticate_user(
    session: Session,
    *,
    email: str,
    password: str,
    user_agent: str | None,
    ip_address: str | None,
) -> IssuedTokens:
    """Verify credentials and issue a short-lived access token plus a refresh session."""

    if get_settings().auth_provider == "supabase_hybrid":
        return _authenticate_supabase_user(
            session,
            email=email,
            password=password,
            user_agent=user_agent,
            ip_address=ip_address,
        )

    users = UserRepository(session)
    user = users.get_by_email(email)
    password_hash = user.hashed_password if user is not None else dummy_password_hash()
    password_matches = verify_password(password, password_hash)
    if user is None or not password_matches or not user.is_active:
        raise UnauthorizedError(_INVALID_CREDENTIALS)

    user.last_login_at = datetime.now(UTC)
    user.updated_at = user.last_login_at
    issued = _issue_tokens(
        session,
        user,
        family_id=uuid.uuid4(),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    logger.info("Login succeeded for user %s", user.id)
    return issued


def refresh_session(
    session: Session,
    *,
    refresh_token: str,
    user_agent: str | None,
    ip_address: str | None,
) -> IssuedTokens:
    """Rotate a refresh token. Reuse of a revoked token revokes the whole family."""

    repositories = AuthSessionRepository(session)
    current = repositories.get_by_token_hash(hash_opaque_token(refresh_token))
    if current is None:
        if get_settings().auth_provider != "supabase_hybrid":
            raise UnauthorizedError(_INVALID_REFRESH)
        return _refresh_supabase_session(session, refresh_token)

    now = datetime.now(UTC)
    if current.revoked_at is not None or current.replaced_by_session_id is not None:
        repositories.revoke_family(current.family_id, when=now)
        session.commit()
        logger.warning(
            "Refresh token reuse detected for session family %s", current.family_id
        )
        raise UnauthorizedError(_INVALID_REFRESH)
    if _as_utc(current.expires_at) <= now:
        current.revoked_at = now
        session.commit()
        raise UnauthorizedError(_INVALID_REFRESH)

    user = UserRepository(session).get_by_id(current.user_id)
    if user is None or not user.is_active:
        repositories.revoke_family(current.family_id, when=now)
        session.commit()
        raise UnauthorizedError(_INVALID_REFRESH)

    issued = _issue_tokens(
        session,
        user,
        family_id=current.family_id,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    current.revoked_at = now
    current.replaced_by_session_id = _session_id_from_access_token(issued.access_token)
    logger.info("Rotated refresh session for user %s", user.id)
    return issued


def logout_session(
    session: Session,
    *,
    user_id: uuid.UUID,
    refresh_token: str | None,
    access_token: str | None = None,
) -> None:
    """Revoke the refresh session that belongs to the authenticated user."""

    repositories = AuthSessionRepository(session)
    current = (
        repositories.get_by_token_hash(hash_opaque_token(refresh_token))
        if refresh_token is not None
        else None
    )
    if current is None:
        if (
            get_settings().auth_provider != "supabase_hybrid"
            or access_token is None
        ):
            raise UnauthorizedError(_INVALID_REFRESH)
        try:
            subject = uuid.UUID(str(decode_supabase_access_token(access_token)["sub"]))
        except (InvalidTokenError, ValueError, TypeError) as exc:
            raise UnauthorizedError(_INVALID_REFRESH) from exc
        user = UserRepository(session).get_by_supabase_auth_id(subject)
        if user is None or user.id != user_id:
            raise UnauthorizedError(_INVALID_REFRESH)
        try:
            get_supabase_auth_client().sign_out(access_token=access_token)
        except SupabaseAuthError as exc:
            raise _supabase_service_error(exc, credentials=True) from exc
        logger.info("Logged out Supabase session for user %s", user.id)
        return
    if current is None or current.user_id != user_id or current.revoked_at is not None:
        raise UnauthorizedError(_INVALID_REFRESH)
    now = datetime.now(UTC)
    current.revoked_at = now
    repositories.revoke_family(current.family_id, when=now)
    logger.info("Revoked refresh session family %s", current.family_id)


def request_password_reset(
    session: Session, *, email: str, mail: EmailService
) -> bool:
    """Store a hashed reset token when the account exists. The caller stays generic."""

    user = UserRepository(session).get_by_email(email)
    if user is None or not user.is_active:
        return False
    if (
        get_settings().auth_provider == "supabase_hybrid"
        and user.supabase_auth_id is not None
    ):
        try:
            get_supabase_auth_client().recover_password(email=user.email)
        except SupabaseAuthError as exc:
            raise _supabase_service_error(exc) from exc
        logger.info("Supabase password recovery requested for user %s", user.id)
        return True
    settings = get_settings()
    now = datetime.now(UTC)
    PasswordResetRepository(session).cancel_outstanding(user.id, when=now)
    raw_token = generate_opaque_token()
    expires_at = now + timedelta(minutes=settings.password_reset_token_expire_minutes)
    PasswordResetRepository(session).add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_token),
            expires_at=expires_at,
        )
    )
    mail.send_password_reset(
        recipient=user.email, token=raw_token, expires_at=expires_at
    )
    logger.info("Password reset requested for user %s", user.id)
    return False


def reset_password(
    session: Session, *, token: str, password: str, mail: EmailService
) -> None:
    """Consume a reset token, replace the password, and revoke refresh sessions."""

    if get_settings().auth_provider == "supabase_hybrid":
        try:
            payload = decode_supabase_access_token(token)
        except InvalidTokenError:
            payload = None
        if payload is not None:
            _reset_supabase_password(
                session,
                token=token,
                password=password,
                payload=payload,
                mail=mail,
            )
            return

    record = PasswordResetRepository(session).get_by_hash(hash_opaque_token(token))
    now = datetime.now(UTC)
    if record is None and get_settings().auth_provider == "supabase_hybrid":
        try:
            provider_session = get_supabase_auth_client().verify_recovery(
                token_hash=token
            )
        except SupabaseAuthError as exc:
            if exc.status_code in {400, 401, 403, 404}:
                raise ServiceError(_INVALID_RESET) from exc
            raise _supabase_service_error(exc) from exc
        access_token = provider_session.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise ServiceError(_INVALID_RESET)
        try:
            payload = decode_supabase_access_token(access_token)
        except InvalidTokenError as exc:
            raise ServiceError(_INVALID_RESET) from exc
        _reset_supabase_password(
            session,
            token=access_token,
            password=password,
            payload=payload,
            mail=mail,
        )
        return
    if (
        record is None
        or record.used_at is not None
        or _as_utc(record.expires_at) <= now
    ):
        raise ServiceError(_INVALID_RESET)

    user = UserRepository(session).get_by_id(record.user_id)
    if user is None or not user.is_active:
        raise ServiceError(_INVALID_RESET)
    validate_new_password(password, username=user.username, email=user.email)
    if verify_password(password, user.hashed_password):
        raise ServiceError("Choose a different password.")

    if get_settings().auth_provider == "supabase_hybrid":
        _provision_or_update_supabase_password(
            session,
            user=user,
            password=password,
        )

    user.hashed_password = hash_password(password)
    user.updated_at = now
    record.used_at = now
    AuthSessionRepository(session).revoke_all_for_user(user.id, when=now)
    mail.send_password_changed(recipient=user.email)
    logger.info("Password reset completed for user %s", user.id)


def verify_email(session: Session, *, token: str) -> User:
    """Mark the account verified when the token is unused and unexpired."""

    settings = get_settings()
    if settings.auth_provider == "supabase_hybrid":
        legacy_record = EmailVerificationRepository(session).get_by_hash(
            hash_opaque_token(token)
        )
        if legacy_record is None:
            return _verify_supabase_email(session, token)

    record = EmailVerificationRepository(session).get_by_hash(hash_opaque_token(token))
    now = datetime.now(UTC)
    if (
        record is None
        or record.used_at is not None
        or _as_utc(record.expires_at) <= now
    ):
        raise ServiceError(_INVALID_VERIFICATION)
    user = UserRepository(session).get_by_id(record.user_id)
    if user is None or not user.is_active:
        raise ServiceError(_INVALID_VERIFICATION)
    record.used_at = now
    EmailVerificationRepository(session).cancel_outstanding(user.id, when=now)
    user.is_verified = True
    user.updated_at = now
    logger.info("Verified email for user %s", user.id)
    return user


def resend_verification(
    session: Session, *, email: str, mail: EmailService
) -> bool:
    """Issue a new verification token, subject to a short cooldown."""

    user = UserRepository(session).get_by_email(email)
    if user is None or not user.is_active or user.is_verified:
        return False
    if (
        get_settings().auth_provider == "supabase_hybrid"
        and user.supabase_auth_id is not None
    ):
        try:
            get_supabase_auth_client().resend_signup(email=user.email)
        except SupabaseAuthError as exc:
            raise _supabase_service_error(exc) from exc
        logger.info("Supabase verification resend requested for user %s", user.id)
        return True
    settings = get_settings()
    now = datetime.now(UTC)
    latest = EmailVerificationRepository(session).latest_unused(user.id)
    if latest is not None:
        age = (now - _as_utc(latest.created_at)).total_seconds()
        if age < settings.verification_resend_cooldown_seconds:
            logger.info(
                "Verification resend suppressed by cooldown for user %s", user.id
            )
            return mail.can_deliver
    _issue_verification_token(session, user, mail)
    logger.info("Verification resend issued for user %s", user.id)
    return mail.can_deliver


def _issue_verification_token(session: Session, user: User, mail: EmailService) -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    EmailVerificationRepository(session).cancel_outstanding(user.id, when=now)
    raw_token = generate_opaque_token()
    expires_at = now + timedelta(hours=settings.email_verification_token_expire_hours)
    EmailVerificationRepository(session).add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_token),
            expires_at=expires_at,
        )
    )
    mail.send_verification(recipient=user.email, token=raw_token, expires_at=expires_at)


def _issue_tokens(
    session: Session,
    user: User,
    *,
    family_id: uuid.UUID,
    user_agent: str | None,
    ip_address: str | None,
) -> IssuedTokens:
    settings = get_settings()
    now = datetime.now(UTC)
    raw_refresh = generate_opaque_token()
    auth_session = AuthSession(
        user_id=user.id,
        family_id=family_id,
        token_hash=hash_opaque_token(raw_refresh),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    AuthSessionRepository(session).add(auth_session)
    access_token = create_access_token(
        str(user.id),
        additional_claims={"sid": str(auth_session.id)},
    )
    return IssuedTokens(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=user,
    )


def _session_id_from_access_token(token: str) -> uuid.UUID | None:
    from app.core.security import decode_access_token

    payload = decode_access_token(token)
    sid = payload.get("sid")
    if not isinstance(sid, str):
        return None
    try:
        return uuid.UUID(sid)
    except ValueError:
        return None


def _as_utc(value: datetime) -> datetime:
    return ensure_utc(value)


def _register_supabase_user(session: Session, payload: RegisterRequest) -> User:
    users = UserRepository(session)
    if users.get_by_username_key(payload.username) is not None:
        raise ConflictError("That username is already in use.")
    if users.get_by_email(str(payload.email)) is not None:
        raise ConflictError("That email address is already in use.")
    validate_new_password(
        payload.password,
        username=payload.username,
        email=str(payload.email),
    )

    client = get_supabase_auth_client()
    try:
        provider_user = client.sign_up(
            email=str(payload.email).casefold(),
            password=payload.password,
            user_metadata={
                "username": payload.username,
                "full_name": payload.full_name,
            },
        )
    except SupabaseAuthError as exc:
        if exc.code in {"email_exists", "user_already_exists"}:
            raise ConflictError("That email address is already in use.") from exc
        raise _supabase_service_error(exc) from exc

    identities = provider_user.get("identities")
    if isinstance(identities, list) and not identities:
        raise ConflictError("That email address is already in use.")
    auth_id = _provider_user_id(provider_user)
    user = User(
        username=payload.username,
        username_key=payload.username.casefold(),
        email=str(payload.email).casefold(),
        full_name=payload.full_name,
        hashed_password=hash_password(generate_opaque_token()),
        supabase_auth_id=auth_id,
        role=UserRole.READER,
        is_active=True,
        is_verified=bool(
            provider_user.get("email_confirmed_at")
            or provider_user.get("confirmed_at")
        ),
    )
    try:
        users.add(user)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        try:
            client.delete_user(str(auth_id))
        except SupabaseAuthError as cleanup_error:
            logger.error(
                "Failed to clean up Supabase user %s after profile conflict: %s",
                auth_id,
                cleanup_error.code,
            )
        raise ConflictError(
            "That username or email address is already in use."
        ) from exc
    except SQLAlchemyError as exc:
        session.rollback()
        try:
            client.delete_user(str(auth_id))
        except SupabaseAuthError as cleanup_error:
            logger.error(
                "Failed to clean up Supabase user %s after profile database error: %s",
                auth_id,
                cleanup_error.code,
            )
        raise ServiceError(
            "The account could not be created. Try again later.",
            status_code=503,
        ) from exc
    logger.info("Registered Supabase user %s", user.id)
    return user


def _authenticate_supabase_user(
    session: Session,
    *,
    email: str,
    password: str,
    user_agent: str | None,
    ip_address: str | None,
) -> IssuedTokens:
    del user_agent, ip_address
    users = UserRepository(session)
    user = users.get_by_email(email)
    if user is None or not user.is_active:
        verify_password(password, dummy_password_hash())
        raise UnauthorizedError(_INVALID_CREDENTIALS)

    client = get_supabase_auth_client()
    if user.supabase_auth_id is None:
        if not verify_password(password, user.hashed_password):
            raise UnauthorizedError(_INVALID_CREDENTIALS)
        try:
            provider_user = client.create_user(
                email=user.email,
                password=password,
                email_confirm=user.is_verified,
                user_metadata={
                    "username": user.username,
                    "full_name": user.full_name,
                },
            )
        except SupabaseAuthError as exc:
            if exc.code in {"email_exists", "user_already_exists"}:
                raise ConflictError(
                    "Unable to migrate this account. Contact support."
                ) from exc
            raise _supabase_service_error(exc) from exc

        user.supabase_auth_id = _provider_user_id(provider_user)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                "Unable to migrate this account. Contact support."
            ) from exc

        if not user.is_verified:
            try:
                client.resend_signup(email=user.email)
            except SupabaseAuthError as exc:
                raise _supabase_service_error(exc) from exc
            raise ServiceError(
                "Verify your email using the link sent to your address.",
                status_code=403,
            )

    try:
        provider_session = client.sign_in(email=user.email, password=password)
    except SupabaseAuthError as exc:
        if exc.code == "email_not_confirmed":
            raise ServiceError(
                "Verify your email before signing in.", status_code=403
            ) from exc
        raise _supabase_service_error(exc, credentials=True) from exc

    issued = _issued_supabase_session(provider_session, user)
    user.last_login_at = datetime.now(UTC)
    user.updated_at = user.last_login_at
    logger.info("Supabase login succeeded for user %s", user.id)
    return issued


def _refresh_supabase_session(session: Session, refresh_token: str) -> IssuedTokens:
    try:
        provider_session = get_supabase_auth_client().refresh_session(
            refresh_token=refresh_token
        )
    except SupabaseAuthError as exc:
        raise _supabase_service_error(exc, credentials=True) from exc
    provider_user = provider_session.get("user")
    if not isinstance(provider_user, dict):
        raise UnauthorizedError(_INVALID_REFRESH)
    auth_id = _provider_user_id(provider_user)
    user = UserRepository(session).get_by_supabase_auth_id(auth_id)
    if user is None or not user.is_active:
        raise UnauthorizedError(_INVALID_REFRESH)
    return _issued_supabase_session(provider_session, user)


def _reset_supabase_password(
    session: Session,
    *,
    token: str,
    password: str,
    payload: dict[str, object],
    mail: EmailService,
) -> None:
    try:
        subject = uuid.UUID(str(payload.get("sub")))
    except (ValueError, TypeError) as exc:
        raise ServiceError(_INVALID_RESET) from exc
    user = UserRepository(session).get_by_supabase_auth_id(subject)
    if user is None or not user.is_active:
        raise ServiceError(_INVALID_RESET)
    validate_new_password(password, username=user.username, email=user.email)
    if verify_password(password, user.hashed_password):
        raise ServiceError("Choose a different password.")
    try:
        get_supabase_auth_client().update_password(
            access_token=token,
            password=password,
        )
    except SupabaseAuthError as exc:
        raise _supabase_service_error(exc, credentials=True) from exc
    user.hashed_password = hash_password(password)
    user.updated_at = datetime.now(UTC)
    AuthSessionRepository(session).revoke_all_for_user(user.id, when=user.updated_at)
    mail.send_password_changed(recipient=user.email)
    logger.info("Supabase password reset completed for user %s", user.id)


def _verify_supabase_email(session: Session, token: str) -> User:
    client = get_supabase_auth_client()
    try:
        payload = decode_supabase_access_token(token)
        auth_id = uuid.UUID(str(payload["sub"]))
    except InvalidTokenError:
        try:
            response = client.verify_email(token_hash=token)
        except SupabaseAuthError as exc:
            if exc.status_code in {400, 401, 403, 404}:
                raise ServiceError(_INVALID_VERIFICATION) from exc
            raise _supabase_service_error(exc) from exc
        provider_user = response.get("user")
        if not isinstance(provider_user, dict):
            raise ServiceError(_INVALID_VERIFICATION)
        auth_id = _provider_user_id(provider_user)
    except (KeyError, ValueError, TypeError) as exc:
        raise ServiceError(_INVALID_VERIFICATION) from exc

    user = UserRepository(session).get_by_supabase_auth_id(auth_id)
    if user is None or not user.is_active:
        raise ServiceError(_INVALID_VERIFICATION)
    user.is_verified = True
    user.updated_at = datetime.now(UTC)
    logger.info("Verified Supabase email for user %s", user.id)
    return user


def _provision_or_update_supabase_password(
    session: Session, *, user: User, password: str
) -> None:
    client = get_supabase_auth_client()
    if user.supabase_auth_id is None:
        try:
            provider_user = client.create_user(
                email=user.email,
                password=password,
                email_confirm=user.is_verified,
                user_metadata={
                    "username": user.username,
                    "full_name": user.full_name,
                },
            )
        except SupabaseAuthError as exc:
            raise ServiceError(_INVALID_RESET) from exc
        user.supabase_auth_id = _provider_user_id(provider_user)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ServiceError(_INVALID_RESET) from exc
        if not user.is_verified:
            try:
                client.resend_signup(email=user.email)
            except SupabaseAuthError as exc:
                raise _supabase_service_error(exc) from exc
    else:
        try:
            client.update_admin_password(
                user_id=str(user.supabase_auth_id),
                password=password,
            )
        except SupabaseAuthError as exc:
            raise _supabase_service_error(exc) from exc


def _provider_user_id(provider_user: dict[str, Any]) -> uuid.UUID:
    try:
        return uuid.UUID(str(provider_user["id"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise ServiceError(
            "The authentication provider returned an invalid user.",
            status_code=502,
        ) from exc


def _issued_supabase_session(
    provider_session: dict[str, Any], user: User
) -> IssuedTokens:
    provider_user = provider_session.get("user")
    if not isinstance(provider_user, dict):
        raise UnauthorizedError(_INVALID_CREDENTIALS)
    auth_id = _provider_user_id(provider_user)
    if auth_id != user.supabase_auth_id:
        raise UnauthorizedError(_INVALID_CREDENTIALS)
    access_token = provider_session.get("access_token")
    refresh_token = provider_session.get("refresh_token")
    expires_in = provider_session.get("expires_in")
    if (
        not isinstance(access_token, str)
        or not access_token
        or not isinstance(refresh_token, str)
        or not refresh_token
        or not isinstance(expires_in, int)
        or expires_in <= 0
    ):
        raise ServiceError(
            "The authentication provider returned an invalid session.",
            status_code=502,
        )
    return IssuedTokens(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=user,
    )


def _supabase_service_error(
    error: SupabaseAuthError, *, credentials: bool = False
) -> ServiceError:
    if error.status_code == 429:
        return ServiceError("Too many authentication attempts. Try again later.", 429)
    if error.code == "weak_password":
        return ServiceError("Choose a stronger password.", 422)
    if error.code == "email_not_confirmed":
        return ServiceError("Verify your email before signing in.", 403)
    if credentials and error.status_code in {400, 401}:
        return UnauthorizedError(_INVALID_CREDENTIALS)
    if error.status_code >= 500:
        return ServiceError(
            "The authentication provider is temporarily unavailable.", 503
        )
    return ServiceError("The authentication provider rejected the request.", 502)
