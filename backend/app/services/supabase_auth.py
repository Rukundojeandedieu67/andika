"""HTTP client for the Supabase Auth REST API."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings, get_settings


class SupabaseAuthError(Exception):
    """A safe, structured error returned by or while contacting Supabase Auth."""

    def __init__(self, status_code: int, code: str) -> None:
        self.status_code = status_code
        self.code = code
        super().__init__(code)


class SupabaseAuthClient:
    """Call Supabase Auth without exposing server credentials to the frontend."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.supabase_url.rstrip("/") + "/auth/v1"
        self._anon_key = settings.supabase_anon_key
        self._service_role_key = settings.supabase_service_role_key
        self._redirect_url = f"{settings.public_app_url}/verify-email"
        self._reset_redirect_url = f"{settings.public_app_url}/reset-password"

    def sign_up(
        self,
        *,
        email: str,
        password: str,
        user_metadata: dict[str, str | None],
    ) -> dict[str, Any]:
        response = self._request(
            "POST",
            "/signup",
            body={
                "email": email,
                "password": password,
                "data": user_metadata,
            },
            params={"redirect_to": self._redirect_url},
        )
        user = response.get("user")
        if not isinstance(user, dict):
            raise SupabaseAuthError(502, "invalid_signup_response")
        return user

    def sign_in(self, *, email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/token",
            params={"grant_type": "password"},
            body={"email": email, "password": password},
        )

    def refresh_session(self, *, refresh_token: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/token",
            params={"grant_type": "refresh_token"},
            body={"refresh_token": refresh_token},
        )

    def create_user(
        self,
        *,
        email: str,
        password: str,
        email_confirm: bool,
        user_metadata: dict[str, str | None],
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/admin/users",
            body={
                "email": email,
                "password": password,
                "email_confirm": email_confirm,
                "user_metadata": user_metadata,
            },
            use_service_role=True,
        )

    def delete_user(self, user_id: str) -> None:
        self._request(
            "DELETE",
            f"/admin/users/{user_id}",
            use_service_role=True,
        )

    def resend_signup(self, *, email: str) -> None:
        self._request(
            "POST",
            "/resend",
            params={"redirect_to": self._redirect_url},
            body={"type": "signup", "email": email},
        )

    def verify_email(self, *, token_hash: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/verify",
            body={"type": "email", "token_hash": token_hash},
        )

    def verify_recovery(self, *, token_hash: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/verify",
            body={"type": "recovery", "token_hash": token_hash},
        )

    def recover_password(self, *, email: str) -> None:
        self._request(
            "POST",
            "/recover",
            params={"redirect_to": self._reset_redirect_url},
            body={"email": email},
        )

    def update_password(self, *, access_token: str, password: str) -> None:
        self._request(
            "PUT",
            "/user",
            body={"password": password},
            access_token=access_token,
        )

    def sign_out(self, *, access_token: str) -> None:
        self._request(
            "POST",
            "/logout",
            params={"scope": "local"},
            access_token=access_token,
        )

    def update_admin_password(self, *, user_id: str, password: str) -> None:
        self._request(
            "PUT",
            f"/admin/users/{user_id}",
            body={"password": password},
            use_service_role=True,
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
        access_token: str | None = None,
        use_service_role: bool = False,
    ) -> dict[str, Any]:
        api_key = self._service_role_key if use_service_role else self._anon_key
        bearer = (
            self._service_role_key
            if use_service_role
            else access_token or self._anon_key
        )
        try:
            with httpx.Client(timeout=httpx.Timeout(8.0, connect=3.0)) as client:
                response = client.request(
                    method,
                    f"{self._base_url}{path}",
                    params=params,
                    json=body,
                    headers={
                        "apikey": api_key,
                        "Authorization": f"Bearer {bearer}",
                    },
                )
        except httpx.RequestError as exc:
            raise SupabaseAuthError(503, "provider_unavailable") from exc

        if response.is_error:
            try:
                error = response.json()
            except ValueError:
                error = {}
            if not isinstance(error, dict):
                error = {}
            code = (
                error.get("code")
                or error.get("error_code")
                or error.get("error")
                or "provider_request_failed"
            )
            raise SupabaseAuthError(response.status_code, str(code))
        if response.status_code == 204 or not response.content:
            return {}
        try:
            result = response.json()
        except ValueError as exc:
            raise SupabaseAuthError(502, "invalid_provider_response") from exc
        if not isinstance(result, dict):
            raise SupabaseAuthError(502, "invalid_provider_response")
        return result


def get_supabase_auth_client() -> SupabaseAuthClient:
    """Create an Auth client using the current application settings."""

    return SupabaseAuthClient(get_settings())
