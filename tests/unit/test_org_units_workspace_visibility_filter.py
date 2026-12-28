"""Unit tests for `WIP-UX-03d` workspace visibility filtering in `org_units`."""

from __future__ import annotations

from orcia_core.bootstrap._internal._sql_org_units_visibility import (
    build_caller_visibility_params,
    build_visible_workspaces_where_sql,
)
from orcia_core.permissions import (
    UserIdentity,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
    filter_workspaces_visible_to_caller,
)


def _user(user_id: str, role: str = "TEAM_LEAD", ou_id: str = "team-a") -> UserIdentity:
    return UserIdentity(
        id=user_id,
        email=f"{user_id}@orcia.test",
        display_name=user_id,
        auth_mode="LOCAL",
        human_profile_archetype="LEAD",
        platform_role=role,  # type: ignore[arg-type]
        primary_org_unit_id=ou_id,
        roles=(role,),
    )


def test_filter_workspaces_visible_to_caller_enforces_private_and_confidential_isolation() -> None:
    """`PRIVATE_USER` is owner-only (ignoring memberships); `CONFIDENTIAL` checks membership."""
    ws_std = WorkspaceEntity(
        id="ws-std",
        slug="ws-std",
        name="Standard",
        owner_org_unit_id="team-a",
        visibility_mode="STANDARD",
    )
    ws_priv_a = WorkspaceEntity(
        id="ws-priv-a",
        slug="ws-priv-a",
        name="Private A",
        owner_org_unit_id="team-a",
        visibility_mode="CONFIDENTIAL_RESTRICTED",
        ui_visibility_mode="PRIVATE_USER",
        personal_owner_user_id="user-a",
    )
    ws_conf_a = WorkspaceEntity(
        id="ws-conf-a",
        slug="ws-conf-a",
        name="Confidential A",
        owner_org_unit_id="team-a",
        visibility_mode="CONFIDENTIAL_RESTRICTED",
        ui_visibility_mode="CONFIDENTIAL_RESTRICTED",
    )
    # Include a stale membership for user-b on ws_priv_a to verify PRIVATE_USER isolation (AD-16)
    memberships = [
        WorkspaceMembershipEntity(
            id="m1",
            workspace_id="ws-priv-a",
            role="CONTRIBUTOR",
            access_mode="READ_ONLY_OBSERVER",
            user_id="user-b",
        ),
        WorkspaceMembershipEntity(
            id="m2",
            workspace_id="ws-conf-a",
            role="TEAM_LEAD",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
            user_id="user-a",
        ),
        WorkspaceMembershipEntity(
            id="m3",
            workspace_id="ws-conf-a",
            role="CONTRIBUTOR",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
            invited_org_unit_id="team-partner",
        ),
    ]
    all_ws = [ws_std, ws_priv_a, ws_conf_a]

    assert [
        w.id for w in filter_workspaces_visible_to_caller(_user("user-a"), all_ws, memberships)
    ] == [
        "ws-std",
        "ws-priv-a",
        "ws-conf-a",
    ]
    assert [
        w.id
        for w in filter_workspaces_visible_to_caller(
            _user("user-b", "TEAM_LEAD", "team-b"), all_ws, memberships
        )
    ] == [
        "ws-std",
    ]
    assert [
        w.id
        for w in filter_workspaces_visible_to_caller(
            _user("admin-1", "PLATFORM_ADMIN", "team-b"), all_ws, memberships
        )
    ] == ["ws-std"]
    assert [
        w.id
        for w in filter_workspaces_visible_to_caller(
            _user("partner-1", "CONTRIBUTOR", "team-partner"), all_ws, memberships
        )
    ] == ["ws-std", "ws-conf-a"]
    assert [w.id for w in filter_workspaces_visible_to_caller(_user(""), all_ws, memberships)] == [
        "ws-std",
    ]
    # Dict-shaped workspace & camelCase membership fallback
    dict_ws = [
        {"id": "d-std", "visibilityMode": "STANDARD"},
        {"id": "d-priv", "uiVisibilityMode": "PRIVATE_USER", "personalOwnerUserId": "user-a"},
        {"id": "d-conf", "visibilityMode": "CONFIDENTIAL_RESTRICTED"},
    ]
    dict_mems = [{"workspaceId": "d-conf", "invitedOrgUnitId": "team-a"}]
    assert [
        w["id"] for w in filter_workspaces_visible_to_caller(_user("user-a"), dict_ws, dict_mems)
    ] == [
        "d-std",
        "d-priv",
        "d-conf",
    ]


