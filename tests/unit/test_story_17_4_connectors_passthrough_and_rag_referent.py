"""Story 17.4 — Unit tests for Enterprise Connectors, AES-256-GCM Passthrough & RAG Referent Health.

Covers:
1. Anti-SSRF URL validation (`HTTP 422 ERR_UNSAFE_CONNECTOR_ENDPOINT_URL` on cloud metadata /
   link-local IPs, accepts `.internal` / `.local` enterprise domains).
2. `AD-21` Write-Only `SecretStatus` (`sha256:<8-hex>`) + `AES-256-GCM` encryption via
   `PassthroughVaultCipher` (canary secret never exposed in DTO/view dicts).
3. Deterministic `TEAM_REFERENT_USER` sync health state machine (`ACTIVE` vs
   `PAUSED_REFERENT_RENEWAL_REQUIRED` with `REFERENT_LEFT_TEAM`, `REFERENT_ACCOUNT_DISABLED`,
   and `REFERENT_TOKEN_MISSING`, plus renewal back to `ACTIVE`).
"""

from __future__ import annotations

from dataclasses import asdict

import pytest

from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors import (
    EnterpriseConnectorsGovernanceService,
    evaluate_datasource_sync_health,
    pack_encrypted_secret,
    unpack_encrypted_secret,
    validate_safe_connector_base_url,
)
from orcia_core.permissions.errors import UnsafeConnectorEndpointUrlError
from orcia_core.permissions.iam_accounts import IamAccountRecord
from orcia_core.permissions.models import OrgUnitNode

CANARY_ADMIN_SECRET = "CANARY-ADMIN-SECRET-17-4-JIRA-CLIENT"  # pragma: allowlist secret
CANARY_USER_PAT = "CANARY-USER-PAT-17-4-ROMAIN-ATTLASSIAN"  # pragma: allowlist secret


def test_validate_safe_connector_base_url_wiring() -> None:
    """Verify `validate_safe_connector_base_url` wires the canonical connector SSRF guard."""
    with pytest.raises(UnsafeConnectorEndpointUrlError) as exc_info:
        validate_safe_connector_base_url(
            "http://169.254.169.254/latest/meta-data/",
            instance="/api/v1/settings/connectors",
        )
    assert exc_info.value.http_status == 422
    assert exc_info.value.error_code == "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL"
    assert validate_safe_connector_base_url("https://gitlab.corp.internal/") == (
        "https://gitlab.corp.internal"
    )


def test_aes_256_gcm_passthrough_encryption_and_write_only_secret_status() -> None:
    cipher = PassthroughVaultCipher("orcia-unit-test-master-key-story-17-4")
    svc = EnterpriseConnectorsGovernanceService(vault_cipher=cipher)

    jira = svc.create_connector(
        connector_kind="JIRA",
        name="Jira Entreprise Core",
        base_url="https://jira.corp.internal/",
        auth_mode="PERSONAL_ACCESS_TOKEN",
        admin_secret_value=CANARY_ADMIN_SECRET,
    )
    assert jira.admin_secret_status.configured is True
    assert jira.admin_secret_status.fingerprint is not None
    assert jira.admin_secret_status.fingerprint.startswith("sha256:")
    assert len(jira.admin_secret_status.fingerprint) == len("sha256:") + 8
    assert CANARY_ADMIN_SECRET not in repr(asdict(jira))

    # Connector without admin secret (Passthrough OAuth2 / OIDC)
    gitlab = svc.create_connector(
        connector_kind="GITLAB",
        name="GitLab Entreprise",
        base_url="https://gitlab.corp.internal",
        auth_mode="OAUTH2_PASSTHROUGH",
    )
    assert gitlab.admin_secret_status.configured is False
    assert gitlab.admin_secret_status.fingerprint is None

    # User personal passthrough token encrypted at rest with AES-256-GCM
    tok_view = svc.upsert_user_passthrough_token(
        user_id="romain@orcia.fr",
        connector_id=jira.id,
        external_author_login="romain.esnault",
        secret_value=CANARY_USER_PAT,
    )
    assert tok_view.connected is True
    assert tok_view.external_author_login == "romain.esnault"
    assert tok_view.secret_status.configured is True
    assert tok_view.secret_status.fingerprint is not None
    assert tok_view.secret_status.fingerprint.startswith("sha256:")
    assert CANARY_USER_PAT not in repr(asdict(tok_view))

    # Direct AES-256-GCM pack/unpack roundtrip verification
    packed = pack_encrypted_secret(
        cipher,
        owner_id="romain@orcia.fr",
        plaintext=CANARY_USER_PAT,
        scheme="jira",
        host="jira.corp.internal",
    )
    assert CANARY_USER_PAT not in packed
    assert (
        unpack_encrypted_secret(
            cipher,
            owner_id="romain@orcia.fr",
            packed=packed,
            scheme="jira",
            host="jira.corp.internal",
        )
        == CANARY_USER_PAT
    )

    # Clear admin secret via PATCH action
    patched = svc.update_connector(jira.id, clear_admin_secret=True)
    assert patched.admin_secret_status.configured is False
    assert patched.admin_secret_status.fingerprint is None


