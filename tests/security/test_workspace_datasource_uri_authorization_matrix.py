"""Canonical Security Matrix: Workspace Datasource URI Authorization & Precedence (REQ-10/11)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import pytest
from pydantic import ValidationError

from orcia_api.dependencies._assistant_guards import (
    filter_allowed_source_uris_with_evaluator,
    prepare_server_source_uri_authorizer,
)
from orcia_api.dependencies._source_uri_canonicalizer import (
    canonicalize_source_uri,
    canonicalize_workspace_datasource_prefixes,
    is_confidential_uri,
    matches_workspace_datasource_prefix,
)
from orcia_api.schemas.assistant_governance_and_three_speed import AssistantTurnCreateRequest
from orcia_core.orchestration.assistant_evidence_table import build_server_evidence_table_for_turn
from orcia_core.permissions.broker import PermissionBrokerPolicy, PermissionBrokerService
from orcia_core.permissions.evaluator import MatrixPermissionEvaluator
from orcia_core.permissions.models import (
    CatalogAclEntry,
    OrgUnitNode,
    PlatformRole,
    UserIdentity,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
)
from orcia_core.rag.models import HybridRagHit

pytestmark = [pytest.mark.security, pytest.mark.story("3")]

_OU_ID = "0192c4e0-0000-7000-8000-000000000101"
_WS_ORCIA = "0192c4e0-0000-7000-8000-000000000210"
_WS_OTHER = "0192c4e0-0000-7000-8000-000000000211"
_WS_SECRET = "0192c4e0-0000-7000-8000-000000000212"
_USER_ID = "0192c4e0-0000-7000-8000-000000000010"
_OUTSIDER_ID = "0192c4e0-0000-7000-8000-000000000019"
_BASE_GIT = "https://github.com/romles/ORCIA.git"


def _make_user(
    uid: str = _USER_ID,
    *,
    platform_role: PlatformRole = "CONTRIBUTOR",
    roles: tuple[str, ...] = ("CONTRIBUTOR",),
    org_unit_id: str = _OU_ID,
) -> UserIdentity:
    return UserIdentity(
        id=uid,
        email=f"{uid}@orcia.local",
        display_name="Security User",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role=platform_role,
        primary_org_unit_id=org_unit_id,
        roles=roles,
    )


def _make_evaluator(*, observer_membership: bool = False) -> MatrixPermissionEvaluator:
    ev = MatrixPermissionEvaluator(org_units=(), workspaces=())
    ev.upsert_org_unit(
        OrgUnitNode(
            id=_OU_ID,
            slug="bu-orcia",
            name="BU ORCIA",
            unit_type="BU",
            member_user_ids=(_USER_ID,),
        )
    )
    ev.upsert_workspace(
        WorkspaceEntity(
            id=_WS_ORCIA,
            slug="ws-orcia",
            name="ORCIA",
            owner_org_unit_id=_OU_ID,
            visibility_mode="STANDARD",
        )
    )
    ev.upsert_workspace(
        WorkspaceEntity(
            id=_WS_OTHER,
            slug="ws-other",
            name="Other",
            owner_org_unit_id=_OU_ID,
            visibility_mode="STANDARD",
        )
    )
    ev.upsert_workspace(
        WorkspaceEntity(
            id=_WS_SECRET,
            slug="ws-secret",
            name="Secret",
            owner_org_unit_id=_OU_ID,
            visibility_mode="CONFIDENTIAL_RESTRICTED",
        )
    )
    if observer_membership:
        ev.upsert_membership(
            WorkspaceMembershipEntity(
                id="mem-obs-1",
                workspace_id=_WS_ORCIA,
                role="OBSERVER",
                access_mode="READ_ONLY_OBSERVER",
                user_id=_USER_ID,
            )
        )
    return ev


def _make_broker() -> PermissionBrokerService:
    pol = PermissionBrokerPolicy(
        id="pol-jira-sec",
        policy_key="jira-sec",
        uri_pattern="jira://SEC*",
        connector_scheme="jira",
        required_role="ARCHITECT",
        approver_team="SecOps",
        request_url_template="https://access.orcia.local/req?u={target_uri}",
        sla_hours=24,
        procedure_markdown="Broker test policy",
    )
    return PermissionBrokerService(policies=(pol,))


def _rag_hit(uri: str, content: str = "README content") -> HybridRagHit:
    return HybridRagHit(
        chunk_key=f"chk-{abs(hash(uri))}",
        parent_chunk_key="par-1",
        document_key="doc-1",
        datasource_alias="orcia-repo",
        source_uri=uri,
        revision_tag="main",
        contextual_header="[orcia-repo | README.md]",
        injected_content=content,
        bm25_rank=1,
        vector_rank=0,
        rrf_score=0.016,
        is_stale=False,
    )


@pytest.mark.parametrize(
    ("raw_uri", "expected"),
    [
        ("https://github.com/romles/ORCIA.git", "https://github.com/romles/ORCIA"),
        ("https://github.com/romles/ORCIA/", "https://github.com/romles/ORCIA"),
        ("https://github.com/romles/ORCIA.git/", "https://github.com/romles/ORCIA"),
        (
            "HTTPS://GITHUB.COM:443/romles/ORCIA/blob/abc123/README.md",
            "https://github.com/romles/ORCIA/blob/abc123/README.md",
        ),
        ("http://EXAMPLE.COM:80/docs/", "http://example.com/docs"),
        ("ssh://GIT.INTERNAL:22/team/repo.git", "ssh://git.internal/team/repo"),
        ("https://[::1]:8443/org/repo.git", "https://[::1]:8443/org/repo"),
        ("https://github.com/.git", "https://github.com/.git"),
        ("https://github.com/", "https://github.com"),
    ],
)
def test_canonicalize_source_uri_normalizes_valid_uris(raw_uri: str, expected: str) -> None:
    """REQ-10: Canonicalize scheme, host, default port, trailing slash, and non-/.git suffix."""
    assert canonicalize_source_uri(raw_uri) == expected


@pytest.mark.parametrize(
    "bad_uri",
    [
        "",
        "   ",
        "confidential://vault/secret",
        "CONFIDENTIAL://vault/secret",
        "https://user:pass@github.com/romles/ORCIA/README.md",  # pragma: allowlist secret
        "https://user@github.com/romles/ORCIA/README.md",
        "https://github.com/romles/ORCIA/README.md?next=evil",
        "https://github.com/romles/ORCIA/README.md?",
        "https://github.com/romles/ORCIA/README.md#frag",
        "https://github.com/romles/ORCIA/README.md#",
        "https://github.com/romles/ORCIA/../secret",
        "https://github.com/romles/ORCIA/%2e%2e/secret",
        "https://github.com/romles/ORCIA/%252e%252e/secret",
        "https://github.com/romles/ORCIA/..\\secret",
        "https://github.com/romles/ORCIA/%5c..%5csecret",
        "https://github.com/romles/ORCIA/README.md\x00",
        "https://github.com/romles/ORCIA/README.md\r\n",
        "https://github.com:abc/romles/ORCIA",
        "https://github.com:99999/romles/ORCIA",
        "/relative/path/only",
    ],
)
def test_canonicalize_source_uri_rejects_smuggling_and_traversal(bad_uri: str) -> None:
    """REQ-10: Reject traversal, backslashes, userinfo, queries, fragments, and bad ports."""
    assert canonicalize_source_uri(bad_uri) is None
    assert (
        matches_workspace_datasource_prefix(bad_uri, ("https://github.com/romles/ORCIA",)) is False
    )


def test_is_confidential_uri_and_prefix_dedup() -> None:
    assert is_confidential_uri("confidential://a/b") is True
    assert is_confidential_uri("  CONFIDENTIAL://a/b  ") is True
    assert is_confidential_uri("https://github.com/romles/ORCIA") is False
    assert canonicalize_workspace_datasource_prefixes(
        [_BASE_GIT, "HTTPS://GITHUB.COM:443/romles/ORCIA/", "invalid"]
    ) == ("https://github.com/romles/ORCIA",)


@pytest.mark.parametrize(
    ("candidate_uri", "should_allow"),
    [
        ("https://github.com/romles/ORCIA", True),
        ("https://github.com/romles/ORCIA.git", True),
        ("https://github.com/romles/ORCIA/", True),
        ("HTTPS://GITHUB.COM:443/romles/ORCIA/blob/deadbeef/README.md", True),
        ("https://github.com/romles/ORCIA/docs/arch.md", True),
        ("https://github.com/romles/ORCIA-evil/README.md", False),
        ("https://github.com/romles/ORCIA/../secret", False),
        ("https://github.com/romles/ORCIA/%2e%2e/secret", False),
        ("https://github.com/romles/ORCIA/%252e%252e/secret", False),
        ("https://github.com/romles/ORCIA/..\\secret", False),
        ("https://user:pass@github.com/romles/ORCIA/README.md", False),  # pragma: allowlist secret
        ("https://github.com/romles/ORCIA/README.md?next=evil", False),
        ("https://github.com/romles/ORCIA/README.md#frag", False),
        ("http://github.com/romles/ORCIA/README.md", False),
        ("https://github.com:8443/romles/ORCIA/README.md", False),
        ("https://github.com/other/repo/README.md", False),
    ],
)
def test_workspace_datasource_prefix_allow_and_smuggling_deny_matrix(
    candidate_uri: str,
    should_allow: bool,
) -> None:
    """REQ-10: Exact base and bounded `/...` subpaths allowed; confusion/smuggling denied."""
    ev = _make_evaluator()
    user = _make_user()
    res = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        user,
        workspace_id=_WS_ORCIA,
        candidate_uris=(candidate_uri,),
        workspace_datasource_uris=(_BASE_GIT,),
    )
    if should_allow:
        assert res == frozenset({candidate_uri})
        table = build_server_evidence_table_for_turn(
            rag_hits=(_rag_hit(candidate_uri),),
            context_slices=(),
            ontology_concepts=(),
            ontology_axioms=(),
            allowed_source_uris=res,
        )
        assert [s.uri for s in table.evidence_table.sources] == [candidate_uri]
    else:
        assert res == frozenset()


def test_unknown_workspace_fails_closed_for_datasource_prefixes() -> None:
    """INV-4: Unknown workspace never receives datasource prefix authorization."""
    ev = _make_evaluator()
    user = _make_user()
    cand = "https://github.com/romles/ORCIA/blob/sha1/README.md"
    assert (
        filter_allowed_source_uris_with_evaluator(
            ev,
            _make_broker(),
            user,
            workspace_id="ws-does-not-exist",
            candidate_uris=(cand,),
            workspace_datasource_uris=(_BASE_GIT,),
        )
        == frozenset()
    )


@pytest.mark.parametrize(
    "acl_uri",
    [
        "HTTPS://GITHUB.COM:443/romles/ORCIA/blob/sha1/README.md",
        "https://github.com/romles/ORCIA/blob/sha1/README.md",
        _BASE_GIT,
        "https://github.com/romles/ORCIA",
        "https://github.com/romles/ORCIA/",
    ],
)
def test_catalog_acl_deny_overrides_datasource_prefix_match(acl_uri: str) -> None:
    """REQ-11: Explicit Catalog ACL deny on exact, canonical, or base URI wins over prefix."""
    ev = _make_evaluator()
    user = _make_user()
    cand = "HTTPS://GITHUB.COM:443/romles/ORCIA/blob/sha1/README.md"
    ev.upsert_catalog_acl(
        CatalogAclEntry(
            id="acl-deny-1",
            resource_id="res-deny-1",
            resource_uri=acl_uri,
            title="Restricted Repo",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=_OU_ID,
            owner_workspace_id=_WS_ORCIA,
            can_discover=True,
            can_execute=False,
            can_read_source=False,
        )
    )
    allowed = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        user,
        workspace_id=_WS_ORCIA,
        candidate_uris=(cand,),
        workspace_datasource_uris=(_BASE_GIT,),
    )
    assert allowed == frozenset()
    table = build_server_evidence_table_for_turn(
        rag_hits=(_rag_hit(cand, content="SECRET_SNIPPET_NEVER_LEAK"),),
        context_slices=(),
        ontology_concepts=(),
        ontology_axioms=(),
        allowed_source_uris=allowed,
    )
    assert table.evidence_table.sources == ()
    assert "SECRET_SNIPPET_NEVER_LEAK" not in table.layer4_markdown


def test_overlapping_exact_allow_and_base_deny_acls_deny_wins() -> None:
    """REQ-11: Base repo ACL deny overrides permissive exact-URI ACL entry."""
    ev = _make_evaluator()
    user = _make_user()
    cand = "https://github.com/romles/ORCIA/blob/sha1/README.md"
    ev.upsert_catalog_acl(
        CatalogAclEntry(
            id="acl-allow-exact",
            resource_id="res-allow-exact",
            resource_uri=cand,
            title="Allowed Exact File",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=_OU_ID,
            owner_workspace_id=_WS_ORCIA,
            can_discover=True,
            can_execute=True,
            can_read_source=True,
        )
    )
    ev.upsert_catalog_acl(
        CatalogAclEntry(
            id="acl-deny-base",
            resource_id="res-deny-base",
            resource_uri=_BASE_GIT,
            title="Denied Base Repo",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=_OU_ID,
            owner_workspace_id=_WS_ORCIA,
            can_discover=True,
            can_execute=False,
            can_read_source=False,
        )
    )
    assert (
        filter_allowed_source_uris_with_evaluator(
            ev,
            _make_broker(),
            user,
            workspace_id=_WS_ORCIA,
            candidate_uris=(cand,),
            workspace_datasource_uris=(_BASE_GIT,),
        )
        == frozenset()
    )


def test_catalog_acl_domain_error_denies_despite_datasource_prefix() -> None:
    """REQ-11: OrciaDomainError during Catalog ACL evaluation denies URI fail-closed."""
    from orcia_core.orchestration.errors import ScopeAccessDeniedError

    class _ErrEvaluator(MatrixPermissionEvaluator):
        def evaluate_catalog_resource(self, *_a: Any, **_kw: Any) -> Any:
            raise ScopeAccessDeniedError(instance="/test")

    ev = _ErrEvaluator(org_units=(), workspaces=())
    ev.upsert_org_unit(
        OrgUnitNode(
            id=_OU_ID, slug="bu-orcia", name="BU ORCIA", unit_type="BU", member_user_ids=(_USER_ID,)
        )
    )
    ev.upsert_workspace(
        WorkspaceEntity(id=_WS_ORCIA, slug="ws-orcia", name="ORCIA", owner_org_unit_id=_OU_ID)
    )
    ev.upsert_catalog_acl(
        CatalogAclEntry(
            id="acl-err",
            resource_id="res-err",
            resource_uri=_BASE_GIT,
            title="Err Repo",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=_OU_ID,
            owner_workspace_id=_WS_ORCIA,
            can_discover=True,
            can_execute=False,
            can_read_source=True,
        )
    )
    cand = "https://github.com/romles/ORCIA/blob/sha1/README.md"
    assert (
        filter_allowed_source_uris_with_evaluator(
            ev,
            None,
            _make_user(),
            workspace_id=_WS_ORCIA,
            candidate_uris=(cand,),
            workspace_datasource_uris=(_BASE_GIT,),
        )
        == frozenset()
    )


def test_confidential_scheme_and_restricted_workspace_precedence() -> None:
    """REQ-11: confidential:// and CONFIDENTIAL_RESTRICTED deny over datasource prefix."""
    ev = _make_evaluator()
    member = _make_user(_USER_ID)
    outsider = _make_user(_OUTSIDER_ID, org_unit_id="ou-other")
    bb_uri = f"orcia://blackboard/{_WS_ORCIA}/step_1"
    repo_uri = "https://github.com/romles/ORCIA/blob/sha1/README.md"

    res_conf = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        member,
        workspace_id=_WS_ORCIA,
        candidate_uris=("confidential://vault/key", "CONFIDENTIAL://vault/key", repo_uri),
        workspace_datasource_uris=("confidential://vault", _BASE_GIT),
    )
    assert res_conf == frozenset({repo_uri})

    res_non_member = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        outsider,
        workspace_id=_WS_SECRET,
        candidate_uris=(repo_uri, f"orcia://blackboard/{_WS_SECRET}/step_1", bb_uri),
        workspace_datasource_uris=(_BASE_GIT,),
    )
    assert res_non_member == frozenset()


