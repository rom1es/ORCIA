"""Unit tests for IAM passwords, RBAC access guards, and route helpers."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI

from orcia_api.routers._iam_accounts_passwords import (
    enforce_iam_accounts_mutation_access,
    enforce_iam_accounts_read_access,
    enforce_iam_anti_escalation,
    provision_human_temporary_password,
    reset_temporary_password_for_account,
    sync_in_memory_team_memberships,
)
from orcia_api.routers._iam_accounts_routes_helpers import (
    execute_create_iam_account,
    execute_update_iam_account,
    is_pg_sync_enabled,
    refresh_evaluator_org_units_from_pg,
    resolve_trace_id,
    serialize_iam_account,
)
from orcia_api.schemas.iam_accounts import IamAccountCreateRequest, IamAccountPatchRequest
from orcia_core.permissions import OrgUnitNode, build_default_auth_and_org_service
from orcia_core.permissions.errors import (
    ObserverModeReadOnlyError,
    PrivilegeEscalationForbiddenError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
    ValidationDomainError,
)
from orcia_core.permissions.models import UserIdentity
from orcia_kernel.ids import new_uuid7_str


def _make_request(
    app: FastAPI,
    *,
    headers: dict[str, str] | None = None,
    path: str = "/api/v1/settings/iam/accounts",
    trace_id: str | None = "trace-iam-unit",
) -> object:
    return SimpleNamespace(
        headers=headers or {},
        url=SimpleNamespace(path=path),
        state=SimpleNamespace(trace_id=trace_id),
        app=app,
    )


@pytest.mark.parametrize(
    ("headers", "persona_key", "require_write", "expected_exc"),
    [
        ({"x-orcia-access-mode": "READ_ONLY_OBSERVER"}, "karim", True, ObserverModeReadOnlyError),
        ({"x-orcia-access-mode": "READ_ONLY_OBSERVER"}, "karim", False, ScopeAccessDeniedError),
        ({"x-orcia-observer-mode": "true"}, "karim", True, ObserverModeReadOnlyError),
        ({"x-orcia-active-hat": "OBSERVER"}, "karim", False, ScopeAccessDeniedError),
        ({"x-orcia-active-hat": "CONTRIBUTOR"}, "karim", True, ScopeAccessDeniedError),
        ({}, "marc", True, ScopeAccessDeniedError),
    ],
)
def test_enforce_iam_accounts_access_rejects_unauthorized_callers(
    seeded_test_app: FastAPI,
    headers: dict[str, str],
    persona_key: str,
    require_write: bool,
    expected_exc: type[Exception],
) -> None:
    req = _make_request(seeded_test_app, headers=headers)
    with pytest.raises(expected_exc):
        if require_write:
            enforce_iam_accounts_mutation_access(req, persona_key)  # type: ignore[arg-type]
        else:
            enforce_iam_accounts_read_access(req, persona_key)  # type: ignore[arg-type]


def test_enforce_iam_accounts_access_rejects_observer_platform_role(
    seeded_test_app: FastAPI,
) -> None:
    auth_svc = seeded_test_app.state.auth_service
    obs_user = UserIdentity(
        id=new_uuid7_str(),
        email="obs.platform@orcia.io",
        display_name="Observer User",
        auth_mode="LOCAL",
        human_profile_archetype="OBSERVER",
        platform_role="OBSERVER",
        primary_org_unit_id="0192c4e0-0000-7000-8000-000000000101",
    )
    auth_svc.register_user(obs_user)
    tok = auth_svc.jwt_manager.issue_token_pair(
        user_id=obs_user.id,
        email=obs_user.email,
        role=obs_user.platform_role,
        org_unit_id=obs_user.primary_org_unit_id,
        archetype=obs_user.human_profile_archetype,
        auth_mode="LOCAL",
    ).access_token
    req = _make_request(seeded_test_app, headers={"Authorization": f"Bearer {tok}"})
    with pytest.raises(ObserverModeReadOnlyError):
        enforce_iam_accounts_mutation_access(req, None)  # type: ignore[arg-type]
    with pytest.raises(ScopeAccessDeniedError):
        enforce_iam_accounts_read_access(req, None)  # type: ignore[arg-type]


def test_enforce_iam_accounts_access_allows_admin_and_secops(
    seeded_test_app: FastAPI,
) -> None:
    req_admin = _make_request(seeded_test_app, headers={"x-orcia-persona": "karim"})
    admin_user = enforce_iam_accounts_read_access(req_admin, None)  # type: ignore[arg-type]
    assert admin_user.platform_role == "PLATFORM_ADMIN"

    auth_svc = seeded_test_app.state.auth_service
    secops_user = UserIdentity(
        id=new_uuid7_str(),
        email="secops.helper@orcia.io",
        display_name="SecOps User",
        auth_mode="LOCAL",
        human_profile_archetype="SECOPS",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="0192c4e0-0000-7000-8000-000000000101",
        roles=("SECOPS",),
    )
    auth_svc.register_user(secops_user)
    token = auth_svc.jwt_manager.issue_token_pair(
        user_id=secops_user.id,
        email=secops_user.email,
        role=secops_user.platform_role,
        org_unit_id=secops_user.primary_org_unit_id,
        archetype=secops_user.human_profile_archetype,
        auth_mode="LOCAL",
    ).access_token
    req_secops = _make_request(
        seeded_test_app,
        headers={"Authorization": f"Bearer {token}", "x-orcia-active-hat": "SECOPS"},
    )
    resolved = enforce_iam_accounts_mutation_access(req_secops, None)  # type: ignore[arg-type]
    assert resolved.id == secops_user.id


def test_enforce_iam_anti_escalation_rules() -> None:
    admin = UserIdentity(
        id="adm-1",
        email="adm@orcia.io",
        display_name="Admin",
        auth_mode="LOCAL",
        human_profile_archetype="CHIEF_ARCHITECT",
        platform_role="PLATFORM_ADMIN",
        primary_org_unit_id="bu-1",
        roles=("PLATFORM_ADMIN",),
    )
    secops = UserIdentity(
        id="sec-1",
        email="sec@orcia.io",
        display_name="SecOps",
        auth_mode="LOCAL",
        human_profile_archetype="SECOPS",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="bu-1",
        roles=("SECOPS",),
    )

    enforce_iam_anti_escalation(
        admin, existing_roles=("PLATFORM_ADMIN",), next_roles=("CONTRIBUTOR",), is_delete=True
    )
    enforce_iam_anti_escalation(
        secops, existing_roles=("CONTRIBUTOR",), next_roles=("TEAM_LEAD",), is_delete=False
    )
    enforce_iam_anti_escalation(
        secops, existing_roles=("CONTRIBUTOR",), next_roles=None, is_delete=False
    )

    with pytest.raises(PrivilegeEscalationForbiddenError) as exc_del:
        enforce_iam_anti_escalation(
            secops, existing_roles=("PLATFORM_ADMIN",), is_delete=True, instance="/iam"
        )
    assert exc_del.value.error_code == "ERR_PRIVILEGE_ESCALATION_FORBIDDEN"
    assert exc_del.value.detail_code == "ERR_IAM_PLATFORM_ADMIN_ONLY_DELETE"

    with pytest.raises(PrivilegeEscalationForbiddenError) as exc_role:
        enforce_iam_anti_escalation(
            secops,
            existing_roles=("CONTRIBUTOR",),
            next_roles=("PLATFORM_ADMIN",),
            instance="/iam",
        )
    assert exc_role.value.error_code == "ERR_PRIVILEGE_ESCALATION_FORBIDDEN"
    assert exc_role.value.detail_code == "ERR_IAM_PLATFORM_ADMIN_ONLY_ROLE"


def test_sync_in_memory_team_memberships_adds_removes_and_clears() -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    ev = svc.evaluator
    ev.upsert_org_unit(
        OrgUnitNode(
            id="bu-1", slug="bu-core", name="Core BU", unit_type="BU", member_user_ids=("u1",)
        )
    )
    ev.upsert_org_unit(
        OrgUnitNode(
            id="team-1",
            slug="team-alpha",
            name="Alpha",
            unit_type="TEAM",
            parent_id="bu-1",
            member_user_ids=(),
        )
    )
    ev.upsert_org_unit(
        OrgUnitNode(
            id="team-2",
            slug="team-beta",
            name="Beta",
            unit_type="SUB_TEAM",
            parent_id="bu-1",
            member_user_ids=("u1",),
        )
    )

    sync_in_memory_team_memberships(ev, "u1", ("team-alpha",))
    by_id = {u.id: u for u in ev.org_units}
    assert "u1" in by_id["team-1"].member_user_ids
    assert "u1" not in by_id["team-2"].member_user_ids
    assert "u1" in by_id["bu-1"].member_user_ids

    # Idempotent second pass keeps same membership
    sync_in_memory_team_memberships(ev, "u1", ("team-1",))
    assert "u1" in {u.id: u for u in ev.org_units}["team-1"].member_user_ids

    sync_in_memory_team_memberships(ev, "u1", (), remove_all=True)
    for unit in ev.org_units:
        assert "u1" not in unit.member_user_ids


@pytest.mark.asyncio
async def test_iam_route_helpers_create_update_temp_password_and_reset(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    assert is_pg_sync_enabled() is False

    req = _make_request(seeded_test_app, trace_id=None)
    assert resolve_trace_id(req)  # type: ignore[arg-type]

    auth_svc = seeded_test_app.state.auth_service
    iam_svc = seeded_test_app.state.iam_accounts_service
    await refresh_evaluator_org_units_from_pg(auth_svc, None)

    caller = auth_svc.resolve_user(persona_key="karim")

    # 1. Create HUMAN account -> provisions temporary password & serializes response
    human_res = await execute_create_iam_account(
        req,  # type: ignore[arg-type]
        IamAccountCreateRequest(
            principal_id="alice.helper@orcia.io",
            display_name="Alice Helper",
            email="alice.helper@orcia.io",
            account_kind="HUMAN",
            roles=["CONTRIBUTOR"],
            team_ids=[],
        ),
        caller,
        iam_svc,
    )
    assert human_res.temporary_password is not None
    assert len(human_res.temporary_password) == 12
    assert auth_svc.has_user_in_memory(human_res.id) is True

    # 2. Update HUMAN account -> updates fields without temp password
    patched_res = await execute_update_iam_account(
        req,  # type: ignore[arg-type]
        human_res.id,
        IamAccountPatchRequest(
            display_name="Alice Helper Updated",
            roles=["TEAM_LEAD"],
            team_ids=[],
        ),
        caller,
        iam_svc,
    )
    assert patched_res.display_name == "Alice Helper Updated"
    assert patched_res.roles == ["TEAM_LEAD"]
    assert patched_res.temporary_password is None

    # 3. Reset temporary password -> generates new 12-char password
    reset_res = await reset_temporary_password_for_account(
        human_res.id,
        iam_svc,
        auth_svc,
        engine=None,
        trace_id="0" * 32,
    )
    assert reset_res.account_id == human_res.id
    assert len(reset_res.temporary_password) == 12
    assert reset_res.must_change_password is True

    # 4. Create SERVICE_PRINCIPAL -> no temp password, reset rejected
    sp_res = await execute_create_iam_account(
        req,  # type: ignore[arg-type]
        IamAccountCreateRequest(
            principal_id="svc-bot-helper",
            display_name="Bot Helper",
            account_kind="SERVICE_PRINCIPAL",
            roles=["CONTRIBUTOR"],
        ),
        caller,
        iam_svc,
    )
    assert sp_res.temporary_password is None
    with pytest.raises(ValidationDomainError) as exc_sp:
        await reset_temporary_password_for_account(
            sp_res.id, iam_svc, auth_svc, engine=None, trace_id="t"
        )
    assert exc_sp.value.error_code == "ERR_VALIDATION_FAILED"
    assert exc_sp.value.detail_code == "ERR_IAM_TEMP_PW_HUMAN_ONLY"

    with pytest.raises(ResourceNotFoundError):
        await reset_temporary_password_for_account(
            "missing-id", iam_svc, auth_svc, engine=None, trace_id="t"
        )

    broken_iam_svc = SimpleNamespace(
        get_account=lambda _id: (_ for _ in ()).throw(RuntimeError("lookup error"))
    )
    with pytest.raises(ResourceNotFoundError):
        await reset_temporary_password_for_account(
            "missing-id",
            broken_iam_svc,  # type: ignore[arg-type]
            auth_svc,
            engine=None,
            trace_id="t",
        )

    # 5. Direct helper coverage: provision_human_temporary_password & serialize_iam_account
    acc_rec = iam_svc.get_account(human_res.id)
    assert serialize_iam_account(acc_rec).id == human_res.id
    temp_pw = await provision_human_temporary_password(
        account_id=new_uuid7_str(),
        email="direct.prov@orcia.io",
        display_name="Direct Prov",
        roles=(),
        auth_svc=auth_svc,
        engine=None,
    )
    assert len(temp_pw) == 12
