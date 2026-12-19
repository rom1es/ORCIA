"""Unified Localized `AssistantPromptBuilder` (`AD-15`, `H-25`, `H-31`, `Story 26.2`)."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Any

from orcia_core.orchestration._assistant_conversational_locales import get_conversational_locale
from orcia_core.orchestration._assistant_conversational_prompt import (
    format_mentioned_agents_prompt_section as format_mentioned_agents_prompt_section,
)
from orcia_core.orchestration._plugin_prompt_capabilities import (
    PluginPromptCapabilitySpec,
    split_plugin_capabilities_by_layer,
)
from orcia_core.orchestration.assistant_governance_models import (
    AssembledLayerPreviewItem,
    UserLayerPreferences,
    WorkspaceLayerSettings,
)
from orcia_core.orchestration.assistant_harness_types import (
    AssembledAssistantPrompt,
    AssistantIntentKind,
    PromptLayerBlock,
)
from orcia_core.orchestration.assistant_profile_adaptation import (
    resolve_profile_adaptation,
    resolve_profile_copy_for_locale,
    sanitize_layer_marker_tags,
)
from orcia_core.orchestration.assistant_prompt_locales import get_prompt_locale_bundle
from orcia_core.orchestration.assistant_prompt_preview import (
    build_five_layers_preview_items,
    format_governance_and_folder_sections,
    format_system_instructions_text,
    resolve_human_workspace_label,
)
from orcia_core.orchestration.assistant_prompt_preview import (
    resolve_default_hat as resolve_default_hat,
)
from orcia_core.orchestration.errors import ImmutableHarnessBoundaryError
from orcia_kernel.context_ports import (
    AssistantWorkflowBlueprint,
    ContextSliceRecord,
    VectorSearchHitRecord,
)


def _sha256_str(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AssistantPromptBuilder:
    """Single source of truth for 5-layer prompt assembly, system instructions, and previews."""

    def assemble_prompt(
        self,
        *,
        user_prompt: str,
        human_profile_archetype: str,
        workspace_id: str,
        intent: AssistantIntentKind,
        ontology_concepts: tuple[dict[str, Any], ...] = (),
        ontology_axioms: tuple[dict[str, Any], ...] = (),
        context_slices: tuple[ContextSliceRecord, ...] = (),
        vector_hits: tuple[VectorSearchHitRecord, ...] = (),
        workflow_blueprint: AssistantWorkflowBlueprint | None = None,
        locale: str = "fr",
        workspace_display_name: str | None = None,
        pack_key: str | None = None,
        user_id: str = "",
        user_display_name: str | None = None,
        user_prefs: UserLayerPreferences | None = None,
        ws_settings: WorkspaceLayerSettings | None = None,
        team_instr: str = "",
        plugin_capabilities: Sequence[PluginPromptCapabilitySpec] = (),
    ) -> AssembledAssistantPrompt:
        """Assemble all 5 layers with canonical IDs and Tab 3 preview SHA-256 parity."""
        bundle = get_prompt_locale_bundle(locale)
        cloc = get_conversational_locale(locale)
        profile_spec = resolve_profile_adaptation(human_profile_archetype)
        cited_uris: list[str] = []
        stale_warnings: list[str] = []
        fanout_lines: list[str] = []
        for s in context_slices:
            cited_uris.append(s.source_uri)
            if s.is_stale and s.stale_warning_marker:
                stale_warnings.append(f"{s.source_uri}: {s.stale_warning_marker}")
            fanout_lines.append(
                f"- [{s.source_kind}] {s.source_uri} ({s.content_sha256[:19]}): "
                f"{sanitize_layer_marker_tags(s.text_excerpt)}"
            )
        for h in vector_hits:
            if h.source_uri not in cited_uris:
                cited_uris.append(h.source_uri)
            if h.is_stale and h.stale_warning_marker:
                stale_warnings.append(f"{h.source_uri}: {h.stale_warning_marker}")
            fanout_lines.append(
                f"- [VECTOR_RRF={h.rrf_score:.4f}] {h.source_uri} ({h.chunk_key}): "
                f"{sanitize_layer_marker_tags(h.injected_content[:180])}"
            )

        if user_prefs is not None or ws_settings is not None:
            eff_user_prefs = user_prefs or UserLayerPreferences(
                user_id=user_id, workspace_id=workspace_id, default_hat=human_profile_archetype
            )
            eff_ws_settings = ws_settings or WorkspaceLayerSettings(workspace_id=workspace_id)
            preview = build_five_layers_preview_items(
                workspace_id=workspace_id,
                user_id=user_id or eff_user_prefs.user_id,
                pack_key=pack_key,
                user_prefs=eff_user_prefs,
                ws_settings=eff_ws_settings,
                team_instr=team_instr,
                locale=locale,
                workspace_display_name=workspace_display_name,
                user_display_name=user_display_name,
                ontology_concepts=ontology_concepts,
                ontology_axioms=ontology_axioms,
                plugin_capabilities=plugin_capabilities,
            )
            layer_4_content = preview[3].content
            if fanout_lines:
                layer_4_content = (
                    f"{layer_4_content}\n{cloc.context_heading}:\n"
                    + "\n".join(fanout_lines)
                    + f"\n{cloc.evidence_citation_rule}"
                )
            layer_5_content = preview[4].content
            if user_prompt:
                layer_5_content = (
                    f"{layer_5_content}\n{bundle.user_message_label}: "
                    f"{sanitize_layer_marker_tags(user_prompt)}"
                )
            layers = (
                PromptLayerBlock(
                    layer_id=preview[0].layer_code,
                    layer_order=1,
                    immutable=preview[0].immutable,
                    content_sha256=_sha256_str(preview[0].content),
                    content=preview[0].content,
                ),
                PromptLayerBlock(
                    layer_id=preview[1].layer_code,
                    layer_order=2,
                    immutable=preview[1].immutable,
                    content_sha256=_sha256_str(preview[1].content),
                    content=preview[1].content,
                ),
                PromptLayerBlock(
                    layer_id=preview[2].layer_code,
                    layer_order=3,
                    immutable=preview[2].immutable,
                    content_sha256=_sha256_str(preview[2].content),
                    content=preview[2].content,
                ),
                PromptLayerBlock(
                    layer_id=preview[3].layer_code,
                    layer_order=4,
                    immutable=preview[3].immutable,
                    content_sha256=_sha256_str(layer_4_content),
                    content=layer_4_content,
                ),
                PromptLayerBlock(
                    layer_id=preview[4].layer_code,
                    layer_order=5,
                    immutable=preview[4].immutable,
                    content_sha256=_sha256_str(layer_5_content),
                    content=layer_5_content,
                ),
            )
            system_prompt = "\n\n".join(block.content for block in layers[:4])
            return AssembledAssistantPrompt(
                layers=layers,
                system_prompt=system_prompt,
                user_prompt=layer_5_content,
                constitutional_sha256=layers[0].content_sha256,
                profile_adaptation=profile_spec,
                cited_uris=tuple(cited_uris),
                stale_warnings=tuple(stale_warnings),
            )

        workspace_label = resolve_human_workspace_label(
            workspace_id, workspace_display_name, locale=locale
        )
        l2_plugins_block, l4_plugins_block = split_plugin_capabilities_by_layer(plugin_capabilities)
        layer_1 = PromptLayerBlock(
            layer_id="1_CONSTITUTION",
            layer_order=1,
            immutable=True,
            content_sha256=_sha256_str(bundle.constitutional_layer_1),
            content=bundle.constitutional_layer_1,
        )

        concept_lines = [
            f"- Concept [{c.get('level', 'L3')}] {c.get('canonical_term', c.get('key', ''))}: "
            f"{c.get('definition', '')}"
            for c in ontology_concepts
        ] or [bundle.no_ontology_concepts]
        axiom_lines = [
            f"- Axiom [IMMUTABLE={a.get('immutable', True)}] {a.get('axiom_key', '')}: "
            f"{a.get('formal_rule', '')}"
            for a in ontology_axioms
        ] or [bundle.base_axiom]
        layer_2_text = (
            f"{bundle.ontology_header}\n"
            f"{bundle.concepts_header}\n"
            + "\n".join(concept_lines)
            + f"\n{bundle.axioms_header}\n"
            + "\n".join(axiom_lines)
        )
        if l2_plugins_block:
            layer_2_text = f"{layer_2_text}\n{l2_plugins_block}"
        layer_2 = PromptLayerBlock(
            layer_id="2_PACK_METIER",
            layer_order=2,
            immutable=True,
            content_sha256=_sha256_str(layer_2_text),
            content=layer_2_text,
        )

        reg_label, indicators, prefix = resolve_profile_copy_for_locale(profile_spec, locale=locale)
        layer_3_text = (
            f"{cloc.profile_heading}:\n"
            f"{bundle.archetype_label}: {profile_spec.archetype}\n"
            f"{bundle.register_label}: {reg_label}\n"
            f"{bundle.indicators_label}: {', '.join(indicators)}\n"
            f"{bundle.prefix_label}: {prefix}"
        )
        layer_3 = PromptLayerBlock(
            layer_id="3_EQUIPE",
            layer_order=3,
            immutable=False,
            content_sha256=_sha256_str(layer_3_text),
            content=layer_3_text,
        )

        if not fanout_lines:
            fanout_lines.append(bundle.empty_fanout_tpl.format(workspace_id=workspace_label))
            fanout_lines.append(cloc.empty_evidence_guard)
        else:
            fanout_lines.append(cloc.evidence_citation_rule)

        layer_4_text = f"{cloc.context_heading}:\n" + "\n".join(fanout_lines)
        if l4_plugins_block:
            layer_4_text = f"{layer_4_text}\n{l4_plugins_block}"
        layer_4 = PromptLayerBlock(
            layer_id="4_ESPACE",
            layer_order=4,
            immutable=False,
            content_sha256=_sha256_str(layer_4_text),
            content=layer_4_text,
        )

        composer_note = (
            bundle.blueprint_tpl.format(
                workflow_uri=workflow_blueprint.workflow_uri, title=workflow_blueprint.title
            )
            if workflow_blueprint is not None
            else bundle.no_blueprint
        )
        layer_5_text = (
            f"{cloc.intent_heading}:\n"
            f"{bundle.workspace_label}: {workspace_label}\n"
            f"{bundle.intent_label}: {intent}\n"
            f"{composer_note}\n"
            f"{bundle.user_message_label}: {sanitize_layer_marker_tags(user_prompt)}"
        )
        layer_5 = PromptLayerBlock(
            layer_id="5_UTILISATEUR",
            layer_order=5,
            immutable=False,
            content_sha256=_sha256_str(layer_5_text),
            content=layer_5_text,
        )

        layers = (layer_1, layer_2, layer_3, layer_4, layer_5)
        system_prompt = "\n\n".join(block.content for block in layers[:4])
        return AssembledAssistantPrompt(
            layers=layers,
            system_prompt=system_prompt,
            user_prompt=layer_5_text,
            constitutional_sha256=layer_1.content_sha256,
            profile_adaptation=profile_spec,
            cited_uris=tuple(cited_uris),
            stale_warnings=tuple(stale_warnings),
        )

    def format_governance_and_folder_block(
        self,
        *,
        response_tone: str | None = None,
        response_format: str | None = None,
        personal_instructions: str | None = None,
        workspace_instructions: str | None = None,
        folder_pinned_notes: str | None = None,
        locale: str = "fr",
    ) -> str:
        """Build sanitized Layer 4 Workspace, Layer 5 User prefs & Folder Notes blocks."""
        return format_governance_and_folder_sections(
            response_tone=response_tone,
            response_format=response_format,
            personal_instructions=personal_instructions,
            workspace_instructions=workspace_instructions,
            folder_pinned_notes=folder_pinned_notes,
            locale=locale,
        )

    def build_system_instructions(
        self,
        *,
        hat: str,
        speed_mode: str,
        requested_tier: str | None = None,
        thinking_effort: str | None = None,
        system_instructions_override: str | None = None,
        allow_system_override: bool = False,
        assembled_5_layers_prompt: str | None = None,
        ontology_concepts_summary: str | None = None,
        federated_evidence_summary: str | None = None,
        response_tone: str | None = None,
        response_format: str | None = None,
        personal_instructions: str | None = None,
        workspace_instructions: str | None = None,
        folder_pinned_notes: str | None = None,
        locale: str = "fr",
        has_evidence: bool | None = None,
        pack_key: str | None = None,
        plugin_capabilities: Sequence[PluginPromptCapabilitySpec] = (),
    ) -> str:
        """Build complete conversational system prompt (`AD-15`, `Story 30.2`)."""
        if system_instructions_override and system_instructions_override.strip():
            if not allow_system_override:
                raise ImmutableHarnessBoundaryError(
                    detail_override="Layer 1 constitutional harness cannot be overridden."
                )
            return system_instructions_override.strip()

        custom_block = self.format_governance_and_folder_block(
            response_tone=response_tone,
            response_format=response_format,
            personal_instructions=personal_instructions,
            workspace_instructions=workspace_instructions,
            folder_pinned_notes=folder_pinned_notes,
            locale=locale,
        )
        l2_plugins, l4_plugins = split_plugin_capabilities_by_layer(plugin_capabilities)
        rendered = format_system_instructions_text(
            hat=hat,
            speed_mode=speed_mode,
            requested_tier=requested_tier,
            thinking_effort=thinking_effort,
            assembled_5_layers_prompt=assembled_5_layers_prompt,
            ontology_concepts_summary=ontology_concepts_summary,
            federated_evidence_summary=federated_evidence_summary,
            custom_block=custom_block,
            locale=locale,
            has_evidence=has_evidence,
            pack_key=pack_key,
        )
        if l2_plugins or l4_plugins:
            cap_sections = "\n\n".join(s for s in (l2_plugins, l4_plugins) if s)
            return f"{rendered}\n\n{cap_sections}".strip()
        return rendered

    def build_five_layers_preview(
        self,
        *,
        workspace_id: str,
        user_id: str,
        pack_key: str | None,
        user_prefs: UserLayerPreferences,
        ws_settings: WorkspaceLayerSettings,
        team_instr: str,
        locale: str = "fr",
        workspace_display_name: str | None = None,
        user_display_name: str | None = None,
        ontology_concepts: tuple[dict[str, Any], ...] = (),
        ontology_axioms: tuple[dict[str, Any], ...] = (),
        plugin_capabilities: Sequence[PluginPromptCapabilitySpec] = (),
    ) -> tuple[AssembledLayerPreviewItem, ...]:
        """Assemble the 5-layer preview tuple with sanitized mutable layers and `locale`."""
        return build_five_layers_preview_items(
            workspace_id=workspace_id,
            user_id=user_id,
            pack_key=pack_key,
            user_prefs=user_prefs,
            ws_settings=ws_settings,
            team_instr=team_instr,
            locale=locale,
            workspace_display_name=workspace_display_name,
            user_display_name=user_display_name,
            ontology_concepts=ontology_concepts,
            ontology_axioms=ontology_axioms,
            plugin_capabilities=plugin_capabilities,
        )
