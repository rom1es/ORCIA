"""Read-Only Mermaid Syntax Validator Tool Descriptor & Checker (`AD-26`, `REQ-12`)."""

from __future__ import annotations

import re
from typing import Any

from orcia_core.ports.assistant_tool_executor_port import AuthorizedToolDescriptor

MERMAID_VALIDATE_TOOL_NAME = "mermaid.validate"
MAX_MERMAID_SOURCE_BYTES = 256 * 1024

_FENCE_START_RE = re.compile(r"^\s*```(?:mermaid)?\s*$", re.IGNORECASE)
_FENCE_END_RE = re.compile(r"^\s*```\s*$")
_UNSAFE_MARKUP_RE = re.compile(
    r"<\s*(?:script|foreignObject)\b|(?:javascript|vbscript)\s*:|\bon[a-z]+\s*=",
    re.IGNORECASE,
)
_HEADER_RE = re.compile(
    r"^(flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|"
    r"erDiagram|gantt|pie|mindmap|timeline|journey|gitGraph|quadrantChart|"
    r"requirementDiagram|xychart-beta|sankey-beta|C4Context|C4Container|"
    r"C4Component|C4Dynamic|C4Deployment|kanban|block-beta|packet-beta|"
    r"architecture-beta|radar-beta|treemap-beta|zenuml)\b"
)
_ER_CARDINALITY_RE = re.compile(r"[|}o][|o](?:--|\.\.)[|o][|{o]")
_ASYMMETRIC_NODE_RE = re.compile(r"([A-Za-z0-9_])>([^\n\[\]]+)\]")
_SUBGRAPH_START_RE = re.compile(r"^\s*subgraph\b", re.IGNORECASE)
_SUBGRAPH_END_RE = re.compile(r"^\s*end\s*$", re.IGNORECASE)

_BRACKET_PAIRS = {"(": ")", "[": "]", "{": "}"}
_CLOSING_BRACKETS = {v: k for k, v in _BRACKET_PAIRS.items()}


def _strip_optional_mermaid_fence(source: str) -> str:
    normalized = source.strip().replace("\r\n", "\n")
    lines = normalized.split("\n")
    if len(lines) >= 2 and _FENCE_START_RE.match(lines[0]) and _FENCE_END_RE.match(lines[-1]):
        return "\n".join(lines[1:-1]).strip()
    return normalized


def _check_balanced_delimiters(text: str, *, diagram_type: str | None = None) -> list[str]:
    errors: list[str] = []
    stack: list[tuple[str, int]] = []
    in_double_quote = False
    in_directive = False
    for line_no, raw_line in enumerate(text.split("\n"), start=1):
        stripped = raw_line.strip()
        if in_directive:
            if "}%%" in stripped:
                in_directive = False
            continue
        if stripped.startswith("%%{"):
            if "}%%" not in stripped:
                in_directive = True
            continue
        if stripped.startswith("%%"):
            continue
        scan_line = raw_line
        if diagram_type == "erDiagram":
            scan_line = _ER_CARDINALITY_RE.sub(" ", scan_line)
        elif diagram_type in ("flowchart", "graph"):
            scan_line = _ASYMMETRIC_NODE_RE.sub(r"\1", scan_line)
        for ch in scan_line:
            if ch == '"':
                in_double_quote = not in_double_quote
                continue
            if in_double_quote:
                continue
            if ch in _BRACKET_PAIRS:
                stack.append((ch, line_no))
            elif ch in _CLOSING_BRACKETS:
                expected = _CLOSING_BRACKETS[ch]
                if not stack or stack[-1][0] != expected:
                    errors.append(f"Unmatched closing '{ch}' on line {line_no}.")
                    return errors
                stack.pop()
    if in_double_quote:
        errors.append("Unclosed double-quoted string literal.")
    if stack:
        opener, line_no = stack[-1]
        errors.append(f"Unclosed '{opener}' opened on line {line_no}.")
    return errors


