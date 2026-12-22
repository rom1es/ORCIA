#!/usr/bin/env python3
"""Deterministic single-command FinOps forensic audit bundle (dev-only, 0-token)."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.finops_audit_forensics import (  # noqa: E402
    analyze_transcript_forensics,
)
from scripts.agent_check_lib.finops_audit_meta import (  # noqa: E402
    compute_tlr_attribution,
    evaluate_wave3_compliance,
    list_projects,
    lookup_conversation_metadata,
    resolve_current_worktree_root,
    resolve_project_by_name,
    resolve_project_by_worktree,
    resolve_summaries_db,
)
from scripts.agent_check_lib.finops_audit_render import (  # noqa: E402
    format_audit_markdown,
    format_projects_markdown,
)
from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    exclude_active_conversation,
    resolve_project_conv_ids,
    resolve_target_transcripts_with_workflow,
    resolve_transcripts_dir,
)
from scripts.agent_check_lib.token_parser import analyze_transcript  # noqa: E402
from scripts.agent_token_report import (  # noqa: E402
    CostModelConfig,
    aggregate_reports,
    load_cost_config,
)

_SHORTSTAT_RE = re.compile(
    r"(?:(?P<files>\d+)\s+files?\s+changed)?"
    r"(?:[,\s]*(?P<ins>\d+)\s+insertions?\(\+\))?"
    r"(?:[,\s]*(?P<del>\d+)\s+deletions?\(-\))?"
)
_ANOMALY_KIND_ORDER: dict[str, int] = {
    "unrecognized_model": 0,
    "other_cold_miss": 1,
    "async_task_wakeup_cold_miss": 2,
}


def _extract_git_churn(git_commit: str | None, git_range: str | None) -> dict[str, int] | None:
    if not git_commit and not git_range:
        return None
    is_range = bool(git_commit and ".." in git_commit) or (not git_commit and bool(git_range))
    target = str(git_commit or git_range)
    cmd = (
        ["git", "diff", "--numstat", target]
        if is_range
        else ["git", "show", "--shortstat", "--format=", target]
    )
    try:
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if not out:
        return {"files": 0, "insertions": 0, "deletions": 0, "total_churn": 0}
    if is_range:
        rows = [ln.split("\t") for ln in out.splitlines() if ln.count("\t") >= 2]
        if not rows:
            return None
        ins = sum(int(r[0]) for r in rows if r[0].isdigit())
        dele = sum(int(r[1]) for r in rows if r[1].isdigit())
        return {"files": len(rows), "insertions": ins, "deletions": dele, "total_churn": ins + dele}
    m = _SHORTSTAT_RE.search(out)
    if not m:
        return None
    ins, dele = int(m.group("ins") or 0), int(m.group("del") or 0)
    return {
        "files": int(m.group("files") or 0),
        "insertions": ins,
        "deletions": dele,
        "total_churn": ins + dele,
    }


def build_audit_bundle(
    *,
    files: list[Path],
    cost_cfg: CostModelConfig,
    scope: dict[str, Any],
    db_path: Path | None,
    tlr_dir: Path | None,
    stories_count: int | None = None,
    git_churn: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Assemble a complete JSON-serializable FinOps audit bundle."""
    report = aggregate_reports([analyze_transcript(f) for f in files], cost_config=cost_cfg)
    forensics = [analyze_transcript_forensics(f, cost_cfg) for f in files]
    matched_ids = list(report.get("matched_conv_ids") or [])
    meta, project_counts = lookup_conversation_metadata(db_path, matched_ids)

    total_wtu = float(report.get("weighted_cost_units", 0.0))
    tlr_attr = compute_tlr_attribution(tlr_dir, matched_ids, total_wtu)
    compliance = evaluate_wave3_compliance(report, forensics, stories_count=stories_count)

    cliff_events = sorted(
        [c for f in forensics for c in f["cliffs"]],
        key=lambda item: (-float(item["excess_wtu"]), item["conv_id"], item["step_index"]),
    )
    cliff_by_cat: dict[str, dict[str, Any]] = {}
    for ev in cliff_events:
        slot = cliff_by_cat.setdefault(
            str(ev["trigger_category"]), {"count": 0, "fresh_input": 0, "excess_wtu": 0.0}
        )
        slot["count"] += 1
        slot["fresh_input"] += int(ev["fresh_input"])
        slot["excess_wtu"] = round(float(slot["excess_wtu"]) + float(ev["excess_wtu"]), 2)

    lifecycle_totals: Counter[str] = Counter()
    all_lenses: set[str] = set()
    verbose_turns: list[dict[str, Any]] = []
    top_turns_pool: list[dict[str, Any]] = []
    anomalies_pool: list[dict[str, Any]] = []
    error_count = wrong_flag_errors = multi_prompt_convs = 0
    error_previews: list[str] = []
    total_tail_wtu = 0.0
    for f in forensics:
        lifecycle_totals.update(f["lifecycle_counts"])
        all_lenses.update(f["review_lenses"])
        verbose_turns.extend(f["verbose_output_turns"])
        top_turns_pool.extend(f["top_turns"])
        anomalies_pool.extend(f.get("anomalies") or [])
        error_count += int(f["error_tool_count"])
        wrong_flag_errors += int(f["wrong_flag_errors"])
        total_tail_wtu += float(f["post_close_tail_wtu"])
        if int(f["user_input_count"]) > 1:
            multi_prompt_convs += 1
        for prev in f["error_previews"]:
            if len(error_previews) < 8:
                error_previews.append(f"{f['conv_id'][:8]}: {prev}")

    peaks_by_id = {str(p["conv_id"]): p for p in (report.get("per_conversation_peaks") or [])}
    per_conv_rows = [
        {
            "conv_id": str(f["conv_id"]),
            "role": str(peaks_by_id.get(str(f["conv_id"]), {}).get("role") or "root"),
            "title": str(meta.get(str(f["conv_id"]), {}).get("title") or ""),
            "turns": int(f["turns"]),
            "user_inputs": int(f["user_input_count"]),
            "wtu": float(f["wtu"]),
            "peak_context": int(
                peaks_by_id.get(str(f["conv_id"]), {}).get("peak_context_tokens", 0)
            ),
            "plan_turns": int(f["plan_turns"]),
            "plan_peak": int(f["plan_peak_tokens"]),
            "max_plan_est_tokens": int(f["max_plan_est_tokens"]),
            "cliffs": len(f["cliffs"]),
            "post_close_tail_wtu": float(f["post_close_tail_wtu"]),
        }
        for f in sorted(forensics, key=lambda item: (-float(item["wtu"]), item["conv_id"]))
    ]

    ws_projects = dict(sorted(project_counts.items()))
    scope_out = dict(scope)
    if ws_projects:
        first_pid = next(iter(ws_projects))
        scope_out.setdefault("workspace_project_id", first_pid)
        scope_out.setdefault("workspace_conversation_count", ws_projects[first_pid])
        scope_out["workspace_projects"] = ws_projects

    wtu_per_1k = (
        round(total_wtu / (git_churn["total_churn"] / 1000.0), 2)
        if git_churn and git_churn.get("total_churn", 0) > 0
        else None
    )
    seen_unrec: set[tuple[str, str]] = set()
    dedup_anomalies: list[dict[str, Any]] = []
    for item in sorted(
        anomalies_pool,
        key=lambda a: (
            _ANOMALY_KIND_ORDER.get(str(a["kind"]), 9),
            str(a["conv_id"]),
            int(a["step_index"]),
        ),
    ):
        if item["kind"] == "unrecognized_model":
            key = (str(item["conv_id"]), str(item["model"]))
            if key in seen_unrec:
                continue
            seen_unrec.add(key)
        dedup_anomalies.append(item)

    return {
        "scope": scope_out,
        "telemetry": report,
        "git_churn": git_churn,
        "wtu_per_1k_loc": wtu_per_1k,
        "compliance": compliance,
        "per_conversation": per_conv_rows,
        "cliffs": {
            "count": len(cliff_events),
            "by_category": cliff_by_cat,
            "events": cliff_events[:15],
        },
        "forensics_summary": {
            "lifecycle_counts": dict(sorted(lifecycle_totals.items())),
            "review_lenses": sorted(all_lenses),
            "error_tool_count": error_count,
            "wrong_flag_errors": wrong_flag_errors,
            "error_previews": error_previews,
            "multi_prompt_conversations": multi_prompt_convs,
            "post_close_tail_wtu": round(total_tail_wtu, 2),
            "verbose_output_turns": sorted(verbose_turns, key=lambda t: -int(t["output_tokens"]))[
                :10
            ],
            "top_turns": sorted(top_turns_pool, key=lambda t: -float(t["wtu"]))[:5],
            "anomalies": dedup_anomalies[:3],
        },
        "tlr_attribution": tlr_attr,
    }