@pytest.mark.parametrize(
    ("role", "roles", "observer_membership", "is_observer_flag"),
    [
        ("OBSERVER", ("OBSERVER",), False, False),
        (cast(PlatformRole, "READ_ONLY_OBSERVER"), ("READ_ONLY_OBSERVER",), False, False),
        ("BU_DIRECTOR", ("BU_DIRECTOR",), False, False),
        ("CONTRIBUTOR", ("READ_ONLY_OBSERVER",), False, False),
        ("CONTRIBUTOR", ("CONTRIBUTOR",), True, False),
        ("CONTRIBUTOR", ("ARCHITECT",), False, True),
    ],
)
def test_read_only_observer_denies_datasource_and_broker_but_keeps_blackboard(
    role: PlatformRole,
    roles: tuple[str, ...],
    observer_membership: bool,
    is_observer_flag: bool,
) -> None:
    """REQ-11: READ_ONLY_OBSERVER denies repo prefixes & broker URIs while keeping blackboard."""
    ev = _make_evaluator(observer_membership=observer_membership)
    user = _make_user(platform_role=role, roles=roles)
    bb_uri = f"orcia://blackboard/{_WS_ORCIA}/step_1"
    repo_uri = "https://github.com/romles/ORCIA/blob/sha1/README.md"
    broker_uri = "jira://SEC-1"
    res = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        user,
        workspace_id=_WS_ORCIA,
        candidate_uris=(repo_uri, broker_uri, bb_uri),
        workspace_datasource_uris=(_BASE_GIT,),
        is_observer=is_observer_flag,
    )
    assert res == frozenset({bb_uri})

    # Even with an explicit can_read_source=True Catalog ACL on repo_uri, observer still denies it
    ev.upsert_catalog_acl(
        CatalogAclEntry(
            id="acl-obs-allow-repo",
            resource_id="res-obs-allow-repo",
            resource_uri=repo_uri,
            title="Allowed Repo",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=_OU_ID,
            owner_workspace_id=_WS_ORCIA,
            can_discover=True,
            can_execute=True,
            can_read_source=True,
        )
    )
    res_with_acl = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        user,
        workspace_id=_WS_ORCIA,
        candidate_uris=(
            repo_uri,
            broker_uri,
            bb_uri,
            f"orcia://blackboard/{_WS_ORCIA}/../other/secret",
            f"orcia://blackboard/{_WS_ORCIA}/step_1?next=evil",
        ),
        workspace_datasource_uris=(_BASE_GIT,),
        is_observer=is_observer_flag,
    )
    assert res_with_acl == frozenset({bb_uri})


