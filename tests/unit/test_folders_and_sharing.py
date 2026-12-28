"""Story 10.4 — Unit & API tests for `📁 Dossiers`, Layer 5 Memory, Sharing & Redis Turn Lock.

Validates:
- 3-tab `Mon Assistant` workspace overview (`ACTIVE_DISCUSSION`, `FOLDERS`, `HISTORY_SEARCH`).
- Layer 5 (`AD-15`) automatic continuity injecting `📌 Notes du dossier`, working attachments
  (`@draft`), and consolidated summaries of previous threads in the folder.
- 1-click Process Bridge (`☍ Lancer un Processus à partir de ce dossier →`) pre-filling
  `orcia://pack-sdlc/workflows/ticket-to-tech-spec`.
- 3 visibility modes (`PRIVATE`, `SHARED_SELECTED` with `READ_ONLY` / `CO_CONTRIBUTOR`,
  `WORKSPACE_OPEN`) strictly confined to the current Workspace (`AD-21`) + preventive warning
  when restricted sources are cited.
- Redis turn lock (`SET lock:thread:<thread_id> <user_id> NX EX 60`, `ERR_THREAD_TURN_LOCK_HELD`),
  real-time SSE banner `✍️ {Prénom} interroge l'assistant...`, and personal `Passthrough`
  identity per message author (`AD-6`).
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from orcia_core.orchestration.assistant_folders_and_sharing import (
    PILOT_WORKFLOW_TICKET_TO_TECH_SPEC_URI,
    AssistantFoldersAndSharingService,
    FolderShareGrant,
)
from orcia_core.orchestration.errors import (
    ObserverModeReadOnlyError,
    ScopeAccessDeniedError,
    ThreadTurnLockHeldError,
)
from orcia_core.permissions.models import UserIdentity


def _make_user(
    user_id: str,
    display_name: str,
    email: str,
    role: str = "CONTRIBUTOR",
) -> UserIdentity:
    return UserIdentity(
        id=user_id,
        email=email,
        display_name=display_name,
        auth_mode="OIDC",
        human_profile_archetype="TECH_BUILDER",
        platform_role=role,  # type: ignore[arg-type]
        primary_org_unit_id="org-claims",
    )


def test_story_10_4_layer5_continuity_and_one_click_process_bridge() -> None:
    """Folder notes, working attachments, and past thread summaries feed Layer 5 & Process."""
    svc = AssistantFoldersAndSharingService()
    helene = _make_user("u-helene-01", "Hélène Martin", "helene@orcia.io", "TEAM_LEAD")

    folder = svc.create_or_update_folder(
        workspace_id="ws-checkout-01",
        user=helene,
        title="Refonte Tunnel Checkout",
        pinned_notes_markdown="Décision #1 : conserver 3DS2 frictionless sous 250 €.",
        working_attachments_uris=["orcia://workspace/ws-checkout-01/drafts/spec-psp@draft"],
        consolidated_summary="Discussion #1 : cadrage PSP Stripe vs Adyen.",
        evidence_tags=["S1", "G1"],
        has_restricted_sources=True,
    )

    svc.create_thread_in_folder(
        workspace_id="ws-checkout-01",
        user=helene,
        title="Analyse latence 3DS2",
        folder_id=folder.folder_id,
        initial_summary="Latence P95 mesurée à 410 ms sur le flux mobile.",
    )

    layer5 = svc.build_layer5_folder_memory_injection(
        workspace_id="ws-checkout-01",
        folder_id=folder.folder_id,
    )
    assert layer5.layer_number == 5
    assert layer5.layer_code == "5_UTILISATEUR"
    assert "3DS2 frictionless sous 250 €" in layer5.assembled_layer5_prompt_block
    assert "spec-psp@draft" in layer5.assembled_layer5_prompt_block
    assert "Latence P95 mesurée à 410 ms" in layer5.assembled_layer5_prompt_block

    launch = svc.prepare_workflow_launch_from_folder(
        workspace_id="ws-checkout-01",
        folder_id=folder.folder_id,
        user=helene,
    )
    assert launch.workflow_uri == PILOT_WORKFLOW_TICKET_TO_TECH_SPEC_URI
    assert launch.passthrough_identity == "passthrough:oidc:u-helene-01:helene@orcia.io"
    assert launch.prefilled_contract_inputs["source_folder_title"] == "Refonte Tunnel Checkout"
    assert "S1" in launch.prefilled_contract_inputs["cited_evidence_tags"]  # type: ignore[operator]


def test_story_10_4_sharing_workspace_confinement_turn_lock_and_passthrough_isolation() -> None:
    """Sharing is confined to Workspace; turn lock blocks peer; Passthrough is per author."""
    svc = AssistantFoldersAndSharingService()
    helene = _make_user("u-helene-01", "Hélène Martin", "helene@orcia.io", "TEAM_LEAD")
    yanis = _make_user("u-yanis-02", "Yanis Benali", "yanis@orcia.io", "CONTRIBUTOR")
    marc_ro = _make_user("u-marc-03", "Marc Leroy", "marc@orcia.io", "CONTRIBUTOR")
    svc.register_workspace_members("ws-checkout-01", [helene.id, yanis.id, marc_ro.id])

    folder = svc.create_or_update_folder(
        workspace_id="ws-checkout-01",
        user=helene,
        title="Refonte Tunnel Checkout",
        pinned_notes_markdown="Notes PSP",
        has_restricted_sources=True,
    )
    thread = svc.create_thread_in_folder(
        workspace_id="ws-checkout-01",
        user=helene,
        title="Fil collaboratif PSP",
        folder_id=folder.folder_id,
    )

    # Reject sharing outside the current Workspace (AD-21)
    with pytest.raises(ScopeAccessDeniedError):
        svc.configure_folder_sharing(
            workspace_id="ws-checkout-01",
            folder_id=folder.folder_id,
            owner_user=helene,
            visibility_mode="SHARED_SELECTED",
            shares=[
                FolderShareGrant(
                    grantee_user_id="u-external-other-ws",
                    access_role="CO_CONTRIBUTOR",
                )
            ],
            outside_workspace_user_ids=["u-external-other-ws"],
        )

    # Valid sharing inside Workspace returns preventive warning when restricted sources exist
    share_res = svc.configure_folder_sharing(
        workspace_id="ws-checkout-01",
        folder_id=folder.folder_id,
        owner_user=helene,
        visibility_mode="SHARED_SELECTED",
        shares=[
            FolderShareGrant(grantee_user_id=yanis.id, access_role="CO_CONTRIBUTOR"),
            FolderShareGrant(grantee_user_id=marc_ro.id, access_role="READ_ONLY"),
        ],
    )
    assert share_res.restricted_sources_warning is not None
    assert "🔒 Source restreinte" in share_res.restricted_sources_warning

    # READ_ONLY colleague cannot send a turn
    with pytest.raises(ObserverModeReadOnlyError):
        svc.send_collaborative_thread_turn(
            workspace_id="ws-checkout-01",
            thread_id=thread.thread_id,
            sender_user=marc_ro,
            message_text="Tentative d'écriture en lecture seule",
        )

    # Co-contributor Yanis sends a turn: acquires Redis lock & uses Yanis's personal Passthrough
    turn_yanis = svc.send_collaborative_thread_turn(
        workspace_id="ws-checkout-01",
        thread_id=thread.thread_id,
        sender_user=yanis,
        message_text="Vérifie les webhooks Stripe @jira-triage",
        release_lock_after_turn=False,
    )
    assert turn_yanis.redis_lock_key == f"lock:thread:{thread.thread_id}"
    assert turn_yanis.lock_ttl_seconds == 60
    assert turn_yanis.sse_presence_banner == "✍️ Yanis interroge l'assistant..."
    assert turn_yanis.author_passthrough_identity == "passthrough:oidc:u-yanis-02:yanis@orcia.io"
    assert turn_yanis.folder_creator_user_id == helene.id
    assert turn_yanis.author_user_id != turn_yanis.folder_creator_user_id

    # While Yanis holds the active turn lock, Hélène receives 409 ERR_THREAD_TURN_LOCK_HELD
    with pytest.raises(ThreadTurnLockHeldError):
        svc.send_collaborative_thread_turn(
            workspace_id="ws-checkout-01",
            thread_id=thread.thread_id,
            sender_user=helene,
            message_text="Message concurrent pendant le tour de Yanis",
        )


def test_story_10_4_fastapi_endpoints_and_rfc9457_errors(
    seeded_test_app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """FastAPI endpoints for Story 10.4 return 200 OK and RFC 9457 409 on turn lock contention."""
    from tests.unit.fakes.fake_embedding import FakeDeterministicEmbeddingAdapter

    from orcia_api.dependencies import get_embedding_port, require_rag_available
    from orcia_core.orchestration.redis_rate_limiter import RedisAssistantRateLimiter
    from orcia_core.orchestration.redis_turn_registry import RedisAssistantTurnRegistry

    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    isolated_app = seeded_test_app
    isolated_app.state.db_engine = None
    isolated_app.state.llm_streaming_port = None
    isolated_app.state.assistant_folders_and_sharing_service = AssistantFoldersAndSharingService()
    isolated_app.state.assistant_turn_registry = RedisAssistantTurnRegistry(None)
    isolated_app.state.assistant_rate_limiter = RedisAssistantRateLimiter(None)
    isolated_app.state.assistant_turn_tasks = set()
    fake_emb = FakeDeterministicEmbeddingAdapter()
    isolated_app.dependency_overrides[get_embedding_port] = lambda: fake_emb
    isolated_app.dependency_overrides[require_rag_available] = lambda: fake_emb
    _run_story_10_4_fastapi_endpoints_assertions(isolated_app)


def _run_story_10_4_fastapi_endpoints_assertions(isolated_app: object) -> None:
    from fastapi import FastAPI

    assert isinstance(isolated_app, FastAPI)
    ws_id = "0192c4e0-0000-7000-8000-000000000201"
    client = TestClient(isolated_app)
    if True:
        # 1. Create folder as karim
        folder_resp = client.post(
            "/api/v1/assistant/folders",
            params={"persona_key": "karim"},
            json={
                "workspace_id": ws_id,
                "title": "Refonte Tunnel Checkout",
                "pinned_notes_markdown": "Décision #1 : 3DS2 obligatoire.",
                "working_attachments_uris": ["orcia://drafts/spec-01@draft"],
                "consolidated_summary": "Résumé initial",
                "evidence_tags": ["S1"],
                "has_restricted_sources": True,
            },
        )
        assert folder_resp.status_code == 200
        folder_data = folder_resp.json()
        folder_id = folder_data["folder_id"]
        # REM-08: API responses never leak internal [LAYER_5_*] tags to UI DTOs
        assert "[LAYER_5_" not in folder_data["assembled_layer5_prompt_block"]
        assert folder_data["assembled_layer5_prompt_block"] == ""
        assert "[LAYER_5_" not in folder_data["pinned_notes_markdown"]
        assert folder_data["pinned_notes_markdown"] == "Décision #1 : 3DS2 obligatoire."
        # Internal Layer 5 block remains assembled internally for AssistantHarness
        folders_svc = isolated_app.state.assistant_folders_and_sharing_service
        internal_l5 = folders_svc.build_layer5_folder_memory_injection(
            workspace_id=ws_id,
            folder_id=folder_id,
        )
        assert "LAYER_5_FOLDER_CONTINUITY" in internal_l5.assembled_layer5_prompt_block

        # 2. Launch process from folder in 1 click
        launch_resp = client.post(
            f"/api/v1/assistant/folders/{folder_id}/launch-process",
            params={"persona_key": "karim"},
            json={"workspace_id": ws_id},
        )
        assert launch_resp.status_code == 200
        assert (
            launch_resp.json()["workflow_uri"] == "orcia://pack-sdlc/workflows/ticket-to-tech-spec"
        )

        # 3. Create thread & share folder with WORKSPACE_OPEN
        thread_resp = client.post(
            "/api/v1/assistant/threads",
            params={"persona_key": "karim"},
            json={
                "workspace_id": ws_id,
                "folder_id": folder_id,
                "title": "Discussion partagée Checkout",
            },
        )
        assert thread_resp.status_code == 200
        thread_id = thread_resp.json()["thread_id"]

        share_resp = client.post(
            f"/api/v1/assistant/folders/{folder_id}/share",
            params={"persona_key": "karim"},
            json={
                "workspace_id": ws_id,
                "visibility_mode": "WORKSPACE_OPEN",
            },
        )
        assert share_resp.status_code == 200
        assert share_resp.json()["restricted_sources_warning"] is not None

        # 4. Marc sends a canonical turn on the thread (`POST /api/v1/assistant/turns`)
        turn1 = client.post(
            "/api/v1/assistant/turns",
            params={"persona_key": "marc"},
            json={
                "workspace_id": ws_id,
                "thread_id": thread_id,
                "folder_id": folder_id,
                "user_prompt": "Synthèse des risques PSP",
            },
        )
        assert turn1.status_code == 202
        stream1 = client.get(turn1.json()["stream_url"], params={"persona_key": "marc"})
        assert stream1.status_code == 200

        # 5. While Marc holds the Redis thread lock, Karim receives 409 ERR_THREAD_TURN_LOCK_HELD
        from orcia_api.routers._assistant_background_registry import (
            get_thread_turn_lock_from_request,
        )

        class _ReqStub:
            def __init__(self, app_obj: object) -> None:
                self.app = app_obj

        lock = get_thread_turn_lock_from_request(_ReqStub(isolated_app))
        _, token = asyncio.run(
            lock.acquire_async(thread_id=thread_id, user_id="u-marc", ttl_seconds=60)
        )
        assert isinstance(token, str) and len(token) > 0
        try:
            turn2_conflict = client.post(
                "/api/v1/assistant/turns",
                params={"persona_key": "karim"},
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "folder_id": folder_id,
                    "user_prompt": "Conflit de tour",
                },
            )
            assert turn2_conflict.status_code == 409
            assert turn2_conflict.json()["error_code"] == "ERR_THREAD_TURN_LOCK_HELD"
        finally:
            asyncio.run(lock.release_async(thread_id=thread_id, user_id="u-marc", token=token))

        # 6. Overview 3 tabs (`💬`, `📁`, `🕘`)
        overview_resp = client.get(
            f"/api/v1/assistant/workspaces/{ws_id}/overview",
            params={"persona_key": "karim"},
        )
        assert overview_resp.status_code == 200
        assert overview_resp.json()["folders_count"] >= 1
