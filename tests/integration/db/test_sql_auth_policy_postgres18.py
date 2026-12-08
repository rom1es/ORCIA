"""Layer 2 PG18 tests for `sql_auth_policy.py` (platform auth policy & OIDC secret)."""

from __future__ import annotations

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap._internal.sql_auth_policy import (
    ensure_platform_auth_policy_schema,
    load_decrypted_oidc_client_secret,
    load_platform_auth_policy_from_postgres18,
    update_platform_auth_policy_on_postgres18,
)
from orcia_core.bootstrap._internal.sql_enterprise_connectors import (
    ensure_enterprise_connectors_schema,
)
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.errors import SmtpConnectorRequiredForEmailOtpError
from orcia_kernel.ids import new_uuid7_str

_OIDC_SECRET = "canary-oidc-client-secret-2026"  # pragma: allowlist secret


@pytest.mark.asyncio
async def test_sql_auth_policy_crud_encryption_and_smtp_2fa_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify schema bootstrap, SSO secret encryption/clear, and SMTP 2FA guard on PG18."""
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    cipher = PassthroughVaultCipher("orcia-sql-auth-policy-test-key-2026")
    try:
        async with engine.begin() as conn:
            await conn.execute(sa.text("DROP TABLE IF EXISTS auth_login_challenges CASCADE"))
            await conn.execute(sa.text("DROP TABLE IF EXISTS platform_auth_settings CASCADE"))
            await ensure_platform_auth_policy_schema(conn)
            await ensure_platform_auth_policy_schema(conn)

        initial = await load_platform_auth_policy_from_postgres18(engine)
        assert initial.auth_mode == "LOCAL"
        assert initial.two_factor_mode == "NONE"
        assert initial.oidc_client_secret_configured is False
        assert initial.smtp_connector_configured is False

        # EMAIL_OTP without active SMTP connector must fail
        with pytest.raises(SmtpConnectorRequiredForEmailOtpError):
            await update_platform_auth_policy_on_postgres18(
                engine,
                cipher=cipher,
                auth_mode="LOCAL",
                two_factor_mode="EMAIL_OTP",
            )

        # Configure SSO with encrypted OIDC client secret
        sso_state = await update_platform_auth_policy_on_postgres18(
            engine,
            cipher=cipher,
            auth_mode="SSO",
            two_factor_mode="NONE",
            oidc_issuer_url="https://idp.corp.internal/realms/orcia",
            oidc_client_id="orcia-web",
            oidc_client_secret=_OIDC_SECRET,
            oidc_redirect_uri="https://app.corp.internal/auth/callback",
            sso_button_label="Corporate SSO",
            updated_by="admin@orcia.io",
        )
        assert sso_state.auth_mode == "SSO"
        assert sso_state.oidc_client_secret_configured is True
        assert sso_state.oidc_client_secret_fingerprint is not None
        assert sso_state.sso_button_label == "Corporate SSO"

        loaded_state, decrypted = await load_decrypted_oidc_client_secret(engine, cipher=cipher)
        assert loaded_state.oidc_client_id == "orcia-web"
        assert decrypted == _OIDC_SECRET

        # Updating without passing secret preserves existing encrypted secret
        preserved = await update_platform_auth_policy_on_postgres18(
            engine,
            cipher=cipher,
            auth_mode="SSO",
            two_factor_mode="TOTP",
            oidc_issuer_url="https://idp.corp.internal/realms/orcia",
            oidc_client_id="orcia-web",
            oidc_redirect_uri="https://app.corp.internal/auth/callback",
            oidc_client_secret=None,
            clear_oidc_client_secret=False,
        )
        assert preserved.two_factor_mode == "TOTP"
        assert preserved.oidc_client_secret_configured is True

        # Seed an active SMTP_MAIL connector -> EMAIL_OTP becomes allowed
        async with engine.begin() as conn:
            await ensure_enterprise_connectors_schema(conn)
            await conn.execute(
                sa.text(
                    "INSERT INTO enterprise_connectors "
                    "(id, connector_kind, name, base_url, auth_mode, enabled) "
                    "VALUES (CAST(:id AS uuid), 'SMTP_MAIL', 'Corp SMTP', "
                    "'https://smtp.corp.internal', 'SERVICE_SECRET', TRUE)"
                ),
                {"id": new_uuid7_str()},
            )

        # Clear OIDC secret and enable EMAIL_OTP
        cleared = await update_platform_auth_policy_on_postgres18(
            engine,
            cipher=cipher,
            auth_mode="LOCAL",
            two_factor_mode="EMAIL_OTP",
            clear_oidc_client_secret=True,
            updated_by="secops@orcia.io",
        )
        assert cleared.smtp_connector_configured is True
        assert cleared.smtp_connector_name == "Corp SMTP"
        assert cleared.oidc_client_secret_configured is False
        assert cleared.oidc_client_secret_fingerprint is None

        final_state, final_secret = await load_decrypted_oidc_client_secret(engine, cipher=cipher)
        assert final_state.two_factor_mode == "EMAIL_OTP"
        assert final_secret is None
    finally:
        await engine.dispose()
