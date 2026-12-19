"""Deterministic 0-token Tech Lead Report (TLR) generator library."""

from __future__ import annotations

from scripts.tlr_generator_lib.lineage import (
    GitLineage,
    TlrValidationError,
    collect_git_lineage,
    load_and_validate_gate_verdict,
    load_optional_json,
)
from scripts.tlr_generator_lib.mutmut_render import (
    format_mutmut_table,
    load_mutmut_results,
    load_triage_fallback,
    resolve_default_scout_pack,
)
from scripts.tlr_generator_lib.parsers import (
    PlanDocument,
    parse_and_validate_ad17_table,
    parse_plan_document,
    parse_yaml_frontmatter,
    resolve_plan_and_ticket,
    sanitize_story_slug,
)
from scripts.tlr_generator_lib.renderer import (
    TlrInputs,
    derive_tlr_filename,
    render_tlr_markdown,
    route_execution_tasks,
)

__all__ = [
    "GitLineage",
    "PlanDocument",
    "TlrInputs",
    "TlrValidationError",
    "collect_git_lineage",
    "derive_tlr_filename",
    "format_mutmut_table",
    "load_and_validate_gate_verdict",
    "load_mutmut_results",
    "load_optional_json",
    "load_triage_fallback",
    "parse_and_validate_ad17_table",
    "parse_plan_document",
    "parse_yaml_frontmatter",
    "render_tlr_markdown",
    "resolve_default_scout_pack",
    "resolve_plan_and_ticket",
    "route_execution_tasks",
    "sanitize_story_slug",
]