def _err(msg: str) -> int:
    print(f"ERROR: {msg}", file=sys.stderr)
    return 2


def _write_output(rendered: str, output: Path | None) -> None:
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="ORCIA single-command FinOps forensic audit tool.")
    p.add_argument("--conv", action="append", default=[])
    p.add_argument("--plan", type=Path, default=None)
    p.add_argument("--project-id", default=None)
    p.add_argument("--project-name", default=None)
    p.add_argument("--current-worktree", action="store_true")
    p.add_argument("--list-projects", action="store_true")
    p.add_argument("--story", default=None)
    p.add_argument("--transcripts-dir", default=None)
    p.add_argument("--summaries-db", type=Path, default=None)
    p.add_argument(
        "--tlr-dir",
        type=Path,
        default=_REPO_ROOT / "docs/implementation-artifacts/tech-lead-reports",
    )
    p.add_argument("--no-tlr", action="store_true")
    p.add_argument("--git-commit", default=None)
    p.add_argument("--git-range", default=None)
    p.add_argument("--stories-count", type=int, default=None)
    p.add_argument("--max-project-convs", type=int, default=40)
    p.add_argument("--allow-large-project", action="store_true")
    p.add_argument("--no-subagents", action="store_true")
    p.add_argument("--no-workflow-children", action="store_true")
    p.add_argument("--cost-config", type=Path, default=None)
    p.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p.add_argument("--output", type=Path, default=None)
    p.add_argument("--strict", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for deterministic FinOps audit bundle generation."""
    args = _build_parser().parse_args(argv)
    proj_flags = (args.project_id, args.project_name, args.current_worktree)
    if args.list_projects and any((args.conv, args.plan, args.story, *proj_flags)):
        return _err("--list-projects cannot be combined with target flags.")
    if sum(bool(x) for x in proj_flags) > 1:
        return _err("Pass only one of --project-id, --project-name, or --current-worktree.")
    if args.list_projects:
        tdir = resolve_transcripts_dir(
            args.transcripts_dir, os.environ.get("ORCIA_TRANSCRIPTS_DIR"), has_explicit_target=True
        )
        db = args.summaries_db if args.summaries_db else resolve_summaries_db(None, tdir)
        if db is None or not db.is_file():
            return _err(f"conversation_summaries.db not found ({db}).")
        projs = list_projects(db)
        out = (
            json.dumps(projs, indent=2, sort_keys=True)
            if args.format == "json"
            else format_projects_markdown(projs)
        )
        _write_output(out, args.output)
        return 0

    has_target = bool(any(c.strip() for c in args.conv) or args.plan or any(proj_flags))
    tdir = resolve_transcripts_dir(
        args.transcripts_dir,
        os.environ.get("ORCIA_TRANSCRIPTS_DIR"),
        has_explicit_target=has_target,
    )
    if tdir is None or not tdir.is_dir():
        print(f"SKIP: transcripts directory not found ({tdir})", file=sys.stderr)
        return 0

    db_path = resolve_summaries_db(args.summaries_db, tdir)
    project_id = (args.project_id or "").strip() or None
    worktree_root: Path | None = None
    matched_ws_sample = ""
    excluded_active_conv_id: str | None = None
    if args.current_worktree:
        worktree_root = resolve_current_worktree_root()
        resolved = resolve_project_by_worktree(db_path, worktree_root)
        if resolved is None:
            return _err(f"No project matched '{worktree_root}' in {db_path}. Try --list-projects.")
        project_id, _, matched_ws_sample = resolved
    elif args.project_name:
        resolved = resolve_project_by_name(db_path, args.project_name)
        if resolved is None:
            return _err(f"No project matched --project-name={args.project_name!r} in {db_path}")
        project_id, _, matched_ws_sample = resolved

    raw_convs = list(args.conv)
    env_conv_id = os.environ.get("ANTIGRAVITY_CONVERSATION_ID")
    if project_id:
        proj_convs = resolve_project_conv_ids(project_id, tdir=tdir, summaries_db=db_path)
        active_env = (env_conv_id or "").strip() or None
        explicit = {c.strip() for raw in args.conv for c in raw.split(",") if c.strip()}
        if active_env and active_env not in explicit:
            proj_convs, excluded_active_conv_id = exclude_active_conversation(
                proj_convs, active_conv_id=active_env, tdir=tdir
            )
        if len(proj_convs) > args.max_project_convs and not args.allow_large_project:
            return _err(
                f"Project '{project_id}' resolves {len(proj_convs)} conversations "
                f"(exceeds --max-project-convs={args.max_project_convs}). "
                "Pass --conv <uuid> or --allow-large-project."
            )
        raw_convs = [*proj_convs, *args.conv]
        env_conv_id = None
    convs, files, workflow_children = resolve_target_transcripts_with_workflow(
        tdir,
        raw_convs=raw_convs,
        plan_path=args.plan,
        env_conv_id=env_conv_id,
        project_id=None,
        summaries_db=db_path,
        story=args.story,
        include_subagents=not args.no_subagents,
        include_workflow_children=not args.no_workflow_children and project_id is None,
    )
    if not project_id and not convs:
        return _err("--conv, --plan, --project-id, --project-name, or --current-worktree required.")

    repro_parts = [
        ".venv/bin/python",
        "scripts/agent_finops_audit.py",
        *(argv if argv is not None else sys.argv[1:]),
    ]
    bundle = build_audit_bundle(
        files=files,
        cost_cfg=load_cost_config(args.cost_config),
        scope={
            "reproduce_command": " ".join(repro_parts),
            "project_id": project_id,
            "project_name": args.project_name,
            "worktree_root": str(worktree_root) if worktree_root is not None else None,
            "workspace_sample": matched_ws_sample or None,
            "excluded_active_conv_id": excluded_active_conv_id,
            "workflow_children_discovered": len(workflow_children),
            "workflow_child_conv_ids": workflow_children,
        },
        db_path=db_path,
        tlr_dir=None if args.no_tlr else args.tlr_dir,
        stories_count=args.stories_count,
        git_churn=_extract_git_churn(args.git_commit, args.git_range),
    )
    rendered = (
        json.dumps(bundle, indent=2, sort_keys=True)
        if args.format == "json"
        else format_audit_markdown(bundle)
    )
    _write_output(rendered, args.output)
    return 1 if args.strict and int(bundle["telemetry"]["conversations_matched"]) == 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
