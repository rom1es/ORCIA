"""Canonical RBAC, delegation & read-only isolation matrix for `/api/v1/org-units`."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from orcia_core.permissions import OrgUnitNode, UserIdentity

pytestmark = [pytest.mark.security, pytest.mark.story("20.1", "25.2")]


def _build_org_units_rbac_client(
    monkeypatch: pytest.MonkeyPatch,
    app: FastAPI,
) -> TestClient:
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    svc = app.state.auth_service

    users = {
        "martin": UserIdentity(
            id="user-martin",
            email="martin.pecheur@orcia.test",
            display_name="Martin Pecheur",
            auth_mode="LOCAL",
            human_profile_archetype="EXECUTIVE",
            platform_role="BU_LEAD",
            primary_org_unit_id="bu-commerce",
            roles=("BU_LEAD",),
        ),
        "pascal": UserIdentity(
            id="user-pascal",
            email="pascal.lacdap@orcia.test",
            display_name="Pascal Lacdap",
            auth_mode="LOCAL",
            human_profile_archetype="TECH_LEAD",
            platform_role="TEAM_LEAD",
            primary_org_unit_id="team-ventes",
            roles=("TEAM_LEAD",),
        ),
        "rssi": UserIdentity(
            id="user-rssi",
            email="rssi.only@orcia.test",
            display_name="RSSI SecOps",
            auth_mode="LOCAL",
            human_profile_archetype="SECOPS",
            platform_role="SECOPS",
            primary_org_unit_id="0192c4e0-0000-7000-8000-000000000101",
            roles=("SECOPS",),
        ),
        "contrib": UserIdentity(
            id="user-contrib",
            email="contrib@orcia.test",
            display_name="Contributeur Test",
            auth_mode="LOCAL",
            human_profile_archetype="CONTRIBUTOR",
            platform_role="CONTRIBUTOR",
            primary_org_unit_id="team-ventes",
            roles=("CONTRIBUTOR",),
        ),
        "observer": UserIdentity(
            id="user-observer",
            email="observer@orcia.test",
            display_name="Observateur Test",
            auth_mode="LOCAL",
            human_profile_archetype="OBSERVER",
            platform_role="OBSERVER",
            primary_org_unit_id="team-ventes",
            roles=("OBSERVER",),
        ),
        "onto": UserIdentity(
            id="user-onto",
            email="onto@orcia.test",
            display_name="Ontology Lead",
            auth_mode="LOCAL",
            human_profile_archetype="ONTOLOGY_LEAD",
            platform_role="ONTOLOGY_LEAD",
            primary_org_unit_id="bu-commerce",
            roles=("ONTOLOGY_LEAD",),
        ),
        "secops": UserIdentity(
            id="user-secops-ro",
            email="secops.ro@orcia.test",
            display_name="SecOps Reader",
            auth_mode="LOCAL",
            human_profile_archetype="SECOPS",
            platform_role="SECOPS",
            primary_org_unit_id="bu-commerce",
            roles=("SECOPS",),
        ),
    }
    for persona_key, identity in users.items():
        svc.register_user(identity)
        svc._persona_map[persona_key] = identity.id  # noqa: SLF001

    svc.evaluator.replace_org_units(
        (
            OrgUnitNode(
                id="bu-commerce",
                slug="bu-commerce",
                name="Direction Commerciale",
                unit_type="BU",
                lead_user_ids=("martin.pecheur@orcia.test",),
                ontology_lead_user_ids=("onto@orcia.test",),
            ),
            OrgUnitNode(
                id="team-ventes",
                slug="team-ventes",
                name="Équipe Ventes",
                unit_type="TEAM",
                parent_id="bu-commerce",
                lead_user_ids=("pascal.lacdap@orcia.test",),
                member_user_ids=("contrib@orcia.test", "observer@orcia.test"),
            ),
            OrgUnitNode(
                id="bu-other",
                slug="bu-other",
                name="Direction Concurrente",
                unit_type="BU",
                lead_user_ids=("claire.bu@orcia.io",),
            ),
            OrgUnitNode(
                id="bu-finance",
                slug="bu-finance",
                name="Direction Finance",
                unit_type="BU",
                lead_user_ids=("claire.bu@orcia.io",),
            ),
        )
    )
    return TestClient(app)


@pytest.mark.parametrize("forbidden_role", ["PLATFORM_ADMIN", "SECOPS"])
def test_forbid_privilege_escalation_on_org_unit_invite_user(
    monkeypatch: pytest.MonkeyPatch,
    forbidden_role: str,
    seeded_test_app: FastAPI,
) -> None:
    """BU_LEAD cannot invite users with PLATFORM_ADMIN or SECOPS privileges."""
    client = _build_org_units_rbac_client(monkeypatch, seeded_test_app)
    res = client.post(
        "/api/v1/org-units/invite-user",
        headers={"X-Orcia-Persona": "martin"},
        json={
            "target_org_unit_id": "bu-commerce",
            "email": f"escalade-{forbidden_role.lower()}@orcia.test",
            "display_name": "Escalade Test",
            "assignment_role": forbidden_role,
        },
    )
    assert res.status_code == 403
    assert res.json()["error_code"] == "ERR_PRIVILEGE_ESCALATION_FORBIDDEN"


def test_cross_bu_and_team_lead_invitation_isolation(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """BU_LEAD cannot mutate/invite outside own BU; TEAM_LEAD cannot invite users."""
    client = _build_org_units_rbac_client(monkeypatch, seeded_test_app)

    assert (
        client.post(
            "/api/v1/org-units/invite-user",
            headers={"X-Orcia-Persona": "martin"},
            json={
                "target_org_unit_id": "bu-other",
                "email": "crossbu@orcia.test",
                "display_name": "Cross BU",
                "assignment_role": "BU_LEAD",
            },
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/org-units/bu-other",
            headers={"X-Orcia-Persona": "martin"},
            json={"name": "Hijacked BU"},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            "/api/v1/org-units/bu-other", headers={"X-Orcia-Persona": "martin"}
        ).status_code
        == 403
    )

    inv_team_lead = client.post(
        "/api/v1/org-units/invite-user",
        headers={"X-Orcia-Persona": "pascal"},
        json={
            "target_org_unit_id": "team-ventes",
            "email": "pascal.invite@orcia.test",
            "display_name": "Blocked",
            "assignment_role": "TEAM_MEMBER",
        },
    )
    assert inv_team_lead.status_code == 403
    assert inv_team_lead.json()["error_code"] == "ERR_ORG_UNIT_SCOPE_FORBIDDEN"


@pytest.mark.parametrize("persona", ["contrib", "observer", "onto", "secops", "nadia", "rssi"])
def test_non_delegated_roles_read_full_org_tree_readonly_and_mutations_403(
    monkeypatch: pytest.MonkeyPatch,
    persona: str,
    seeded_test_app: FastAPI,
) -> None:
    """Non-delegated roles read full org tree with all `can_*` False and mutations 403."""
    client = _build_org_units_rbac_client(monkeypatch, seeded_test_app)
    headers = {"X-Orcia-Persona": persona}

    res = client.get("/api/v1/org-units", headers=headers)
    assert res.status_code == 200, res.text
    units = {u["id"]: u for u in res.json()["org_units"]}
    assert {"bu-commerce", "team-ventes", "bu-finance"}.issubset(units.keys())

    for unit in units.values():
        assert unit["can_edit"] is False
        assert unit["can_create_child"] is False
        assert unit["can_delete"] is False
        assert unit["can_manage_members"] is False
        assert unit["can_manage_ontology_leads"] is False
        assert unit["can_invite_users"] is False

    assert (
        client.post(
            "/api/v1/org-units",
            headers=headers,
            json={"name": "Unauthorized BU", "kind": "BU"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/org-units/bu-commerce",
            headers=headers,
            json={"name": "Mutated BU"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/org-units/team-ventes",
            headers=headers,
            json={"member_user_ids": ["nadia.dev@orcia.io"]},
        ).status_code
        == 403
    )
    assert client.delete("/api/v1/org-units/team-ventes", headers=headers).status_code == 403
    assert (
        client.post(
            "/api/v1/org-units/invite-user",
            headers=headers,
            json={
                "target_org_unit_id": "team-ventes",
                "email": "unauthorized.invite@orcia.test",
                "display_name": "Unauthorized",
                "assignment_role": "TEAM_MEMBER",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/org-units/invite-user",
            headers=headers,
            json={
                "target_org_unit_id": "bu-commerce",
                "email": "unauthorized.onto@orcia.test",
                "display_name": "Unauthorized Onto",
                "assignment_role": "ONTOLOGY_LEAD",
            },
        ).status_code
        == 403
    )


def test_read_only_observer_header_blocks_delegated_bu_lead_mutations(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """READ_ONLY_OBSERVER header strips `can_*` capabilities and blocks BU_LEAD mutations."""
    client = _build_org_units_rbac_client(monkeypatch, seeded_test_app)
    obs_headers = {"X-Orcia-Persona": "martin", "X-Orcia-Access-Mode": "READ_ONLY_OBSERVER"}
    obs_get = client.get("/api/v1/org-units", headers=obs_headers)
    assert obs_get.status_code == 200
    for unit in obs_get.json()["org_units"]:
        assert unit["can_edit"] is False
        assert unit["can_delete"] is False
    assert (
        client.patch(
            "/api/v1/org-units/bu-commerce",
            headers=obs_headers,
            json={"name": "Observer Edit"},
        ).status_code
        == 403
    )
