"""Canonical URI normalization and bounded prefix matching (`REQ-10`, `REQ-11`)."""

from __future__ import annotations

import posixpath
from collections.abc import Iterable
from urllib.parse import unquote, urlsplit

_DEFAULT_PORTS: dict[str, int] = {"http": 80, "https": 443, "ssh": 22}


def is_confidential_uri(raw_uri: str | None) -> bool:
    """Return True when ``raw_uri`` uses the reserved ``confidential://`` scheme."""
    return isinstance(raw_uri, str) and raw_uri.strip().lower().startswith("confidential://")


def _has_forbidden_chars(raw: str) -> bool:
    return "\\" in raw or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw)


def _contains_parent_traversal(path: str) -> bool:
    once = unquote(path)
    twice = unquote(once)
    for variant in (path, once, twice):
        if _has_forbidden_chars(variant) or ".." in variant.split("/"):
            return True
    return False


def canonicalize_source_uri(
    raw_uri: str | None,
    *,
    strip_git_suffix: bool = True,
) -> str | None:
    """Canonicalize a source URI and reject traversal, userinfo, queries, and fragments."""
    if not isinstance(raw_uri, str) or _has_forbidden_chars(raw_uri):
        return None
    cleaned = raw_uri.strip()
    if not cleaned or "?" in cleaned or "#" in cleaned:
        return None
    parts = urlsplit(cleaned)
    scheme = parts.scheme.lower()
    if not scheme or scheme == "confidential":
        return None
    if parts.query or parts.fragment:
        return None
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        return None
    try:
        port = parts.port
    except ValueError:
        return None
    hostname = (parts.hostname or "").lower()
    if not hostname:
        return None
    host_part = f"[{hostname}]" if ":" in hostname else hostname
    netloc = (
        host_part if (port is None or port == _DEFAULT_PORTS.get(scheme)) else f"{host_part}:{port}"
    )

    raw_path = parts.path or ""
    if _contains_parent_traversal(raw_path):
        return None
    if raw_path:
        norm_path = posixpath.normpath(raw_path)
        norm_path = "/" + norm_path.lstrip("/") if norm_path != "/" else ""
        norm_path = norm_path.rstrip("/")
        lower_path = norm_path.lower()
        if strip_git_suffix and lower_path.endswith(".git") and not lower_path.endswith("/.git"):
            norm_path = norm_path[:-4].rstrip("/")
    else:
        norm_path = ""
    return f"{scheme}://{netloc}{norm_path}"


def canonicalize_workspace_datasource_prefixes(raw_uris: Iterable[str]) -> tuple[str, ...]:
    """Return deduplicated canonical datasource prefix URIs in stable order."""
    seen: dict[str, None] = {}
    for raw in raw_uris:
        canon = canonicalize_source_uri(raw)
        if canon is not None:
            seen.setdefault(canon, None)
    return tuple(seen.keys())


def matching_workspace_datasource_uris(
    candidate_uri: str,
    raw_datasource_uris: Iterable[str],
) -> tuple[str, ...]:
    """Return matching raw and canonical datasource base URIs for ``candidate_uri``."""
    canon_cand = canonicalize_source_uri(candidate_uri)
    if canon_cand is None:
        return ()
    seen: dict[str, None] = {}
    for raw_base in raw_datasource_uris:
        canon_base = canonicalize_source_uri(raw_base)
        if canon_base is not None and (
            canon_cand == canon_base or canon_cand.startswith(f"{canon_base}/")
        ):
            clean_raw = raw_base.strip()
            if clean_raw:
                seen.setdefault(clean_raw, None)
            seen.setdefault(canon_base, None)
    return tuple(seen.keys())


def matches_workspace_datasource_prefix(
    candidate_uri: str,
    canonical_prefixes: Iterable[str],
) -> bool:
    """Return True iff ``candidate_uri`` equals or is bounded under a canonical prefix."""
    canon_cand = canonicalize_source_uri(candidate_uri)
    if canon_cand is None:
        return False
    return any(
        canon_cand == base or canon_cand.startswith(f"{base}/")
        for base in canonical_prefixes
        if base
    )


__all__ = [
    "canonicalize_source_uri",
    "canonicalize_workspace_datasource_prefixes",
    "is_confidential_uri",
    "matches_workspace_datasource_prefix",
    "matching_workspace_datasource_uris",
]