def test_team_referent_rag_sync_health_state_machine() -> None:
    team_portail = OrgUnitNode(
        id="team-portail",
        slug="equipe-portail",
        name="Équipe Portail",
        unit_type="TEAM",
        parent_id="bu-core-eng",
        billing_enabled=True,
        lead_user_id="alice@orcia.fr",
        member_user_ids=("romain@orcia.fr", "claire@orcia.fr"),
    )
    romain_active = IamAccountRecord(
        id="acc-romain",
        principal_id="romain@orcia.fr",
        display_name="Romain",
        email="romain@orcia.fr",
        account_kind="HUMAN",
        auth_source="OIDC_FEDERATED",
        roles=("CONTRIBUTOR",),
        team_ids=("team-portail",),
        status="ACTIVE",
        created_at_iso="2026-11-11T10:00:00+00:00",
        updated_at_iso="2026-11-11T10:00:00+00:00",
    )
    claire_active = IamAccountRecord(
        id="acc-claire",
        principal_id="claire@orcia.fr",
        display_name="Claire",
        email="claire@orcia.fr",
        account_kind="HUMAN",
        auth_source="OIDC_FEDERATED",
        roles=("TEAM_LEAD",),
        team_ids=("team-portail",),
        status="ACTIVE",
        created_at_iso="2026-11-11T10:00:00+00:00",
        updated_at_iso="2026-11-11T10:00:00+00:00",
    )

    # 1. SERVICE_ACCOUNT mode is always ACTIVE
    assert evaluate_datasource_sync_health(
        sync_identity_mode="SERVICE_ACCOUNT",
        referent_user_id=None,
        connector_id="conn-jira",
        owner_org_unit=team_portail,
        iam_accounts=[romain_active],
        active_token_pairs=set(),
    ) == ("ACTIVE", None)

    # 2. TEAM_REFERENT_USER with active member + active token -> ACTIVE
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="romain@orcia.fr",
        connector_id="conn-jira",
        owner_org_unit=team_portail,
        iam_accounts=[romain_active, claire_active],
        active_token_pairs={("romain@orcia.fr", "conn-jira")},
    ) == ("ACTIVE", None)

    # 3. Referent leaves team -> PAUSED_REFERENT_RENEWAL_REQUIRED (REFERENT_LEFT_TEAM)
    team_without_romain = OrgUnitNode(
        id="team-portail",
        slug="equipe-portail",
        name="Équipe Portail",
        unit_type="TEAM",
        parent_id="bu-core-eng",
        billing_enabled=True,
        lead_user_id="alice@orcia.fr",
        member_user_ids=("claire@orcia.fr",),
    )
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="romain@orcia.fr",
        connector_id="conn-jira",
        owner_org_unit=team_without_romain,
        iam_accounts=[romain_active, claire_active],
        active_token_pairs={("romain@orcia.fr", "conn-jira")},
    ) == ("PAUSED_REFERENT_RENEWAL_REQUIRED", "REFERENT_LEFT_TEAM")

    # 4. Referent account disabled -> PAUSED_REFERENT_RENEWAL_REQUIRED (REFERENT_ACCOUNT_DISABLED)
    romain_disabled = IamAccountRecord(
        id="acc-romain",
        principal_id="romain@orcia.fr",
        display_name="Romain",
        email="romain@orcia.fr",
        account_kind="HUMAN",
        auth_source="OIDC_FEDERATED",
        roles=("CONTRIBUTOR",),
        team_ids=("team-portail",),
        status="DISABLED",
        created_at_iso="2026-11-11T10:00:00+00:00",
        updated_at_iso="2026-11-11T10:00:00+00:00",
    )
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="romain@orcia.fr",
        connector_id="conn-jira",
        owner_org_unit=team_portail,
        iam_accounts=[romain_disabled, claire_active],
        active_token_pairs={("romain@orcia.fr", "conn-jira")},
    ) == ("PAUSED_REFERENT_RENEWAL_REQUIRED", "REFERENT_ACCOUNT_DISABLED")

    # 5. Referent token revoked/missing -> PAUSED_REFERENT_RENEWAL_REQUIRED (REFERENT_TOKEN_MISSING)
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="romain@orcia.fr",
        connector_id="conn-jira",
        owner_org_unit=team_portail,
        iam_accounts=[romain_active, claire_active],
        active_token_pairs=set(),
    ) == ("PAUSED_REFERENT_RENEWAL_REQUIRED", "REFERENT_TOKEN_MISSING")

    # 6. Renewing referent to Claire (active member + active token) restores ACTIVE
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="claire@orcia.fr",
        connector_id="conn-jira",
        owner_org_unit=team_without_romain,
        iam_accounts=[romain_active, claire_active],
        active_token_pairs={("claire@orcia.fr", "conn-jira")},
    ) == ("ACTIVE", None)


