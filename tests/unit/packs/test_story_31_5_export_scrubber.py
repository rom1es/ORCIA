"""Unit tests for Story 31.5 export scrubber, tenant loader & leak scanner (`<= 280 L`)."""

from __future__ import annotations

import pytest
from uuid_utils import uuid7

from orcia_core.packs._internal._pack_export_infra_loader import (
    extract_host as _extract_host,
)
from orcia_core.packs._internal._pack_export_scrubber import (
    TenantInfraIdentifiers,
    _is_forbidden_host_or_ip,
    scan_rendered_files_for_leaks,
)
from orcia_core.packs._internal._pack_export_scrubber_mappers import (
    debind_ref_value,
    normalize_model_tier,
    normalize_skill_ref,
)
from orcia_core.packs.errors import PackPiiOrInfraLeakError
from orcia_core.packs.models import PackSlotSpec

pytestmark = pytest.mark.story("31.5")


def test_host_ip_and_tier_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify SSRF/private host checks, model tier normalization & slot de-binding."""
    monkeypatch.setenv("ORCIA_LLM_ALLOWED_PRIVATE_HOSTS", "llm-internal.example.net")
    assert _extract_host("https://api.example.com:8443/v1") == "api.example.com"
    assert _extract_host("http://[::1") == ""
    assert not _is_forbidden_host_or_ip("json-schema.org", frozenset())
    assert _is_forbidden_host_or_ip("169.254.169.254", frozenset())
    assert _is_forbidden_host_or_ip("100.100.100.200", frozenset())
    assert _is_forbidden_host_or_ip("10.0.1.5", frozenset())
    assert _is_forbidden_host_or_ip("service.internal", frozenset())
    assert _is_forbidden_host_or_ip("tenant-host.corp", frozenset({"tenant-host.corp"}))
    assert not _is_forbidden_host_or_ip("api.github.com", frozenset())

    assert normalize_model_tier("fast") == "simple"
    assert normalize_model_tier("reasoning") == "complex"
    assert normalize_model_tier("gpt-4o-custom") == "medium"
    assert normalize_skill_ref("orcia://workspaces/ws-1/skills/lint-code") == "lint-code"
    assert normalize_skill_ref("/pack-a/lint-code") == "lint-code"

    ds_uuid = str(uuid7())
    infra = TenantInfraIdentifiers(
        datasource_slots_by_ref={
            ds_uuid: {
                "slot_key": "repo_main",
                "scheme": "git",
                "connector_kind": "git",
                "source_nature": "SOURCE_CODE",
            }
        }
    )
    slots: dict[str, PackSlotSpec] = {}
    assert (
        debind_ref_value(ds_uuid, pack_slug="my-pack", infra=infra, slots_by_key=slots)
        == "slot://repo_main"
    )
    assert "repo_main" in slots
    assert (
        debind_ref_value("slot://extra_kb", pack_slug="my-pack", infra=infra, slots_by_key=slots)
        == "slot://extra_kb"
    )
    assert (
        debind_ref_value(
            "orcia://workspaces/ws-1/agents/helper",
            pack_slug="my-pack",
            infra=infra,
            slots_by_key=slots,
        )
        == "orcia://packs/my-pack/agents/helper"
    )
    assert (
        debind_ref_value(
            "pack://old/skills/lint", pack_slug="my-pack", infra=infra, slots_by_key=slots
        )
        == "orcia://packs/my-pack/skills/lint"
    )


def test_leak_scanner_rejects_pii_secrets_uuids_and_private_hosts() -> None:
    """Verify O(1) leak scanner fails closed with `PackPiiOrInfraLeakError`."""
    ws_uuid = str(uuid7())
    infra = TenantInfraIdentifiers(
        tenant_uuids=frozenset({ws_uuid}),
        tenant_emails=frozenset({"secret.owner@company.com"}),
        tenant_hosts=frozenset({"gitlab.corp.internal"}),
    )
    bad_cases: list[dict[str, bytes]] = [
        {"agents/a.agent.md": f"Workspace {ws_uuid} instructions.".encode()},
        {"agents/a.agent.md": b"Contact alice@example.org for details."},
        {"apm.yml": b"name: p\nauthor: secret.owner@company.com\n"},
        {"apm.yml": b"name: p\ndescription: ping somebody@public.org\n"},
        {"workflows/wf.yaml": b"endpoint: http://169.254.169.254/latest/meta-data"},
        {"workflows/wf.yaml": b"endpoint: https://gitlab.corp.internal/repo"},
        {"agents/a.agent.md": b"Use token sk-abcdefghijklmnopqrstuvwxyz123456"},
        {"agents/a.agent.md": b"Ref vault://orcia/datasources/ws/secret"},
        {"agents/a.agent.md": b"Authorization: Bearer super_secret_token_99999"},
        {
            "workflows/wf.yaml": (
                b"dsn: postgresql://" + b"user:pass" + b"@db.corp.local:5432/orcia"
            )
        },
        {"workflows/wf.yaml": b"cache: redis://10.0.0.5:6379/0"},
        {"agents/a.agent.md": b"Connect ::1 or fe80::1 directly."},
        {"apm.yml": b"name: p\nquick_actions:\n  - label: ping me@public.org\n"},
    ]
    for files in bad_cases:
        with pytest.raises(PackPiiOrInfraLeakError) as exc_info:
            scan_rendered_files_for_leaks(files, infra)
        assert exc_info.value.http_status == 422
        assert exc_info.value.leak_findings

    clean_files = {
        "apm.yml": (
            b"name: clean\nversion: 1.0.0\nauthor: external@oss.org\n"
            b"maintainers:\n  - email: lead@oss.org\n"
        ),
        "apm.lock.yaml": b"bundle_sha256: abc\n",
        "policies/git-ro.policy.md": b"---\nuri_pattern: git://*\n---\nRead.\n",
        "agents/a.agent.md": (
            b"---\nname: Clean\n$schema: https://json-schema.org/draft/2020-12/schema\n"
            b"---\nFollow slot://repo rules.\n"
        ),
    }
    scan_rendered_files_for_leaks(clean_files, infra)


def test_workflow_and_vsm_v2_scrubber_debinds_all_nested_branches() -> None:
    """Cover workflow v2 and VSM v2 scrubbing helpers and recursive de-binding."""
    from orcia_core.packs._internal._pack_export_workflow_scrubber import (
        _scrub_controls_pipeline,
        _scrub_value_recursive,
        scrub_vsm_v2_spec,
        scrub_workflow_v2_spec,
    )

    ds_uuid = str(uuid7())
    leak_uuid = str(uuid7())
    infra = TenantInfraIdentifiers(
        tenant_uuids=frozenset({leak_uuid, ds_uuid}),
        tenant_emails=frozenset({"owner@corp.internal"}),
        datasource_slots_by_ref={
            ds_uuid: {
                "slot_key": "git_repo",
                "scheme": "git",
                "connector_kind": "git",
                "source_nature": "SOURCE_CODE",
            }
        },
    )
    slots: dict[str, PackSlotSpec] = {}

    assert _scrub_value_recursive(42, pack_slug="p", infra=infra, slots_by_key=slots) == 42
    assert (
        _scrub_value_recursive(
            "owner@corp.internal", pack_slug="p", infra=infra, slots_by_key=slots
        )
        == ""
    )
    assert _scrub_value_recursive(leak_uuid, pack_slug="p", infra=infra, slots_by_key=slots) == ""
    assert (
        _scrub_value_recursive(ds_uuid, pack_slug="p", infra=infra, slots_by_key=slots)
        == "slot://git_repo"
    )
    assert (
        _scrub_controls_pipeline("not-a-dict", pack_slug="p", infra=infra, slots_by_key=slots)
        == "not-a-dict"
    )
    scrubbed_raw = _scrub_controls_pipeline(
        {"deterministic": ["non-dict-det"], "non_deterministic": ["non-dict-nd"]},
        pack_slug="p",
        infra=infra,
        slots_by_key=slots,
    )
    assert scrubbed_raw == {"deterministic": ["non-dict-det"], "non_deterministic": ["non-dict-nd"]}

    wf = scrub_workflow_v2_spec(
        {
            "id": "wf-1",
            "slug": "wf-1",
            "title": "WF 1",
            "pack_id": "workspace",
            "model_override": "claude-3-7-sonnet",
            "global_system_prompt_or_ref": "orcia://workspaces/ws-1/skills/guide",
            "knowledge_feedback_target_agent": "orcia://workspaces/ws-1/agents/curator",
            "allowed_delegate_agents": ["orcia://workspaces/ws-1/agents/helper"],
            "contract": {
                "output_schema_uri": "pack://old/schemas/out.json",
                "parameters": [
                    {
                        "name": "repo",
                        "label": "Repo",
                        "catalog_entity_uri_pattern": ds_uuid,
                    },
                    {"name": "plain", "label": "Plain"},
                ],
            },
            "controls": {
                "deterministic": [
                    {
                        "id": "det-1",
                        "name": "Det",
                        "short_label": "D",
                        "runner_plugin_id": "markdown_contract_runner",
                        "verifies_description": "v",
                        "on_ko_behavior": "fail",
                        "config": {"email": "owner@corp.internal", "retries": 2},
                    },
                ],
                "non_deterministic": [
                    {
                        "id": "nd-1",
                        "name": "ND 1",
                        "short_label": "N1",
                        "evaluator_type": "adversarial_agent",
                        "agent_ref": "orcia://workspaces/ws-1/agents/judge",
                        "model_override": "gpt-4o-mini",
                        "verifies_description": "v",
                        "on_ko_behavior": "warn",
                    },
                    {
                        "id": "nd-2",
                        "name": "ND 2",
                        "short_label": "N2",
                        "evaluator_type": "self_check",
                        "agent_ref": "",
                        "model_override": "simple",
                        "verifies_description": "v",
                        "on_ko_behavior": "warn",
                    },
                ],
            },
            "sub_steps": [
                "non-dict-step",
                {
                    "id": "s1",
                    "name": "Step 1",
                    "short_label": "S1",
                    "trigger_condition_label": "Start",
                    "role_description": "Dev",
                    "instruction_prompt_or_ref": "orcia://workspaces/ws-1/skills/check",
                    "output_description": "Out",
                    "checkpoint_label": "OK",
                    "allowed_rag_sources": [ds_uuid],
                    "skill_refs": ["orcia://workspaces/ws-1/skills/lint"],
                    "toolbox_mcp_permissions": [{"source": ds_uuid}],
                },
            ],
        },
        pack_slug="my-pack",
        infra=infra,
        slots_by_key=slots,
    )
    assert wf.pack_id == "orcia-pack-my-pack"
    assert wf.model_override == "medium"
    assert wf.contract.parameters[0].catalog_entity_uri_pattern == "slot://git_repo"
    assert wf.sub_steps[0].toolbox_mcp_permissions == [{"source": "slot://git_repo"}]

    wf_minimal = scrub_workflow_v2_spec(
        {
            "id": "wf-min",
            "slug": "wf-min",
            "title": "WF Min",
            "pack_id": "workspace",
            "model_override": "auto",
            "contract": {},
        },
        pack_slug="my-pack",
        infra=infra,
        slots_by_key=slots,
    )
    assert wf_minimal.model_override == "auto"

    vsm = scrub_vsm_v2_spec(
        {
            "id": "vsm-1",
            "slug": "vsm-1",
            "title": "VSM 1",
            "subtitle": "Sub",
            "source_note": "Note",
            "guiding_principle": "Principle",
            "pack_id": "workspace",
            "knowledge_foundation": {"author": "owner@corp.internal"},
            "agents_catalog": {"lead": {"ref": "orcia://workspaces/ws-1/agents/lead"}},
            "phases": [{"id": "p1", "label": "P1"}],
            "nodes": [
                {
                    "node_type": "step",
                    "num": "1",
                    "phase_id": "p1",
                    "title": "Build",
                    "linked_workflow_id": "orcia://workspaces/ws-1/workflows/wf-1",
                    "agent_ref": "orcia://workspaces/ws-1/agents/dev",
                    "human_co_author": "owner@corp.internal",
                    "tools_actuel": [ds_uuid],
                    "tools_ia": ["slot://git_repo"],
                    "input_actuel": "in",
                    "input_ia": "in",
                    "output_actuel": "out",
                    "output_ia": "out",
                    "actor_actuel": "dev",
                    "actor_ia": "agent",
                    "validation_actuel": "ok",
                    "validation_ia": "ok",
                    "controls": {"deterministic": [], "non_deterministic": []},
                }
            ],
        },
        pack_slug="my-pack",
        infra=infra,
        slots_by_key=slots,
    )
    assert vsm.pack_id == "orcia-pack-my-pack"
    assert vsm.knowledge_foundation["author"] == ""

    vsm_empty_nodes = scrub_vsm_v2_spec(
        {
            "id": "vsm-2",
            "slug": "vsm-2",
            "title": "VSM 2",
            "subtitle": "Sub",
            "source_note": "Note",
            "guiding_principle": "Principle",
            "pack_id": "workspace",
            "phases": [],
            "nodes": [],
        },
        pack_slug="my-pack",
        infra=infra,
        slots_by_key=slots,
    )
    assert vsm_empty_nodes.nodes == []
