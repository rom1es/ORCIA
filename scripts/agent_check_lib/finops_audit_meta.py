"""SQLite metadata, TLR §3.4 attribution, and Wave 3 compliance helpers."""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

WAVE3_BASELINES: dict[str, float | int] = {
    "wtu_per_story_target": 3_790_000.0,
    "deep_share_baseline_pct": 6.1,
    "deep_share_cap_pct": 7.0,
    "root_peak_target": 180_000,
    "root_peak_hard_cap": 220_000,
    "plan_peak_target": 60_000,
    "plan_turns_target": 12,
    "coordinator_turns_cap": 45,
    "exec_turns_hard_cap": 65,
    "q08b_git_wtu_cap": 350_000.0,
    "dup_read_rate_cap": 0.05,
    "verbose_output_threshold": 1_500,
}

_TLR_COST_RE = re.compile(
    r"Weighted Cost[^0-9\n]{0,30}`?([0-9][0-9,]*(?:\.[0-9]+)?)`?",
    re.IGNORECASE,
)


def resolve_summaries_db(summaries_db: Path | None, tdir: Path | None) -> Path | None:
    """Resolve read-only `conversation_summaries.db` without hardcoded home paths."""
    candidates: list[Path] = []
    if summaries_db is not None:
        candidates.append(summaries_db)
    if tdir is not None:
        candidates.extend(
            [tdir / "conversation_summaries.db", tdir.parent / "conversation_summaries.db"]
        )
    candidates.append(Path.home() / ".gemini" / "antigravity" / "conversation_summaries.db")
    return next((c for c in candidates if c.is_file()), None)


def lookup_conversation_metadata(
    db_path: Path | None, conv_ids: Sequence[str]
) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Fetch conversation metadata and distinct `project_id` counts from SQLite."""
    if db_path is None or not db_path.is_file() or not conv_ids:
        return {}, {}
    meta: dict[str, dict[str, Any]] = {}
    project_counts: dict[str, int] = {}
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as conn:
        try:
            for cid in conv_ids:
                row = conn.execute(
                    "SELECT conversation_id, title, project_id, workspace_uris, "
                    "step_count, last_modified_time FROM conversation_summaries "
                    "WHERE conversation_id = ?",
                    (cid,),
                ).fetchone()
                if row:
                    meta[str(row[0])] = {
                        "title": str(row[1] or ""),
                        "project_id": str(row[2] or ""),
                        "workspace_uris": str(row[3] or ""),
                        "step_count": int(row[4] or 0),
                        "last_modified_time": str(row[5] or ""),
                    }
            pids = sorted({str(v["project_id"]) for v in meta.values() if v.get("project_id")})
            for pid in pids:
                cnt_row = conn.execute(
                    "SELECT COUNT(*) FROM conversation_summaries WHERE project_id = ?",
                    (pid,),
                ).fetchone()
                project_counts[pid] = int(cnt_row[0]) if cnt_row else 0
        except sqlite3.Error:
            return meta, project_counts
    return meta, project_counts


def _parse_workspace_uris(raw: str) -> list[str]:
    text = raw.strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    return [text]


def _normalize_uri_path(uri: str) -> str:
    text = uri.strip()
    if not text:
        return ""
    path = unquote(urlparse(text).path) if "://" in text else unquote(text)
    stripped = path.rstrip("/")
    return stripped or ("/" if path.startswith("/") else "")


def resolve_current_worktree_root(cwd: Path | None = None) -> Path:
    """Resolve current Git worktree top-level directory, falling back to `cwd`."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(cwd) if cwd is not None else None,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        out = ""
    return Path(out).resolve() if out else (cwd or Path.cwd()).resolve()


def _query_project_rows(db_path: Path | None, columns: str) -> list[tuple[Any, ...]] | None:
    if db_path is None or not db_path.is_file():
        return None
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as conn:
        try:
            return conn.execute(
                f"SELECT {columns} FROM conversation_summaries WHERE project_id != ''"
            ).fetchall()
        except sqlite3.Error:
            return None


def resolve_project_by_name(db_path: Path | None, name: str) -> tuple[str, int, str] | None:
    """Resolve a project name/substring against `project_id` or `workspace_uris`."""
    query = name.strip().lower()
    rows = _query_project_rows(db_path, "project_id, workspace_uris") if query else None
    if not rows:
        return None
    counts: dict[str, int] = {}
    samples: dict[str, str] = {}
    for raw_pid, raw_uri in rows:
        pid = str(raw_pid or "").strip()
        ws_uri = str(raw_uri or "").strip()
        if pid and (pid.lower() == query or query in ws_uri.lower()):
            counts[pid] = counts.get(pid, 0) + 1
            samples.setdefault(pid, ws_uri)
    if not counts:
        return None
    best_pid = max(sorted(counts), key=lambda k: counts[k])
    return best_pid, counts[best_pid], samples[best_pid]


