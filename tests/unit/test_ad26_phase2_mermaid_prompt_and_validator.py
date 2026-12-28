"""Unit Tests — AD-26 Phase 2 Mermaid Prompt Capability & Read-Only Validator Tool (`REQ-12`)."""

from __future__ import annotations

import pytest

from orcia_core.agents import (
    GovernedAssistantToolRouter,
    build_authorized_tool_catalog,
)
from orcia_core.agents._assistant_mermaid_validator import (
    MAX_MERMAID_SOURCE_BYTES,
    MERMAID_VALIDATE_TOOL_NAME,
    validate_mermaid_syntax,
)
from orcia_core.gates.pii_scrubber import PiiReversibleScrubber
from orcia_core.orchestration._plugin_prompt_capabilities import (
    MAX_PLUGIN_CAPABILITY_CHARS,
    MERMAID_PLUGIN_ID,
    MERMAID_PROMPT_CAPABILITY_SNIPPET,
    build_mermaid_prompt_capability,
)
from orcia_core.orchestration.assistant_governance_models import (
    UserLayerPreferences,
    WorkspaceLayerSettings,
)
from orcia_core.orchestration.assistant_prompt_builder import AssistantPromptBuilder
from orcia_core.orchestration.assistant_prompt_preview import build_five_layers_preview_items
from orcia_core.orchestration.assistant_turn_engine import AssistantTurnEngine
from orcia_core.permissions.models import UserIdentity
from orcia_core.ports.assistant_tool_executor_port import (
    AssistantToolCatalogContext,
    AssistantToolExecutionRequest,
)


def _member_user() -> UserIdentity:
    return UserIdentity(
        id="u-mermaid-1",
        email="member@orcia.test",
        display_name="Member",
        auth_mode="LOCAL",
        primary_org_unit_id="org-1",
        platform_role="CONTRIBUTOR",
        roles=("CONTRIBUTOR",),
        human_profile_archetype="ARCHITECT",
    )


def test_mermaid_prompt_capability_respects_cap_and_layer_parity() -> None:
    assert len(MERMAID_PROMPT_CAPABILITY_SNIPPET) <= MAX_PLUGIN_CAPABILITY_CHARS
    sys_cap = build_mermaid_prompt_capability(pack_kind="SYSTEM")
    ws_cap = build_mermaid_prompt_capability(pack_kind="CUSTOM")
    assert sys_cap.plugin_id == MERMAID_PLUGIN_ID
    assert ws_cap.plugin_id == MERMAID_PLUGIN_ID

    builder = AssistantPromptBuilder()
    caps = (sys_cap, ws_cap)
    user_prefs = UserLayerPreferences(
        user_id="u-1", workspace_id="ws-mermaid", default_hat="ARCHITECT"
    )
    ws_settings = WorkspaceLayerSettings(workspace_id="ws-mermaid")
    for loc in ("en", "fr"):
        preview = build_five_layers_preview_items(
            workspace_id="ws-mermaid",
            user_id="u-1",
            pack_key="sdlc",
            user_prefs=user_prefs,
            ws_settings=ws_settings,
            team_instr="",
            locale=loc,
            workspace_display_name="Architecture",
            user_display_name="Alice",
            plugin_capabilities=caps,
        )
        assembled = builder.assemble_prompt(
            user_prompt="",
            human_profile_archetype="ARCHITECT",
            workspace_id="ws-mermaid",
            intent="QA_COACHING",
            locale=loc,
            workspace_display_name="Architecture",
            pack_key="sdlc",
            user_id="u-1",
            user_display_name="Alice",
            user_prefs=user_prefs,
            ws_settings=ws_settings,
            team_instr="",
            plugin_capabilities=caps,
        )
        assert [b.layer_id for b in assembled.layers] == [
            "1_CONSTITUTION",
            "2_PACK_METIER",
            "3_EQUIPE",
            "4_ESPACE",
            "5_UTILISATEUR",
        ]
        assert [b.immutable for b in assembled.layers] == [True, True, False, False, False]
        assert [b.content_sha256 for b in assembled.layers] == [p.sha256 for p in preview]
        assert '<plugin_formatting_capabilities untrusted="true">' in assembled.layers[1].content
        assert MERMAID_PLUGIN_ID in assembled.layers[1].content
        assert '<plugin_formatting_capabilities untrusted="true">' in assembled.layers[3].content
        assert MERMAID_PLUGIN_ID in assembled.layers[3].content


@pytest.mark.asyncio
async def test_assistant_turn_engine_forwards_plugin_capabilities() -> None:
    engine = AssistantTurnEngine()
    plan = await engine.n2_plan_and_assemble_async(
        _member_user(),
        workspace_id="ws-mermaid",
        user_prompt="Draw a simple flowchart",
        locale="en",
        plugin_capabilities=(build_mermaid_prompt_capability(pack_kind="CUSTOM"),),
    )
    assert '<plugin_formatting_capabilities untrusted="true">' in plan.system_instructions
    assert MERMAID_PLUGIN_ID in plan.system_instructions
    assert MERMAID_PROMPT_CAPABILITY_SNIPPET in plan.system_instructions


