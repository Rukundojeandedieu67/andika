"""Supabase Storage adapter using the server-side Storage REST API."""

from __future__ import annotations

from urllib.parse import quote

import httpx

from app.infrastructure.storage.base import Storage, StorageError


class SupabaseStorage(Storage):
    """Store private objects in a Supabase bucket using a service-role key."""

    def __init__(
        self,
        *,
        url: str,
        service_role_key: str,
        bucket: str,
        signed_url_seconds: int = 3600,
    ) -> None:
        self.url = url.rstrip("/")
        self.service_role_key = service_role_key
        self.bucket = bucket
        self.signed_url_seconds = signed_url_seconds

    def save(self, key: str, data: bytes, content_type: str) -> None:
        self._validate_key(key)
        try:
            response = httpx.post(
                self._object_url(key),
                headers={
                    **self._headers(),
                    "Content-Type": content_type,
                    "x-upsert": "false",
                },
                content=data,
                timeout=15,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise StorageError("The file could not be stored.") from exc

    def delete(self, key: str) -> None:
        self._validate_key(key)
        try:
            response = httpx.delete(
                f"{self.url}/storage/v1/object/{quote(self.bucket, safe='')}",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={"prefixes": [key]},
                timeout=15,
            )
            if response.status_code == 404:
                return
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise StorageError("The stored file could not be removed.") from exc

    def exists(self, key: str) -> bool:
        self._validate_key(key)
        try:
            response = httpx.head(self._object_url(key), headers=self._headers(), timeout=15)
        except httpx.HTTPError as exc:
            raise StorageError("The stored file could not be read.") from exc
        if response.status_code == 404:
            return False
        try:
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise StorageError("The stored file could not be read.") from exc
        return True

    def read(self, key: str) -> bytes:
        self._validate_key(key)
        try:
            response = httpx.get(
                self._object_url(key), headers=self._headers(), timeout=15
            )
            response.raise_for_status()
            return response.content
        except httpx.HTTPError as exc:
            raise StorageError("The stored file could not be read.") from exc

    def get_url(self, key: str) -> str:
        self._validate_key(key)
        bucket = quote(self.bucket, safe="")
        encoded_key = quote(key, safe="/")
        try:
            response = httpx.post(
                f"{self.url}/storage/v1/object/sign/{bucket}/{encoded_key}",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={"expiresIn": self.signed_url_seconds},
                timeout=15,
            )
            response.raise_for_status()
            signed_url = response.json().get("signedURL")
        except (httpx.HTTPError, ValueError, AttributeError) as exc:
            raise StorageError("A delivery URL could not be created.") from exc

        if not isinstance(signed_url, str) or not signed_url:
            raise StorageError("A delivery URL could not be created.")
        if signed_url.startswith("/storage/v1/"):
            return f"{self.url}{signed_url}"
        if signed_url.startswith("/"):
            return f"{self.url}/storage/v1{signed_url}"
        return f"{self.url}/storage/v1/{signed_url.lstrip('/')}"

    def _object_url(self, key: str) -> str:
        return (
            f"{self.url}/storage/v1/object/"
            f"{quote(self.bucket, safe='')}/{quote(key, safe='/')}"
        )

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self.service_role_key,
            "Authorization": f"Bearer {self.service_role_key}",
        }

    @staticmethod
    def _validate_key(key: str) -> None:
        if (
            not key
            or key.startswith("/")
            or ".." in key.split("/")
            or "\\" in key
            or "\0" in key
        ):
            raise StorageError("Invalid storage key.")