def resolve_project_by_worktree(
    db_path: Path | None, worktree_root: Path
) -> tuple[str, int, str] | None:
    """Resolve project by exact normalized URI path, then exact URI basename (no substring)."""
    rows = _query_project_rows(db_path, "project_id, workspace_uris")
    if not rows:
        return None
    target_path = worktree_root.resolve().as_posix().rstrip("/").lower()
    target_base = target_path.rsplit("/", 1)[-1]
    totals: dict[str, int] = {}
    path_counts: dict[str, int] = {}
    path_samples: dict[str, str] = {}
    base_counts: dict[str, int] = {}
    base_samples: dict[str, str] = {}
    for raw_pid, raw_uri in rows:
        pid = str(raw_pid or "").strip()
        ws_raw = str(raw_uri or "").strip()
        if not pid:
            continue
        totals[pid] = totals.get(pid, 0) + 1
        norms = [_normalize_uri_path(u) for u in _parse_workspace_uris(ws_raw)]
        norms = [n for n in norms if n]
        if any(n.lower() == target_path for n in norms):
            path_counts[pid] = path_counts.get(pid, 0) + 1
            path_samples.setdefault(pid, ws_raw)
        elif target_base and any(n.rsplit("/", 1)[-1].lower() == target_base for n in norms):
            base_counts[pid] = base_counts.get(pid, 0) + 1
            base_samples.setdefault(pid, ws_raw)
    if path_counts:
        best = max(sorted(path_counts), key=lambda k: path_counts[k])
        return best, totals[best], path_samples[best]
    if base_counts:
        best = max(sorted(base_counts), key=lambda k: base_counts[k])
        return best, totals[best], base_samples[best]
    return None


def list_projects(db_path: Path | None) -> list[dict[str, Any]]:
    """List distinct projects from SQLite sorted by `(-conversation_count, project_id)`."""
    rows = _query_project_rows(db_path, "project_id, workspace_uris, last_modified_time")
    if not rows:
        return []
    agg: dict[str, dict[str, Any]] = {}
    for raw_pid, raw_uri, raw_mtime in rows:
        pid = str(raw_pid or "").strip()
        if not pid:
            continue
        entry = agg.setdefault(
            pid,
            {"project_id": pid, "conversation_count": 0, "uris": set(), "last_modified_time": ""},
        )
        entry["conversation_count"] += 1
        entry["uris"].update(_parse_workspace_uris(str(raw_uri or "")))
        mtime = str(raw_mtime or "").strip()
        if mtime > entry["last_modified_time"]:
            entry["last_modified_time"] = mtime
    items = [
        {
            "project_id": v["project_id"],
            "conversation_count": int(v["conversation_count"]),
            "workspace_uris": sorted(v["uris"]),
            "last_modified_time": v["last_modified_time"],
        }
        for v in agg.values()
    ]
    return sorted(items, key=lambda item: (-item["conversation_count"], item["project_id"]))


def compute_tlr_attribution(
    tlr_dir: Path | None, matched_conv_ids: Sequence[str], actual_wtu: float
) -> dict[str, Any]:
    """Compare committed TLR §3.4 Weighted Cost totals against audited `actual_wtu`."""
    if tlr_dir is None or not tlr_dir.is_dir() or not matched_conv_ids:
        return {
            "matched_tlrs": [],
            "attributed_wtu": 0.0,
            "actual_wtu": round(actual_wtu, 2),
            "gap_wtu": round(actual_wtu, 2),
            "gap_pct": 100.0 if actual_wtu > 0 else 0.0,
        }
    matched: list[dict[str, Any]] = []
    attributed = 0.0
    id_set = [cid for cid in matched_conv_ids if cid]
    for path in sorted(tlr_dir.glob("*.md")):
        if not path.is_file() or path.name == "README.md":
            continue
        text = path.read_text("utf-8", "replace")
        if not any(cid in text for cid in id_set):
            continue
        m = _TLR_COST_RE.search(text)
        cost = float(m.group(1).replace(",", "")) if m else 0.0
        attributed += cost
        matched.append({"file": path.name, "weighted_cost_wtu": round(cost, 2)})
    gap = actual_wtu - attributed
    gap_pct = (gap / actual_wtu * 100.0) if actual_wtu > 0 else 0.0
    return {
        "matched_tlrs": matched,
        "attributed_wtu": round(attributed, 2),
        "actual_wtu": round(actual_wtu, 2),
        "gap_wtu": round(gap, 2),
        "gap_pct": round(gap_pct, 2),
    }


def _row(control: str, target: str, observed: str, verdict: str) -> dict[str, str]:
    return {"control": control, "target": target, "observed": observed, "verdict": verdict}