def test_mermaid_validate_catalog_gating_and_read_only_descriptor() -> None:
    disabled_ctx = AssistantToolCatalogContext(
        workspace_id="ws-1", user_id="u-1", mermaid_validator_enabled=False
    )
    assert all(
        d.tool_name != MERMAID_VALIDATE_TOOL_NAME
        for d in build_authorized_tool_catalog(disabled_ctx)
    )

    enabled_ctx = AssistantToolCatalogContext(
        workspace_id="ws-1",
        user_id="u-1",
        user_role="OBSERVER",
        user_permissions=frozenset({"read"}),
        mermaid_validator_enabled=True,
    )
    catalog = build_authorized_tool_catalog(enabled_ctx)
    desc = next(d for d in catalog if d.tool_name == MERMAID_VALIDATE_TOOL_NAME)
    assert desc.category == "plugin_validator"
    assert desc.read_only is True
    assert desc.is_si_write is False
    assert desc.human_authored_required is False
    assert desc.required_permission == "read"
    assert desc.sandbox_tier == "NONE"


@pytest.mark.parametrize(
    ("source", "expected_valid", "expected_type", "error_substr"),
    [
        ("flowchart LR\n  A --> B", True, "flowchart", None),
        (
            "\n\n```mermaid\nsequenceDiagram\n  A->>B: ping\n"
            "  alt ok\n    B-->>A: pong\n  end\n```\n",
            True,
            "sequenceDiagram",
            None,
        ),
        ("erDiagram\n  USER ||--o{ ORDER : places", True, "erDiagram", None),
        (
            "%%{\n  init: {'theme': 'dark'}\n}%%\ngraph TD\n"
            "  subgraph S1\n    A>flag] --> B\n  end",
            True,
            "graph",
            None,
        ),
        ("", False, None, "empty"),
        ("%% comment only", False, None, "No Mermaid diagram header"),
        ("notADiagram\n  A --> B", False, None, "Unsupported or missing"),
        ("flowchart LR\n  subgraph S1\n    A --> B", False, "flowchart", "Unclosed subgraph"),
        ("flowchart LR\n  A --> B\n  end", False, "flowchart", "Unexpected 'end'"),
        ("flowchart LR\n  A[label --> B", False, "flowchart", "Unclosed '['"),
        ('flowchart LR\n  A["oops] --> B', False, "flowchart", "Unclosed double-quoted"),
        (
            "flowchart LR\n  A[<script>alert(1)</script>] --> B",
            False,
            "flowchart",
            "Forbidden active markup",
        ),
        (
            'flowchart LR\n  click A "javascript:alert(1)"',
            False,
            "flowchart",
            "Forbidden active markup",
        ),
        (
            "flowchart LR\n  A[<foreignObject></foreignObject>] --> B",
            False,
            "flowchart",
            "Forbidden active markup",
        ),
    ],
)
def test_validate_mermaid_syntax_matrix(
    source: str,
    expected_valid: bool,
    expected_type: str | None,
    error_substr: str | None,
) -> None:
    res = validate_mermaid_syntax(source)
    assert res["tool"] == MERMAID_VALIDATE_TOOL_NAME
    assert res["valid"] is expected_valid
    assert res["diagram_type"] == expected_type
    if error_substr:
        assert any(error_substr in err for err in res["errors"]), res["errors"]


def test_validate_mermaid_syntax_enforces_256kb_cap() -> None:
    oversized = "flowchart LR\n" + ("A --> B\n" * (MAX_MERMAID_SOURCE_BYTES // 6))
    res = validate_mermaid_syntax(oversized)
    assert res["valid"] is False
    assert res["byte_length"] > MAX_MERMAID_SOURCE_BYTES
    assert any("262144" in err for err in res["errors"])


@pytest.mark.asyncio
async def test_mermaid_validator_executes_through_governed_router_steps_a_to_e() -> None:
    router = GovernedAssistantToolRouter(pii_scrubber=PiiReversibleScrubber())
    ctx = AssistantToolCatalogContext(
        workspace_id="11111111-1111-1111-1111-111111111111",
        user_id="u-mermaid-1",
        user_role="CONTRIBUTOR",
        user_permissions=frozenset({"read", "execute"}),
        mermaid_validator_enabled=True,
    )
    catalog = router.build_authorized_catalog(ctx)

    ok_res = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="turn-1",
            iteration=0,
            tool_call_id="call-1",
            tool_name=MERMAID_VALIDATE_TOOL_NAME,
            arguments={"source": "flowchart LR\n  A[alice@example.com] --> B"},
            workspace_id=ctx.workspace_id,
            user_id="u-mermaid-1",
            user_role="CONTRIBUTOR",
            execution_identity="passthrough",
            delegated_permissions=frozenset({"read"}),
            user_identity=_member_user(),
        ),
        catalog=catalog,
    )
    assert ok_res.verdict == "EXECUTED"
    assert ok_res.audit_event_type == "ASSISTANT_TOOL_INVOKED"
    assert "alice@example.com" not in ok_res.delimited_output

    denied_res = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="turn-2",
            iteration=0,
            tool_call_id="call-2",
            tool_name=MERMAID_VALIDATE_TOOL_NAME,
            arguments={"source": "flowchart LR\n  A --> B"},
            workspace_id=ctx.workspace_id,
            user_id="u-obs-1",
            user_role="OBSERVER",
            execution_identity="passthrough",
            delegated_permissions=frozenset(),
        ),
        catalog=catalog,
    )
    assert denied_res.verdict == "DENIED"
    assert denied_res.audit_event_type == "ASSISTANT_TOOL_DENIED"
