"""Unit & contract coverage for destructive ops, broker channel, org-unit helpers & RBAC."""

from __future__ import annotations

import pytest
import sqlalchemy.exc as sa_exc
from fastapi import Request
from fastapi.testclient import TestClient

from orcia_api.routers import _org_units_helpers as org_helpers
from orcia_api.routers._personal_workspace_sync import (
    ensure_email_personal_workspace_from_pg,
    ensure_user_personal_workspace_from_pg,
)
from orcia_core.kernel import connector_ports
from orcia_core.kernel.connector_ports import AccessRequestChannelPort
from orcia_core.kernel.errors import (
    ResourceNotFoundError as KernelResourceNotFoundError,
)
from orcia_core.kernel.errors import (
    ScopeAccessDeniedError as KernelScopeAccessDeniedError,
)
from orcia_core.kernel.errors import (
    ValidationDomainError as KernelValidationDomainError,
)
from orcia_core.permissions import (
    AttachedWorkspaceRef,
    MatrixPermissionEvaluator,
    OrgUnitCapabilities,
    OrgUnitSummary,
    UserIdentity,
)
from orcia_core.permissions._broker_access_channel import (
    DefaultAccessRequestChannel,
    build_jira_request_url,
    build_prefilled_jira_request_url,
    resolve_active_access_request_channel,
)
from orcia_core.permissions.errors import (
    AdminLockoutPreventedError,
    ObserverModeReadOnlyError,
    OrgUnitStorageSchemaError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
    SecretConfigReadDeniedError,
)
from orcia_core.permissions.hierarchical_rbac import HierarchicalRbacService
from orcia_core.permissions.role_matrix import RolePermissionGrant
from orcia_core.storage.entity_delete_tx import (
    _enforce_pack_ownership_guard,
    delete_entity_guarded_tx,
)

pytestmark = [pytest.mark.unit, pytest.mark.story("34.6a2")]


def _user(
    uid: str,
    role: str = "CONTRIBUTOR",
    *,
    roles: tuple[str, ...] = (),
    archetype: str | None = None,
) -> UserIdentity:
    return UserIdentity(
        id=uid,
        email=f"{uid}@orcia.test",
        display_name=uid,
        auth_mode="LOCAL",
        human_profile_archetype=archetype or "DEV",
        platform_role=role,  # type: ignore[arg-type]
        primary_org_unit_id="org-1",
        roles=roles,
    )


def _make_request(
    seeded_test_app: object,
    *,
    path: str = "/api/v1/org-units",
    headers: dict[str, str] | None = None,
    trace_id: str | None = None,
) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()
    ]
    req = Request({"type": "http", "path": path, "headers": raw_headers, "app": seeded_test_app})
    if trace_id is not None:
        req.state.trace_id = trace_id
    return req


class _CustomAccessChannel(AccessRequestChannelPort):
    @property
    def channel_name(self) -> str:
        return "servicenow"

    def build_access_request_url(
        self,
        template: str,
        *,
        target_uri: str,
        required_role: str,
        approver_team: str,
        requester_email: str,
        step_key: str,
        execution_identity: str,
        locale: str = "fr",
    ) -> str:
        return f"{template}?uri={target_uri}&role={required_role}&step={step_key}"

    def build_access_request_hint(
        self,
        *,
        target_uri: str,
        required_role: str,
        approver_team: str,
        sla_hours: int,
    ) -> str:
        return f"snow://{required_role}/{sla_hours}"


class _AsyncBeginStub:
    async def begin(self) -> None:
        return None


class _BrokenBeginStub:
    def begin(self) -> object:
        raise RuntimeError("db unavailable")


