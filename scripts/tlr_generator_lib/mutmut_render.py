"""Mutation testing, triage fallback, and story-scoped scout-pack helpers for TLR generation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from scripts.tlr_generator_lib.lineage import TlrValidationError

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _cell(value: object) -> str:
    return " ".join(str(value or "").replace("|", " / ").split()) or "—"


def _n(val: object) -> int:
    return val if isinstance(val, int) and not isinstance(val, bool) else 0


def _score(row: dict[str, Any], killed: int, survived: int) -> float:
    raw = row.get("score_percent")
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    return round((100.0 * killed) / (killed + survived), 2) if (killed + survived) > 0 else 0.0


def _read_json(path: Path, label: str) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TlrValidationError(f"Invalid {label} JSON ({path}): {exc}") from exc


def _tmp_find(
    repo_root: Path, prefix: str, story_id: str, ext: str, *, kebab: bool = False
) -> Path | None:
    tmp = repo_root / ".agent_check" / "tmp"
    sid = story_id.strip()
    slugs = [re.sub(r"[^A-Za-z0-9._-]+", "_", sid).strip("-._") or "story"]
    if ".." not in sid and _SAFE_ID_RE.fullmatch(sid) and sid not in slugs:
        slugs.append(sid)
    if (
        kebab
        and (kb := re.sub(r"[^a-z0-9._-]+", "-", sid.lower()).strip("-._") or "story") not in slugs
    ):
        slugs.append(kb)
    return next((p for s in slugs if s and (p := tmp / f"{prefix}-{s}{ext}").is_file()), None)


def load_mutmut_results(path: Path | None) -> dict[str, Any] | None:
    """Load and validate batch or single-run `mutmut` results JSON (fail closed)."""
    if path is None:
        return None
    if not path.is_file():
        raise TlrValidationError(f"Missing mutmut results JSON: {path}")
    parsed = _read_json(path, "mutmut results")
    if not isinstance(parsed, dict):
        raise TlrValidationError(f"Mutmut results JSON must be an object: {path}")
    if "results" in parsed:
        rows = parsed.get("results")
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise TlrValidationError(f"Invalid mutmut batch schema in {path}: 'results' invalid.")
        return parsed
    if isinstance(parsed.get("killed"), int) and not isinstance(parsed.get("killed"), bool):
        return parsed
    raise TlrValidationError(f"Invalid mutmut results schema in {path}: missing results/killed.")


def format_mutmut_table(data: dict[str, Any] | None) -> list[str]:
    """Render deterministic `mutmut` summary line and Markdown table for TLR `§3.2`."""
    if data is None:
        return []
    raw_res = data.get("results")
    rows = [r for r in raw_res if isinstance(r, dict)] if isinstance(raw_res, list) else [data]
    tot: dict[str, Any] = data["totals"] if isinstance(data.get("totals"), dict) else data

    def _tot(f: str) -> int:
        return _n(tot[f]) if f in tot else sum(_n(r.get(f)) for r in rows)

    k, s, susp = _tot("killed"), _tot("survived"), _tot("suspicious")
    targets_n = _n(tot.get("targets")) or len(rows)
    rows_ok = bool(rows) and all(bool(r.get("passed", True)) for r in rows)
    passed = data.get("passed")
    ok = passed if isinstance(passed, bool) else (rows_ok and susp == 0 and k + s > 0)
    lines = [
        f"- **Mutation Testing (`mutmut`)**: `{'PASS' if ok else 'FAIL'}` ({targets_n} target(s), "
        f"score `{_score(tot, k, s):.2f}%`, killed=`{k}`, survived=`{s}`, suspicious=`{susp}`)",
        "",
        "| Package | Only Mutate | Killed | Survived | Suspicious | Score | Status |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in rows:
        raw_om = row.get("only_mutate")
        om = ", ".join(str(x) for x in raw_om) if isinstance(raw_om, list) else str(raw_om or "")
        rk, rs, rsusp = _n(row.get("killed")), _n(row.get("survived")), _n(row.get("suspicious"))
        rp = row.get("passed")
        row_ok = rp if isinstance(rp, bool) else (rsusp == 0 and rk + rs > 0)
        lines.append(
            f"| `{_cell(row.get('package'))}` | `{_cell(om)}` | {rk} | {rs} | {rsusp} "
            f"| {_score(row, rk, rs):.2f}% | `{'PASS' if row_ok else 'FAIL'}` |"
        )
    return lines


def _format_triage_item(item: object) -> str:
    if isinstance(item, str):
        cleaned = " ".join(item.split())
        return "" if not cleaned else (cleaned if cleaned.startswith("- ") else f"- {cleaned}")
    if not isinstance(item, dict):
        raise TlrValidationError("Triage JSON entries must be strings or objects.")

    def _pick(*keys: str, default: str = "") -> str:
        return next(
            (s for k in keys if (v := item.get(k)) is not None and (s := " ".join(str(v).split()))),
            default,
        )

    sev = _cell(_pick("severity", "level", default="info"))
    act = _cell(_pick("action", "status", "disposition", "decision", default="logged"))
    loc = _pick("location", "file", "target", "path")
    if loc and item.get("line") is not None and f":{item['line']}" not in loc:
        loc = f"{loc}:{item['line']}"
    summ = _pick("summary", "message", "title", "description", "finding")
    tail = f"`{loc}` — {summ}" if loc and summ else (summ or (f"`{loc}`" if loc else ""))
    return f"- [{sev}] [{act}] {tail}".rstrip()


def load_triage_fallback(
    repo_root: Path, story_id: str, explicit_path: Path | None = None
) -> str | None:
    """Load optional triage JSON fallback and format Markdown bullets for TLR `§3.5`."""
    if explicit_path is None:
        if not story_id.strip():
            return None
        target = _tmp_find(repo_root, "triage", story_id, ".json", kebab=True)
    else:
        target = explicit_path if explicit_path.is_absolute() else (repo_root / explicit_path)
        if not target.is_file():
            raise TlrValidationError(f"Missing triage JSON: {target}")
    if target is None:
        return None
    parsed = _read_json(target, "triage")
    if isinstance(parsed, dict):
        keys = ("findings", "entries", "items", "triage")
        parsed = next((parsed[k] for k in keys if isinstance(parsed.get(k), list)), None)
    if not isinstance(parsed, list):
        raise TlrValidationError(f"Invalid triage JSON schema in {target}.")
    return "\n".join(ln for e in parsed if (ln := _format_triage_item(e))) or None


def resolve_default_scout_pack(
    repo_root: Path, story_id: str | None, explicit_scout_pack: Path | None
) -> Path:
    """Resolve explicit `--scout-pack`, story-scoped tmp scout pack, or default scout pack."""
    if explicit_scout_pack is not None:
        p = explicit_scout_pack
        return p if p.is_absolute() else (repo_root / p)
    default = repo_root / ".agent_check" / "scout_pack.md"
    if not (story_id and story_id.strip()):
        return default
    return _tmp_find(repo_root, "scout_pack", story_id, ".md", kebab=True) or default
