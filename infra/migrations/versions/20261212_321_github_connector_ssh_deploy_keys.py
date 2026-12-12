"""Native GitHub Connector & Ed25519 SSH Deploy Keys (`REQ-01`, `REQ-03`, `INV-1`).

Revision ID: 20261212_321
Revises: 20261126_311
Create Date: 2026-12-12

Pure raw SQL migration (`op.execute(sa.text(...))`), zero ORM imports, fully reversible.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261212_321"
down_revision: str | None = "20261126_311"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Expand connector kinds/auth modes and add write-only SSH deploy key columns."""
    op.execute(
        sa.text(
            """
            DO $$
            DECLARE
                constraint_row RECORD;
            BEGIN
                FOR constraint_row IN
                    SELECT conname
                    FROM pg_constraint
                    WHERE conrelid = 'enterprise_connectors'::regclass
                      AND contype = 'c'
                      AND (
                          pg_get_constraintdef(oid) LIKE '%connector_kind%'
                          OR pg_get_constraintdef(oid) LIKE '%auth_mode%'
                      )
                LOOP
                    EXECUTE format(
                        'ALTER TABLE enterprise_connectors DROP CONSTRAINT IF EXISTS %I',
                        constraint_row.conname
                    );
                END LOOP;
            END $$;
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                ADD CONSTRAINT enterprise_connectors_connector_kind_check
                CHECK (
                    connector_kind IN (
                        'GITHUB',
                        'GITLAB',
                        'JIRA',
                        'CONFLUENCE',
                        'OIDC_SSO',
                        'S3_OBJECT_STORE',
                        'SMTP_MAIL'
                    )
                );
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                ADD CONSTRAINT enterprise_connectors_auth_mode_check
                CHECK (
                    auth_mode IN (
                        'OAUTH2_PASSTHROUGH',
                        'PERSONAL_ACCESS_TOKEN',
                        'OIDC_FEDERATION',
                        'SERVICE_SECRET',
                        'SSH_DEPLOY_KEY'
                    )
                );
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                ADD COLUMN IF NOT EXISTS encrypted_ssh_private_key TEXT NULL,
                ADD COLUMN IF NOT EXISTS ssh_public_key TEXT NULL,
                ADD COLUMN IF NOT EXISTS ssh_key_fingerprint VARCHAR(64) NULL,
                ADD COLUMN IF NOT EXISTS ssh_key_updated_at TIMESTAMPTZ NULL;
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE workspace_datasources
                ADD COLUMN IF NOT EXISTS encrypted_ssh_private_key TEXT NULL,
                ADD COLUMN IF NOT EXISTS ssh_public_key TEXT NULL,
                ADD COLUMN IF NOT EXISTS ssh_key_fingerprint VARCHAR(64) NULL,
                ADD COLUMN IF NOT EXISTS ssh_key_updated_at TIMESTAMPTZ NULL;
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO connector_schemes (id, scheme, display_name, pack_name, is_active)
            VALUES (
                '0192c4e0-0000-7000-8000-00000000c009',
                'github',
                'GitHub Repository Connector',
                'orcia-pack-sdlc',
                TRUE
            )
            ON CONFLICT (scheme) DO UPDATE
            SET display_name = EXCLUDED.display_name,
                pack_name = EXCLUDED.pack_name,
                is_active = EXCLUDED.is_active;
            """
        )
    )


def downgrade() -> None:
    """Drop SSH deploy key columns and restore pre-321 connector CHECK constraints."""
    op.execute(sa.text("DELETE FROM workspace_datasources WHERE scheme = 'github';"))
    op.execute(
        sa.text("DELETE FROM user_passthrough_credentials WHERE connector_scheme = 'github';")
    )
    op.execute(sa.text("DELETE FROM permission_broker_policies WHERE connector_scheme = 'github';"))
    op.execute(sa.text("DELETE FROM permission_broker_tickets WHERE connector_scheme = 'github';"))
    op.execute(
        sa.text(
            "UPDATE workspace_pack_slot_bindings "
            "SET connector_scheme = NULL WHERE connector_scheme = 'github';"
        )
    )
    op.execute(sa.text("DELETE FROM connector_schemes WHERE scheme = 'github';"))
    op.execute(
        sa.text(
            """
            ALTER TABLE workspace_datasources
                DROP COLUMN IF EXISTS ssh_key_updated_at,
                DROP COLUMN IF EXISTS ssh_key_fingerprint,
                DROP COLUMN IF EXISTS ssh_public_key,
                DROP COLUMN IF EXISTS encrypted_ssh_private_key;
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                DROP COLUMN IF EXISTS ssh_key_updated_at,
                DROP COLUMN IF EXISTS ssh_key_fingerprint,
                DROP COLUMN IF EXISTS ssh_public_key,
                DROP COLUMN IF EXISTS encrypted_ssh_private_key;
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                DROP CONSTRAINT IF EXISTS enterprise_connectors_auth_mode_check;
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                DROP CONSTRAINT IF EXISTS enterprise_connectors_connector_kind_check;
            """
        )
    )
    op.execute(
        sa.text(
            """
            DELETE FROM enterprise_connectors
            WHERE connector_kind = 'GITHUB' OR auth_mode = 'SSH_DEPLOY_KEY';
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                ADD CONSTRAINT enterprise_connectors_connector_kind_check
                CHECK (
                    connector_kind IN (
                        'GITLAB',
                        'JIRA',
                        'CONFLUENCE',
                        'OIDC_SSO',
                        'S3_OBJECT_STORE',
                        'SMTP_MAIL'
                    )
                );
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE enterprise_connectors
                ADD CONSTRAINT enterprise_connectors_auth_mode_check
                CHECK (
                    auth_mode IN (
                        'OAUTH2_PASSTHROUGH',
                        'PERSONAL_ACCESS_TOKEN',
                        'OIDC_FEDERATION',
                        'SERVICE_SECRET'
                    )
                );
            """
        )
    )