def test_broker_access_channel_urls_locales_and_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    channel = DefaultAccessRequestChannel()
    assert channel.channel_name == "default"
    assert build_jira_request_url is build_prefilled_jira_request_url

    tpl = (
        "https://jira.internal/create?sum={summary}&desc={description}"
        "&u={target_uri}&r={required_role}&t={approver_team}&e={requester_email}&s={step_key}"
    )
    en_url = channel.build_access_request_url(
        tpl,
        target_uri="git://repo/a",
        required_role="MAINTAINER/ADMIN",
        approver_team="sec/ops",
        requester_email="dev/1@orcia.test",
        step_key="step/1",
        execution_identity="agent/reviewer",
        locale="en",
    )
    assert "git%3A%2F%2Frepo%2Fa" in en_url
    assert "&r=MAINTAINER%2FADMIN&t=sec%2Fops&e=dev%2F1%40orcia.test&s=step%2F1" in en_url
    assert "agent%2Freviewer" in en_url and "sum=" in en_url and "Access" in en_url
    assert "{summary}" not in en_url and "{description}" not in en_url

    fr_fallback = channel.build_access_request_url(
        "https://jira.internal/create",
        target_uri="git://repo/b",
        required_role="READER",
        approver_team="iam/team",
        requester_email="u/1@orcia.test",
        step_key="s/2",
        execution_identity="u/exec",
        locale="de",  # type: ignore[arg-type]
    )
    assert fr_fallback.startswith("https://jira.internal/create?summary=")
    assert "&description=" in fr_fallback and "u%2Fexec" in fr_fallback and "Demande" in fr_fallback

    with_qs = channel.build_access_request_url(
        "https://jira.internal/create?pid=42",
        target_uri="git://repo/c",
        required_role="READER",
        approver_team="iam",
        requester_email="u@orcia.test",
        step_key="s3",
        execution_identity="u@orcia.test",
    )
    assert with_qs.startswith("https://jira.internal/create?pid=42&summary=")

    hint = channel.build_access_request_hint(
        target_uri="git://repo/c", required_role="OWNER/1", approver_team="team/a", sla_hours=12
    )
    assert (
        hint == "orcia://iam/OWNER%2F1?target=git%3A%2F%2Frepo%2Fc&approver=team%2Fa&sla_hours=12"
    )

    monkeypatch.setattr(connector_ports, "_ACCESS_REQUEST_CHANNEL", None)
    assert isinstance(resolve_active_access_request_channel(), DefaultAccessRequestChannel)
    built_default = build_prefilled_jira_request_url(
        "https://jira.internal/form",
        target_uri="git://repo/d",
        required_role="READER",
        approver_team="sec",
        requester_email="u@orcia.test",
        step_key="s4",
        execution_identity="u@orcia.test",
    )
    assert built_default.startswith("https://jira.internal/form?summary=")

    custom = _CustomAccessChannel()
    monkeypatch.setattr(connector_ports, "_ACCESS_REQUEST_CHANNEL", custom)
    assert resolve_active_access_request_channel() is custom
    assert (
        build_prefilled_jira_request_url(
            "https://snow.internal",
            target_uri="git://x",
            required_role="DEV",
            approver_team="t",
            requester_email="a@b.c",
            step_key="k1",
            execution_identity="a@b.c",
        )
        == "https://snow.internal?uri=git://x&role=DEV&step=k1"
    )


