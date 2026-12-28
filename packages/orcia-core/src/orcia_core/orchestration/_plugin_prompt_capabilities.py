"""Plugin Formatting Capabilities Prompt Isolation Helpers (`AD-26`, `PREREQ-26.6`)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from orcia_core.observability.prompt_sanitization import neutralize_untrusted_text
from orcia_core.orchestration.assistant_profile_adaptation import sanitize_layer_marker_tags

MAX_PLUGIN_CAPABILITY_CHARS = 800
MAX_TOTAL_PLUGIN_CAPABILITIES_CHARS = 2400
MERMAID_PLUGIN_ID = "orcia.builtin.mermaid"
MERMAID_PROMPT_CAPABILITY_SNIPPET = (
    "You may emit fenced ```mermaid code blocks for architecture, flow, sequence, ER, or state "
    "diagrams. Supported headers include flowchart, graph, sequenceDiagram, classDiagram, "
    "stateDiagram-v2, erDiagram, gantt, pie, mindmap, and timeline. Keep diagrams concise, avoid "
    "HTML/script tags, and validate complex syntax with mermaid.validate when available."
)

PluginPackKind = Literal["SYSTEM", "CUSTOM", "IMPORTED"]


@dataclass(frozen=True, slots=True)
class PluginPromptCapabilitySpec:
    """Declarative `contributes.promptCapabilities` snippet contributed by an active plugin."""

    plugin_id: str
    snippet: str
    pack_kind: PluginPackKind = "CUSTOM"


def _sanitize_plugin_id(plugin_id: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.:-]", "_", (plugin_id or "plugin").strip())
    return cleaned[:64] or "plugin"


def _sanitize_snippet(raw_snippet: str) -> str:
    if not isinstance(raw_snippet, str):
        return ""
    capped = raw_snippet.strip()[:MAX_PLUGIN_CAPABILITY_CHARS]
    neutral = neutralize_untrusted_text(capped)
    return sanitize_layer_marker_tags(neutral).strip()


def format_plugin_formatting_capabilities_block(
    capabilities: Sequence[PluginPromptCapabilitySpec],
    *,
    max_total_chars: int = MAX_TOTAL_PLUGIN_CAPABILITIES_CHARS,
) -> str:
    """Format sanitized, length-capped `<plugin_formatting_capabilities>` delimiter block."""
    if not capabilities or max_total_chars <= 0:
        return ""
    lines: list[str] = []
    used_chars = 0
    for cap in capabilities:
        safe_snippet = _sanitize_snippet(cap.snippet)
        if not safe_snippet:
            continue
        remaining = max_total_chars - used_chars
        if remaining <= 0:
            break
        if len(safe_snippet) > remaining:
            safe_snippet = safe_snippet[:remaining]
        pid = _sanitize_plugin_id(cap.plugin_id)
        safe_prefix = sanitize_layer_marker_tags(neutralize_untrusted_text(f"[{pid}]"))
        lines.append(f"- {safe_prefix} {safe_snippet}")
        used_chars += len(safe_snippet)
    if not lines:
        return ""
    return (
        '<plugin_formatting_capabilities untrusted="true">\n'
        + "\n".join(lines)
        + "\n</plugin_formatting_capabilities>"
    )


def split_plugin_capabilities_by_layer(
    capabilities: Sequence[PluginPromptCapabilitySpec],
) -> tuple[str, str]:
    """Split plugin capabilities into Layer 2 (`SYSTEM`) and Layer 4 (workspace-activated)."""
    if not capabilities:
        return "", ""
    system_caps: list[PluginPromptCapabilitySpec] = []
    ws_caps: list[PluginPromptCapabilitySpec] = []
    for cap in capabilities:
        if str(cap.pack_kind).strip().upper() == "SYSTEM":
            system_caps.append(cap)
        else:
            ws_caps.append(cap)
    total_remaining = MAX_TOTAL_PLUGIN_CAPABILITIES_CHARS
    l2_block = format_plugin_formatting_capabilities_block(
        system_caps, max_total_chars=total_remaining
    )
    sys_used = sum(
        len(_sanitize_snippet(c.snippet)) for c in system_caps if _sanitize_snippet(c.snippet)
    )
    ws_budget = max(0, MAX_TOTAL_PLUGIN_CAPABILITIES_CHARS - min(sys_used, total_remaining))
    l4_block = format_plugin_formatting_capabilities_block(ws_caps, max_total_chars=ws_budget)
    return l2_block, l4_block


def build_mermaid_prompt_capability(
    *, pack_kind: PluginPackKind = "CUSTOM"
) -> PluginPromptCapabilitySpec:
    """Return Mermaid's concise Layer 2 (`SYSTEM`) or Layer 4 (`CUSTOM`) formatting snippet."""
    return PluginPromptCapabilitySpec(
        plugin_id=MERMAID_PLUGIN_ID,
        snippet=MERMAID_PROMPT_CAPABILITY_SNIPPET,
        pack_kind=pack_kind,
    )


__all__ = [
    "MAX_PLUGIN_CAPABILITY_CHARS",
    "MAX_TOTAL_PLUGIN_CAPABILITIES_CHARS",
    "MERMAID_PLUGIN_ID",
    "MERMAID_PROMPT_CAPABILITY_SNIPPET",
    "PluginPackKind",
    "PluginPromptCapabilitySpec",
    "build_mermaid_prompt_capability",
    "format_plugin_formatting_capabilities_block",
    "split_plugin_capabilities_by_layer",
]
