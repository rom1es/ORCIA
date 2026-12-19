"""Shared untrusted-text & prompt-tag neutralization helpers (`AD-15`, `AD-19`, `AD-26`)."""

from __future__ import annotations

import re

from orcia_core.observability.logging import scrub_sensitive_text

_MARKER_TAG_RE = re.compile(
    r"\[((?:"
    r"LAYER|CONSTITUTIONAL|ONTOLOGY|HUMAN_PROFILE|ADAPTATION|"
    r"FEDERATED_CONTEXT_FANOUT|CONVERSATIONAL_INTENT|"
    r"SERVER_EVIDENCE_TABLE|TABLE_PREUVES_SERVEUR|"
    r"NO_HUMAN_ANCHOR_WRITE|NO_GATE_SELF_APPROVAL|"
    r"EXPLICIT_PROVENANCE_URI|STALE_WARNING"
    r")(?:[_\s:=-]*[^\]]*)?)\]",
    re.IGNORECASE,
)
_TOOL_TAG_OPEN_RE = re.compile(r"<\s*untrusted_tool_output\b", re.IGNORECASE)
_TOOL_TAG_CLOSE_RE = re.compile(r"<\s*/\s*untrusted_tool_output\b", re.IGNORECASE)
_PLUGIN_CAP_OPEN_RE = re.compile(r"<\s*plugin_formatting_capabilities\b", re.IGNORECASE)
_PLUGIN_CAP_CLOSE_RE = re.compile(r"<\s*/\s*plugin_formatting_capabilities\b", re.IGNORECASE)


def neutralize_untrusted_text(raw_text: str) -> str:
    """Scrub secrets and escape `[LAYER_*]`, `<untrusted_tool_output>`, and plugin tags."""
    scrubbed = scrub_sensitive_text(raw_text)
    neutralized = _MARKER_TAG_RE.sub(r"(escaped:\1)", scrubbed)
    neutralized = _TOOL_TAG_CLOSE_RE.sub("&lt;/untrusted_tool_output", neutralized)
    neutralized = _TOOL_TAG_OPEN_RE.sub("&lt;untrusted_tool_output", neutralized)
    neutralized = _PLUGIN_CAP_CLOSE_RE.sub("&lt;/plugin_formatting_capabilities", neutralized)
    neutralized = _PLUGIN_CAP_OPEN_RE.sub("&lt;plugin_formatting_capabilities", neutralized)
    return neutralized


__all__ = ["neutralize_untrusted_text"]
