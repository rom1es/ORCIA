"""Markdown renderer for `scripts/agent_finops_audit.py` forensic bundles."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def format_audit_markdown(bundle: dict[str, Any]) -> str:
    """Render compact, reproducible Markdown ready for the audit report template."""
    sc = bundle["scope"]
    tel = bundle["telemetry"]
    if int(tel.get("conversations_matched", 0)) == 0:
        return "### FinOps Forensic Bundle\n> WARNING: 0 transcript files matched."

    total_wtu = float(tel["weighted_cost_units"])
    by_tier = tel.get("weighted_cost_by_tier") or {}
    deep_wtu = float(by_tier.get("deep", by_tier.get("pro", 0.0)))
    deep_pct = (deep_wtu / total_wtu * 100.0) if total_wtu > 0 else 0.0
    lines = [
        "### FinOps Forensic Bundle",
        f"- **Reproduce:** `{sc.get('reproduce_command', '')}`",
        f"- **Conversations:** `{tel['conversations_matched']}` "
        f"(root `{tel['root_conversations']}`, subagents `{tel['subagent_conversations']}`), "
        f"Turns: `{tel['turns']}`",
    ]
    if sc.get("workflow_children_discovered"):
        lines.append(
            f"- **Workflow Children:** `{sc['workflow_children_discovered']}` "
            "`self` workers discovered via `run_workflow` window"
        )
    if sc.get("workspace_project_id"):
        lines.append(
            f"- **Workspace Project:** `{sc['workspace_project_id']}` "
            f"(`{sc.get('workspace_conversation_count', 0)}` total convs in DB)"
        )
    if sc.get("excluded_active_conv_id"):
        lines.append(f"- **Excluded Active Conv:** `{sc['excluded_active_conv_id']}`")
    if bundle.get("wtu_per_1k_loc") is not None and bundle.get("git_churn"):
        ch = bundle["git_churn"]
        lines.append(
            f"- **Git Churn:** `{ch['files']}` files (`+{ch['insertions']}/-{ch['deletions']}`, "
            f"`{ch['total_churn']}` LOC) -> **`{bundle['wtu_per_1k_loc']:,.0f}` WtU / 1k LOC**"
        )
    lines.extend(
        [
            f"- **Weighted Cost:** `{total_wtu:,.2f}` WtU (`deep`: `{deep_pct:.1f}%`), "
            f"Cache Hit `{tel['cache_hit_rate'] * 100:.1f}%`, "
            f"Billed In `{tel['total_input_tokens']:,}` (fresh `{tel['fresh_input_tokens']:,}`), "
            f"Output `{tel['output_tokens']:,}`",
            f"- **Hygiene:** Dup reads `{tel['duplicate_read_rate'] * 100:.1f}%` "
            f"(`{tel['duplicate_read_file_calls']}/{tel['total_read_file_calls']}`), "
            f"`R-READ-02` `{tel['r_read_02_full_read_count']}`, "
            f"`&&` chains `{tel['shell_and_chain_count']}`, "
            f"raw `grep`/`rg` `{tel['raw_grep_or_rg_count']}`, "
            f"`edit_file` fails `{tel['edit_file_failure_count']}`",
            "",
            "#### Model Breakdown",
            "| Model | Tier | Turns | Billed Input | Cache Hit | Output | WtU | Share |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for model, mv in (tel.get("model_breakdown") or {}).items():
        lines.append(
            f"| `{model}` | `{mv['tier']}` | {mv['turns']} | {mv['total_input_tokens']:,} "
            f"| {mv['cache_hit_rate'] * 100:.1f}% | {mv['output_tokens']:,} "
            f"| {mv['weighted_cost_units']:,.2f} | {mv['cost_share_pct']:.1f}% |"
        )

    lines.extend(
        [
            "",
            "#### Wave 3 Compliance",
            "| Control | Target | Observed | Verdict |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for row in bundle["compliance"]:
        lines.append(
            f"| {row['control']} | {row['target']} | {row['observed']} | **{row['verdict']}** |"
        )

    lines.extend(
        [
            "",
            "#### Per-Conversation Breakdown (Top 15 by WtU)",
            "| Conv ID | Role | Title | Turns | Inputs | Peak | Cliffs | WtU |",
            "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in bundle["per_conversation"][:15]:
        title = (row["title"] or "-")[:40].replace("|", "/")
        lines.append(
            f"| `{row['conv_id'][:8]}` | `{row['role']}` | {title} | {row['turns']} "
            f"| {row['user_inputs']} | {row['peak_context']:,} | {row['cliffs']} "
            f"| {row['wtu']:,.0f} |"
        )

    cliffs = bundle["cliffs"]
    if cliffs["count"] > 0:
        lines.extend(
            [
                "",
                f"#### Exact KV-Cache Cliffs ({cliffs['count']} total, "
                f"`{tel['cliff_excess_wtu']:,.0f}` excess WtU)",
                "| Conv | Step | Trigger | Transition | Fresh In | Hit % | Gap (s) | Excess WtU |",
                "| :--- | ---: | :--- | :--- | ---: | ---: | ---: | ---: |",
            ]
        )
        for ev in cliffs["events"][:10]:
            gap = "-" if ev["idle_gap_s"] is None else f"{ev['idle_gap_s']:.0f}"
            lines.append(
                f"| `{ev['conv_id'][:8]}` | S{ev['step_index']} | `{ev['trigger_category']}` "
                f"| `{ev['prev_model']}` -> `{ev['model']}` | {ev['fresh_input']:,} "
                f"| {ev['cache_hit_rate'] * 100:.1f}% | {gap} | {ev['excess_wtu']:,.0f} |"
            )

    fs = bundle["forensics_summary"]
    nz_life = {k: v for k, v in fs["lifecycle_counts"].items() if v > 0}
    lines.extend(
        [
            "",
            "#### Lifecycle, Errors & Top Cost Drivers",
            f"- **Lifecycle counts:** `{nz_life or 'none'}`",
            f"- **Review lenses detected:** `{fs['review_lenses'] or 'none'}`",
            f"- **Tool errors:** `{fs['error_tool_count']}` "
            f"(wrong-flag errors: `{fs['wrong_flag_errors']}`), "
            f"Multi-prompt convs: `{fs['multi_prompt_conversations']}`, "
            f"Post-close tail: `{fs['post_close_tail_wtu']:,.0f}` WtU",
        ]
    )
    if fs["error_previews"]:
        joined = " ; ".join(f"`{p}`" for p in fs["error_previews"][:4])
        lines.append(f"- **Error samples:** {joined}")
    if fs["verbose_output_turns"]:
        v_items = ", ".join(
            f"`{t['conv_id'][:8]}:S{t['step_index']}` ({t['output_tokens']:,} out)"
            for t in fs["verbose_output_turns"][:5]
        )
        lines.append(f"- **Verbose output turns (>=1,500 out):** {v_items}")
    if fs["top_turns"]:
        lines.extend(
            [
                "",
                "| Top Turn | Model | Fresh In | Cached In | Output | WtU | Tools |",
                "| :--- | :--- | ---: | ---: | ---: | ---: | :--- |",
            ]
        )
        for t in fs["top_turns"]:
            tools = ",".join(t["tools"][:3]) or "-"
            lines.append(
                f"| `{t['conv_id'][:8]}:S{t['step_index']}` | `{t['model']}` "
                f"| {t['fresh_input']:,} | {t['cached_input']:,} | {t['output_tokens']:,} "
                f"| {t['wtu']:,.0f} | `{tools}` |"
            )

    anomalies = list(fs.get("anomalies") or [])[:3]
    if anomalies:
        lines.extend(["", "#### Anomalies (Max 3)"])
        for item in anomalies:
            tools = ",".join(item.get("tools") or []) or "-"
            lines.append(
                f"- `{item['kind']}` `{str(item['conv_id'])[:8]}:S{item['step_index']}` "
                f"model=`{item['model']}` tools=`{tools}`"
            )

    tlr = bundle["tlr_attribution"]
    lines.extend(
        [
            "",
            "#### TLR §3.4 Attribution Gap",
            f"- **Matched TLRs:** `{len(tlr['matched_tlrs'])}` | "
            f"Attributed: `{tlr['attributed_wtu']:,.2f}` WtU | "
            f"Actual: `{tlr['actual_wtu']:,.2f}` WtU | "
            f"Gap: **`{tlr['gap_wtu']:,.2f}` WtU (`{tlr['gap_pct']:.1f}%`)**",
        ]
    )
    return "\n".join(lines)


def format_projects_markdown(projects: Sequence[Mapping[str, Any]]) -> str:
    """Render distinct `conversation_summaries.db` projects as a Markdown table."""
    if not projects:
        return "### Antigravity Projects\n> No projects found in conversation_summaries.db."
    lines = [
        f"### Antigravity Projects (`{len(projects)}` total)",
        "| Project ID | Conversations | Workspace URIs | Last Modified |",
        "| :--- | ---: | :--- | :--- |",
    ]
    for row in projects:
        uris = ", ".join(str(u) for u in (row.get("workspace_uris") or ())) or "-"
        safe_uris = uris.replace("|", "/")
        mtime = str(row.get("last_modified_time") or "-")
        lines.append(
            f"| `{row['project_id']}` | {int(row['conversation_count'])} | {safe_uris} | {mtime} |"
        )
    return "\n".join(lines)
