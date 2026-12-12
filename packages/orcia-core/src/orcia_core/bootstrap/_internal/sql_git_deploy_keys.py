"""PostgreSQL 18 persistence for Ed25519 SSH Deploy Keys and Git Probe Credentials (`INV-1`)."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_core.bootstrap._internal.sql_enterprise_connectors import (
    ensure_enterprise_connectors_schema,
)
from orcia_core.bootstrap._internal.sql_workspace_datasources_queries import (
    ensure_workspace_datasources_schema,
)
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors_crypto import (
    extract_url_host,
    generate_ed25519_deploy_keypair,
    pack_encrypted_secret,
    unpack_encrypted_secret,
)
from orcia_core.permissions.errors import ResourceNotFoundError


@dataclass(frozen=True, slots=True)
class SshDeployKeyMetadata:
    """Public metadata for an Ed25519 deploy key (never exposes private PEM)."""

    target_id: str
    ssh_public_key: str
    ssh_key_fingerprint: str
    updated_at_iso: str | None = None


@dataclass(frozen=True, slots=True)
class GitProbeCredentials:
    """Decrypted credentials resolved strictly in-memory for a live Git probe."""

    target_uri: str
    auth_mode: str
    pat_token: str | None = field(default=None, repr=False)
    ssh_private_key_pem: str | None = field(default=None, repr=False)
    ssh_key_fingerprint: str | None = None
    target_ref: str | None = None


def _parse_uuid(raw_id: str, *, instance: str | None = None) -> UUID:
    try:
        return UUID(raw_id.strip())
    except (ValueError, TypeError, AttributeError) as exc:
        raise ResourceNotFoundError(instance=instance) from exc


async def generate_and_store_connector_ssh_key_on_postgres18(
    engine: AsyncEngine,
    *,
    connector_id: str,
    cipher: PassthroughVaultCipher,
    instance: str | None = None,
) -> SshDeployKeyMetadata:
    """Generate an Ed25519 deploy keypair and store the private key AES-256-GCM encrypted."""
    cid_uuid = _parse_uuid(connector_id, instance=instance)
    cid_str = str(cid_uuid)
    async with engine.begin() as conn:
        await ensure_enterprise_connectors_schema(conn)
        current = (
            await conn.execute(
                sa.text(
                    "SELECT id, base_url FROM enterprise_connectors WHERE id = :cid FOR UPDATE"
                ),
                {"cid": cid_uuid},
            )
        ).fetchone()
        if current is None:
            raise ResourceNotFoundError(instance=instance)

        kp = generate_ed25519_deploy_keypair(comment=f"orcia-connector-{cid_str[:8]}")
        enc_pem = pack_encrypted_secret(
            cipher,
            owner_id=f"ssh-connector:{cid_str}",
            plaintext=kp.private_key_pem,
            scheme="ssh",
            host=extract_url_host(str(current[1])),
        )
        row = (
            await conn.execute(
                sa.text(
                    """
                    UPDATE enterprise_connectors
                    SET encrypted_ssh_private_key = :enc_pem,
                        ssh_public_key = :pub_key,
                        ssh_key_fingerprint = :fp,
                        ssh_key_updated_at = NOW(),
                        updated_at = NOW()
                    WHERE id = :cid
                    RETURNING ssh_public_key, ssh_key_fingerprint, ssh_key_updated_at
                    """
                ),
                {
                    "cid": cid_uuid,
                    "enc_pem": enc_pem,
                    "pub_key": kp.public_key,
                    "fp": kp.fingerprint,
                },
            )
        ).fetchone()
        assert row is not None
        return SshDeployKeyMetadata(
            target_id=str(cid_uuid),
            ssh_public_key=str(row[0]),
            ssh_key_fingerprint=str(row[1]),
            updated_at_iso=row[2].isoformat() if row[2] else None,
        )


async def generate_and_store_datasource_ssh_key_on_postgres18(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    datasource_id: str,
    cipher: PassthroughVaultCipher,
    instance: str | None = None,
) -> SshDeployKeyMetadata:
    """Generate an Ed25519 deploy keypair for a workspace datasource (`INV-1`)."""
    wid_uuid = _parse_uuid(workspace_id, instance=instance)
    ds_uuid = _parse_uuid(datasource_id, instance=instance)
    ds_str = str(ds_uuid)
    async with engine.begin() as conn:
        await ensure_workspace_datasources_schema(conn)
        current = (
            await conn.execute(
                sa.text(
                    "SELECT id, uri FROM workspace_datasources "
                    "WHERE id = :ds_id AND workspace_id = :wid FOR UPDATE"
                ),
                {"ds_id": ds_uuid, "wid": wid_uuid},
            )
        ).fetchone()
        if current is None:
            raise ResourceNotFoundError(instance=instance)

        kp = generate_ed25519_deploy_keypair(comment=f"orcia-source-{ds_str[:8]}")
        enc_pem = pack_encrypted_secret(
            cipher,
            owner_id=f"ssh-datasource:{ds_str}",
            plaintext=kp.private_key_pem,
            scheme="ssh",
            host=extract_url_host(str(current[1])),
        )
        row = (
            await conn.execute(
                sa.text(
                    """
                    UPDATE workspace_datasources
                    SET encrypted_ssh_private_key = :enc_pem,
                        ssh_public_key = :pub_key,
                        ssh_key_fingerprint = :fp,
                        ssh_key_updated_at = NOW()
                    WHERE id = :ds_id AND workspace_id = :wid
                    RETURNING ssh_public_key, ssh_key_fingerprint, ssh_key_updated_at
                    """
                ),
                {
                    "ds_id": ds_uuid,
                    "wid": wid_uuid,
                    "enc_pem": enc_pem,
                    "pub_key": kp.public_key,
                    "fp": kp.fingerprint,
                },
            )
        ).fetchone()
        assert row is not None
        return SshDeployKeyMetadata(
            target_id=str(ds_uuid),
            ssh_public_key=str(row[0]),
            ssh_key_fingerprint=str(row[1]),
            updated_at_iso=row[2].isoformat() if row[2] else None,
        )


async def load_connector_probe_credentials_on_postgres18(
    engine: AsyncEngine,
    *,
    connector_id: str,
    cipher: PassthroughVaultCipher,
    user_id: str | None = None,
    instance: str | None = None,
) -> GitProbeCredentials:
    """Resolve decrypted PAT or Ed25519 SSH key for probing an enterprise connector."""
    cid_uuid = _parse_uuid(connector_id, instance=instance)
    cid_str = str(cid_uuid)
    async with engine.begin() as conn:
        await ensure_enterprise_connectors_schema(conn)
        row = (
            await conn.execute(
                sa.text(
                    """
                    SELECT connector_kind, base_url, auth_mode,
                           encrypted_admin_secret, encrypted_ssh_private_key, ssh_key_fingerprint
                    FROM enterprise_connectors
                    WHERE id = :cid
                    """
                ),
                {"cid": cid_uuid},
            )
        ).fetchone()
        if row is None:
            raise ResourceNotFoundError(instance=instance)

        kind = str(row[0])
        base_url = str(row[1])
        auth_mode = str(row[2])
        host = extract_url_host(base_url)

        pat_token: str | None = None
        if row[3]:
            pat_token = unpack_encrypted_secret(
                cipher,
                owner_id=f"admin:{cid_str}",
                packed=str(row[3]),
                scheme=kind,
                host=host,
            )
        elif user_id:
            tok_row = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT encrypted_token
                        FROM user_connector_passthrough_tokens
                        WHERE LOWER(user_id) = :uid AND connector_id = :cid AND status = 'ACTIVE'
                        """
                    ),
                    {"uid": user_id.strip().lower(), "cid": cid_uuid},
                )
            ).fetchone()
            if tok_row and tok_row[0]:
                pat_token = unpack_encrypted_secret(
                    cipher,
                    owner_id=user_id.strip().lower(),
                    packed=str(tok_row[0]),
                    scheme=kind,
                    host=host,
                )

        ssh_pem: str | None = None
        if row[4]:
            ssh_pem = unpack_encrypted_secret(
                cipher,
                owner_id=f"ssh-connector:{cid_str}",
                packed=str(row[4]),
                scheme="ssh",
                host=host,
            )

        return GitProbeCredentials(
            target_uri=base_url,
            auth_mode=auth_mode,
            pat_token=pat_token,
            ssh_private_key_pem=ssh_pem,
            ssh_key_fingerprint=str(row[5]) if row[5] else None,
        )