def test_sql_visibility_builder_guards_empty_caller_and_avoids_uuid_casts() -> None:
    """SQL visibility clause uses `::text` `LOWER` comparisons and strict empty-caller guard."""
    sql = build_visible_workspaces_where_sql("w")
    assert "ui_visibility_mode" in sql
    assert "is_personal_workspace" in sql
    assert "personal_owner_user_id" in sql
    assert ":caller_user_id <> ''" in sql
    assert "LOWER(wm.user_id::text) = LOWER(:caller_user_id)" in sql
    assert "CAST(:caller_user_id AS uuid)" not in sql
    assert build_caller_visibility_params(" User-A ", None) == {
        "caller_user_id": "User-A",
        "caller_primary_org_unit_id": "",
    }


def test_sql_org_units_pure_jsonb_parsers_summary_sort_and_node_resolution() -> None:
    """Cover pure JSONB parsers, DFS summary projection, and node resolution."""
    import pytest

    from orcia_core.bootstrap._internal.sql_org_units_queries import (
        build_sorted_summaries,
        parse_attached_workspaces_jsonb,
        parse_member_ids_jsonb,
        resolve_target_node,
    )
    from orcia_core.permissions import AttachedWorkspaceRef, OrgUnitNode
    from orcia_core.permissions.errors import ResourceNotFoundError

    assert parse_member_ids_jsonb([" u1 ", "u2", "u1"]) == ("u1", "u2")
    assert parse_member_ids_jsonb('["a", "b"]') == ("a", "b")
    assert parse_member_ids_jsonb("{bad json") == ()
    assert parse_member_ids_jsonb('{"not": "list"}') == ()
    assert parse_member_ids_jsonb(123) == ()

    refs_list = parse_attached_workspaces_jsonb(
        [{"id": "w1", "slug": "s1", "name": "WS 1"}, "ignore-non-dict"]
    )
    assert refs_list == (AttachedWorkspaceRef(id="w1", slug="s1", name="WS 1"),)
    assert parse_attached_workspaces_jsonb('[{"id": "w2", "slug": "s2", "name": "WS 2"}]') == (
        AttachedWorkspaceRef(id="w2", slug="s2", name="WS 2"),
    )
    assert parse_attached_workspaces_jsonb("{bad") == ()
    assert parse_attached_workspaces_jsonb('{"not": "list"}') == ()
    assert parse_attached_workspaces_jsonb(None) == ()

    ent = OrgUnitNode(id="ent-1", slug="global", name="Global", unit_type="ENTERPRISE")
    bu = OrgUnitNode(id="bu-1", slug="bu-alpha", name="BU Alpha", unit_type="BU", parent_id="ent-1")
    team = OrgUnitNode(
        id="team-1", slug="team-alpha", name="Team Alpha", unit_type="TEAM", parent_id="bu-1"
    )
    nodes = {"ent-1": ent, "bu-1": bu, "team-1": team}

    summaries = build_sorted_summaries(
        nodes,
        {"team-1": 1},
        {"team-1": refs_list},
    )
    assert [s.id for s in summaries] == ["bu-1", "team-1"]
    assert summaries[1].attached_workspaces_count == 1
    assert summaries[1].attached_workspaces == refs_list

    assert resolve_target_node(nodes, "bu-1").slug == "bu-alpha"
    assert resolve_target_node(nodes, "team-alpha").id == "team-1"
    with pytest.raises(ResourceNotFoundError):
        resolve_target_node(nodes, "global")
    with pytest.raises(ResourceNotFoundError):
        resolve_target_node(nodes, "nonexistent")
