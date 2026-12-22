#!/usr/bin/env python3
"""Deterministic 0-token Tech Lead Report (`R-CORE-11`) generator for BMAD v7.2."""

from __future__ import annotations

import argparse
import contextlib
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    discover_transcript_files,
    resolve_transcripts_dir,
)
from scripts.agent_check_lib.token_kpi import resolve_report_conv_ids  # noqa: E402
from scripts.agent_check_lib.token_parser import analyze_transcript  # noqa: E402
from scripts.tlr_generator_lib import (  # noqa: E402
    TlrInputs,
    TlrValidationError,
    collect_git_lineage,
    derive_tlr_filename,
    load_and_validate_gate_verdict,
    load_mutmut_results,
    load_optional_json,
    load_triage_fallback,
    parse_plan_document,
    render_tlr_markdown,
    resolve_default_scout_pack,
    resolve_plan_and_ticket,
    sanitize_story_slug,
)

from scripts import (  # noqa: E402
    agent_token_report,
    check_agent_rules,
    generate_tlr_index,
)

DEFAULT_SCOUT_PACK = Path(".agent_check/scout_pack.md")
DEFAULT_GATE_VERDICT = Path(".agent_check/gate_verdict.json")
DEFAULT_TOKEN_REPORT = Path(".agent_check/token_report.json")
DEFAULT_RULES_BYTES = Path(".agent_check/rules_bytes.json")
DEFAULT_REPORTS_DIR = Path("docs/implementation-artifacts/tech-lead-reports")


def _resolve_path(repo_root: Path, raw: Path) -> Path:
    return raw if raw.is_absolute() else repo_root / raw


def _auto_collect_token_report(plan_path: Path) -> dict[str, Any] | None:
    convs = resolve_report_conv_ids(
        None,
        plan_path=plan_path,
        env_conv_id=os.environ.get("ANTIGRAVITY_CONVERSATION_ID"),
    )
    if not convs:
        return None
    tdir = resolve_transcripts_dir(
        None, os.environ.get("ORCIA_TRANSCRIPTS_DIR"), has_explicit_target=True
    )
    if tdir is None or not tdir.is_dir():
        return None
    files = discover_transcript_files(tdir, convs=convs, include_subagents=True)
    cost_cfg = agent_token_report.load_cost_config(None)
    return agent_token_report.aggregate_reports(
        [analyze_transcript(f) for f in files], cost_config=cost_cfg
    )


