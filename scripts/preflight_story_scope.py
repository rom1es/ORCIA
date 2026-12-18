#!/usr/bin/env python3
"""Preflight story scope sizing & spec path integrity gate."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.changes import normalize_rel_posix_path  # noqa: E402
from scripts.agent_check_lib.gitnexus_ast import sanitize_repo_rel_path  # noqa: E402
from scripts.agent_check_lib.guardrails_config import (  # noqa: E402
    is_diff_excluded,
    load_guardrails_config,
)
from scripts.tlr_generator_lib.parsers import (  # noqa: E402
    parse_and_validate_ad17_table,
    parse_yaml_frontmatter,
)

_KNOWN_PREFIXES = (
    "apps/",
    "packages/",
    "scripts/",
    "tests/",
    "docs/",
    "infra/",
    ".agents/",
    "_bmad/",
    ".github/",
    "src/",
    "lib/",
)
_ROOT_FILES = frozenset(
    {
        "AGENTS.md",
        "GEMINI.md",
        "README.md",
        "pyproject.toml",
        "package.json",
        "pnpm-lock.yaml",
        "uv.lock",
        "turbo.json",
        ".gitignore",
        ".rgignore",
        ".secrets.baseline",
    }
)
_MIME_PREFIXES = ("application/", "text/", "image/", "multipart/", "audio/", "video/")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_BARE_PATH_RE = re.compile(r"(?<![A-Za-z0-9_./~$-])([A-Za-z0-9_.\-{}*,/]+/[A-Za-z0-9_.\-{}*,/?]+)")
_NEW_ANNOT_RE = re.compile(r"\b(?:new|create|created|to\s+create|add|added)\b", re.I)
_LINE_SUFFIX_RE = re.compile(r"(:\d+(?:-\d+)?|#L\d+(?:-L\d+)?)$")
_EXT_RE = re.compile(r"\.[A-Za-z0-9]{1,10}$")


def expand_braces(pattern: str) -> list[str]:
    """Recursively expand shell-style `{a,b}` brace groups containing commas."""
    depth, start, parts, part_start = 0, -1, [], 0
    for idx, ch in enumerate(pattern):
        if ch == "{":
            if depth == 0:
                start, part_start = idx, idx + 1
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start != -1:
                parts.append(pattern[part_start:idx])
                if len(parts) > 1:
                    prefix, suffix = pattern[:start], pattern[idx + 1 :]
                    return [sub for opt in parts for sub in expand_braces(f"{prefix}{opt}{suffix}")]
                start, parts = -1, []
        elif ch == "," and depth == 1:
            parts.append(pattern[part_start:idx])
            part_start = idx + 1
    return [pattern]


def _normalize_candidate(raw: str) -> str | None:
    token = _LINE_SUFFIX_RE.sub("", raw.strip().strip("'\"()[]"))
    if not token or token.startswith(("/", "\\")):
        return None
    token = normalize_rel_posix_path(token)
    if not token or any(ch in token for ch in (" ", "\t", "=", "<", ">", "|", ";")):
        return None
    if token.startswith(("/", "http://", "https://", "file://", "mailto:", "$", "~", "@", "-")):
        return None
    if "->" in token or "=>" in token or "::" in token or token.startswith(_MIME_PREFIXES):
        return None
    if token in _ROOT_FILES:
        return token
    if "/" not in token:
        return None
    if token.endswith("/") or "{" in token or token.startswith(_KNOWN_PREFIXES):
        return token
    return token if _EXT_RE.search(token.rsplit("/", 1)[-1]) else None


def extract_story_paths(story_text: str) -> tuple[set[str], set[str]]:
    """Return `(all_expanded_paths, required_existing_paths)` extracted from Markdown."""
    all_paths: set[str] = set()
    required_existing: set[str] = set()
    for line in story_text.splitlines():
        raw_hits = [m.group(1) for m in _BACKTICK_RE.finditer(line)]
        masked = _BACKTICK_RE.sub(" ", line)
        raw_hits.extend(m.group(1).rstrip(".,;:)") for m in _BARE_PATH_RE.finditer(masked))
        is_new_line = bool(_NEW_ANNOT_RE.search(_BARE_PATH_RE.sub(" ", masked)))
        for raw_hit in raw_hits:
            norm = _normalize_candidate(raw_hit)
            if norm is None:
                continue
            for expanded in expand_braces(norm):
                clean = expanded.strip()
                if not clean:
                    continue
                all_paths.add(clean)
                if not is_new_line and "*" not in clean and "?" not in clean:
                    required_existing.add(clean)
    return all_paths, required_existing


def load_impact_json(impact_path: Path) -> set[str]:
    """Load paths from `--impact-json` (list of paths or dict with files/impacted_files/nodes)."""
    data = json.loads(impact_path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        items: list[object] = data
    elif isinstance(data, dict):
        items = [
            item
            for key in ("files", "impacted_files", "nodes", "callers", "callees")
            if isinstance(raw := data.get(key), list)
            for item in raw
        ]
    else:
        raise ValueError("impact JSON must be a list or dict")
    paths: set[str] = set()
    for item in items:
        if isinstance(item, str):
            val: object = item
        elif isinstance(item, dict):
            val = item.get("file") or item.get("path")
        else:
            val = None
        if isinstance(val, str) and (norm := sanitize_repo_rel_path(val)):
            paths.add(norm)
    return paths


MAX_PLAN_ESTIMATED_TOKENS = 1600
TARGET_PLAN_TOKENS = 1300
_TRIAGE_H2_RE = re.compile(r"^##\s+Review\s+Triage\s+Log\b", re.IGNORECASE)
_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
_PLACEHOLDER_CONV_IDS = frozenset(
    {
        "",
        "tbd",
        "todo",
        "none",
        "null",
        "n/a",
        "na",
        "unknown",
        "placeholder",
        "replace_me",
        "changeme",
        "xxx",
    }
)


def _strip_review_triage_log(text: str) -> str:
    kept: list[str] = []
    fence: str | None = None
    skip_triage = False
    for line in text.splitlines():
        if m := _FENCE_RE.match(line):
            marker, rest = m.group(1), m.group(2)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not rest.strip():
                fence = None
        elif fence is None:
            if _TRIAGE_H2_RE.match(line):
                skip_triage = True
                continue
            if skip_triage and line.startswith("## "):
                skip_triage = False
        if not skip_triage:
            kept.append(line)
    return "\n".join(kept)


def _validate_plan_schema(story_text: str) -> list[str]:
    fm, body = parse_yaml_frontmatter(story_text)
    errors: list[str] = []
    raw_conv_id = fm.get("plan_conv_id")
    if isinstance(raw_conv_id, list):
        conv_vals = [str(v).strip() for v in raw_conv_id if str(v).strip()]
    else:
        single = str(raw_conv_id).strip() if raw_conv_id is not None else ""
        conv_vals = [single] if single else []
    if not conv_vals or any(
        v.lower() in _PLACEHOLDER_CONV_IDS or "<" in v or ">" in v for v in conv_vals
    ):
        errors.append("Missing or placeholder `plan_conv_id` in YAML frontmatter.")
    table_md, ad17_errors = parse_and_validate_ad17_table(body)
    errors.extend(ad17_errors)
    if table_md and any(
        len(row.strip().strip("|").split("|")) < 4 for row in table_md.splitlines()
    ):
        errors.append("Invalid `### AD-17 Test Delta` row with < 4 columns.")
    return errors


def _verdict(
    passed: bool,
    est: int,
    missing: list[str],
    reason: str,
    *,
    estimated_tokens: int | None = None,
    warnings: list[str] | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "passed": passed,
        "estimated_files": est,
        "missing_paths": missing,
        "reason": reason,
    }
    if estimated_tokens is not None and warnings:
        payload["estimated_tokens"] = estimated_tokens
        payload["warnings"] = warnings
    return payload


def evaluate_story_scope(
    *,
    story_path: Path,
    repo_root: Path,
    impact_json: Path | None = None,
    impact_files: list[str] | None = None,
    max_files: int | None = None,
    allow_oversize: bool = False,
    reason: str = "",
    config_path: Path | None = None,
) -> dict[str, object]:
    """Validate spec path existence and scope ceiling, returning structured verdict dict."""
    cfg = load_guardrails_config(repo_root, config_path=config_path)
    effective_max = max_files if max_files is not None else cfg.max_story_files
    if not story_path.is_file():
        return _verdict(False, 0, [], f"Story file not found: {story_path}")
    story_text = story_path.read_text(encoding="utf-8")
    trimmed = _strip_review_triage_log(story_text)
    est_tokens = (len(trimmed) + 3) // 4
    warnings: list[str] = []
    if est_tokens > MAX_PLAN_ESTIMATED_TOKENS:
        warnings.append(
            f"Plan oversize warning: estimated {est_tokens:,} tokens "
            f"(> {MAX_PLAN_ESTIMATED_TOKENS:,} threshold; target <= {TARGET_PLAN_TOKENS:,} tokens)."
        )
    spec_paths, required = extract_story_paths(story_text)
    excludes = cfg.diff_excludes
    spec_paths = {p for p in spec_paths if not is_diff_excluded(p, excludes)}
    required = {p for p in required if not is_diff_excluded(p, excludes)}
    missing = sorted(p for p in required if not (repo_root / p).exists())
    merged = set(spec_paths)
    if impact_json is not None:
        if not impact_json.is_file():
            return _verdict(
                False,
                len(merged),
                missing,
                f"Impact JSON not found: {impact_json}",
                estimated_tokens=est_tokens,
                warnings=warnings,
            )
        try:
            merged.update(
                p for p in load_impact_json(impact_json) if not is_diff_excluded(p, excludes)
            )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            return _verdict(
                False,
                len(merged),
                missing,
                f"Invalid --impact-json: {exc}",
                estimated_tokens=est_tokens,
                warnings=warnings,
            )
    merged.update(
        norm
        for x in (impact_files or [])
        if (norm := sanitize_repo_rel_path(x, repo_root=repo_root))
        and not is_diff_excluded(norm, excludes)
    )

    est, clean_reason = len(merged), reason.strip()
    if missing:
        return _verdict(
            False,
            est,
            missing,
            f"Missing {len(missing)} path(s): {', '.join(missing[:5])}",
            estimated_tokens=est_tokens,
            warnings=warnings,
        )
    if story_path.name.endswith("-plan.md"):
        plan_errors = _validate_plan_schema(story_text)
        if plan_errors:
            return _verdict(
                False,
                est,
                [],
                f"Invalid plan schema: {'; '.join(plan_errors)}",
                estimated_tokens=est_tokens,
                warnings=warnings,
            )
    oversize_parts: list[str] = []
    if est > effective_max:
        oversize_parts.append(f"Scope {est} > {effective_max}")
    if est_tokens > MAX_PLAN_ESTIMATED_TOKENS:
        oversize_parts.append(f"Tokens {est_tokens} > {MAX_PLAN_ESTIMATED_TOKENS}")
    if oversize_parts:
        detail = "; ".join(oversize_parts)
        if allow_oversize and clean_reason:
            return _verdict(
                True,
                est,
                [],
                f"Oversize override ({detail}): {clean_reason}",
                estimated_tokens=est_tokens,
                warnings=warnings,
            )
        return _verdict(
            False,
            est,
            [],
            f"{detail}; pass --allow-oversize --reason",
            estimated_tokens=est_tokens,
            warnings=warnings,
        )
    return _verdict(
        True,
        est,
        [],
        clean_reason or f"OK ({est} <= {effective_max} files)",
        estimated_tokens=est_tokens,
        warnings=warnings,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint emitting compact JSON verdict and exiting 0 if passed else 1."""
    p = argparse.ArgumentParser(description="Preflight story scope sizing & spec path gate.")
    p.add_argument("--story", type=Path, required=True, help="Story Markdown path.")
    p.add_argument("--impact-json", type=Path, default=None, help="Optional impact JSON.")
    p.add_argument("--impact-files", nargs="+", default=None, help="Additional impacted paths.")
    p.add_argument("--max-files", type=int, default=None, help="Max files before fail-closed.")
    p.add_argument("--config", type=Path, default=None, help="Optional guardrails TOML path.")
    p.add_argument("--allow-oversize", action="store_true", help="Allow > max-files w/ reason.")
    p.add_argument("--reason", default="", help="Override rationale for --allow-oversize.")
    p.add_argument("--root", type=Path, default=_REPO_ROOT, help="Repository root path.")
    args = p.parse_args(argv)

    root = args.root.resolve()
    story = args.story if args.story.is_absolute() else (root / args.story)
    imp = (
        None
        if args.impact_json is None
        else (args.impact_json if args.impact_json.is_absolute() else (root / args.impact_json))
    )
    verdict = evaluate_story_scope(
        story_path=story,
        repo_root=root,
        impact_json=imp,
        impact_files=args.impact_files,
        max_files=args.max_files,
        allow_oversize=bool(args.allow_oversize),
        reason=args.reason,
        config_path=args.config,
    )
    raw_warnings = verdict.get("warnings")
    if isinstance(raw_warnings, list):
        for warn in raw_warnings:
            print(f"WARN [preflight]: {warn}", file=sys.stderr)
    print(json.dumps(verdict, separators=(",", ":")))
    return 0 if bool(verdict["passed"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