async def load_datasource_probe_credentials_on_postgres18(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    datasource_id: str,
    cipher: PassthroughVaultCipher,
    user_id: str | None = None,
    instance: str | None = None,
) -> GitProbeCredentials:
    """Resolve decrypted PAT or Ed25519 SSH key for probing a workspace datasource."""
    wid_uuid = _parse_uuid(workspace_id, instance=instance)
    ds_uuid = _parse_uuid(datasource_id, instance=instance)
    ds_str = str(ds_uuid)
    async with engine.begin() as conn:
        await ensure_enterprise_connectors_schema(conn)
        await ensure_workspace_datasources_schema(conn)
        row = (
            await conn.execute(
                sa.text(
                    """
                    SELECT ds.uri, ds.connector_id, ds.sync_identity_mode, ds.referent_user_id,
                           ds.target_ref, ds.encrypted_ssh_private_key, ds.ssh_key_fingerprint,
                           ec.connector_kind, ec.base_url, ec.auth_mode,
                           ec.encrypted_admin_secret, ec.encrypted_ssh_private_key,
                           ec.ssh_key_fingerprint
                    FROM workspace_datasources ds
                    LEFT JOIN enterprise_connectors ec ON ec.id = ds.connector_id
                    WHERE ds.id = :ds_id AND ds.workspace_id = :wid
                    """
                ),
                {"ds_id": ds_uuid, "wid": wid_uuid},
            )
        ).fetchone()
        if row is None:
            raise ResourceNotFoundError(instance=instance)

        ds_uri = str(row[0])
        cid_str = str(row[1]) if row[1] else None
        sync_mode = str(row[2] or "SERVICE_ACCOUNT")
        ref_user = str(row[3]) if row[3] else None
        target_ref = str(row[4]) if row[4] else None

        ssh_pem: str | None = None
        ssh_fp: str | None = None
        if row[5]:
            ssh_pem = unpack_encrypted_secret(
                cipher,
                owner_id=f"ssh-datasource:{ds_str}",
                packed=str(row[5]),
                scheme="ssh",
                host=extract_url_host(ds_uri),
            )
            ssh_fp = str(row[6]) if row[6] else None
        elif row[11] and cid_str:
            ssh_pem = unpack_encrypted_secret(
                cipher,
                owner_id=f"ssh-connector:{cid_str}",
                packed=str(row[11]),
                scheme="ssh",
                host=extract_url_host(str(row[8] or ds_uri)),
            )
            ssh_fp = str(row[12]) if row[12] else None

        pat_token: str | None = None
        if cid_str and row[7]:
            kind = str(row[7])
            conn_host = extract_url_host(str(row[8] or ds_uri))
            token_owner = ref_user if sync_mode == "TEAM_REFERENT_USER" else user_id
            if token_owner:
                tok_row = (
                    await conn.execute(
                        sa.text(
                            """
                            SELECT encrypted_token
                            FROM user_connector_passthrough_tokens
                            WHERE LOWER(user_id) = :uid AND connector_id = :cid
                              AND status = 'ACTIVE'
                            """
                        ),
                        {"uid": token_owner.strip().lower(), "cid": UUID(cid_str)},
                    )
                ).fetchone()
                if tok_row and tok_row[0]:
                    pat_token = unpack_encrypted_secret(
                        cipher,
                        owner_id=token_owner.strip().lower(),
                        packed=str(tok_row[0]),
                        scheme=kind,
                        host=conn_host,
                    )
            if pat_token is None and row[10]:
                pat_token = unpack_encrypted_secret(
                    cipher,
                    owner_id=f"admin:{cid_str}",
                    packed=str(row[10]),
                    scheme=kind,
                    host=conn_host,
                )

        auth_mode = str(row[9] or ("SSH_DEPLOY_KEY" if ssh_pem else "SERVICE_ACCOUNT"))
        return GitProbeCredentials(
            target_uri=ds_uri,
            auth_mode=auth_mode,
            pat_token=pat_token,
            ssh_private_key_pem=ssh_pem,
            ssh_key_fingerprint=ssh_fp,
            target_ref=target_ref,
        )
