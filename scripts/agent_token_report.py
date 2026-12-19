#!/usr/bin/env python3
"""Dev-only agent transcript token and read-discipline telemetry (`T-D9`, never in CI)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.model_catalog import (  # noqa: E402
    DEFAULT_MODEL_CATALOG_PATH as DEFAULT_MODEL_CATALOG_PATH,
)
from scripts.agent_check_lib.model_catalog import (  # noqa: E402
    FALLBACK_MODEL_CATALOG as FALLBACK_MODEL_CATALOG,
)
from scripts.agent_check_lib.model_catalog import (  # noqa: E402
    TIER_ALIASES,
    TIER_ORDER,
    CatalogModelEntry,
    classify_catalog_model,
    load_model_catalog_entries,
)
from scripts.agent_check_lib.token_kpi import (  # noqa: E402
    compute_cross_conversation_rereads,
    count_reused_worker_sessions,
)
from scripts.agent_check_lib.token_parser import (  # noqa: E402
    TEST_ACTIVITIES,
    ConversationStats,
    analyze_transcript,
    resolve_target_transcripts,
    resolve_transcripts_dir,
)

DEFAULT_CACHED_INPUT_WEIGHT: float = 0.10
DEFAULT_OUTPUT_WEIGHT: float = 4.0
DEFAULT_TIER_MULTIPLIERS: dict[str, float] = {
    "router": 0.5, "quick": 1.0, "standard": 1.5, "deep": 3.0, "unknown": 1.0,
}  # fmt: skip


@dataclass(frozen=True, slots=True)
class CostModelConfig:
    """Relative weighted cost model normalized to 1.0 = 1 fresh `quick` input token."""

    cached_input_weight: float = DEFAULT_CACHED_INPUT_WEIGHT
    output_weight: float = DEFAULT_OUTPUT_WEIGHT
    tier_multipliers: dict[str, float] = field(
        default_factory=lambda: dict(DEFAULT_TIER_MULTIPLIERS)
    )
    catalog_entries: tuple[CatalogModelEntry, ...] = field(
        default_factory=load_model_catalog_entries
    )
    deep_patterns: tuple[str, ...] = ()
    standard_patterns: tuple[str, ...] = ()
    quick_patterns: tuple[str, ...] = ()
    router_patterns: tuple[str, ...] = ()


def _coerce_patterns(raw: Any) -> tuple[str, ...]:
    if isinstance(raw, list):
        return tuple(str(item).strip().lower() for item in raw if str(item).strip())
    return ()


def load_cost_config(config_path: Path | None) -> CostModelConfig:
    """Load optional JSON cost-model overrides merged over ORCIA defaults."""
    if config_path is None:
        return CostModelConfig()
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Cost config must be a JSON object: {config_path}")
    multipliers = dict(DEFAULT_TIER_MULTIPLIERS)
    raw_tiers = raw.get("tier_multipliers")
    if isinstance(raw_tiers, dict):
        for tier, val in raw_tiers.items():
            norm_tier = TIER_ALIASES.get(str(tier).strip().lower(), str(tier).strip().lower())
            multipliers[norm_tier] = float(val)
    return CostModelConfig(
        cached_input_weight=float(raw.get("cached_input_weight", DEFAULT_CACHED_INPUT_WEIGHT)),
        output_weight=float(raw.get("output_weight", DEFAULT_OUTPUT_WEIGHT)),
        tier_multipliers=multipliers,
        deep_patterns=_coerce_patterns(raw.get("deep_patterns", raw.get("pro_patterns"))),
        standard_patterns=_coerce_patterns(raw.get("standard_patterns")),
        quick_patterns=_coerce_patterns(raw.get("quick_patterns", raw.get("flash_patterns"))),
        router_patterns=_coerce_patterns(raw.get("router_patterns")),
    )


def classify_model_tier(model_name: str, cfg: CostModelConfig | None = None) -> str:
    """Map a model ID to `router`, `quick`, `standard`, `deep`, or `unknown`."""
    resolved_cfg = cfg if cfg is not None else CostModelConfig()
    low = model_name.lower()
    if resolved_cfg.deep_patterns and any(pat in low for pat in resolved_cfg.deep_patterns):
        return "deep"
    if resolved_cfg.standard_patterns and any(pat in low for pat in resolved_cfg.standard_patterns):
        return "standard"
    if resolved_cfg.quick_patterns and any(pat in low for pat in resolved_cfg.quick_patterns):
        return "quick"
    if resolved_cfg.router_patterns and any(pat in low for pat in resolved_cfg.router_patterns):
        return "router"
    return classify_catalog_model(model_name, resolved_cfg.catalog_entries)


def aggregate_reports(
    stats_list: list[ConversationStats],
    *,
    cost_config: CostModelConfig | None = None,
) -> dict[str, Any]:
    """Combine per-conversation stats into a single JSON-serializable report."""
    cfg = cost_config or CostModelConfig()
    fresh = sum(s.fresh_input_tokens for s in stats_list)
    cached = sum(s.cached_input_tokens for s in stats_list)
    total_in = fresh + cached
    turns = sum(s.turns for s in stats_list)
    reads = sum(s.total_read_file_calls for s in stats_list)
    dupes = sum(s.duplicate_read_file_calls for s in stats_list)
    cross_rereads, cross_reread_files = compute_cross_conversation_rereads(stats_list)
    subagents = sum(1 for s in stats_list if s.parent_conv_id is not None)
    all_acts = sorted({act for s in stats_list for act in s.activity_turns})
    all_models = sorted(
        {m for s in stats_list for m in (*s.model_turns, *s.model_cliff_fresh_input_tokens)}
    )
    act_breakdown = {
        act: {
            "turns": sum(s.activity_turns.get(act, 0) for s in stats_list),
            "input_tokens": sum(s.activity_input_tokens.get(act, 0) for s in stats_list),
        }
        for act in all_acts
    }
    test_tokens = sum(
        act_breakdown[a]["input_tokens"] for a in TEST_ACTIVITIES if a in act_breakdown
    )

    model_breakdown: dict[str, dict[str, Any]] = {}
    raw_by_model: dict[str, float] = {}
    tier_raw: dict[str, float] = {tier: 0.0 for tier in TIER_ORDER}
    unrecognized_models: list[str] = []
    total_weighted_raw = 0.0
    cliff_excess_raw = 0.0

    for model in all_models:
        m_fresh = sum(s.model_fresh_input_tokens.get(model, 0) for s in stats_list)
        m_cached = sum(s.model_cached_input_tokens.get(model, 0) for s in stats_list)
        m_output = sum(s.model_output_tokens.get(model, 0) for s in stats_list)
        m_cliff_fresh = sum(s.model_cliff_fresh_input_tokens.get(model, 0) for s in stats_list)
        m_total = m_fresh + m_cached
        tier = classify_model_tier(model, cfg)
        if tier == "unknown":
            unrecognized_models.append(model)
        mult = cfg.tier_multipliers.get(tier, 1.0)
        raw_units = (
            m_fresh + m_cached * cfg.cached_input_weight + m_output * cfg.output_weight
        ) * mult
        cliff_excess_raw += (m_cliff_fresh * (1.0 - cfg.cached_input_weight)) * mult
        raw_by_model[model] = raw_units
        tier_raw[tier] = tier_raw.get(tier, 0.0) + raw_units
        total_weighted_raw += raw_units
        model_breakdown[model] = {
            "tier": tier,
            "turns": sum(s.model_turns.get(model, 0) for s in stats_list),
            "fresh_input_tokens": m_fresh,
            "cached_input_tokens": m_cached,
            "total_input_tokens": m_total,
            "cache_hit_rate": round(m_cached / m_total, 4) if m_total else 0.0,
            "output_tokens": m_output,
            "weighted_cost_units": round(raw_units, 2),
        }

    for model, raw_units in raw_by_model.items():
        share = (raw_units / total_weighted_raw) * 100.0 if total_weighted_raw > 0 else 0.0
        model_breakdown[model]["cost_share_pct"] = round(share, 2)

    per_conversation_peaks = [
        {
            "conv_id": s.conv_id,
            "role": "subagent" if s.parent_conv_id is not None else "root",
            "parent_conv_id": s.parent_conv_id,
            "turns": s.turns,
            "peak_context_tokens": s.peak_context_tokens,
            "edit_file_failure_count": s.edit_file_failure_count,
            "step_index_inversions": s.step_index_inversions,
        }
        for s in sorted(stats_list, key=lambda item: (-item.peak_context_tokens, item.conv_id))
    ]

    return {
        "conversations_matched": len(stats_list),
        "root_conversations": len(stats_list) - subagents,
        "subagent_conversations": subagents,
        "matched_conv_ids": [s.conv_id for s in stats_list],
        "turns": turns,
        "fresh_input_tokens": fresh,
        "cached_input_tokens": cached,
        "total_input_tokens": total_in,
        "cache_hit_rate": round(cached / total_in, 4) if total_in else 0.0,
        "test_related_input_tokens": test_tokens,
        "avg_context_per_turn": round(total_in / turns) if turns else 0,
        "output_tokens": sum(s.output_tokens for s in stats_list),
        "weighted_cost_units": round(total_weighted_raw, 2),
        "weighted_cost_by_tier": {tier: round(tier_raw.get(tier, 0.0), 2) for tier in TIER_ORDER},
        "unrecognized_models": unrecognized_models,
        "total_read_file_calls": reads,
        "duplicate_read_file_calls": dupes,
        "duplicate_read_rate": round(dupes / reads, 4) if reads else 0.0,
        "post_edit_reread_count": sum(s.post_edit_reread_count for s in stats_list),
        "cross_conversation_reread_count": cross_rereads,
        "cross_conversation_reread_files": cross_reread_files,
        "generated_full_read_count": sum(s.generated_full_read_count for s in stats_list),
        "r_read_02_full_read_count": sum(s.r_read_02_full_read_count for s in stats_list),
        "kv_cache_cliff_count": sum(s.kv_cache_cliff_count for s in stats_list),
        "cliff_excess_wtu": round(cliff_excess_raw, 2),
        "shell_and_chain_count": sum(s.shell_and_chain_count for s in stats_list),
        "raw_grep_or_rg_count": sum(s.raw_grep_or_rg_count for s in stats_list),
        "root_peak_context_tokens": max(
            (s.peak_context_tokens for s in stats_list if s.parent_conv_id is None), default=0
        ),
        "max_subagent_peak_context_tokens": max(
            (s.peak_context_tokens for s in stats_list if s.parent_conv_id is not None), default=0
        ),
        "per_conversation_peaks": per_conversation_peaks,
        "edit_file_failure_count": sum(s.edit_file_failure_count for s in stats_list),
        "reused_worker_session_count": count_reused_worker_sessions(stats_list),
        "step_index_inversions": sum(s.step_index_inversions for s in stats_list),
        "model_breakdown": model_breakdown,
        "activity_breakdown": act_breakdown,
    }


def format_markdown(r: dict[str, Any]) -> str:
    """Render report dictionary as compact Markdown for Tech Lead Report §3.4."""
    if r["conversations_matched"] == 0:
        return (
            "### Token Telemetry Report\n"
            "> WARNING: 0 transcript files matched the given `--conv`/`--story` filter."
        )
    rate = f"{r['duplicate_read_rate'] * 100:.1f}%"
    cache_pct = f"{r['cache_hit_rate'] * 100:.1f}%"
    dupes = f"{r['duplicate_read_file_calls']}/{r['total_read_file_calls']}"
    total_in = r["total_input_tokens"]
    test_in = r["test_related_input_tokens"]
    test_pct = f"{(test_in / total_in * 100):.1f}%" if total_in else "0.0%"
    total_units = float(r.get("weighted_cost_units", 0.0))
    by_tier = r.get("weighted_cost_by_tier") or {}
    deep_units = float(by_tier.get("deep", by_tier.get("pro", 0.0)))
    deep_pct = (deep_units / total_units * 100.0) if total_units > 0 else 0.0
    lines = [
        "### Token Telemetry Report",
        f"- Conversations: `{r['conversations_matched']}` "
        f"(root `{r['root_conversations']}`, subagents `{r['subagent_conversations']}`), "
        f"Turns: `{r['turns']}`",
        f"- Billed Input: `{total_in:,}` "
        f"(fresh `{r['fresh_input_tokens']:,}`, cached `{r['cached_input_tokens']:,}` "
        f"[`{cache_pct}` hit], avg/turn `{r['avg_context_per_turn']:,}`)",
        f"- Test-Related Input: `{test_in:,}` (`{test_pct}` of billed input)",
        f"- Output: `{r['output_tokens']:,}`",
        f"- Weighted Cost: `{total_units:,.2f}` units (deep/pro share `{deep_pct:.1f}%`)",
        f"- Read Discipline: Duplicate `read_file` `{rate}` (`{dupes}`), "
        f"post-edit re-reads `{r.get('post_edit_reread_count', 0)}`, "
        f"cross-conv re-reads `{r.get('cross_conversation_reread_count', 0)}` "
        f"(`{r.get('cross_conversation_reread_files', 0)}` files), "
        f"`generated/` full reads `{r['generated_full_read_count']}`, "
        f"`R-READ-02` full reads `{r['r_read_02_full_read_count']}`",
        f"- Session Hygiene: KV-Cache cliffs `{r.get('kv_cache_cliff_count', 0)}`, "
        f"`&&` chains `{r.get('shell_and_chain_count', 0)}`, "
        f"raw `grep`/`rg` `{r.get('raw_grep_or_rg_count', 0)}`, "
        f"cliff excess `{float(r.get('cliff_excess_wtu', 0.0)):,.2f}` WtU",
        f"- Session KPIs: Root peak `{r.get('root_peak_context_tokens', 0):,}`, "
        f"Max subagent peak `{r.get('max_subagent_peak_context_tokens', 0):,}`, "
        f"`edit_file` failures `{r.get('edit_file_failure_count', 0)}`, "
        f"reused worker sessions `{r.get('reused_worker_session_count', 0)}`",
    ]
    unrecognized = r.get("unrecognized_models") or []
    if unrecognized:
        rendered_unrec = ", ".join(f"`{m}`" for m in unrecognized)
        lines.append(
            f"- Unrecognized Models (`unknown` tier, `1.0x` default weight): {rendered_unrec}"
        )
    inversions = int(r.get("step_index_inversions", 0))
    if inversions > 0:
        lines.append(
            f"> WARNING: Split-brain transcript detected: `{inversions}` `step_index_inversions`."
        )
    lines.extend(
        [
            "",
            "| Model | Tier | Turns | Billed Input | Cache Hit | Output | "
            "Weighted Units | Cost Share |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for model, mv in r["model_breakdown"].items():
        m_tier = str(mv.get("tier") or "unknown")
        m_hit = f"{mv['cache_hit_rate'] * 100:.1f}%"
        m_units = float(mv.get("weighted_cost_units", 0.0))
        m_share = float(mv.get("cost_share_pct", 0.0))
        lines.append(
            f"| `{model}` | `{m_tier}` | {mv['turns']} | {mv['total_input_tokens']:,} "
            f"| {m_hit} | {mv['output_tokens']:,} | {m_units:,.2f} | {m_share:.1f}% |"
        )
    lines.extend(["", "| Activity | Turns | Input Tokens |", "| :--- | ---: | ---: |"])
    for a, v in r["activity_breakdown"].items():
        lines.append(f"| `{a}` | {v['turns']} | {v['input_tokens']:,} |")
    peaks = r.get("per_conversation_peaks") or []
    if peaks:
        lines.extend(
            [
                "",
                "#### Per-Conversation Peak Context",
                "",
                "| Conversation | Role | Turns | Peak Context | `edit_file` Failures |",
                "| :--- | :--- | ---: | ---: | ---: |",
            ]
        )
        for p in peaks:
            lines.append(
                f"| `{p['conv_id']}` | `{p['role']}` | {p['turns']} "
                f"| {p['peak_context_tokens']:,} | {p.get('edit_file_failure_count', 0)} |"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint; emits `SKIP:` to stderr, deletes stale `--output`, and exits 0."""
    p = argparse.ArgumentParser(description="Dev-only ORCIA agent token telemetry report.")
    p.add_argument("--transcripts-dir", default=None)
    p.add_argument("--story", default=None)
    p.add_argument("--plan", type=Path, default=None, help="Optional plan for `plan_conv_id`.")
    p.add_argument("--conv", action="append", default=[])
    p.add_argument("--project-id", default=None, help="Roll up all conversations for a project.")
    p.add_argument("--summaries-db", type=Path, default=None, help="Optional summaries SQLite DB.")
    p.add_argument("--no-subagents", action="store_true", help="Skip child subagent transcripts.")
    p.add_argument("--strict", action="store_true", help="Exit 1 when 0 transcripts match.")
    p.add_argument("--cost-config", type=Path, default=None, help="Cost config JSON override.")
    p.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p.add_argument("--output", type=Path, default=None, help="Output file path (unlinked on SKIP).")
    args = p.parse_args(argv)

    def _abort(msg: str, rc: int) -> int:
        if args.output is not None:
            args.output.unlink(missing_ok=True)
        print(msg, file=sys.stderr)
        return rc

    env_conv = os.environ.get("ANTIGRAVITY_CONVERSATION_ID")
    has_target = bool(args.plan or (env_conv or "").strip() or (args.project_id or "").strip())
    has_target = has_target or any(c.strip() for c in args.conv)
    env_dir = os.environ.get("ORCIA_TRANSCRIPTS_DIR")
    tdir = resolve_transcripts_dir(args.transcripts_dir, env_dir, has_explicit_target=has_target)
    if tdir is None:
        return _abort("SKIP: ORCIA_TRANSCRIPTS_DIR not set", 0)
    if not tdir.is_dir():
        return _abort(f"SKIP: transcripts directory not found: {tdir}", 0)
    project_id = (args.project_id or "").strip() or None
    if args.project_id is not None and project_id is None:
        return _abort("ERROR: --project-id must be non-empty.", 2)
    convs, files = resolve_target_transcripts(
        tdir,
        raw_convs=args.conv,
        plan_path=args.plan,
        env_conv_id=env_conv,
        project_id=project_id,
        summaries_db=args.summaries_db,
        story=args.story,
        include_subagents=not args.no_subagents,
    )
    if not project_id and not convs:
        return _abort(
            "ERROR: --conv (or ANTIGRAVITY_CONVERSATION_ID) is required; "
            "brain-wide --story sweeps are forbidden.",
            2,
        )
    cost_cfg = load_cost_config(args.cost_config)
    report = aggregate_reports([analyze_transcript(f) for f in files], cost_config=cost_cfg)
    rendered = (
        json.dumps(report, indent=2, sort_keys=True)
        if args.format == "json"
        else format_markdown(report)
    )
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    if args.strict and report["conversations_matched"] == 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
