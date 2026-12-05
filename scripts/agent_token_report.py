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

from scripts.agent_check_lib.token_parser import (  # noqa: E402
    TEST_ACTIVITIES,
    ConversationStats,
    analyze_transcript,
    discover_transcript_files,
)

DEFAULT_CACHED_INPUT_WEIGHT: float = 0.10
DEFAULT_OUTPUT_WEIGHT: float = 4.0
DEFAULT_TIER_MULTIPLIERS: dict[str, float] = {
    "flash": 1.0,
    "standard": 1.5,
    "pro": 3.0,
}
PRO_MODEL_SUBSTRINGS: tuple[str, ...] = ("xhigh", "pro", "carbon", "neon")
STANDARD_MODEL_SUBSTRINGS: tuple[str, ...] = ("hydrogen-high",)
FLASH_MODEL_SUBSTRINGS: tuple[str, ...] = ("tiered-high", "flash", "argon", "quick")
TIER_ORDER: tuple[str, ...] = ("flash", "standard", "pro")


@dataclass(frozen=True, slots=True)
class CostModelConfig:
    """Relative weighted cost model normalized to 1.0 = 1 fresh `flash` input token."""

    cached_input_weight: float = DEFAULT_CACHED_INPUT_WEIGHT
    output_weight: float = DEFAULT_OUTPUT_WEIGHT
    tier_multipliers: dict[str, float] = field(
        default_factory=lambda: dict(DEFAULT_TIER_MULTIPLIERS)
    )
    pro_patterns: tuple[str, ...] = PRO_MODEL_SUBSTRINGS
    standard_patterns: tuple[str, ...] = STANDARD_MODEL_SUBSTRINGS
    flash_patterns: tuple[str, ...] = FLASH_MODEL_SUBSTRINGS


def _coerce_patterns(raw: Any, default: tuple[str, ...]) -> tuple[str, ...]:
    if isinstance(raw, list):
        cleaned = tuple(str(item).strip().lower() for item in raw if str(item).strip())
        if cleaned:
            return cleaned
    return default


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
            multipliers[str(tier)] = float(val)
    return CostModelConfig(
        cached_input_weight=float(raw.get("cached_input_weight", DEFAULT_CACHED_INPUT_WEIGHT)),
        output_weight=float(raw.get("output_weight", DEFAULT_OUTPUT_WEIGHT)),
        tier_multipliers=multipliers,
        pro_patterns=_coerce_patterns(raw.get("pro_patterns"), PRO_MODEL_SUBSTRINGS),
        standard_patterns=_coerce_patterns(raw.get("standard_patterns"), STANDARD_MODEL_SUBSTRINGS),
        flash_patterns=_coerce_patterns(raw.get("flash_patterns"), FLASH_MODEL_SUBSTRINGS),
    )


def classify_model_tier(model_name: str, cfg: CostModelConfig) -> str:
    """Map a raw model identifier to `pro`, `standard`, or `flash` (`pro` checked first)."""
    low = model_name.lower()
    if any(pat in low for pat in cfg.pro_patterns):
        return "pro"
    if any(pat in low for pat in cfg.standard_patterns):
        return "standard"
    if any(pat in low for pat in cfg.flash_patterns):
        return "flash"
    return "flash"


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
    subagents = sum(1 for s in stats_list if s.parent_conv_id is not None)
    all_acts = sorted({act for s in stats_list for act in s.activity_turns})
    all_models = sorted({m for s in stats_list for m in s.model_turns})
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
    total_weighted_raw = 0.0

    for model in all_models:
        m_fresh = sum(s.model_fresh_input_tokens.get(model, 0) for s in stats_list)
        m_cached = sum(s.model_cached_input_tokens.get(model, 0) for s in stats_list)
        m_output = sum(s.model_output_tokens.get(model, 0) for s in stats_list)
        m_total = m_fresh + m_cached
        tier = classify_model_tier(model, cfg)
        mult = cfg.tier_multipliers.get(tier, 1.0)
        raw_units = (
            m_fresh + m_cached * cfg.cached_input_weight + m_output * cfg.output_weight
        ) * mult
        raw_by_model[model] = raw_units
        tier_raw[tier] = tier_raw.get(tier, 0.0) + raw_units
        total_weighted_raw += raw_units
        model_breakdown[model] = {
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
        "total_read_file_calls": reads,
        "duplicate_read_file_calls": dupes,
        "duplicate_read_rate": round(dupes / reads, 4) if reads else 0.0,
        "generated_full_read_count": sum(s.generated_full_read_count for s in stats_list),
        "r_read_02_full_read_count": sum(s.r_read_02_full_read_count for s in stats_list),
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
    pro_units = float(r.get("weighted_cost_by_tier", {}).get("pro", 0.0))
    pro_pct = (pro_units / total_units * 100.0) if total_units > 0 else 0.0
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
        f"- Weighted Cost: `{total_units:,.2f}` units (pro share `{pro_pct:.1f}%`)",
        f"- Read Discipline: Duplicate `read_file` `{rate}` (`{dupes}`), "
        f"`generated/` full reads `{r['generated_full_read_count']}`, "
        f"`R-READ-02` full reads `{r['r_read_02_full_read_count']}`",
        "",
        "| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for model, mv in r["model_breakdown"].items():
        m_hit = f"{mv['cache_hit_rate'] * 100:.1f}%"
        m_units = float(mv.get("weighted_cost_units", 0.0))
        m_share = float(mv.get("cost_share_pct", 0.0))
        lines.append(
            f"| `{model}` | {mv['turns']} | {mv['total_input_tokens']:,} "
            f"| {m_hit} | {mv['output_tokens']:,} | {m_units:,.2f} | {m_share:.1f}% |"
        )
    lines.extend(["", "| Activity | Turns | Input Tokens |", "| :--- | ---: | ---: |"])
    for a, v in r["activity_breakdown"].items():
        lines.append(f"| `{a}` | {v['turns']} | {v['input_tokens']:,} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint; exits 0 gracefully with SKIP if `ORCIA_TRANSCRIPTS_DIR` is unset."""
    p = argparse.ArgumentParser(description="Dev-only ORCIA agent token telemetry report.")
    p.add_argument("--transcripts-dir", default=None)
    p.add_argument("--story", default=None)
    p.add_argument("--conv", action="append", default=[])
    p.add_argument(
        "--no-subagents",
        action="store_true",
        help="Do not auto-include child subagent transcripts linked via `sender=<parent_uuid>`.",
    )
    p.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 when 0 transcript files match the filter.",
    )
    p.add_argument(
        "--cost-config",
        type=Path,
        default=None,
        help="Optional JSON file overriding weighted cost model weights/multipliers.",
    )
    p.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = p.parse_args(argv)
    raw = (args.transcripts_dir or os.environ.get("ORCIA_TRANSCRIPTS_DIR", "")).strip()
    if not raw:
        print("SKIP: ORCIA_TRANSCRIPTS_DIR not set")
        return 0
    tdir = Path(raw).expanduser()
    if not tdir.is_dir():
        print(f"SKIP: transcripts directory not found: {tdir}")
        return 0
    files = discover_transcript_files(
        tdir,
        story=args.story,
        convs=args.conv,
        include_subagents=not args.no_subagents,
    )
    cost_cfg = load_cost_config(args.cost_config)
    report = aggregate_reports([analyze_transcript(f) for f in files], cost_config=cost_cfg)
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(format_markdown(report))
    if args.strict and report["conversations_matched"] == 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