def build_tlr_from_args(args: argparse.Namespace) -> tuple[Path, str]:
    """Validate inputs, collect deterministic lineage, and return `(out_path, markdown)`."""
    repo_root = args.repo_root.resolve()
    plan_arg = _resolve_path(repo_root, args.plan) if args.plan else None
    tdir_arg = _resolve_path(repo_root, args.ticket_dir) if args.ticket_dir else None

    plan_path, ticket_entry, resolved_story = resolve_plan_and_ticket(
        plan_path=plan_arg, ticket_dir=tdir_arg, ref=args.ref
    )
    plan_doc = parse_plan_document(plan_path)
    errors: list[str] = list(plan_doc.ad17_errors) if not args.allow_partial else []

    base_rev = (args.base_rev or str(plan_doc.frontmatter.get("baseline_revision") or "")).strip()
    if (not base_rev or base_rev.upper() == "NO_VCS") and not args.allow_partial:
        errors.append("Missing valid `baseline_revision` (got empty or `NO_VCS`).")

    verdict_path = _resolve_path(repo_root, args.gate_verdict)
    verdict_data, verdict_errors = load_and_validate_gate_verdict(
        verdict_path, allow_partial=args.allow_partial
    )
    errors.extend(verdict_errors)
    if errors:
        raise TlrValidationError("\n".join(errors))

    story_key = (
        sanitize_story_slug(args.story)
        or sanitize_story_slug(resolved_story)
        or sanitize_story_slug(args.ref)
        or sanitize_story_slug(str(plan_doc.frontmatter.get("ticket") or ""))
        or plan_path.stem.removesuffix("-plan")
    )
    title = str(
        ticket_entry.get("title")
        or plan_doc.frontmatter.get("title")
        or plan_path.stem.removesuffix("-plan")
    )
    if args.out is not None:
        out_path = _resolve_path(repo_root, args.out)
    else:
        fname = derive_tlr_filename(
            date=args.date,
            story_ref=story_key,
            title=title,
            plan_stem=plan_path.stem,
        )
        out_path = repo_root / DEFAULT_REPORTS_DIR / fname

    exclude_paths: list[str] = []
    with contextlib.suppress(ValueError):
        exclude_paths.append(out_path.resolve().relative_to(repo_root).as_posix())
    if args.sync_index or out_path.parent.resolve() == (repo_root / DEFAULT_REPORTS_DIR).resolve():
        with contextlib.suppress(ValueError):
            exclude_paths.append(
                (out_path.parent / "README.md").resolve().relative_to(repo_root).as_posix()
            )

    lineage = collect_git_lineage(
        repo_root,
        base_rev,
        allow_partial=args.allow_partial,
        head_rev=args.head_rev,
        exclude_paths=exclude_paths,
    )
    scout_path = resolve_default_scout_pack(repo_root, story_key, args.scout_pack)
    scout_text = scout_path.read_text(encoding="utf-8") if scout_path.is_file() else None
    mutmut_path = _resolve_path(repo_root, args.mutmut_results) if args.mutmut_results else None
    mutmut_results = load_mutmut_results(mutmut_path)
    triage_path = _resolve_path(repo_root, args.triage_json) if args.triage_json else None
    triage_fallback_md = load_triage_fallback(repo_root, story_key, triage_path)
    token_report = load_optional_json(_resolve_path(repo_root, args.token_report_json))
    if token_report is None:
        token_report = _auto_collect_token_report(plan_path)
    rules_bytes = load_optional_json(_resolve_path(repo_root, args.rules_bytes_json))
    if rules_bytes is None and (repo_root / "AGENTS.md").is_file():
        always_on = check_agent_rules.discover_always_on_rule_files(repo_root)
        rules_bytes = {
            "agents_md_bytes": len((repo_root / "AGENTS.md").read_bytes()),
            "always_on_total_bytes": check_agent_rules._collect_always_on_total_bytes(
                always_on, repo_root
            ),
        }

    inputs = TlrInputs(
        date=args.date,
        story_key=story_key,
        domain=args.domain,
        plan=plan_doc,
        ticket_entry=ticket_entry,
        scout_pack_text=scout_text,
        gate_verdict=verdict_data,
        token_report=token_report,
        rules_bytes=rules_bytes,
        lineage=lineage,
        base_rev=base_rev or "NO_VCS",
        mutmut_results=mutmut_results,
        triage_fallback_md=triage_fallback_md,
    )
    return out_path, render_tlr_markdown(inputs)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate a 0-token ORCIA Tech Lead Report.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--plan", type=Path, help="Path to `<leaf-stem>-plan.md`.")
    src.add_argument("--ticket-dir", type=Path, help="Epic or backlog ticket folder.")
    p.add_argument("--ref", default=None, help="Ticket ref/id when using `--ticket-dir`.")
    p.add_argument(
        "--story",
        default=None,
        help="Optional story ID for artifact auto-resolution and TLR header.",
    )
    p.add_argument("--scout-pack", type=Path, default=None)
    p.add_argument(
        "--mutmut-results",
        type=Path,
        default=None,
        help="Optional batch/single mutmut results JSON.",
    )
    p.add_argument(
        "--triage-json",
        type=Path,
        default=None,
        help="Optional fallback triage JSON when plan lacks `## Review Triage Log`.",
    )
    p.add_argument("--gate-verdict", type=Path, default=DEFAULT_GATE_VERDICT)
    p.add_argument("--token-report-json", type=Path, default=DEFAULT_TOKEN_REPORT)
    p.add_argument("--rules-bytes-json", type=Path, default=DEFAULT_RULES_BYTES)
    p.add_argument("--base-rev", default=None, help="Override `baseline_revision` SHA.")
    p.add_argument("--head-rev", default="HEAD", help="Target end revision (default: HEAD).")
    p.add_argument(
        "--date",
        default=datetime.now(UTC).strftime("%Y-%m-%d"),
        help="Report date in YYYY-MM-DD format.",
    )
    p.add_argument("--domain", default="General (feature)", help="Domain label for index.")
    p.add_argument("--out", type=Path, default=None, help="Explicit output TLR path.")
    p.add_argument("--repo-root", type=Path, default=_REPO_ROOT, help="Repository root.")
    p.add_argument("--sync-index", action="store_true", help="Regenerate README.md index.")
    p.add_argument("--allow-partial", action="store_true", help="Allow missing verdict/baseline.")
    p.add_argument("--check", action="store_true", help="Exit 1 if output is missing or differs.")
    args = p.parse_args(argv)
    if args.ticket_dir is not None and not args.ref:
        p.error("--ref is required when --ticket-dir is provided")
    return args


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `scripts/generate_story_tlr.py`."""
    args = _parse_args(argv)
    try:
        out_path, markdown = build_tlr_from_args(args)
    except TlrValidationError as exc:
        for line in str(exc).splitlines():
            print(f"FAIL [generate-tlr]: {line}", file=sys.stderr)
        return 1

    if args.check:
        if not out_path.is_file():
            print(f"FAIL [generate-tlr]: Missing TLR output at {out_path}", file=sys.stderr)
            return 1
        if out_path.read_text(encoding="utf-8") != markdown:
            print(f"FAIL [generate-tlr]: TLR drift detected at {out_path}", file=sys.stderr)
            return 1
        print(f"PASS [generate-tlr]: {out_path} is up to date")
        return 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(markdown, encoding="utf-8")
    if args.sync_index:
        generate_tlr_index.run(out_path.parent)
    print(f"PASS [generate-tlr]: wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
