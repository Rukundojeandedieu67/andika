"""Supabase Storage adapter tests."""

from __future__ import annotations

import httpx
import pytest

from app.infrastructure.storage.base import StorageError
from app.infrastructure.storage.supabase import SupabaseStorage


def test_private_delivery_uses_authenticated_signed_urls(monkeypatch) -> None:
    request_data: dict[str, object] = {}

    def create_signed_url(url: str, **kwargs: object) -> httpx.Response:
        request_data["url"] = url
        request_data.update(kwargs)
        return httpx.Response(
            200,
            json={
                "signedURL": (
                    "/object/sign/andika-media/media/user/image%20a.webp?token=one"
                )
            },
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(
        "app.infrastructure.storage.supabase.httpx.post", create_signed_url
    )
    storage = SupabaseStorage(
        url="https://project.supabase.co",
        service_role_key="server-only-key",
        bucket="andika-media",
    )

    url = storage.get_url("media/user/image a.webp")

    assert url == (
        "https://project.supabase.co/storage/v1/object/sign/"
        "andika-media/media/user/image%20a.webp?token=one"
    )
    assert request_data["url"] == (
        "https://project.supabase.co/storage/v1/object/sign/"
        "andika-media/media/user/image%20a.webp"
    )
    assert request_data["json"] == {"expiresIn": 3600}
    headers = request_data["headers"]
    assert isinstance(headers, dict)
    assert headers["Authorization"] == "Bearer server-only-key"


def test_supabase_storage_rejects_traversal_keys() -> None:
    storage = SupabaseStorage(
        url="https://project.supabase.co",
        service_role_key="server-only-key",
        bucket="andika-media",
    )

    with pytest.raises(StorageError, match="Invalid storage key"):
        storage.get_url("media/../private.webp")
