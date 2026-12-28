"""Story 17.4 — Enterprise Connectors, AES-256-GCM Passthrough & RAG Referent Health."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import asdict
from typing import Literal

import pytest

from orcia_core.permissions import OfficialIamRole
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors import (
    EnterpriseConnectorsGovernanceService,
    evaluate_datasource_sync_health,
    pack_encrypted_secret,
    unpack_encrypted_secret,
    validate_safe_connector_base_url,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    compute_secret_fingerprint,
    pack_connector_ssh_key,
    resolve_connector_base_url,
    unpack_connector_probe_secrets,
    validate_connector_auth_mode,
)
from orcia_core.permissions.errors import (
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)
from orcia_core.permissions.iam_accounts import IamAccountRecord
from orcia_core.permissions.models import OrgUnitNode

CANARY_ADMIN_SECRET = "CANARY-ADMIN-SECRET-17-4-JIRA-CLIENT"  # pragma: allowlist secret
CANARY_USER_PAT = "CANARY-USER-PAT-17-4-MORGAN-ATTLASSIAN"  # pragma: allowlist secret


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
        user_id="morgan@orcia.test",
        connector_id=jira.id,
        external_author_login="morgan.dupont",
        secret_value=CANARY_USER_PAT,
    )
    assert tok_view.connected is True
    assert tok_view.external_author_login == "morgan.dupont"
    assert tok_view.secret_status.configured is True
    assert tok_view.secret_status.fingerprint is not None
    assert tok_view.secret_status.fingerprint.startswith("sha256:")
    assert CANARY_USER_PAT not in repr(asdict(tok_view))

    # Direct AES-256-GCM pack/unpack roundtrip verification
    packed = pack_encrypted_secret(
        cipher,
        owner_id="morgan@orcia.test",
        plaintext=CANARY_USER_PAT,
        scheme="jira",
        host="jira.corp.internal",
    )
    assert CANARY_USER_PAT not in packed
    assert (
        unpack_encrypted_secret(
            cipher,
            owner_id="morgan@orcia.test",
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
    def _ou(members: tuple[str, ...]) -> OrgUnitNode:
        return OrgUnitNode(
            id="team-portail",
            slug="equipe-portail",
            name="Équipe Portail",
            unit_type="TEAM",
            parent_id="bu-core-eng",
            billing_enabled=True,
            lead_user_id="alice@orcia.test",
            member_user_ids=members,
        )

    def _acc(
        aid: str,
        mail: str,
        roles: tuple[OfficialIamRole, ...],
        status: Literal["ACTIVE", "DISABLED"] = "ACTIVE",
    ) -> IamAccountRecord:
        ts = "2026-11-11T10:00:00+00:00"
        return IamAccountRecord(
            id=aid,
            principal_id=mail,
            display_name=mail.split("@")[0].title(),
            email=mail,
            account_kind="HUMAN",
            auth_source="OIDC_FEDERATED",
            roles=roles,
            team_ids=("team-portail",),
            status=status,
            created_at_iso=ts,
            updated_at_iso=ts,
        )

    team_portail = _ou(("morgan@orcia.test", "claire@orcia.test"))
    morgan_active = _acc("acc-morgan", "morgan@orcia.test", ("CONTRIBUTOR",))
    claire_active = _acc("acc-claire", "claire@orcia.test", ("TEAM_LEAD",))
    morgan_disabled = _acc("acc-morgan", "morgan@orcia.test", ("CONTRIBUTOR",), "DISABLED")
    team_without_morgan = _ou(("claire@orcia.test",))
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="morgan@orcia.test",
        connector_id="conn-jira",
        owner_org_unit=team_portail,
        iam_accounts=[morgan_disabled, claire_active],
        active_token_pairs={("morgan@orcia.test", "conn-jira")},
    ) == ("PAUSED_REFERENT_RENEWAL_REQUIRED", "REFERENT_ACCOUNT_DISABLED")

    # 5. Referent token revoked/missing -> PAUSED_REFERENT_RENEWAL_REQUIRED (REFERENT_TOKEN_MISSING)
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="morgan@orcia.test",
        connector_id="conn-jira",
        owner_org_unit=team_portail,
        iam_accounts=[morgan_active, claire_active],
        active_token_pairs=set(),
    ) == ("PAUSED_REFERENT_RENEWAL_REQUIRED", "REFERENT_TOKEN_MISSING")

    # 6. Renewing referent to Claire (active member + active token) restores ACTIVE
    assert evaluate_datasource_sync_health(
        sync_identity_mode="TEAM_REFERENT_USER",
        referent_user_id="claire@orcia.test",
        connector_id="conn-jira",
        owner_org_unit=team_without_morgan,
        iam_accounts=[morgan_active, claire_active],
        active_token_pairs={("claire@orcia.test", "conn-jira")},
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

    def _req(trace: str, broker_svc: object) -> object:
        return SimpleNamespace(
            headers={},
            url=SimpleNamespace(path="/api/v1/auth/passthrough-credentials"),
            state=SimpleNamespace(trace_id=trace),
            app=SimpleNamespace(
                state=SimpleNamespace(auth_service=svc, permission_broker_service=broker_svc)
            ),
        )

    # 1. With permission_broker_service present on app.state
    broker = _RecordingBroker()
    res1 = await store_passthrough_credential(
        payload=payload,
        request=_req("0" * 32, broker),  # type: ignore[arg-type]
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
    res2 = await store_passthrough_credential(
        payload=payload,
        request=_req("1" * 32, None),  # type: ignore[arg-type]
        persona_key="marc",
    )
    assert res2.encrypted_at_rest is True
    assert res2.trace_id == "1" * 32
    assert svc.decrypt_passthrough_credential(marc, res2.id) == CANARY_USER_PAT


def test_github_connector_default_url_auth_mode_and_ssh_key_vault() -> None:
    """Verify GITHUB defaults `https://github.com`, enforces auth modes, and vaults Ed25519 keys."""
    cipher = PassthroughVaultCipher("orcia-unit-test-master-key-github-conn")
    svc = EnterpriseConnectorsGovernanceService(vault_cipher=cipher)

    github = svc.create_connector(
        connector_kind="GITHUB",
        name="GitHub Enterprise Cloud",
        base_url="",
        auth_mode="PERSONAL_ACCESS_TOKEN",
        admin_secret_value=CANARY_ADMIN_SECRET,
    )
    assert github.connector_kind == "GITHUB"
    assert github.base_url == "https://github.com"
    assert github.admin_secret_status.configured is True
    assert CANARY_ADMIN_SECRET not in repr(asdict(github))

    with pytest.raises(ValidationDomainError):
        svc.create_connector(
            connector_kind="GITHUB",
            name="Bad GitHub Auth",
            base_url="",
            auth_mode="SERVICE_SECRET",
        )

    with_key = svc.generate_connector_ssh_key(github.id)
    assert with_key.ssh_public_key and with_key.ssh_public_key.startswith("ssh-ed25519 ")
    assert with_key.ssh_key_fingerprint and with_key.ssh_key_fingerprint.startswith("SHA256:")
    assert "PRIVATE KEY" not in repr(asdict(with_key))

    rec, pat, ssh_pem = svc.resolve_connector_probe_secrets(github.id)
    assert rec.id == github.id and pat == CANARY_ADMIN_SECRET
    assert ssh_pem is not None and "OPENSSH PRIVATE KEY" in ssh_pem
    svc.upsert_user_passthrough_token(
        user_id="morgan@orcia.test",
        connector_id=github.id,
        external_author_login="r",
        secret_value=CANARY_USER_PAT,
    )
    with pytest.raises(ValidationDomainError):
        svc.update_connector(github.id, auth_mode="SERVICE_SECRET")
    assert svc.update_connector(github.id, base_url="").base_url == "https://github.com"
    rebound = svc.update_connector(github.id, base_url="https://github.internal")
    assert rebound.base_url == "https://github.internal"
    rec2, pat2, ssh2 = svc.resolve_connector_probe_secrets(github.id, user_id="morgan@orcia.test")
    assert (
        rec2.base_url == "https://github.internal"
        and pat2 == CANARY_ADMIN_SECRET
        and ssh2 == ssh_pem
    )
    svc2 = EnterpriseConnectorsGovernanceService(vault_cipher=cipher)
    gh_tok = svc2.create_connector(
        connector_kind="GITHUB", name="GH Tok", base_url="", auth_mode="OAUTH2_PASSTHROUGH"
    )
    svc2.upsert_user_passthrough_token(
        user_id="morgan@orcia.test",
        connector_id=gh_tok.id,
        external_author_login="r",
        secret_value=CANARY_USER_PAT,
    )
    svc2.update_connector(gh_tok.id, base_url="https://github.internal")
    assert (
        svc2.resolve_connector_probe_secrets(gh_tok.id, user_id="morgan@orcia.test")[1]
        == CANARY_USER_PAT
    )


def test_crypto_helpers_fingerprint_envelope_auth_mode_and_probe_secrets() -> None:
    cipher = PassthroughVaultCipher("orcia-unit-test-master-key-helpers")
    exp = hmac.new(b"orcia:secret-fp:conn-1", b"sec-a", hashlib.sha256).hexdigest()[:8]
    fp = compute_secret_fingerprint("conn-1", "sec-a")
    assert fp == f"sha256:{exp}"
    assert fp not in {
        compute_secret_fingerprint("conn-2", "sec-a"),
        compute_secret_fingerprint("conn-1", "sec-b"),
    }

    def _pk(oid: str, pt: str, host: str = "github.com") -> str:
        return pack_encrypted_secret(cipher, owner_id=oid, plaintext=pt, scheme="GITHUB", host=host)

    packed = _pk("u1", "p1", host="GitHub.COM")
    got = unpack_encrypted_secret(
        cipher, owner_id="u1", packed=packed, scheme="github", host="github.com"
    )
    assert got == "p1"
    with pytest.raises(ValidationDomainError, match="Malformed encrypted secret envelope."):
        unpack_encrypted_secret(
            cipher, owner_id="u1", packed="bad", scheme="github", host="github.com"
        )
    for kind, raw_u, exp_u in (
        ("GITHUB", None, "https://github.com"),
        ("GITHUB", " ", "https://github.com"),
        ("GITHUB", " https://x ", "https://x"),
        ("GITLAB", None, ""),
        ("GITLAB", " ", ""),
    ):
        assert resolve_connector_base_url(kind, raw_u) == exp_u
    for mode in ("PERSONAL_ACCESS_TOKEN", "SSH_DEPLOY_KEY", "OAUTH2_PASSTHROUGH"):
        validate_connector_auth_mode("GITHUB", mode)
    validate_connector_auth_mode("GITLAB", "OIDC_FEDERATION")
    with pytest.raises(ValidationDomainError) as mode_exc:
        validate_connector_auth_mode("GITHUB", "SERVICE_SECRET", instance="/connectors")
    assert "SERVICE_SECRET" in str(mode_exc.value) and mode_exc.value.instance == "/connectors"
    cid = "1234567890abcdef"  # pragma: allowlist secret
    enc_ssh, kp = pack_connector_ssh_key(cipher, connector_id=cid, base_url="https://GitHub.COM/")
    assert kp.public_key.endswith(" orcia-connector-12345678")
    enc_adm, enc_usr = _pk(f"admin:{cid}", "adm"), _pk("morgan@orcia.test", "usr")

    def _unpack(
        adm: str | None, usr: str | None, uid: str | None, ssh: str | None
    ) -> tuple[str | None, str | None]:
        return unpack_connector_probe_secrets(
            cipher,
            connector_id=cid,
            connector_kind="GITHUB",
            base_url="https://github.com",
            encrypted_admin_secret=adm,
            encrypted_user_token=usr,
            user_id=uid,
            encrypted_ssh_key=ssh,
        )

    assert _unpack(enc_adm, enc_usr, "Morgan@Orcia.Test", enc_ssh) == ("adm", kp.private_key_pem)
    assert _unpack(None, enc_usr, "  Morgan@Orcia.Test ", None) == ("usr", None)
    assert _unpack(None, enc_usr, None, None) == (None, None)
