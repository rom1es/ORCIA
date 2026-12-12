"""Story 17.4 & 18.1 — Domain Model for Enterprise Connectors, Passthrough & RAG Referent."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Literal

from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors_crypto import (
    GITHUB_ALLOWED_AUTH_MODES as GITHUB_ALLOWED_AUTH_MODES,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    GITHUB_DEFAULT_BASE_URL as GITHUB_DEFAULT_BASE_URL,
)
from orcia_core.permissions.enterprise_connectors_crypto import NormalizedGitUri as NormalizedGitUri
from orcia_core.permissions.enterprise_connectors_crypto import (
    compute_secret_fingerprint as compute_secret_fingerprint,
)
from orcia_core.permissions.enterprise_connectors_crypto import extract_url_host as extract_url_host
from orcia_core.permissions.enterprise_connectors_crypto import (
    generate_ed25519_deploy_keypair as generate_ed25519_deploy_keypair,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    normalize_and_validate_git_uri as normalize_and_validate_git_uri,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    pack_connector_ssh_key,
    reencrypt_secret_host,
    unpack_connector_probe_secrets,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    pack_encrypted_secret as pack_encrypted_secret,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    resolve_connector_base_url as resolve_connector_base_url,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    unpack_encrypted_secret as unpack_encrypted_secret,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    validate_connector_auth_mode as validate_connector_auth_mode,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    validate_probe_target_matches_bound_uri as validate_probe_target_matches_bound_uri,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    validate_safe_connector_base_url as validate_safe_connector_base_url,
)
from orcia_core.permissions.errors import ResourceNotFoundError, ValidationDomainError
from orcia_core.permissions.workspace_sources_governance import (
    DatasourceSyncReason as DatasourceSyncReason,
)
from orcia_core.permissions.workspace_sources_governance import (
    DatasourceSyncStatus as DatasourceSyncStatus,
)
from orcia_core.permissions.workspace_sources_governance import SyncIdentityMode as SyncIdentityMode
from orcia_core.permissions.workspace_sources_governance import (
    WorkspaceDatasourceRecord as WorkspaceDatasourceRecord,
)
from orcia_core.permissions.workspace_sources_governance import (
    evaluate_datasource_sync_health as evaluate_datasource_sync_health,
)
from orcia_kernel.ids import new_uuid7_str

EnterpriseConnectorKind = Literal[
    "GITHUB", "GITLAB", "JIRA", "CONFLUENCE", "OIDC_SSO", "S3_OBJECT_STORE", "SMTP_MAIL"
]
EnterpriseConnectorAuthMode = (
    Literal["OAUTH2_PASSTHROUGH", "PERSONAL_ACCESS_TOKEN"]
    | Literal["OIDC_FEDERATION", "SERVICE_SECRET", "SSH_DEPLOY_KEY"]
)
VALID_CONNECTOR_KINDS: tuple[EnterpriseConnectorKind, ...] = (
    "GITHUB",
    "GITLAB",
    "JIRA",
    "CONFLUENCE",
) + ("OIDC_SSO", "S3_OBJECT_STORE", "SMTP_MAIL")
VALID_CONNECTOR_AUTH_MODES: tuple[EnterpriseConnectorAuthMode, ...] = (
    "OAUTH2_PASSTHROUGH",
    "PERSONAL_ACCESS_TOKEN",
) + ("OIDC_FEDERATION", "SERVICE_SECRET", "SSH_DEPLOY_KEY")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True, slots=True)
class ConnectorSecretStatus:
    """Write-Only secret metadata (`AD-21` — never exposes raw secret value)."""

    configured: bool
    fingerprint: str | None = None
    updated_at_iso: str | None = None


@dataclass(frozen=True, slots=True)
class EnterpriseConnectorRecord:
    """Immutable view of a platform-level Enterprise Connector (`Connecteurs & SSO`)."""

    id: str
    connector_kind: EnterpriseConnectorKind
    name: str
    base_url: str
    auth_mode: EnterpriseConnectorAuthMode
    enabled: bool
    admin_secret_status: ConnectorSecretStatus
    created_at_iso: str
    updated_at_iso: str
    ssh_public_key: str | None = None
    ssh_key_fingerprint: str | None = None


@dataclass(frozen=True, slots=True)
class UserPassthroughConnectorView:
    """Per-user Passthrough connection status for one Enterprise Connector (`Mon Compte`)."""

    connector_id: str
    connector_name: str
    connector_kind: EnterpriseConnectorKind
    base_url: str
    auth_mode: EnterpriseConnectorAuthMode
    connected: bool
    external_author_login: str | None
    secret_status: ConnectorSecretStatus


class EnterpriseConnectorsGovernanceService:
    """In-memory domain service for Enterprise Connectors, Passthrough tokens & RAG datasources."""

    def __init__(self, *, vault_cipher: PassthroughVaultCipher) -> None:
        self._cipher = vault_cipher
        self._connectors: dict[str, EnterpriseConnectorRecord] = {}
        self._encrypted_admin_secrets: dict[str, str] = {}
        self._encrypted_ssh_keys: dict[str, str] = {}
        self._user_tokens: dict[tuple[str, str], tuple[str | None, str, ConnectorSecretStatus]] = {}
        self._datasources: dict[str, list[WorkspaceDatasourceRecord]] = {}

    def list_connectors(self) -> list[EnterpriseConnectorRecord]:
        return list(self._connectors.values())

    @staticmethod
    def _safe_url(kind: EnterpriseConnectorKind, base_url: str, instance: str | None) -> str:
        return validate_safe_connector_base_url(
            resolve_connector_base_url(kind, base_url),
            instance=instance,
            allow_smtp_schemes=(kind == "SMTP_MAIL"),
        )

    def _pack_admin_secret(
        self, cid: str, kind: EnterpriseConnectorKind, raw: str | None, host: str, now: str
    ) -> ConnectorSecretStatus:
        plain = (raw or "").strip()
        if not plain:
            return ConnectorSecretStatus(configured=False)
        self._encrypted_admin_secrets[cid] = pack_encrypted_secret(
            self._cipher, owner_id=f"admin:{cid}", plaintext=plain, scheme=kind, host=host
        )
        return ConnectorSecretStatus(True, compute_secret_fingerprint(cid, plain), now)

    def create_connector(
        self,
        *,
        connector_kind: EnterpriseConnectorKind,
        name: str,
        base_url: str,
        auth_mode: EnterpriseConnectorAuthMode,
        admin_secret_value: str | None = None,
        enabled: bool = True,
        instance: str | None = None,
    ) -> EnterpriseConnectorRecord:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValidationDomainError(
                detail_override="Connector name is required.", instance=instance
            )
        validate_connector_auth_mode(connector_kind, auth_mode, instance=instance)
        safe_url = self._safe_url(connector_kind, base_url, instance)
        cid, now = new_uuid7_str(), _now_iso()
        sec_st = self._pack_admin_secret(
            cid, connector_kind, admin_secret_value, extract_url_host(safe_url), now
        )
        self._connectors[cid] = EnterpriseConnectorRecord(
            cid, connector_kind, cleaned_name, safe_url, auth_mode, enabled, sec_st, now, now
        )
        return self._connectors[cid]

    def _get_conn(self, cid: str, instance: str | None) -> EnterpriseConnectorRecord:
        conn = self._connectors.get(cid)
        if conn is None:
            raise ResourceNotFoundError(instance=instance)
        return conn

    def update_connector(
        self,
        connector_id: str,
        *,
        name: str | None = None,
        base_url: str | None = None,
        auth_mode: EnterpriseConnectorAuthMode | None = None,
        enabled: bool | None = None,
        admin_secret_value: str | None = None,
        clear_admin_secret: bool = False,
        instance: str | None = None,
    ) -> EnterpriseConnectorRecord:
        existing = self._get_conn(connector_id, instance)
        now = _now_iso()
        if auth_mode is not None:
            validate_connector_auth_mode(existing.connector_kind, auth_mode, instance=instance)
        next_url = (
            self._safe_url(existing.connector_kind, base_url, instance)
            if base_url is not None
            else existing.base_url
        )
        old_host, new_host = extract_url_host(existing.base_url), extract_url_host(next_url)
        sec_st = existing.admin_secret_status
        replaced_admin = bool(admin_secret_value and admin_secret_value.strip())
        if clear_admin_secret:
            self._encrypted_admin_secrets.pop(connector_id, None)
            sec_st = ConnectorSecretStatus(configured=False)
        elif replaced_admin:
            sec_st = self._pack_admin_secret(
                connector_id, existing.connector_kind, admin_secret_value, new_host, now
            )
        if base_url is not None:
            self._reencrypt_connector_bound_secrets(
                connector_id,
                existing.connector_kind,
                old_host,
                new_host,
                include_admin=not clear_admin_secret and not replaced_admin,
            )
        self._connectors[connector_id] = replace(
            existing,
            name=name.strip() if name and name.strip() else existing.name,
            base_url=next_url,
            auth_mode=auth_mode if auth_mode is not None else existing.auth_mode,
            enabled=enabled if enabled is not None else existing.enabled,
            admin_secret_status=sec_st,
            updated_at_iso=now,
        )
        return self._connectors[connector_id]

    def _reencrypt_connector_bound_secrets(
        self, cid: str, kind: str, old_host: str, new_host: str, *, include_admin: bool
    ) -> None:
        if old_host == new_host:
            return
        c, oh, nh = self._cipher, old_host, new_host
        if cid in self._encrypted_ssh_keys:
            self._encrypted_ssh_keys[cid] = reencrypt_secret_host(
                c, f"ssh-connector:{cid}", self._encrypted_ssh_keys[cid], "ssh", oh, nh
            )
        if include_admin and cid in self._encrypted_admin_secrets:
            self._encrypted_admin_secrets[cid] = reencrypt_secret_host(
                c, f"admin:{cid}", self._encrypted_admin_secrets[cid], kind, oh, nh
            )
        for (uid, tc), (login, enc_tok, tok_st) in list(self._user_tokens.items()):
            if tc == cid:
                self._user_tokens[(uid, tc)] = (
                    login,
                    reencrypt_secret_host(c, uid, enc_tok, kind, oh, nh),
                    tok_st,
                )

    def delete_connector(self, connector_id: str, *, instance: str | None = None) -> None:
        self._get_conn(connector_id, instance)
        self._connectors.pop(connector_id, None)
        self._encrypted_admin_secrets.pop(connector_id, None)
        self._encrypted_ssh_keys.pop(connector_id, None)
        for key in [k for k in self._user_tokens if k[1] == connector_id]:
            self._user_tokens.pop(key, None)

    def generate_connector_ssh_key(
        self, connector_id: str, *, instance: str | None = None
    ) -> EnterpriseConnectorRecord:
        existing = self._get_conn(connector_id, instance)
        enc, kp = pack_connector_ssh_key(
            self._cipher, connector_id=connector_id, base_url=existing.base_url
        )
        self._encrypted_ssh_keys[connector_id] = enc
        self._connectors[connector_id] = replace(
            existing,
            ssh_public_key=kp.public_key,
            ssh_key_fingerprint=kp.fingerprint,
            updated_at_iso=_now_iso(),
        )
        return self._connectors[connector_id]

    def resolve_connector_probe_secrets(
        self, connector_id: str, *, user_id: str | None = None, instance: str | None = None
    ) -> tuple[EnterpriseConnectorRecord, str | None, str | None]:
        conn = self._get_conn(connector_id, instance)
        tok = self._user_tokens.get((user_id.strip().lower(), connector_id)) if user_id else None
        pat, ssh_pem = unpack_connector_probe_secrets(
            self._cipher,
            connector_id=connector_id,
            connector_kind=conn.connector_kind,
            base_url=conn.base_url,
            encrypted_admin_secret=self._encrypted_admin_secrets.get(connector_id),
            encrypted_user_token=tok[1] if tok else None,
            user_id=user_id,
            encrypted_ssh_key=self._encrypted_ssh_keys.get(connector_id),
        )
        return conn, pat, ssh_pem

    def list_user_passthrough_tokens(self, user_id: str) -> list[UserPassthroughConnectorView]:
        uid, empty = user_id.strip().lower(), ConnectorSecretStatus(configured=False)
        out: list[UserPassthroughConnectorView] = []
        for c in self._connectors.values():
            if c.enabled:
                t = self._user_tokens.get((uid, c.id))
                on, login, st = (True, t[0], t[2]) if t else (False, None, empty)
                out.append(
                    UserPassthroughConnectorView(
                        c.id, c.name, c.connector_kind, c.base_url, c.auth_mode, on, login, st
                    )
                )
        return out

    def upsert_user_passthrough_token(
        self,
        *,
        user_id: str,
        connector_id: str,
        external_author_login: str | None,
        secret_value: str,
        instance: str | None = None,
    ) -> UserPassthroughConnectorView:
        c = self._get_conn(connector_id, instance)
        plain = secret_value.strip()
        if not plain:
            raise ValidationDomainError(
                detail_override="Passthrough token must not be empty.", instance=instance
            )
        uid, now = user_id.strip().lower(), _now_iso()
        host = extract_url_host(c.base_url)
        enc = pack_encrypted_secret(
            self._cipher, owner_id=uid, plaintext=plain, scheme=c.connector_kind, host=host
        )
        st = ConnectorSecretStatus(
            True, compute_secret_fingerprint(f"{uid}:{connector_id}", plain), now
        )
        login = (external_author_login or "").strip() or None
        self._user_tokens[(uid, connector_id)] = (login, enc, st)
        return UserPassthroughConnectorView(
            c.id, c.name, c.connector_kind, c.base_url, c.auth_mode, True, login, st
        )

    def revoke_user_passthrough_token(
        self, *, user_id: str, connector_id: str, instance: str | None = None
    ) -> None:
        self._get_conn(connector_id, instance)
        self._user_tokens.pop((user_id.strip().lower(), connector_id), None)

    def active_token_pairs(self) -> set[tuple[str, str]]:
        return set(self._user_tokens.keys())

    def list_workspace_datasources(self, workspace_id: str) -> list[WorkspaceDatasourceRecord]:
        return list(self._datasources.get(workspace_id, []))

    def register_workspace_datasource(
        self, ds: WorkspaceDatasourceRecord
    ) -> WorkspaceDatasourceRecord:
        self._datasources.setdefault(ds.workspace_id, []).append(ds)
        return ds

    def _find_ds(
        self, workspace_id: str, datasource_id: str, instance: str | None
    ) -> tuple[list[WorkspaceDatasourceRecord], int]:
        sources = self._datasources.get(workspace_id, [])
        for idx, src in enumerate(sources):
            if src.id == datasource_id:
                return sources, idx
        raise ResourceNotFoundError(instance=instance)

    def delete_workspace_datasource(
        self, workspace_id: str, datasource_id: str, *, instance: str | None = None
    ) -> None:
        sources, idx = self._find_ds(workspace_id, datasource_id, instance)
        sources.pop(idx)

    def request_workspace_datasource_sync(
        self, workspace_id: str, datasource_id: str, *, instance: str | None = None
    ) -> WorkspaceDatasourceRecord:
        sources, idx = self._find_ds(workspace_id, datasource_id, instance)
        src, now = sources[idx], _now_iso()
        cg_ok = src.codegraph_enabled and src.codegraph_status != "PAUSED_REFERENT_RENEWAL_REQUIRED"
        sources[idx] = replace(
            src,
            last_sync_at_iso=now,
            freshness_status="SYNCED",
            codegraph_status="READY" if cg_ok else src.codegraph_status,
            codegraph_last_indexed_at_iso=now
            if src.codegraph_enabled
            else src.codegraph_last_indexed_at_iso,
        )
        return sources[idx]
