"""Anti-Injection Delimiters & Secret/PII Scrubbing for Tool Outputs (`Story 26.6b`, `AD-26`)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from orcia_core.observability.logging import (
    scrub_secrets_only_dict,
    scrub_secrets_only_text,
    scrub_sensitive_text,
)
from orcia_core.permissions.connector_invoker import scrub_connector_secrets
from orcia_core.ports.pii_scrubber_port import PiiScrubberPort

_MARKER_TAG_RE = re.compile(
    r"\[((?:"
    r"LAYER|CONSTITUTIONAL|ONTOLOGY|HUMAN_PROFILE|ADAPTATION|"
    r"FEDERATED_CONTEXT_FANOUT|CONVERSATIONAL_INTENT|"
    r"SERVER_EVIDENCE_TABLE|TABLE_PREUVES_SERVEUR|"
    r"NO_HUMAN_ANCHOR_WRITE|NO_GATE_SELF_APPROVAL|"
    r"EXPLICIT_PROVENANCE_URI|STALE_WARNING"
    r")(?:[_\s:=-]+[^\]]*)?)\]",
    re.IGNORECASE,
)
_TOOL_TAG_OPEN_RE = re.compile(r"<\s*untrusted_tool_output\b", re.IGNORECASE)
_TOOL_TAG_CLOSE_RE = re.compile(r"<\s*/\s*untrusted_tool_output\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ToolSanitizationOutcome:
    """Result of Step E secret scrubbing, reversible PII pseudonymization, and delimiting."""

    delimited_output: str
    raw_scrubbed_summary: str
    pii_redacted_count: int = 0


def neutralize_untrusted_text(raw_text: str) -> str:
    """Scrub secrets and escape `[LAYER_*]` / `<untrusted_tool_output>` prompt-injection tags."""
    scrubbed = scrub_sensitive_text(raw_text)
    neutralized = _MARKER_TAG_RE.sub(r"(escaped:\1)", scrubbed)
    neutralized = _TOOL_TAG_CLOSE_RE.sub("&lt;/untrusted_tool_output", neutralized)
    neutralized = _TOOL_TAG_OPEN_RE.sub("&lt;untrusted_tool_output", neutralized)
    return neutralized


def sanitize_untrusted_tool_output(
    *,
    tool_call_id: str,
    tool_name: str,
    payload: str | dict[str, Any],
    pii_scrubber: PiiScrubberPort | None = None,
    run_id: str | None = None,
) -> ToolSanitizationOutcome:
    """Scrub secrets first, pseudonymize PII via `PiiScrubberPort`, neutralize, and delimit."""
    pii_redacted_count = 0
    if pii_scrubber is not None:
        vault_run_id = (run_id or "").strip() or (tool_call_id or "").strip() or uuid4().hex
        if isinstance(payload, dict):
            secrets_scrubbed = scrub_secrets_only_dict(payload)
            pii_scrubbed_dict, _token_map, pii_redacted_count = pii_scrubber.scrub_payload(
                vault_run_id, secrets_scrubbed
            )
            scrubbed_dict = scrub_connector_secrets(pii_scrubbed_dict)
            raw_str = json.dumps(scrubbed_dict, ensure_ascii=False, sort_keys=True)
        else:
            secrets_scrubbed_str = scrub_secrets_only_text(str(payload))
            pii_res = pii_scrubber.scrub_text(vault_run_id, secrets_scrubbed_str)
            raw_str = pii_res.scrubbed_text
            pii_redacted_count = pii_res.redacted_count
    elif isinstance(payload, dict):
        scrubbed_dict = scrub_connector_secrets(payload)
        raw_str = json.dumps(scrubbed_dict, ensure_ascii=False, sort_keys=True)
    else:
        raw_str = str(payload)

    clean_body = neutralize_untrusted_text(raw_str)
    clean_call_id = re.sub(r"[^a-zA-Z0-9_.:-]", "_", tool_call_id or "call_1")
    clean_tool = re.sub(r"[^a-zA-Z0-9_.:-]", "_", tool_name or "tool")
    delimited = (
        f'<untrusted_tool_output tool_call_id="{clean_call_id}" '
        f'tool_name="{clean_tool}" untrusted="true">\n'
        f"{clean_body}\n"
        "</untrusted_tool_output>"
    )
    return ToolSanitizationOutcome(
        delimited_output=delimited,
        raw_scrubbed_summary=clean_body[:512],
        pii_redacted_count=pii_redacted_count,
    )


def wrap_untrusted_tool_output(
    *,
    tool_call_id: str,
    tool_name: str,
    payload: str | dict[str, Any],
    pii_scrubber: PiiScrubberPort | None = None,
    run_id: str | None = None,
) -> tuple[str, str]:
    """Scrub secrets/PII, neutralize injection markers, and wrap in delimited untrusted tags."""
    outcome = sanitize_untrusted_tool_output(
        tool_call_id=tool_call_id,
        tool_name=tool_name,
        payload=payload,
        pii_scrubber=pii_scrubber,
        run_id=run_id,
    )
    return outcome.delimited_output, outcome.raw_scrubbed_summary


__all__ = [
    "ToolSanitizationOutcome",
    "neutralize_untrusted_text",
    "sanitize_untrusted_tool_output",
    "wrap_untrusted_tool_output",
]
