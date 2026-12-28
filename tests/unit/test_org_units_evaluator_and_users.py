"""Unit tests for `_org_units_evaluator_ops` and `_org_units_users`."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import Request

from orcia_api.routers._org_units_evaluator_ops import (
    create_in_evaluator,
    delete_in_evaluator,
    update_in_evaluator,
)
from orcia_api.routers._org_units_users import (
    collect_known_org_users,
    filter_known_users_in_memory,
    search_known_org_users_for_request,
    serialize_known_users,
    validate_and_normalize_org_unit_users_in_request,
)
from orcia_api.schemas.auth_and_org import OrgUnitCreateRequest, OrgUnitPatchRequest
from orcia_core.permissions import (
    MatrixPermissionEvaluator,
    OrgUnitNode,
    UserIdentity,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
)
from orcia_core.permissions.errors import (
    OrgUnitNotEmptyError,
    ResourceNotFoundError,
    ValidationDomainError,
)
from orcia_core.permissions.org_user_validation import KnownOrgUser

pytestmark = pytest.mark.unit


def _user(uid: str, *, role: str = "TEAM_LEAD", ou: str = "team-a") -> UserIdentity:
    return UserIdentity(
        id=uid,
        email=f"{uid}@orcia.test",
        display_name=uid,
        auth_mode="LOCAL",
        human_profile_archetype="LEAD",
        platform_role=role,  # type: ignore[arg-type]
        primary_org_unit_id=ou,
        roles=(role,),
    )


def _evaluator() -> MatrixPermissionEvaluator:
    ent = OrgUnitNode(id="ent-1", slug="root", name="Root", unit_type="ENTERPRISE")
    bu = OrgUnitNode(
        id="bu-1",
        slug="bu-alpha",
        name="BU Alpha",
        unit_type="BU",
        parent_id="ent-1",
        lead_user_id="lead@orcia.test",
        lead_user_ids=("lead@orcia.test",),
        ontology_lead_user_ids=("onto@orcia.test",),
    )
    team = OrgUnitNode(
        id="team-a",
        slug="team-alpha",
        name="Team Alpha",
        unit_type="TEAM",
        parent_id="bu-1",
        lead_user_id="lead@orcia.test",
        lead_user_ids=("lead@orcia.test",),
        member_user_ids=("member@orcia.test",),
    )
    ws_std = WorkspaceEntity(
        id="ws-std",
        slug="ws-std",
        name="Alpha Shared",
        owner_org_unit_id="team-a",
        visibility_mode="STANDARD",
    )
    ws_priv = WorkspaceEntity(
        id="ws-priv",
        slug="ws-priv",
        name="Alice Private",
        owner_org_unit_id="team-a",
        visibility_mode="CONFIDENTIAL_RESTRICTED",
        ui_visibility_mode="PRIVATE_USER",
        personal_owner_user_id="alice",
    )
    return MatrixPermissionEvaluator(
        org_units=(ent, bu, team),
        workspaces=(ws_std, ws_priv),
        memberships=(
            WorkspaceMembershipEntity(
                id="m1",
                workspace_id="ws-priv",
                role="CONTRIBUTOR",
                access_mode="READ_ONLY_OBSERVER",
                user_id="bob",
            ),
        ),
    )


def test_evaluator_create_update_and_delete_org_units() -> None:
    """Cover create, update (including caller workspace visibility), and delete guards."""
    ev = _evaluator()

    with pytest.raises(ValidationDomainError):
        create_in_evaluator(ev, OrgUnitCreateRequest(name="   ", kind="BU"))

    created_bu = create_in_evaluator(
        ev,
        OrgUnitCreateRequest(
            name="BU Beta",
            kind="BU",
            lead_user_id="lead-b@orcia.test",
            ontology_lead_user_ids=["onto-b@orcia.test"],
        ),
        resolved_members=(),
    )
    assert created_bu.slug == "bu-beta"
    assert created_bu.lead_user_ids == ("lead-b@orcia.test",)
    assert created_bu.ontology_lead_user_ids == ("onto-b@orcia.test",)

    created_team = create_in_evaluator(
        ev,
        OrgUnitCreateRequest(
            name="Team Beta",
            kind="TEAM",
            parent_id=created_bu.id,
            lead_user_ids=["lead-b@orcia.test"],
            member_user_ids=["m1@orcia.test"],
        ),
        resolved_lead="lead-b@orcia.test",
    )
    assert created_team.parent_id == created_bu.id
    assert created_team.member_user_ids == ("m1@orcia.test",)

    with pytest.raises(ResourceNotFoundError):
        update_in_evaluator(ev, "missing-id", OrgUnitPatchRequest(name="X"))
    with pytest.raises(ResourceNotFoundError):
        update_in_evaluator(ev, "ent-1", OrgUnitPatchRequest(name="X"))
    with pytest.raises(ValidationDomainError):
        update_in_evaluator(ev, "team-a", OrgUnitPatchRequest(name="  "))

    updated_team = update_in_evaluator(
        ev,
        "team-a",
        OrgUnitPatchRequest(
            name="Team Alpha Renamed",
            lead_user_id="newlead@orcia.test",
            member_user_ids=["m2@orcia.test"],
        ),
        caller=_user("bob"),
    )
    assert updated_team.name == "Team Alpha Renamed"
    assert updated_team.attached_workspaces_count == 1
    assert [w.id for w in updated_team.attached_workspaces] == ["ws-std"]

    updated_bu = update_in_evaluator(
        ev,
        "bu-1",
        OrgUnitPatchRequest(
            parent_id=None,
            billing_enabled=False,
            lead_user_ids=["lead2@orcia.test"],
            ontology_lead_user_ids=["onto2@orcia.test"],
        ),
    )
    assert updated_bu.parent_id is None
    assert updated_bu.billing_enabled is False
    assert updated_bu.ontology_lead_user_ids == ("onto2@orcia.test",)

    with pytest.raises(ResourceNotFoundError):
        delete_in_evaluator(ev, "missing-id")
    with pytest.raises(ResourceNotFoundError):
        delete_in_evaluator(ev, "ent-1")
    with pytest.raises(OrgUnitNotEmptyError):
        delete_in_evaluator(ev, "bu-1")
    with pytest.raises(OrgUnitNotEmptyError):
        delete_in_evaluator(ev, "team-a")

    deleted_id = delete_in_evaluator(ev, created_team.id)
    assert deleted_id == created_team.id
    assert ev.get_org_unit(created_team.id) is None


@pytest.mark.asyncio
async def test_collect_filter_search_serialize_and_validate_known_users(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover user collection merge, accent filtering, search fallback, and validation."""
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    auth_users = {
        "u1": SimpleNamespace(
            id="u1", email="alice@orcia.test", display_name="Alice Martin", is_active=True
        ),
        "u2": SimpleNamespace(id="u2", email="", display_name="", is_active=True),
        "u3": SimpleNamespace(
            id="u3", email="inactive@orcia.test", display_name="Inactive", is_active=False
        ),
        "u4": SimpleNamespace(id="", email="", display_name="Blank", is_active=True),
    }
    iam_accounts = {
        "a1": SimpleNamespace(
            principal_id="alice@orcia.test",
            display_name="Alice IAM",
            email="alice@orcia.test",
            account_kind="HUMAN",
            status="ACTIVE",
        ),
        "a2": SimpleNamespace(
            principal_id="elodie@orcia.test",
            display_name="Élodie Dupont",
            email="elodie@orcia.test",
            account_kind="HUMAN",
            status="ACTIVE",
        ),
        "a3": SimpleNamespace(
            principal_id="no-mail-human",
            display_name="No Mail",
            email="",
            account_kind="HUMAN",
            status="ACTIVE",
        ),
        "a4": SimpleNamespace(
            principal_id="svc-bot",
            display_name="Bot",
            email="bot@orcia.test",
            account_kind="SERVICE_ACCOUNT",
            status="ACTIVE",
        ),
        "a5": SimpleNamespace(
            principal_id="disabled-u",
            display_name="Disabled",
            email="dis@orcia.test",
            account_kind="HUMAN",
            status="DISABLED",
        ),
        "a6": SimpleNamespace(
            principal_id="",
            display_name="Empty",
            email=None,
            account_kind="HUMAN",
            status="ACTIVE",
        ),
    }
    fake_app = SimpleNamespace(
        state=SimpleNamespace(
            auth_service=SimpleNamespace(_users_by_id=auth_users),
            iam_accounts_service=SimpleNamespace(_accounts=iam_accounts),
        )
    )
    req = Request({"type": "http", "path": "/api/v1/org-units/known-users", "app": fake_app})

    collected = await collect_known_org_users(req, None)
    assert [u.principal_id for u in collected] == [
        "alice@orcia.test",
        "no-mail-human",
        "u2",
        "elodie@orcia.test",
    ]
    assert collected[0].display_name == "Alice Martin"

    page, has_more = filter_known_users_in_memory(collected, q=None, limit=2)
    assert len(page) == 2
    assert has_more is True

    accent_hits, accent_more = filter_known_users_in_memory(collected, q="elodie", limit=10)
    assert [u.principal_id for u in accent_hits] == ["elodie@orcia.test"]
    assert accent_more is False

    no_mail_hits, _ = filter_known_users_in_memory(
        [KnownOrgUser(principal_id="id-only", display_name="Only ID", email=None)],
        q="id-only",
        limit=10,
    )
    assert [u.principal_id for u in no_mail_hits] == ["id-only"]

    searched, s_more = await search_known_org_users_for_request(
        req, fake_app.state.auth_service, q="alice", limit=5
    )
    assert [u.principal_id for u in searched] == ["alice@orcia.test"]
    assert s_more is False

    dtos = serialize_known_users(searched)
    assert len(dtos) == 1
    assert dtos[0].email == "alice@orcia.test"

    lead, members = await validate_and_normalize_org_unit_users_in_request(
        req, "alice@orcia.test", ["elodie@orcia.test", "no-mail-human"]
    )
    assert lead == "alice@orcia.test"
    assert members == ("elodie@orcia.test", "no-mail-human")