def test_hierarchical_rbac_grants_conditions_revocation_and_lockout() -> None:
    admin_1 = "0195f000-0000-7000-8000-000000000201"
    admin_2 = "0195f000-0000-7000-8000-000000000206"
    admin_user = _user(admin_1, "PLATFORM_ADMIN")
    secops_user = _user("sec-1", "CONTRIBUTOR", archetype="SECOPS")
    obs_user = _user("obs-1", "OBSERVER")
    contrib = _user("dev-1", "CONTRIBUTOR")

    g_org = RolePermissionGrant(
        id="g-org",
        subject_type="ROLE",
        subject_id="CONTRIBUTOR",
        scope_path="org/bu-1",
        verb="read",
        effect="ALLOW",
    )
    g_ws_exec = RolePermissionGrant(
        id="g-exec",
        subject_type="USER",
        subject_id="dev-1",
        scope_path="org/bu-1/ws-1",
        verb="execute",
        effect="ALLOW",
        resource_kind="WORKFLOW",
        conditions={"env": "staging"},
    )
    g_ws_deny_wf = RolePermissionGrant(
        id="g-deny-wf",
        subject_type="ROLE",
        subject_id="SECOPS",
        scope_path="org/bu-1/ws-1",
        verb="delete",
        effect="DENY",
        resource_kind="WORKFLOW",
    )
    g_block_wf = RolePermissionGrant(
        id="g-blk-wf",
        subject_type="USER",
        subject_id="dev-1",
        scope_path="org/bu-1/ws-1",
        verb="read",
        effect="INHERITANCE_BLOCK",
        inheritance_block=True,
        resource_kind="WORKFLOW",
    )
    g_other = RolePermissionGrant(
        id="g-other",
        subject_type="USER",
        subject_id="dev-1",
        scope_path="org/bu-2",
        verb="read",
        effect="ALLOW",
    )
    svc = HierarchicalRbacService(
        initial_grants=(g_org, g_ws_exec, g_ws_deny_wf, g_block_wf, g_other),
        active_platform_admin_ids={admin_1, admin_2},
        active_auth_methods={"OIDC", "LOCAL"},
    )

    assert len(svc.list_grants()) == 5
    scoped = svc.list_grants("org/bu-1/ws-1")
    assert {g.id for g in scoped} == {"g-org", "g-exec", "g-deny-wf", "g-blk-wf"}
    req_evt = svc.request_access(contrib, scope_path="org/bu-1/ws-1", justification=" need ")
    assert req_evt.event_type == "AccessRequested" and req_evt in svc.outbox_events

    # _matches_conditions env check + resource_kind isolation on INHERITANCE_BLOCK & admin DENY
    assert svc.resolve_effective_verbs(
        user=contrib,
        roles=("TEAM_LEAD",),
        scope_path="org/bu-1/ws-1",
        context={"resource_kind": "WORKFLOW", "env": "staging"},
    ) == {"execute"}
    assert (
        svc.resolve_effective_verbs(
            user=contrib,
            scope_path="org/bu-1/ws-1",
            context={"resource_kind": "WORKFLOW", "env": "prod"},
        )
        == set()
    )
    assert svc.resolve_effective_verbs(
        user=contrib,
        scope_path="org/bu-1/ws-1",
        context={"resource_kind": "AGENT", "env": "staging"},
    ) == {"read"}
    assert "delete" not in svc.resolve_effective_verbs(
        user=secops_user, scope_path="org/bu-1/ws-1", context={"resource_kind": "WORKFLOW"}
    )
    assert "delete" in svc.resolve_effective_verbs(
        user=secops_user, scope_path="org/bu-1/ws-1", context={"resource_kind": "AGENT"}
    )

    # Hidden scope toggle + require_secret_read / require_execute branches
    svc.set_scope_hidden_when_unauthorized("org/bu-1/ws-1", True)
    with pytest.raises(ResourceNotFoundError):
        svc.evaluate_resource_access(
            user=contrib,
            scope_path="org/bu-1/ws-1",
            context={"resource_kind": "WORKFLOW", "env": "prod"},
        )
    svc.set_scope_hidden_when_unauthorized("org/bu-1/ws-1", False)
    locked = svc.evaluate_resource_access(
        user=contrib,
        scope_path="org/bu-1/ws-1",
        context={"resource_kind": "WORKFLOW", "env": "prod"},
    )
    assert locked.locked is True
    with pytest.raises(SecretConfigReadDeniedError):
        svc.evaluate_resource_access(
            user=contrib,
            scope_path="org/bu-1/ws-1",
            context={"resource_kind": "WORKFLOW", "env": "staging"},
            require_secret_read=True,
        )
    with pytest.raises(ScopeAccessDeniedError):
        svc.evaluate_resource_access(
            user=contrib,
            scope_path="org/bu-1/ws-1",
            context={"resource_kind": "WORKFLOW", "env": "prod"},
            require_execute=True,
        )

    # Default constructor admins & auth methods + boundary conditions
    default_svc = HierarchicalRbacService()
    default_svc.remove_platform_admin(admin_user, admin_1, instance="/adm")
    with pytest.raises(AdminLockoutPreventedError) as err_adm:
        default_svc.remove_platform_admin(admin_user, admin_2, instance="/adm")
    assert err_adm.value.instance == "/adm"
    default_svc.disable_auth_method(admin_user, "local", instance="/auth")
    with pytest.raises(AdminLockoutPreventedError) as err_auth:
        default_svc.disable_auth_method(admin_user, "oidc", instance="/auth")
    assert err_auth.value.instance == "/auth"

    tok_grant = RolePermissionGrant(
        id="g-tok",
        subject_type="USER",
        subject_id="dev-1",
        scope_path="org/bu-1",
        verb="execute",
        effect="ALLOW",
        conditions={"allowed_environments": ["staging"], "max_tokens_per_run": 100},
    )
    default_svc.replace_grants((tok_grant,))
    assert default_svc.resolve_effective_verbs(
        user=contrib,
        scope_path="org/bu-1",
        context={"env": "staging", "requested_tokens": 100},
    ) == {"execute"}
    assert (
        default_svc.resolve_effective_verbs(
            user=contrib,
            scope_path="org/bu-1",
            context={"env": "staging", "requested_tokens": 101},
        )
        == set()
    )
    assert (
        default_svc.resolve_effective_verbs(
            user=contrib,
            scope_path="org/bu-1",
            context={"env": "prod", "requested_tokens": 50},
        )
        == set()
    )

    # revoke_grant, revoke_subject_immediately, remove_platform_admin, disable_auth_method
    with pytest.raises(ObserverModeReadOnlyError) as err_obs:
        svc.revoke_grant(obs_user, "g-exec", instance="/g")
    assert err_obs.value.instance == "/g"
    with pytest.raises(ResourceNotFoundError) as err_nf:
        svc.revoke_grant(admin_user, "missing-grant", instance="/g")
    assert err_nf.value.instance == "/g"
    revoked = svc.revoke_grant(admin_user, "g-other", workspace_id="ws-1")
    assert revoked.id == "g-other"
    assert svc.outbox_events[-1].event_type == "PermissionRevoked"
    assert svc.outbox_events[-1].workspace_id == "ws-1"

    with pytest.raises(ObserverModeReadOnlyError):
        svc.revoke_subject_immediately(obs_user, "dev-1")
    svc.revoke_subject_immediately(admin_user, "dev-1")
    assert svc.resolve_effective_verbs(user=contrib, scope_path="org/bu-1/ws-1") == set()

    with pytest.raises(ScopeAccessDeniedError) as err_ra:
        svc.remove_platform_admin(contrib, admin_2, instance="/ra")
    assert err_ra.value.instance == "/ra"
    svc.remove_platform_admin(admin_user, admin_2)
    with pytest.raises(AdminLockoutPreventedError):
        svc.remove_platform_admin(admin_user, admin_1)
    with pytest.raises(AdminLockoutPreventedError):
        svc.revoke_subject_immediately(admin_user, admin_1)

    single_admin_grant = RolePermissionGrant(
        id="g-adm-del",
        subject_type="USER",
        subject_id=admin_1,
        scope_path="org",
        verb="delete",
        effect="ALLOW",
    )
    svc.replace_grants((single_admin_grant,))
    with pytest.raises(AdminLockoutPreventedError) as err_lk:
        svc.revoke_grant(admin_user, "g-adm-del", instance="/lk")
    assert err_lk.value.instance == "/lk"

    with pytest.raises(ScopeAccessDeniedError) as err_da:
        svc.disable_auth_method(contrib, "LOCAL", instance="/da")
    assert err_da.value.instance == "/da"
    svc.disable_auth_method(admin_user, "local")
    with pytest.raises(AdminLockoutPreventedError):
        svc.disable_auth_method(admin_user, "OIDC")


