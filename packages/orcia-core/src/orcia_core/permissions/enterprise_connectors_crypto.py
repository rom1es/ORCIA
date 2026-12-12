"""Story 17.4 & 18.1 — Enterprise Connectors Cryptography & URL Safety Helpers.

Zero SQL / FastAPI / external library imports:
- Anti-SSRF URL validation (`validate_safe_connector_base_url`)
- Git URI normalization & anti-SSRF / flag-injection guard (`normalize_and_validate_git_uri`)
- Ed25519 SSH deploy keypair generation (`generate_ed25519_deploy_keypair`)
- URL hostname extraction (`extract_url_host`, SCP-aware)
- Salted Write-Only fingerprint generation (`compute_secret_fingerprint`)
- AES-256-GCM packing and unpacking (`pack_encrypted_secret`, `unpack_encrypted_secret`)
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import re
import socket
from dataclasses import dataclass, field
from urllib.parse import urlparse

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.errors import (
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)
from orcia_core.permissions.ssrf_policy import PERMANENT_BLOCKED_PORTS

_BLOCKED_METADATA_HOSTS: frozenset[str] = frozenset(
    {
        "169.254.169.254",
        "metadata.google.internal",
        "metadata",
        "100.100.100.200",
        "instance-data",
    }
)


_SCP_GIT_URI_RE = re.compile(r"^([A-Za-z0-9._-]+)@(\[[0-9A-Fa-f:]+\]|[A-Za-z0-9.-]+):(.+)$")
_SSH_USER_RE = re.compile(r"^[A-Za-z0-9._-]+$")


@dataclass(frozen=True, slots=True)
class NormalizedGitUri:
    """Validated and normalized Git remote URI."""

    normalized_uri: str
    scheme: str
    host: str
    port: int | None
    path: str


@dataclass(frozen=True, slots=True)
class GeneratedSshKeypair:
    """Ephemeral Ed25519 deploy keypair (`private_key_pem` omitted from repr)."""

    private_key_pem: str = field(repr=False)
    public_key: str
    fingerprint: str


def _validate_safe_host(host: str, *, instance: str | None = None) -> str:
    """Validate hostname or IP literal against metadata, link-local, unspecified, and multicast."""
    cleaned = (host or "").strip().lower().rstrip(".")
    if (
        not cleaned
        or cleaned.startswith("-")
        or cleaned in _BLOCKED_METADATA_HOSTS
        or cleaned.endswith(".google.internal")
    ):
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    try:
        ip = ipaddress.ip_address(cleaned)
        check_ip = ip.ipv4_mapped or ip if isinstance(ip, ipaddress.IPv6Address) else ip
        if check_ip.is_link_local or check_ip.is_unspecified or check_ip.is_multicast:
            raise UnsafeConnectorEndpointUrlError(instance=instance)
    except ValueError:
        try:
            socket.inet_aton(cleaned)
        except OSError:
            pass
        else:
            raise UnsafeConnectorEndpointUrlError(instance=instance) from None
    return cleaned


def validate_safe_connector_base_url(
    base_url: str,
    *,
    instance: str | None = None,
    allow_smtp_schemes: bool = False,
) -> str:
    """Validate `base_url` against SSRF while allowing `.local` and `.internal`."""
    raw = (base_url or "").strip()
    try:
        parsed = urlparse(raw)
        port = parsed.port
    except ValueError as exc:
        raise UnsafeConnectorEndpointUrlError(instance=instance) from exc
    if port is not None and port in PERMANENT_BLOCKED_PORTS:
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    allowed_schemes = (
        ("http", "https", "smtp", "smtps") if allow_smtp_schemes else ("http", "https")
    )
    if parsed.scheme.lower() not in allowed_schemes:
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    _validate_safe_host(parsed.hostname or "", instance=instance)
    return raw.rstrip("/")


def normalize_and_validate_git_uri(
    raw_uri: str,
    *,
    instance: str | None = None,
) -> NormalizedGitUri:
    """Normalize HTTPS, `ssh://`, and `git@host:org/repo.git` URIs with anti-SSRF & flag guards."""
    raw = (raw_uri or "").strip()
    scp_match = _SCP_GIT_URI_RE.fullmatch(raw) if "://" not in raw else None
    has_valid_ipv6_scp_colons = (
        scp_match is not None
        and scp_match.group(2).startswith("[")
        and not scp_match.group(3).startswith(":")
        and "::" not in scp_match.group(3)
    )
    if (
        raw.startswith("-")
        or any(ch.isspace() or ord(ch) < 32 for ch in raw)
        or raw.lower().startswith("ext:")
        or ("::" in raw.split("/", 1)[0] and not has_valid_ipv6_scp_colons)
    ):
        raise UnsafeConnectorEndpointUrlError(instance=instance)

    if "://" not in raw:
        if scp_match is None:
            raise UnsafeConnectorEndpointUrlError(instance=instance)
        user, raw_host, raw_path = scp_match.groups()
        if user.startswith("-") or raw_path.startswith("-"):
            raise UnsafeConnectorEndpointUrlError(instance=instance)
        host_inner = raw_host[1:-1] if raw_host.startswith("[") else raw_host
        safe_host = _validate_safe_host(host_inner, instance=instance)
        clean_path = "/" + raw_path.lstrip("/").rstrip("/")
        if clean_path == "/" or ".." in clean_path.split("/"):
            raise UnsafeConnectorEndpointUrlError(instance=instance)
        host_fmt = f"[{safe_host}]" if ":" in safe_host else safe_host
        return NormalizedGitUri(
            normalized_uri=f"ssh://{user}@{host_fmt}{clean_path}",
            scheme="ssh",
            host=safe_host,
            port=None,
            path=clean_path,
        )

    try:
        parsed = urlparse(raw)
        port = parsed.port
    except ValueError as exc:
        raise UnsafeConnectorEndpointUrlError(instance=instance) from exc
    if port is not None and port in PERMANENT_BLOCKED_PORTS:
        raise UnsafeConnectorEndpointUrlError(instance=instance)

    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https", "ssh"):
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    if parsed.params or parsed.query or parsed.fragment or parsed.password is not None:
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    if scheme in ("http", "https") and parsed.username is not None:
        raise UnsafeConnectorEndpointUrlError(instance=instance)

    user = parsed.username
    if user is not None and (user.startswith("-") or _SSH_USER_RE.fullmatch(user) is None):
        raise UnsafeConnectorEndpointUrlError(instance=instance)

    safe_host = _validate_safe_host(parsed.hostname or "", instance=instance)
    clean_path = parsed.path.rstrip("/")
    if ".." in clean_path.split("/"):
        raise UnsafeConnectorEndpointUrlError(instance=instance)

    host_fmt = f"[{safe_host}]" if ":" in safe_host else safe_host
    port_suffix = f":{port}" if port is not None else ""
    user_prefix = f"{user}@" if (scheme == "ssh" and user) else ""
    return NormalizedGitUri(
        normalized_uri=f"{scheme}://{user_prefix}{host_fmt}{port_suffix}{clean_path}",
        scheme=scheme,
        host=safe_host,
        port=port,
        path=clean_path,
    )


def generate_ed25519_deploy_keypair(comment: str = "orcia-deploy-key") -> GeneratedSshKeypair:
    """Generate an Ed25519 OpenSSH deploy keypair and `SHA256:...` fingerprint."""
    private_key = ed25519.Ed25519PrivateKey.generate()
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.OpenSSH,
        serialization.NoEncryption(),
    ).decode("ascii")
    pub_openssh = (
        private_key.public_key()
        .public_bytes(serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH)
        .decode("ascii")
    )
    pub_parts = pub_openssh.split()
    wire_blob = base64.b64decode(pub_parts[1].encode("ascii"))
    fp_b64 = base64.b64encode(hashlib.sha256(wire_blob).digest()).decode("ascii").rstrip("=")
    clean_comment = re.sub(r"[\r\n]+", " ", comment).strip()
    full_pub = f"{pub_openssh} {clean_comment}" if clean_comment else pub_openssh
    return GeneratedSshKeypair(
        private_key_pem=private_pem,
        public_key=full_pub,
        fingerprint=f"SHA256:{fp_b64}",
    )


def extract_url_host(url: str) -> str:
    """Extract lowercase hostname from HTTP(S), `ssh://`, or `git@host:repo` URI."""
    raw = (url or "").strip()
    if "://" not in raw:
        match = _SCP_GIT_URI_RE.fullmatch(raw)
        if match is not None:
            raw_host = match.group(2).lower()
            return raw_host[1:-1] if raw_host.startswith("[") else raw_host
    parsed = urlparse(raw)
    return (parsed.hostname or "default").strip().lower() or "default"


def compute_secret_fingerprint(entity_id: str, plaintext_secret: str) -> str:
    """Compute a deterministic salted Write-Only fingerprint (`sha256:<8-hex>`, `AD-21`)."""
    digest = hmac.new(
        f"orcia:secret-fp:{entity_id}".encode(),
        plaintext_secret.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"sha256:{digest[:8]}"


def pack_encrypted_secret(
    cipher: PassthroughVaultCipher,
    *,
    owner_id: str,
    plaintext: str,
    scheme: str,
    host: str,
) -> str:
    """Encrypt `plaintext` with `AES-256-GCM` and pack as `ciphertext_b64:nonce_b64`."""
    ct_b64, nonce_b64 = cipher.encrypt(
        owner_id,
        plaintext,
        connector_scheme=scheme.lower(),
        target_host=host.lower(),
    )
    return f"{ct_b64}:{nonce_b64}"


def unpack_encrypted_secret(
    cipher: PassthroughVaultCipher,
    *,
    owner_id: str,
    packed: str,
    scheme: str,
    host: str,
) -> str:
    """Verify `AES-256-GCM` tag and return plaintext for internal connector execution only."""
    parts = packed.split(":", 1)
    if len(parts) != 2:
        raise ValidationDomainError(detail_override="Malformed encrypted secret envelope.")
    return cipher.decrypt(
        owner_id,
        parts[0],
        parts[1],
        connector_scheme=scheme.lower(),
        target_host=host.lower(),
    )


GITHUB_DEFAULT_BASE_URL = "https://github.com"
GITHUB_ALLOWED_AUTH_MODES: frozenset[str] = frozenset(
    {"PERSONAL_ACCESS_TOKEN", "SSH_DEPLOY_KEY", "OAUTH2_PASSTHROUGH"}
)


def resolve_connector_base_url(connector_kind: str, base_url: str | None) -> str:
    """Apply provider default URL (`https://github.com` for `GITHUB`) when empty."""
    cleaned = (base_url or "").strip()
    if not cleaned and connector_kind == "GITHUB":
        return GITHUB_DEFAULT_BASE_URL
    return cleaned


def validate_connector_auth_mode(
    connector_kind: str,
    auth_mode: str,
    *,
    instance: str | None = None,
) -> None:
    """Enforce provider auth-mode rules for `GITHUB` while preserving legacy kinds."""
    if connector_kind == "GITHUB" and auth_mode not in GITHUB_ALLOWED_AUTH_MODES:
        raise ValidationDomainError(
            detail_override=f"Auth mode '{auth_mode}' is not supported for GITHUB connectors.",
            instance=instance,
        )


def pack_connector_ssh_key(
    cipher: PassthroughVaultCipher,
    *,
    connector_id: str,
    base_url: str,
) -> tuple[str, GeneratedSshKeypair]:
    """Generate and AES-256-GCM pack an Ed25519 deploy key for `connector_id`."""
    kp = generate_ed25519_deploy_keypair(comment=f"orcia-connector-{connector_id[:8]}")
    encrypted = pack_encrypted_secret(
        cipher,
        owner_id=f"ssh-connector:{connector_id}",
        plaintext=kp.private_key_pem,
        scheme="ssh",
        host=extract_url_host(base_url),
    )
    return encrypted, kp


def unpack_connector_probe_secrets(
    cipher: PassthroughVaultCipher,
    *,
    connector_id: str,
    connector_kind: str,
    base_url: str,
    encrypted_admin_secret: str | None,
    encrypted_user_token: str | None,
    user_id: str | None,
    encrypted_ssh_key: str | None,
) -> tuple[str | None, str | None]:
    """Unpack PAT (admin or user passthrough) and SSH PEM key for in-memory probing."""
    host = extract_url_host(base_url)

    def _up(oid: str, packed: str, sch: str) -> str:
        return unpack_encrypted_secret(cipher, owner_id=oid, packed=packed, scheme=sch, host=host)

    pat: str | None = None
    if encrypted_admin_secret:
        pat = _up(f"admin:{connector_id}", encrypted_admin_secret, connector_kind)
    elif encrypted_user_token and user_id:
        pat = _up(user_id.strip().lower(), encrypted_user_token, connector_kind)
    ssh_pem = (
        _up(f"ssh-connector:{connector_id}", encrypted_ssh_key, "ssh")
        if encrypted_ssh_key
        else None
    )
    return pat, ssh_pem


def validate_probe_target_matches_bound_uri(
    effective_uri: str,
    bound_uri: str,
    *,
    instance: str | None = None,
) -> NormalizedGitUri:
    """Ensure probe target matches bound host and never downgrades `https://` to `http://`."""
    parsed = normalize_and_validate_git_uri(effective_uri, instance=instance)
    if parsed.host != extract_url_host(bound_uri):
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    if bound_uri.strip().lower().startswith("https://") and parsed.scheme == "http":
        raise UnsafeConnectorEndpointUrlError(instance=instance)
    return parsed


def reencrypt_secret_host(
    cipher: PassthroughVaultCipher,
    owner_id: str,
    packed: str,
    scheme: str,
    old_host: str,
    new_host: str,
) -> str:
    """Re-encrypt an AES-256-GCM secret envelope when the bound connector host changes."""
    plaintext = unpack_encrypted_secret(
        cipher, owner_id=owner_id, packed=packed, scheme=scheme, host=old_host
    )
    return pack_encrypted_secret(
        cipher, owner_id=owner_id, plaintext=plaintext, scheme=scheme, host=new_host
    )
