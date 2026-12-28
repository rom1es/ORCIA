"""Read-Only CodeGraph Tool Descriptors for `GovernedAssistantToolRouter` (`REQ-15`)."""

from __future__ import annotations

from orcia_core.ports.assistant_tool_executor_port import AuthorizedToolDescriptor


def build_codegraph_descriptors(
    ready_repo_aliases: tuple[str, ...], *, workspace_id: str
) -> tuple[AuthorizedToolDescriptor, ...]:
    """Return the 5 read-only `codegraph_*` descriptors scoped to `READY` repo aliases."""
    aliases = tuple(dict.fromkeys(a.strip() for a in ready_repo_aliases if a and a.strip()))
    if not aliases:
        return ()
    alias_schema = {
        "type": "string",
        "enum": list(aliases),
        "description": "READY repository alias",
    }
    scope = f"orcia://workspaces/{workspace_id}/codegraph"
    return (
        AuthorizedToolDescriptor(
            tool_name="codegraph_locate_symbol",
            description="Locate definitions and declarations of symbols in a READY repository.",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repo_alias": dict(alias_schema),
                    "query": {"type": "string", "description": "Symbol name or substring"},
                    "kind": {"type": "string", "description": "Optional symbol kind filter"},
                },
                "required": ["repo_alias", "query"],
            },
            category="codegraph_read",
            read_only=True,
            is_si_write=False,
            human_authored_required=False,
            source_uri_or_scope=scope,
            required_permission="read",
            sandbox_tier="NONE",
            timeout_s=15.0,
        ),
        AuthorizedToolDescriptor(
            tool_name="codegraph_get_call_hierarchy",
            description="Get callers and callees for a symbol in a READY repository file.",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repo_alias": dict(alias_schema),
                    "symbol": {"type": "string", "description": "Symbol name"},
                    "file_path": {"type": "string", "description": "Relative repository file path"},
                    "direction": {
                        "type": "string",
                        "enum": ["callers", "callees", "both"],
                        "default": "both",
                    },
                },
                "required": ["repo_alias", "symbol", "file_path"],
            },
            category="codegraph_read",
            read_only=True,
            is_si_write=False,
            human_authored_required=False,
            source_uri_or_scope=scope,
            required_permission="read",
            sandbox_tier="NONE",
            timeout_s=15.0,
        ),
        AuthorizedToolDescriptor(
            tool_name="codegraph_find_references",
            description="Find code references for a symbol in a READY repository.",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repo_alias": dict(alias_schema),
                    "symbol": {"type": "string", "description": "Symbol name"},
                },
                "required": ["repo_alias", "symbol"],
            },
            category="codegraph_read",
            read_only=True,
            is_si_write=False,
            human_authored_required=False,
            source_uri_or_scope=scope,
            required_permission="read",
            sandbox_tier="NONE",
            timeout_s=15.0,
        ),
        AuthorizedToolDescriptor(
            tool_name="codegraph_calculate_blast_radius",
            description="Calculate blast radius and drift warnings for modified files.",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repo_alias": dict(alias_schema),
                    "modified_files": {"type": "array", "items": {"type": "string"}},
                    "run_lock_commit_sha": {"type": "string"},
                },
                "required": ["repo_alias", "modified_files"],
            },
            category="codegraph_read",
            read_only=True,
            is_si_write=False,
            human_authored_required=False,
            source_uri_or_scope=scope,
            required_permission="read",
            sandbox_tier="NONE",
            timeout_s=15.0,
        ),
        AuthorizedToolDescriptor(
            tool_name="codegraph_read_span",
            description="Read a bounded code span (max 250 lines) with anti-traversal check.",
            parameters_schema={
                "type": "object",
                "properties": {
                    "repo_alias": dict(alias_schema),
                    "file_path": {"type": "string", "description": "Relative repository file path"},
                    "start_line": {"type": "integer", "minimum": 1},
                    "end_line": {"type": "integer", "minimum": 1},
                },
                "required": ["repo_alias", "file_path", "start_line", "end_line"],
            },
            category="codegraph_read",
            read_only=True,
            is_si_write=False,
            human_authored_required=False,
            source_uri_or_scope=scope,
            required_permission="read",
            sandbox_tier="NONE",
            timeout_s=15.0,
        ),
    )


__all__ = ["build_codegraph_descriptors"]