def test_org_units_helpers_serialization_filtering_access_and_error_classification(
    seeded_test_app: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    req_traced = _make_request(seeded_test_app, trace_id="trace-xyz")
    assert org_helpers.resolve_trace_id(req_traced) == "trace-xyz"
    assert isinstance(org_helpers.resolve_trace_id(_make_request(seeded_test_app)), str)

    bu = OrgUnitSummary(
        id="bu-1",
        slug="bu-alpha",
        name="Équipe Alpha",
        kind="BU",
        parent_id=None,
        billing_enabled=True,
        lead_user_id="u-1",
        member_user_ids=("u-1",),
        attached_workspaces_count=1,
        attached_workspaces=(AttachedWorkspaceRef(id="ws-1", slug="ws-1", name="WS 1"),),
    )
    team = OrgUnitSummary(
        id="tm-1",
        slug="team-beta",
        name="Team Beta",
        kind="TEAM",
        parent_id="bu-1",
        billing_enabled=False,
        lead_user_id=None,
    )
    bu_dto = org_helpers.serialize_org_unit_summary(bu)
    team_dto = org_helpers.serialize_org_unit_summary(team)
    assert bu_dto.can_create_child is True and bu_dto.can_manage_ontology_leads is True
    assert team_dto.can_manage_members is True and team_dto.can_create_child is False
    custom_dto = org_helpers.serialize_org_unit_summary(
        team,
        OrgUnitCapabilities(
            can_edit=False,
            can_create_child=False,
            can_delete=False,
            can_manage_members=True,
            can_manage_ontology_leads=False,
            can_invite_users=False,
        ),
    )
    assert custom_dto.can_edit is False and custom_dto.can_invite_users is False

    ev = MatrixPermissionEvaluator(org_units=(), workspaces=())
    org_helpers.sync_evaluator_from_summaries(ev, [bu, team])
    assert ev.get_org_unit("bu-1") is not None

    assert org_helpers.normalize_text_search("  Équipe Démo ") == "equipe demo"
    filtered = org_helpers.filter_org_unit_summaries_in_memory(
        [bu, team], q="equipe", kind="BU", limit=1
    )
    assert [s.id for s in filtered] == ["bu-1"]
    assert len(org_helpers.filter_org_unit_summaries_in_memory([bu, team], q="  ")) == 2

    # Mutation access guards
    for hdrs in (
        {"x-orcia-access-mode": "READ_ONLY_OBSERVER"},
        {"x-orcia-observer-mode": "true"},
        {"x-orcia-active-hat": "OBSERVER"},
    ):
        with pytest.raises(ObserverModeReadOnlyError):
            org_helpers.enforce_org_unit_mutation_access(
                _make_request(seeded_test_app, headers=hdrs), None
            )
    with pytest.raises(ScopeAccessDeniedError):
        org_helpers.enforce_org_unit_mutation_access(
            _make_request(seeded_test_app, headers={"x-orcia-active-hat": "CONTRIBUTOR"}), None
        )
    monkeypatch.setattr(
        org_helpers,
        "resolve_request_user",
        lambda _r, persona_key=None: _user("dev", "CONTRIBUTOR"),
    )
    with pytest.raises(ScopeAccessDeniedError):
        org_helpers.enforce_org_unit_mutation_access(
            _make_request(seeded_test_app, headers={"x-orcia-persona": "dev"}), None
        )
    monkeypatch.setattr(
        org_helpers, "resolve_request_user", lambda _r, persona_key=None: _user("obs", "OBSERVER")
    )
    with pytest.raises(ObserverModeReadOnlyError):
        org_helpers.enforce_org_unit_mutation_access(
            _make_request(seeded_test_app), persona_key="observer"
        )
    monkeypatch.setattr(
        org_helpers,
        "resolve_request_user",
        lambda _r, persona_key=None: _user("adm", "PLATFORM_ADMIN"),
    )
    org_helpers.enforce_org_unit_mutation_access(
        _make_request(seeded_test_app, headers={"x-orcia-active-hat": "BU_LEAD"}), None
    )
    assert isinstance(org_helpers.pg_sync_enabled(), bool)

    # Error classification
    class UndefinedColumnError(Exception):
        pass

    class PgCodeErr(Exception):
        def __init__(self, pgcode: str) -> None:
            super().__init__("pg")
            self.pgcode = pgcode

    assert org_helpers.is_pg_connectivity_error(TimeoutError("t")) is True
    assert org_helpers.is_pg_connectivity_error(UndefinedColumnError("col")) is False
    assert org_helpers.is_pg_connectivity_error(PgCodeErr("42P01")) is False
    assert org_helpers.is_pg_connectivity_error(RuntimeError("connection refused")) is True
    wrapped = RuntimeError("outer")
    wrapped.__cause__ = ConnectionResetError("reset")
    assert org_helpers.is_pg_connectivity_error(wrapped) is True
    assert (
        org_helpers.is_pg_connectivity_error(
            sa_exc.OperationalError("SELECT 1", {}, Exception("connection closed"))
        )
        is True
    )
    assert (
        org_helpers.is_pg_connectivity_error(
            sa_exc.InterfaceError("SELECT 1", {}, Exception("codec mismatch"))
        )
        is False
    )

    with pytest.raises(ScopeAccessDeniedError):
        org_helpers.classify_and_handle_pg_error(ScopeAccessDeniedError(), "update")
    org_helpers.classify_and_handle_pg_error(ConnectionError("down"), "list")
    with pytest.raises(OrgUnitStorageSchemaError):
        org_helpers.classify_and_handle_pg_error(ValueError("bad schema"), "create")


async def test_delete_routes_entity_tx_and_personal_sync_unit_guards(
    seeded_test_app: object,
) -> None:
    with TestClient(seeded_test_app) as client:  # type: ignore[arg-type]
        r_wf = client.delete("/api/v1/workflows/v2/wf-missing")
        r_vsm = client.delete("/api/v1/vsm/vsm-missing")
        assert r_wf.status_code == 404
        assert r_vsm.status_code == 404

    with pytest.raises(KernelValidationDomainError) as err_et:
        await delete_entity_guarded_tx(  # type: ignore[arg-type]
            object(), entity_type="UNKNOWN_KIND", entity_id_or_key="x", instance="/x"
        )
    assert err_et.value.instance == "/x" and "Unsupported" in str(err_et.value.detail_override)
    with pytest.raises(KernelResourceNotFoundError) as err_empty:
        await delete_entity_guarded_tx(  # type: ignore[arg-type]
            object(), entity_type="workflow_v2", entity_id_or_key="   ", instance="/x"
        )
    assert err_empty.value.instance == "/x" and "WORKFLOW_V2" in str(
        err_empty.value.detail_override
    )
    await _enforce_pack_ownership_guard("WORKFLOW_V2", {"bid": None}, instance="/x")
    await _enforce_pack_ownership_guard(
        "DNA_MECHANISM",
        {"bid": "b1", "bundle_kind": "CUSTOM", "bundle_status": "DRAFT"},
        instance="/x",
    )
    for bad_row in (
        {"bid": "b1", "bundle_kind": "IMPORTED", "bundle_status": "PUBLISHED"},
        {"bid": "b1", "bundle_kind": "CUSTOM", "bundle_status": "PUBLISHED"},
        {"bid": "b1", "bundle_kind": "IMPORTED", "bundle_status": "DRAFT"},
    ):
        with pytest.raises(KernelScopeAccessDeniedError) as err_own:
            await _enforce_pack_ownership_guard("DNA_MECHANISM", bad_row, instance="/x")
        assert err_own.value.instance == "/x" and "cannot be deleted" in str(
            err_own.value.detail_override
        )

    uid_user = _user("0195f000-0000-7000-8000-000000000299")
    bad_uid_user = _user("not-a-uuid")
    assert await ensure_user_personal_workspace_from_pg(None, uid_user) is None
    assert await ensure_user_personal_workspace_from_pg(object(), bad_uid_user) is None  # type: ignore[arg-type]
    assert (
        await ensure_user_personal_workspace_from_pg(_AsyncBeginStub(), uid_user) is None  # type: ignore[arg-type]
    )
    assert (
        await ensure_user_personal_workspace_from_pg(_BrokenBeginStub(), uid_user) is None  # type: ignore[arg-type]
    )

    assert (
        await ensure_email_personal_workspace_from_pg(None, email="a@orcia.test", display_name="A")
        is None
    )
    assert (
        await ensure_email_personal_workspace_from_pg(
            object(),
            email="   ",
            display_name="A",  # type: ignore[arg-type]
        )
        is None
    )
    assert (
        await ensure_email_personal_workspace_from_pg(
            _AsyncBeginStub(),
            email="a@orcia.test",
            display_name="A",  # type: ignore[arg-type]
        )
        is None
    )
    assert (
        await ensure_email_personal_workspace_from_pg(
            _BrokenBeginStub(),
            email="a@orcia.test",
            display_name="A",  # type: ignore[arg-type]
        )
        is None
    )