def validate_mermaid_syntax(source: str) -> dict[str, Any]:
    """Perform deterministic, read-only structural validation of a Mermaid diagram."""
    raw = source if isinstance(source, str) else ""
    raw_bytes = len(raw.encode("utf-8"))
    if raw_bytes > MAX_MERMAID_SOURCE_BYTES:
        return {
            "tool": MERMAID_VALIDATE_TOOL_NAME,
            "valid": False,
            "diagram_type": None,
            "line_count": 0,
            "byte_length": raw_bytes,
            "errors": [
                f"Mermaid diagram exceeds the {MAX_MERMAID_SOURCE_BYTES} byte payload cap "
                f"({raw_bytes} bytes)."
            ],
        }
    body = _strip_optional_mermaid_fence(raw)
    byte_length = len(body.encode("utf-8"))
    line_count = len(body.split("\n")) if body else 0

    if not body:
        return {
            "tool": MERMAID_VALIDATE_TOOL_NAME,
            "valid": False,
            "diagram_type": None,
            "line_count": 0,
            "byte_length": 0,
            "errors": ["Mermaid diagram source is empty."],
        }

    errors: list[str] = []
    if _UNSAFE_MARKUP_RE.search(body):
        errors.append("Forbidden active markup detected in diagram.")

    diagram_type: str | None = None
    header_found = False
    subgraph_depth = 0
    in_directive = False
    for line_no, raw_line in enumerate(body.split("\n"), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        if in_directive:
            if "}%%" in stripped:
                in_directive = False
            continue
        if stripped.startswith("%%{"):
            if "}%%" not in stripped:
                in_directive = True
            continue
        if stripped.startswith("%%"):
            continue
        if not header_found:
            header_found = True
            match = _HEADER_RE.match(stripped)
            if match is None:
                errors.append(
                    f"Unsupported or missing Mermaid diagram header on line {line_no}: "
                    f"{stripped[:48]!r}."
                )
            else:
                diagram_type = match.group(1)
            continue
        if diagram_type in ("flowchart", "graph"):
            if _SUBGRAPH_START_RE.match(stripped):
                subgraph_depth += 1
            elif _SUBGRAPH_END_RE.match(stripped):
                subgraph_depth -= 1
                if subgraph_depth < 0:
                    errors.append(
                        f"Unexpected 'end' without matching 'subgraph' on line {line_no}."
                    )
                    subgraph_depth = 0

    if in_directive:
        errors.append("Unclosed Mermaid directive block (missing '}%%').")
    if not header_found:
        errors.append("No Mermaid diagram header found (comments only).")
    if subgraph_depth > 0:
        errors.append(f"Unclosed subgraph block(s): {subgraph_depth} missing 'end'.")

    errors.extend(_check_balanced_delimiters(body, diagram_type=diagram_type))
    return {
        "tool": MERMAID_VALIDATE_TOOL_NAME,
        "valid": len(errors) == 0,
        "diagram_type": diagram_type,
        "line_count": line_count,
        "byte_length": byte_length,
        "errors": errors,
    }


def build_mermaid_validator_descriptor(workspace_id: str) -> AuthorizedToolDescriptor:
    """Build the read-only `mermaid.validate` descriptor for `GovernedAssistantToolRouter`."""
    return AuthorizedToolDescriptor(
        tool_name=MERMAID_VALIDATE_TOOL_NAME,
        description=(
            "Validate Mermaid diagram syntax, header type, payload cap (<= 256 KB), and "
            "structural safety in read-only mode before rendering."
        ),
        parameters_schema={
            "type": "object",
            "properties": {
                "source": {
                    "type": "string",
                    "description": "Raw Mermaid diagram definition (optionally fenced).",
                }
            },
            "required": ["source"],
            "additionalProperties": False,
        },
        category="plugin_validator",
        read_only=True,
        is_si_write=False,
        human_authored_required=False,
        source_uri_or_scope=f"orcia://workspaces/{workspace_id}/plugins/mermaid/validate",
        required_permission="read",
        sandbox_tier="NONE",
        timeout_s=5.0,
    )


__all__ = [
    "MAX_MERMAID_SOURCE_BYTES",
    "MERMAID_VALIDATE_TOOL_NAME",
    "build_mermaid_validator_descriptor",
    "validate_mermaid_syntax",
]