def test_unattached_broker_policy_preserved_and_client_allowlist_banned() -> None:
    """REQ-10/11 & AD-25: Unattached broker URIs stay allowed; client allowlist stays banned."""
    ev = _make_evaluator()
    architect = _make_user(platform_role="CONTRIBUTOR", roles=("ARCHITECT",))
    res = filter_allowed_source_uris_with_evaluator(
        ev,
        _make_broker(),
        architect,
        workspace_id=_WS_ORCIA,
        candidate_uris=("jira://SEC-42", "jira://OTHER-1"),
        workspace_datasource_uris=(_BASE_GIT,),
    )
    assert res == frozenset({"jira://SEC-42"})

    with pytest.raises(ValidationError):
        AssistantTurnCreateRequest.model_validate(
            {
                "workspace_id": _WS_ORCIA,
                "user_prompt": "hello",
                "reader_allowed_source_uris": [_BASE_GIT],
            }
        )


@pytest.mark.asyncio
async def test_prepare_authorizer_excludes_paused_and_cross_workspace_and_observer_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-10/11: prepare_server_source_uri_authorizer filters paused/cross-WS & respects header."""
    from orcia_api.dependencies import _assistant_guards as guards_mod

    ev = _make_evaluator()
    user = _make_user(platform_role="CONTRIBUTOR", roles=("ARCHITECT",))
    req_normal: Any = SimpleNamespace(
        headers={},
        app=SimpleNamespace(
            state=SimpleNamespace(
                auth_service=SimpleNamespace(evaluator=ev),
                permission_broker_service=_make_broker(),
                db_engine=object(),
            )
        ),
    )
    req_observer: Any = SimpleNamespace(
        headers={"X-Orcia-Access-Mode": "READ_ONLY_OBSERVER"},
        app=req_normal.app,
    )

    async def _noop_sync(*_a: Any, **_kw: Any) -> None:
        return None

    async def _fake_list_ds(_engine: Any, *, workspace_id: str) -> list[Any]:
        assert workspace_id == _WS_ORCIA
        return [
            SimpleNamespace(
                workspace_id=_WS_ORCIA,
                uri=_BASE_GIT,
                sync_status="ACTIVE",
            ),
            SimpleNamespace(
                workspace_id=_WS_ORCIA,
                uri="https://github.com/romles/PAUSED.git",
                sync_status="PAUSED_REFERENT_RENEWAL_REQUIRED",
            ),
            SimpleNamespace(
                workspace_id=_WS_OTHER,
                uri="https://github.com/romles/OTHER.git",
                sync_status="ACTIVE",
            ),
        ]

    monkeypatch.setattr(guards_mod, "sync_evaluator_topology_from_pg", _noop_sync)
    monkeypatch.setattr(guards_mod, "list_workspace_datasources_from_postgres18", _fake_list_ds)

    active_uri = "https://github.com/romles/ORCIA/blob/sha1/README.md"
    paused_uri = "https://github.com/romles/PAUSED/README.md"
    other_uri = "https://github.com/romles/OTHER/README.md"
    bb_uri = f"orcia://blackboard/{_WS_ORCIA}/step_1"
    cands = (active_uri, paused_uri, other_uri, bb_uri, "confidential://vault/x")

    auth_normal = await prepare_server_source_uri_authorizer(
        cast(Any, req_normal), user, workspace_id=_WS_ORCIA
    )
    assert auth_normal(cands) == frozenset({active_uri, bb_uri})

    auth_obs = await prepare_server_source_uri_authorizer(
        cast(Any, req_observer), user, workspace_id=_WS_ORCIA
    )
    assert auth_obs(cands) == frozenset({bb_uri})

    # Mixed-case header key + whitespace value + missing headers attribute
    req_mixed: Any = SimpleNamespace(
        headers={"X-ORCIA-ACCESS-MODE": "  read_only_observer  "},
        app=req_normal.app,
    )
    auth_mixed = await prepare_server_source_uri_authorizer(
        cast(Any, req_mixed), user, workspace_id=_WS_ORCIA
    )
    assert auth_mixed(cands) == frozenset({bb_uri})

    req_no_hdr: Any = SimpleNamespace(app=req_normal.app)
    auth_no_hdr = await prepare_server_source_uri_authorizer(
        cast(Any, req_no_hdr), user, workspace_id=_WS_ORCIA
    )
    assert auth_no_hdr(()) == frozenset()
    assert auth_no_hdr(cands) == frozenset({active_uri, bb_uri})

    # Slug workspace_id resolves blackboard slug & blank datasource URI is ignored
    async def _fake_list_ds_edge(_engine: Any, *, workspace_id: str) -> list[Any]:
        assert workspace_id == _WS_ORCIA
        return [
            SimpleNamespace(workspace_id=_WS_ORCIA.upper(), uri="   ", sync_status="ACTIVE"),
            SimpleNamespace(
                workspace_id=_WS_ORCIA.upper(), uri=f"  {_BASE_GIT}  ", sync_status="ACTIVE"
            ),
        ]

    monkeypatch.setattr(
        guards_mod, "list_workspace_datasources_from_postgres18", _fake_list_ds_edge
    )
    auth_slug = await prepare_server_source_uri_authorizer(
        cast(Any, req_normal), user, workspace_id="ws-orcia"
    )
    bb_slug_uri = "orcia://blackboard/ws-orcia/step_2"
    assert auth_slug((active_uri, bb_slug_uri)) == frozenset({active_uri, bb_slug_uri})

    # None db_engine fails closed for datasource prefixes while preserving blackboard
    req_no_db: Any = SimpleNamespace(
        headers={"x-orcia-access-mode": "STANDARD"},
        app=SimpleNamespace(
            state=SimpleNamespace(
                auth_service=SimpleNamespace(evaluator=ev),
                permission_broker_service=_make_broker(),
                db_engine=None,
            )
        ),
    )
    monkeypatch.setattr(guards_mod, "get_configured_db_engine", lambda _r: None)
    auth_no_db = await prepare_server_source_uri_authorizer(
        cast(Any, req_no_db), user, workspace_id=_WS_ORCIA
    )
    assert auth_no_db((active_uri, bb_uri)) == frozenset({bb_uri})


def test_filter_allows_passthrough_credential_and_can_read_source_acl() -> None:
    """REQ-10/11: Passthrough credential and permissive Catalog ACL allow non-observer."""
    ev = _make_evaluator()
    contrib = _make_user(platform_role="CONTRIBUTOR", roles=("CONTRIBUTOR",))
    ev.upsert_catalog_acl(
        CatalogAclEntry(
            id="acl-allow-doc",
            resource_id="res-allow-doc",
            resource_uri="https://github.com/romles/ORCIA/blob/sha1/PUBLIC.md",
            title="Public Doc",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=_OU_ID,
            owner_workspace_id=_WS_ORCIA,
            can_discover=True,
            can_execute=True,
            can_read_source=True,
        )
    )

    class _PassthroughBroker(PermissionBrokerService):
        def has_passthrough_credential(self, user_id: str, scheme: str, uri: str) -> bool:
            return user_id == contrib.id and scheme == "jira" and uri == "jira://SEC-99"

    broker = _PassthroughBroker(policies=tuple(_make_broker().list_policies()))
    pub = "https://github.com/romles/ORCIA/blob/sha1/PUBLIC.md"
    assert filter_allowed_source_uris_with_evaluator(
        ev,
        broker,
        contrib,
        workspace_id=_WS_ORCIA,
        candidate_uris=(pub, "jira://SEC-99", "https://unattached.example/x"),
    ) == frozenset({pub, "jira://SEC-99"})
    assert (
        filter_allowed_source_uris_with_evaluator(
            ev,
            None,
            contrib,
            workspace_id=_WS_ORCIA,
            candidate_uris=("jira://SEC-99",),
        )
        == frozenset()
    )
