"""Single-pass JSONL transcript forensics for `scripts/agent_finops_audit.py`."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.finops_audit_meta import (
    WAVE3_BASELINES as WAVE3_BASELINES,
)
from scripts.agent_check_lib.finops_audit_meta import (
    compute_tlr_attribution as compute_tlr_attribution,
)
from scripts.agent_check_lib.finops_audit_meta import (
    evaluate_wave3_compliance as evaluate_wave3_compliance,
)
from scripts.agent_check_lib.finops_audit_meta import (
    lookup_conversation_metadata as lookup_conversation_metadata,
)
from scripts.agent_check_lib.finops_audit_meta import (
    resolve_project_by_name as resolve_project_by_name,
)
from scripts.agent_check_lib.finops_audit_meta import (
    resolve_summaries_db as resolve_summaries_db,
)
from scripts.agent_check_lib.token_discovery import _conv_id_from_path
from scripts.agent_check_lib.token_kpi import extract_record_timestamp, first_val
from scripts.agent_check_lib.token_parser import (
    KV_CLIFF_FRESH_MIN,
    KV_CLIFF_MAX_HIT_RATE,
    _is_llm_turn_record,
    extract_tokens,
    extract_tool_calls,
    is_async_task_wakeup_message,
)
from scripts.agent_token_report import CostModelConfig, classify_model_tier

_TIER_RANK: dict[str, int] = {"router": 0, "quick": 1, "unknown": 1, "standard": 2, "deep": 3}
_IDLE_TTL_GAP_SECONDS = 300.0
_HOUSEKEEPING_RE = re.compile(
    r"\b(?:git\s+(?:commit|merge|push)|merge\s+on\s+main|housekeeping|ticket)\b", re.IGNORECASE
)
_WRONG_FLAG_RE = re.compile(
    r"(?:unrecognized arguments|agent_search\.py.*--query|--query.*agent_search)", re.IGNORECASE
)
_REVIEW_LENS_NAMES: tuple[str, ...] = (
    "arch-orcia",
    "edge-case-hunter",
    "verification-gap",
    "intent-alignment",
    "quick",
)
_LIFECYCLE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("close_story", re.compile(r"\bagent_check\.py\s+close-story\b")),
    (
        "gate_post_worker",
        re.compile(r"\bagent_check\.py\s+gate\b[^\n]*--profile[=\s]+post-worker\b"),
    ),
    ("gate_pre_merge", re.compile(r"\bagent_check\.py\s+gate\b[^\n]*--profile[=\s]+pre-merge\b")),
    ("fmt_check", re.compile(r"\bagent_check\.py\s+fmt-check\b")),
    ("fmt_fix", re.compile(r"\bagent_check\.py\s+fmt-fix\b")),
    ("stage_diff", re.compile(r"\bagent_check\.py\s+stage-diff\b")),
    ("phase0", re.compile(r"\bagent_check\.py\s+phase0\b")),
    ("scout_pack", re.compile(r"\bscout_pack\.py\b")),
)


def _turn_wtu(fresh: int, cached: int, output: int, tier: str, cfg: CostModelConfig) -> float:
    mult = cfg.tier_multipliers.get(tier, 1.0)
    return (fresh + cached * cfg.cached_input_weight + output * cfg.output_weight) * mult


def _classify_cliff_trigger(
    *,
    prev_model: str | None,
    model: str,
    prev_tier: str,
    tier: str,
    prev_tools: list[str],
    turns_since_exit_plan: int | None,
    saw_plan_review: bool,
    idle_gap_s: float | None,
    saw_async_task_wakeup: bool = False,
) -> str:
    if prev_model is not None and prev_model != model:
        if saw_plan_review:
            return "model_switch_plan_review"
        if "exit_plan_mode" in prev_tools or _TIER_RANK.get(tier, 1) < _TIER_RANK.get(prev_tier, 1):
            return "model_switch_plan_to_exec"
        if _TIER_RANK.get(tier, 1) > _TIER_RANK.get(prev_tier, 1):
            return "model_switch_plan_review"
        return "model_switch_plan_to_exec"
    if turns_since_exit_plan is not None and turns_since_exit_plan <= 2:
        return "post_exit_plan_mode_prefix"
    if idle_gap_s is not None and idle_gap_s >= _IDLE_TTL_GAP_SECONDS:
        return "idle_ttl_expiry"
    if saw_async_task_wakeup:
        return "async_task_wakeup_cold_miss"
    return "other_cold_miss"


def _detect_review_lenses(args: Mapping[str, Any]) -> list[str]:
    role = first_val(args, "Role", "role") or ""
    prompt = first_val(args, "Prompt", "prompt") or ""
    blob = f"{role} {prompt}".lower()
    return [lens for lens in _REVIEW_LENS_NAMES if lens in blob]


def analyze_transcript_forensics(
    jsonl_path: Path, cost_cfg: CostModelConfig | None = None
) -> dict[str, Any]:
    """Extract deep single-pass FinOps forensics from one conversation JSONL transcript."""
    cfg = cost_cfg or CostModelConfig()
    cid = _conv_id_from_path(jsonl_path)
    turns = user_inputs = plan_turns = exec_turns = 0
    plan_peak = exec_peak = exit_plan_mode_count = max_plan_est_tokens = tail_turns = 0
    total_wtu = plan_wtu = exec_wtu = tail_wtu = 0.0
    in_exec_phase = tail_active = saw_plan_review = saw_close_story = saw_async_task_wakeup = False
    prev_model: str | None = None
    prev_tier = "unknown"
    prev_tools: list[str] = []
    last_ts = None
    last_exit_plan_turn: int | None = None

    cliffs: list[dict[str, Any]] = []
    anomalies: list[dict[str, Any]] = []
    seen_unrecognized_models: set[str] = set()
    lifecycle: dict[str, int] = {k: 0 for k, _ in _LIFECYCLE_PATTERNS}
    error_count = wrong_flag_errors = 0
    error_previews: list[str] = []
    review_lenses: set[str] = set()
    verbose_turns: list[dict[str, Any]] = []
    all_turns: list[dict[str, Any]] = []
    verbose_thresh = int(WAVE3_BASELINES["verbose_output_threshold"])

    for raw in jsonl_path.read_text("utf-8", "replace").splitlines():
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(rec, dict):
            continue
        rec_type = rec.get("type")
        if rec_type == "USER_INPUT":
            user_inputs += 1
            saw_async_task_wakeup = False
            is_tail = saw_close_story or (
                turns > 5 and _HOUSEKEEPING_RE.search(str(rec.get("content") or "")) is not None
            )
            if is_tail:
                tail_active = True
            continue
        if rec_type == "SYSTEM_MESSAGE":
            if "[plan review]" in str(rec.get("content") or "").lower():
                saw_plan_review = True
            if is_async_task_wakeup_message(rec):
                saw_async_task_wakeup = True
            continue
        if rec_type == "GENERIC" and str(rec.get("status") or "").upper() == "ERROR":
            error_count += 1
            err = f"{rec.get('error') or ''} {rec.get('content') or ''}".strip().replace("\n", " ")
            if _WRONG_FLAG_RE.search(err):
                wrong_flag_errors += 1
            if len(error_previews) < 5:
                error_previews.append(err[:120])
            continue
        if not _is_llm_turn_record(rec):
            continue

        turns += 1
        step_idx = int(rec.get("step_index") or 0)
        fresh, cached, output = extract_tokens(rec)
        total_in = fresh + cached
        model = str(first_val(rec, "model", "model_name", "modelVersion") or "unknown").strip()
        tier = classify_model_tier(model, cfg)
        mult = cfg.tier_multipliers.get(tier, 1.0)
        wtu = _turn_wtu(fresh, cached, output, tier, cfg)
        total_wtu += wtu

        ts = extract_record_timestamp(rec)
        gap_s = (ts - last_ts).total_seconds() if (ts is not None and last_ts is not None) else None
        if ts is not None:
            last_ts = ts

        is_cliff = (
            turns > 1
            and total_in > 0
            and fresh >= KV_CLIFF_FRESH_MIN
            and (cached / total_in) < KV_CLIFF_MAX_HIT_RATE
        )
        cliff_trigger: str | None = None
        if is_cliff:
            since_epm = (turns - last_exit_plan_turn) if last_exit_plan_turn is not None else None
            trigger = _classify_cliff_trigger(
                prev_model=prev_model,
                model=model,
                prev_tier=prev_tier,
                tier=tier,
                prev_tools=prev_tools,
                turns_since_exit_plan=since_epm,
                saw_plan_review=saw_plan_review,
                idle_gap_s=gap_s,
                saw_async_task_wakeup=saw_async_task_wakeup,
            )
            cliff_trigger = trigger
            cliffs.append(
                {
                    "conv_id": cid,
                    "step_index": step_idx,
                    "turn_number": turns,
                    "prev_model": prev_model or "none",
                    "model": model,
                    "tier": tier,
                    "fresh_input": fresh,
                    "cached_input": cached,
                    "cache_hit_rate": round(cached / total_in, 4),
                    "excess_wtu": round((fresh * (1.0 - cfg.cached_input_weight)) * mult, 2),
                    "idle_gap_s": round(gap_s, 1) if gap_s is not None else None,
                    "trigger_category": trigger,
                    "preceding_tools": list(prev_tools[:5]),
                }
            )

        if in_exec_phase:
            exec_turns += 1
            exec_peak = max(exec_peak, total_in)
            exec_wtu += wtu
        else:
            plan_turns += 1
            plan_peak = max(plan_peak, total_in)
            plan_wtu += wtu
        if tail_active:
            tail_turns += 1
            tail_wtu += wtu

        tool_names: list[str] = []
        turn_saw_exit = False
        for name, args in extract_tool_calls(rec):
            tool_names.append(name)
            low = name.lower()
            if low == "exit_plan_mode":
                exit_plan_mode_count += 1
                turn_saw_exit = True
                max_plan_est_tokens = max(
                    max_plan_est_tokens, len(str(first_val(args, "plan", "Plan") or "")) // 4
                )
            elif low in {"run_command", "bash", "shell"}:
                cmd = str(first_val(args, "CommandLine", "command") or "")
                for key, pat in _LIFECYCLE_PATTERNS:
                    if pat.search(cmd):
                        lifecycle[key] += 1
                        if key == "close_story":
                            saw_close_story = True
            elif low == "invoke_subagent":
                review_lenses.update(_detect_review_lenses(args))

        if output >= verbose_thresh:
            verbose_turns.append(
                {
                    "conv_id": cid,
                    "step_index": step_idx,
                    "model": model,
                    "output_tokens": output,
                    "wtu": round(wtu, 2),
                }
            )
        all_turns.append(
            {
                "conv_id": cid,
                "step_index": step_idx,
                "model": model,
                "fresh_input": fresh,
                "cached_input": cached,
                "output_tokens": output,
                "wtu": round(wtu, 2),
                "tools": tool_names[:6],
            }
        )
        if tier == "unknown" and model not in seen_unrecognized_models:
            seen_unrecognized_models.add(model)
            anomalies.append(
                {
                    "kind": "unrecognized_model",
                    "conv_id": cid,
                    "step_index": step_idx,
                    "model": model,
                    "tools": tool_names[:3],
                }
            )
        if cliff_trigger in {"other_cold_miss", "async_task_wakeup_cold_miss"}:
            anomalies.append(
                {
                    "kind": cliff_trigger,
                    "conv_id": cid,
                    "step_index": step_idx,
                    "model": model,
                    "tools": tool_names[:3],
                }
            )
        if turn_saw_exit:
            in_exec_phase = True
            last_exit_plan_turn = turns
        prev_model, prev_tier, prev_tools = model, tier, tool_names
        saw_plan_review = saw_async_task_wakeup = False

    if exit_plan_mode_count == 0:
        plan_turns, exec_turns = 0, turns
        plan_peak, exec_peak = (
            0,
            max((t["fresh_input"] + t["cached_input"] for t in all_turns), default=0),
        )
        plan_wtu, exec_wtu = 0.0, total_wtu

    return {
        "conv_id": cid,
        "turns": turns,
        "wtu": round(total_wtu, 2),
        "user_input_count": user_inputs,
        "plan_turns": plan_turns,
        "plan_peak_tokens": plan_peak,
        "plan_wtu": round(plan_wtu, 2),
        "exec_turns": exec_turns,
        "exec_peak_tokens": exec_peak,
        "exec_wtu": round(exec_wtu, 2),
        "exit_plan_mode_count": exit_plan_mode_count,
        "max_plan_est_tokens": max_plan_est_tokens,
        "post_close_tail_turns": tail_turns,
        "post_close_tail_wtu": round(tail_wtu, 2),
        "cliffs": cliffs,
        "anomalies": anomalies,
        "lifecycle_counts": lifecycle,
        "error_tool_count": error_count,
        "wrong_flag_errors": wrong_flag_errors,
        "error_previews": error_previews,
        "review_lenses": sorted(review_lenses),
        "verbose_output_turns": verbose_turns,
        "top_turns": sorted(all_turns, key=lambda t: (-t["wtu"], t["step_index"]))[:5],
    }
