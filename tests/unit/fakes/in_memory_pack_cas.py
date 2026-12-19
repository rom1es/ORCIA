"""Deterministic in-memory fake for `PackCasStoragePort` (`tests/unit/fakes` only)."""

from __future__ import annotations

import hashlib

from orcia_core.packs._internal.seaweedfs_pack_cas import (
    build_pack_cas_key,
    build_plugin_asset_cas_key,
)
from orcia_core.packs.ports import PackCasStoragePort


class InMemoryPackCasStorage(PackCasStoragePort):
    """In-memory CAS store for Story 31.2 unit tests."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def put_archive_zip(
        self,
        *,
        slug: str,
        version: str,
        archive_sha256: str,
        zip_bytes: bytes,
    ) -> str:
        computed = hashlib.sha256(zip_bytes).hexdigest()
        expected = archive_sha256.strip().lower()
        if computed != expected:
            raise ValueError(f"SHA-256 mismatch: expected {expected}, got {computed}")
        key = build_pack_cas_key(slug=slug, version=version, archive_sha256=expected)
        self.objects[key] = zip_bytes
        return key

    async def get_archive_zip(self, cas_key: str) -> bytes | None:
        return self.objects.get(cas_key)

    async def head_archive_zip(self, cas_key: str) -> bool:
        return cas_key in self.objects

    async def put_plugin_asset(
        self,
        *,
        asset_sha256: str,
        content: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        _ = content_type
        computed = hashlib.sha256(content).hexdigest()
        expected = asset_sha256.strip().lower()
        if expected.startswith("sha256:"):
            expected = expected[7:].strip()
        if computed != expected:
            raise ValueError(f"Plugin asset SHA-256 mismatch: expected {expected}, got {computed}")
        key = build_plugin_asset_cas_key(expected)
        self.objects[key] = content
        return key

    async def get_plugin_asset(self, cas_key: str) -> bytes | None:
        return self.objects.get(cas_key)

    async def head_plugin_asset(self, cas_key: str) -> bool:
        return cas_key in self.objects


__all__ = ["InMemoryPackCasStorage"]