@pytest.mark.asyncio
async def test_store_passthrough_credential_route_with_and_without_broker() -> None:
    """Verify `/passthrough-credentials` encrypts secret and registers on broker iff present."""
    from types import SimpleNamespace

    from orcia_api.routers._auth_passthrough_routes import store_passthrough_credential
    from orcia_api.schemas.auth_and_org import PassthroughSecretStoreRequest
    from orcia_core.permissions import build_default_auth_and_org_service

    class _RecordingBroker:
        def __init__(self) -> None:
            self.records: list[object] = []

        def register_passthrough_credential(self, record: object) -> None:
            self.records.append(record)

    svc = build_default_auth_and_org_service()
    payload = PassthroughSecretStoreRequest(
        connector_scheme="git",
        target_host="gitlab.corp.internal",
        plaintext_secret=CANARY_USER_PAT,
    )

    # 1. With permission_broker_service present on app.state
    broker = _RecordingBroker()
    req_with_broker = SimpleNamespace(
        headers={},
        url=SimpleNamespace(path="/api/v1/auth/passthrough-credentials"),
        state=SimpleNamespace(trace_id="0" * 32),
        app=SimpleNamespace(
            state=SimpleNamespace(auth_service=svc, permission_broker_service=broker)
        ),
    )
    res1 = await store_passthrough_credential(
        payload=payload,
        request=req_with_broker,  # type: ignore[arg-type]
        persona_key="marc",
    )
    assert res1.encrypted_at_rest is True
    assert res1.connector_scheme == "git"
    assert res1.target_host == "gitlab.corp.internal"
    assert res1.trace_id == "0" * 32
    assert len(broker.records) == 1
    marc = svc.resolve_user(persona_key="marc")
    assert svc.decrypt_passthrough_credential(marc, res1.id) == CANARY_USER_PAT

    # 2. Without permission_broker_service on app.state (None branch)
    req_without_broker = SimpleNamespace(
        headers={},
        url=SimpleNamespace(path="/api/v1/auth/passthrough-credentials"),
        state=SimpleNamespace(trace_id="1" * 32),
        app=SimpleNamespace(
            state=SimpleNamespace(auth_service=svc, permission_broker_service=None)
        ),
    )
    res2 = await store_passthrough_credential(
        payload=payload,
        request=req_without_broker,  # type: ignore[arg-type]
        persona_key="marc",
    )
    assert res2.encrypted_at_rest is True
    assert res2.trace_id == "1" * 32
    assert svc.decrypt_passthrough_credential(marc, res2.id) == CANARY_USER_PAT