def evaluate_wave3_compliance(
    report: Mapping[str, Any],
    forensics: Sequence[Mapping[str, Any]],
    *,
    stories_count: int | None = None,
) -> list[dict[str, str]]:
    """Evaluate ORCIA Wave 3 compliance rules deterministically."""
    b = WAVE3_BASELINES
    total_wtu = float(report.get("weighted_cost_units", 0.0))
    by_tier = report.get("weighted_cost_by_tier") or {}
    deep_wtu = float(by_tier.get("deep", by_tier.get("pro", 0.0)))
    deep_pct = (deep_wtu / total_wtu * 100.0) if total_wtu > 0 else 0.0
    root_peak = int(report.get("root_peak_context_tokens", 0))
    dup_rate = float(report.get("duplicate_read_rate", 0.0))
    r_read_02 = int(report.get("r_read_02_full_read_count", 0))
    chains = int(report.get("shell_and_chain_count", 0))
    raw_grep = int(report.get("raw_grep_or_rg_count", 0))
    cliffs = int(report.get("kv_cache_cliff_count", 0))
    cliff_wtu = float(report.get("cliff_excess_wtu", 0.0))
    unrec = list(report.get("unrecognized_models") or [])
    inversions = int(report.get("step_index_inversions", 0))

    max_plan_peak = max((int(f.get("plan_peak_tokens", 0)) for f in forensics), default=0)
    max_plan_turns = max((int(f.get("plan_turns", 0)) for f in forensics), default=0)
    max_turns = max((int(f.get("turns", 0)) for f in forensics), default=0)
    tail_wtu = sum(float(f.get("post_close_tail_wtu", 0.0)) for f in forensics)
    close_runs = sum(
        int((f.get("lifecycle_counts") or {}).get("close_story", 0)) for f in forensics
    )

    eff = stories_count if (stories_count and stories_count > 0) else None
    wtu_obs = f"{total_wtu / eff:,.0f} WtU" if eff else "N/A (no --stories-count)"
    wtu_v = (
        "N/A"
        if eff is None
        else ("PASS" if total_wtu / eff <= b["wtu_per_story_target"] else "FAIL")
    )
    peak_v = (
        "PASS"
        if root_peak <= b["root_peak_target"]
        else ("WARN" if root_peak <= b["root_peak_hard_cap"] else "FAIL")
    )
    plan_v = (
        "N/A"
        if max_plan_turns == 0
        else (
            "PASS"
            if max_plan_peak <= b["plan_peak_target"] and max_plan_turns <= b["plan_turns_target"]
            else "WARN"
        )
    )
    turns_v = (
        "PASS"
        if max_turns <= b["coordinator_turns_cap"]
        else ("WARN" if max_turns <= b["exec_turns_hard_cap"] else "FAIL")
    )
    tail_v = "N/A" if tail_wtu == 0 else ("PASS" if tail_wtu <= b["q08b_git_wtu_cap"] else "FAIL")
    close_v = "N/A" if close_runs == 0 else ("PASS" if close_runs == 1 else "WARN")

    plan_obs = (
        f"{max_plan_peak:,} tokens, {max_plan_turns} turns"
        if max_plan_turns
        else "No exit_plan_mode"
    )
    dup_ok = dup_rate < float(b["dup_read_rate_cap"]) and r_read_02 == 0
    return [
        _row("WtU / story", "<= 3.79M WtU", wtu_obs, wtu_v),
        _row(
            "deep (3.0x) share",
            "<= 7.0% (6.1% baseline)",
            f"{deep_pct:.1f}% ({deep_wtu:,.0f} WtU)",
            "PASS" if deep_pct <= float(b["deep_share_cap_pct"]) else "FAIL",
        ),
        _row("Root peak context", "<= 180k target (<= 220k hard)", f"{root_peak:,} tokens", peak_v),
        _row("Planning phase (Q-08)", "<= 60k tokens, <= 12 turns", plan_obs, plan_v),
        _row(
            "Session rotation / turn cap",
            "<= 45 coord (<= 65 hard)",
            f"max {max_turns} turns",
            turns_v,
        ),
        _row(
            "Q-08b Git isolation",
            "<= 350k WtU post-close tail",
            f"{tail_wtu:,.0f} WtU" if tail_wtu else "0 WtU tail",
            tail_v,
        ),
        _row(
            "duplicate_read_rate & R-READ-02",
            "< 5.0%, 0 R-READ-02 full",
            f"{dup_rate * 100:.1f}%, {r_read_02} R-READ-02",
            "PASS" if dup_ok else "FAIL",
        ),
        _row(
            "shell_and_chain_count & raw grep",
            "0 chains, 0 raw grep/rg",
            f"{chains} chains, {raw_grep} grep/rg",
            "PASS" if chains == 0 and raw_grep == 0 else "FAIL",
        ),
        _row(
            "KV-cache cliffs",
            "0 cliffs",
            f"{cliffs} cliffs ({cliff_wtu:,.0f} excess WtU)",
            "PASS" if cliffs == 0 else "WARN",
        ),
        _row(
            "close-story retries",
            "1 run (0 retries)",
            f"{close_runs} runs" if close_runs else "Not invoked",
            close_v,
        ),
        _row(
            "Unrecognized models",
            "0 unknown-tier models",
            ", ".join(unrec) or "0",
            "PASS" if not unrec else "WARN",
        ),
        _row(
            "Split-brain inversions",
            "0 step_index_inversions",
            str(inversions),
            "PASS" if inversions == 0 else "FAIL",
        ),
    ]
