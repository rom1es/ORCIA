"""Fail-closed test quarantine registry validation and unregistered marker detection."""

from __future__ import annotations

import ast
import json
import re
from datetime import UTC, date, datetime
from pathlib import Path

from scripts.lint_tests_lib.fast_suite_app import parse_python_ast_cached

DEFAULT_QUARANTINE_PATH = Path("scripts/test_quarantine.json")
QUARANTINE_SCHEMA_VERSION = 1
_OWNER_PLACEHOLDERS: frozenset[str] = frozenset({"tbd", "none", "unknown", "n/a"})
_TICKET_RE = re.compile(r"^(?:[A-Z][A-Z0-9_-]*-\d+|#\d+|ACTION_ITEM-\d+)$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_E2E_COMMENT_LINE_RE = re.compile(r"^\s*(?://|\*)")
_E2E_QUARANTINE_TAG_RE = re.compile(r"@quarantine\b")
_E2E_SKIP_OR_FIXME_RE = re.compile(r"\b(?:test|describe)\.(?:skip|fixme)\s*\(")
_E2E_FLAKE_WORD_RE = re.compile(r"\b(?:quarantine|flaky)\b", re.IGNORECASE)
_E2E_MULTILINE_SKIP_RE = re.compile(
    r"\b(?:test|describe)\.(?:skip|fixme)\s*\([^;{}]*?\b(?:quarantine|flaky)\b",
    re.IGNORECASE | re.DOTALL,
)


def _dotted_name(node: ast.AST) -> str:
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _is_quarantine_mark(expr: ast.AST) -> bool:
    name = _dotted_name(expr.func if isinstance(expr, ast.Call) else expr)
    return name in {"pytest.mark.quarantine", "mark.quarantine"} or name.endswith(
        ".mark.quarantine"
    )


def _validate_entry(
    entry: object, idx: int, registered: dict[str, dict[str, str]], ref_date: date
) -> list[str]:
    if not isinstance(entry, dict):
        return [f"entries[{idx}] must be a JSON object"]
    errs: list[str] = []
    raw_tid = entry.get("test_id")
    tid = raw_tid.strip() if isinstance(raw_tid, str) and raw_tid.strip() else ""
    if not tid:
        errs.append(f"entries[{idx}] missing non-empty 'test_id'")
    elif tid in registered:
        errs.append(f"Duplicate quarantine entry for test_id {tid!r}")
        tid = ""
    label = tid or f"entries[{idx}]"

    raw_owner = entry.get("owner")
    owner = raw_owner.strip() if isinstance(raw_owner, str) else ""
    if not owner or owner.lower() in _OWNER_PLACEHOLDERS:
        errs.append(f"Invalid/placeholder owner {raw_owner!r} for {label}")

    raw_ticket = entry.get("ticket")
    ticket = raw_ticket.strip() if isinstance(raw_ticket, str) else ""
    if not _TICKET_RE.match(ticket):
        errs.append(f"Invalid ticket {raw_ticket!r} for {label}")

    raw_exp = entry.get("expires_on")
    exp_str = raw_exp.strip() if isinstance(raw_exp, str) else ""
    if len(exp_str) != 10 or not _ISO_DATE_RE.match(exp_str):
        errs.append(f"Invalid expires_on date {raw_exp!r} for {label} (expected YYYY-MM-DD)")
    else:
        try:
            if date.fromisoformat(exp_str) < ref_date:
                errs.append(
                    f"Expired quarantine entry for {tid or label}: "
                    f"expires_on={exp_str} owner={owner or '?'} ticket={ticket or '?'}"
                )
        except ValueError:
            errs.append(f"Invalid expires_on calendar date {raw_exp!r} for {label}")

    if "reason" in entry and (not isinstance(entry["reason"], str) or not entry["reason"].strip()):
        errs.append(f"Optional 'reason' must be a non-empty string for {label}")
    if tid:
        registered[tid] = {"test_id": tid, "owner": owner, "ticket": ticket, "expires_on": exp_str}
    return errs


def load_quarantine_registry(
    quarantine_path: Path, *, today: date | None = None
) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Load and fail-closed validate `scripts/test_quarantine.json`."""
    if not quarantine_path.is_file():
        return {}, [f"Quarantine registry not found: {quarantine_path}"]
    try:
        raw = json.loads(quarantine_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, [f"Invalid quarantine registry JSON in {quarantine_path}: {exc}"]
    if not isinstance(raw, dict):
        return {}, [f"Invalid quarantine registry schema in {quarantine_path}: expected object"]
    sv = raw.get("schema_version")
    if isinstance(sv, bool) or sv != QUARANTINE_SCHEMA_VERSION:
        return {}, [
            f"Invalid quarantine schema_version in {quarantine_path}: expected 1, got {sv!r}"
        ]
    entries_raw = raw.get("entries")
    if not isinstance(entries_raw, list):
        return {}, [f"Invalid quarantine schema in {quarantine_path}: 'entries' must be a list"]

    ref_date = today or datetime.now(UTC).date()
    registered: dict[str, dict[str, str]] = {}
    errors: list[str] = []
    for idx, entry in enumerate(entries_raw):
        errors.extend(_validate_entry(entry, idx, registered, ref_date))
    return registered, errors


def _module_has_quarantine_pytestmark(tree: ast.Module) -> bool:
    for node in tree.body:
        val: ast.AST | None = None
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "pytestmark" for t in node.targets
        ):
            val = node.value
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "pytestmark"
        ):
            val = node.value
        if val is not None and any(
            isinstance(s, (ast.Attribute, ast.Call)) and _is_quarantine_mark(s)
            for s in ast.walk(val)
        ):
            return True
    return False


def find_unregistered_quarantined_tests(repo_root: Path, registered_ids: set[str]) -> list[str]:
    """Scan Python and Playwright tests for unregistered quarantine/flake markers."""
    violations: list[str] = []
    tests_dir = repo_root / "tests"
    if tests_dir.is_dir():
        for path in sorted(tests_dir.rglob("*.py")):
            if "__pycache__" in path.parts or "fakes" in path.parts:
                continue
            tree = parse_python_ast_cached(path)
            if tree is None:
                continue
            rel = path.relative_to(repo_root).as_posix()
            if _module_has_quarantine_pytestmark(tree) and rel not in registered_ids:
                violations.append(f"Unregistered module quarantine marker: {rel}")
            for fn in (
                n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ):
                if fn.name.startswith("test_") and any(
                    _is_quarantine_mark(d) for d in fn.decorator_list
                ):
                    key = f"{rel}::{fn.name}"
                    if key not in registered_ids and rel not in registered_ids:
                        violations.append(f"Unregistered test quarantine marker: {key}")
            for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
                cls_key = f"{rel}::{cls.name}"
                if (
                    any(_is_quarantine_mark(d) for d in cls.decorator_list)
                    and rel not in registered_ids
                    and cls_key not in registered_ids
                ):
                    violations.append(f"Unregistered class quarantine marker: {cls_key}")
                for fn in (
                    m for m in cls.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                ):
                    if fn.name.startswith("test_") and any(
                        _is_quarantine_mark(d) for d in fn.decorator_list
                    ):
                        method_key = f"{rel}::{cls.name}::{fn.name}"
                        if not ({method_key, f"{rel}::{fn.name}", cls_key, rel} & registered_ids):
                            violations.append(f"Unregistered test quarantine marker: {method_key}")

    e2e_dir = repo_root / "apps" / "web" / "e2e"
    if e2e_dir.is_dir():
        for path in sorted(e2e_dir.rglob("*.ts")):
            rel = path.relative_to(repo_root).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            non_comment = "\n".join(
                ln for ln in text.splitlines() if not _E2E_COMMENT_LINE_RE.match(ln)
            )
            comment_skip, prev_comment = False, ""
            for ln in text.splitlines():
                if _E2E_COMMENT_LINE_RE.match(ln):
                    prev_comment = f"{prev_comment}\n{ln}" if prev_comment else ln
                    continue
                if _E2E_SKIP_OR_FIXME_RE.search(ln) and _E2E_FLAKE_WORD_RE.search(prev_comment):
                    comment_skip = True
                    break
                prev_comment = ""
            flagged = bool(
                _E2E_QUARANTINE_TAG_RE.search(non_comment)
                or _E2E_MULTILINE_SKIP_RE.search(non_comment)
                or comment_skip
            )
            if flagged and rel not in registered_ids:
                violations.append(f"Unregistered Playwright quarantine/flake marker: {rel}")
    return sorted(violations)


def check_test_quarantine(
    repo_root: Path, *, quarantine_path: Path | None = None, today: date | None = None
) -> list[str]:
    """Validate quarantine registry and detect unregistered quarantine/flake markers."""
    if quarantine_path is not None:
        registered, errors = load_quarantine_registry(quarantine_path, today=today)
    else:
        resolved = repo_root / DEFAULT_QUARANTINE_PATH
        if (repo_root / "scripts").is_dir() or resolved.is_file():
            registered, errors = load_quarantine_registry(resolved, today=today)
        else:
            registered, errors = {}, []
    return sorted(errors + find_unregistered_quarantined_tests(repo_root, set(registered)))
