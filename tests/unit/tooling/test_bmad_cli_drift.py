"""In-process CLI surface & BMAD custom TOML drift tests for ORCIA (`ORC-03`)."""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import io
import json
import re
import tomllib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any, cast

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
BMAD_CUSTOM_DIR = REPO_ROOT / "_bmad" / "custom"
SSOT_PATH = REPO_ROOT / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md"

VALID_AGENT_CHECK_SUBCOMMANDS = frozenset(
    {
        "static",
        "impact",
        "full",
        "all",
        "fuzz",
        "budget",
        "gate",
        "e2e-shards",
        "preflight",
        "phase0",
        "fmt-check",
        "fmt-fix",
        "run",
        "search",
        "stage-diff",
        "fixer-guard",
        "close-story",
    }
)

_SCRIPT_CALL_RE = re.compile(r"(?<![A-Za-z0-9_./-])scripts/([A-Za-z0-9_]+\.py)")
_SUBCMD_RE = re.compile(r"^\s*([a-z][a-z0-9-]*)(?=\s|$)")
_FLAG_RE = re.compile(r"(?<![A-Za-z0-9_.-])(--[A-Za-z0-9][A-Za-z0-9-]*)")
_HELP_FLAG_RE = re.compile(r"(?<![A-Za-z0-9_-])(--[A-Za-z0-9][A-Za-z0-9-]*)")
_QUOTED_SPAN_RE = re.compile(r'"[^"]*"|\'[^\']*\'')
_PROSE_STOP_WORDS = frozenset(
    {"and", "or", "if", "when", "after", "before", "passes", "with", "without", "to", "for"}
)


@dataclass(frozen=True)
class CliInvocation:
    """Parsed `scripts/<name>.py` invocation extracted from TOML/prose."""

    script: str
    subcommand: str | None
    flags: tuple[str, ...]
    source: str


def _iter_toml_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _iter_toml_strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _iter_toml_strings(item)


def _extract_command_tail(text: str, start_idx: int, end_idx: int) -> str:
    line_start = text.rfind("\n", 0, start_idx) + 1
    if text[line_start:start_idx].count("`") % 2 == 1:
        line_end = text.find("\n", end_idx)
        tick_end = text.find("`", end_idx)
        stops = [idx for idx in (line_end, tick_end) if idx != -1]
        return text[end_idx : min(stops, default=len(text))]

    quote: str | None = None
    pos = end_idx
    while pos < len(text):
        ch = text[pos]
        if ch in ("\n", "`"):
            break
        if quote is None:
            if ch in ('"', "'"):
                if pos > end_idx and text[pos - 1].isspace():
                    quote = ch
                else:
                    break
            elif ch in (",", ";", ")") or (ch == "(" and pos > end_idx and text[pos - 1].isspace()):
                break
        elif ch == quote:
            quote = None
        pos += 1
    return text[end_idx:pos].rstrip(".")


def scan_cli_invocations(text: str, *, source: str) -> list[CliInvocation]:
    """Extract `scripts/<name>.py` invocations, subcommands, and `--flags` from text."""
    invocations: list[CliInvocation] = []
    for match in _SCRIPT_CALL_RE.finditer(text):
        script = match.group(1)
        tail = _extract_command_tail(text, match.start(), match.end())
        subcommand: str | None = None
        if script == "agent_check.py":
            sub_m = _SUBCMD_RE.match(tail)
            if sub_m and sub_m.group(1) not in _PROSE_STOP_WORDS:
                subcommand = sub_m.group(1)
        flags = tuple(_FLAG_RE.findall(_QUOTED_SPAN_RE.sub(" ", tail)))
        invocations.append(
            CliInvocation(script=script, subcommand=subcommand, flags=flags, source=source)
        )
    return invocations


@cache
def _capture_help(script: str, subcommand: str | None = None) -> str:
    module = importlib.import_module(f"scripts.{Path(script).stem}")
    main_fn = cast(Callable[[list[str] | None], int], module.main)
    argv = [subcommand, "--help"] if subcommand else ["--help"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = main_fn(argv)
        except SystemExit as exc:
            assert exc.code in (0, None), f"{script} {argv} exited {exc.code}: {buf.getvalue()}"
        else:
            assert rc == 0, f"{script} {argv} returned {rc}: {buf.getvalue()}"
    return buf.getvalue()


def validate_cli_invocations(invocations: list[CliInvocation]) -> list[str]:
    """Return deterministic drift error messages for any unknown script, subcommand, or flag."""
    errors: list[str] = []
    for inv in invocations:
        if not (REPO_ROOT / "scripts" / inv.script).is_file():
            errors.append(f"{inv.source}: missing script scripts/{inv.script}")
            continue
        if (
            inv.script == "agent_check.py"
            and inv.subcommand is not None
            and inv.subcommand not in VALID_AGENT_CHECK_SUBCOMMANDS
        ):
            errors.append(f"{inv.source}: unknown agent_check.py subcommand '{inv.subcommand}'")
            continue
        if not inv.flags:
            continue
        supported = set(_HELP_FLAG_RE.findall(_capture_help(inv.script, inv.subcommand)))
        sub = f" {inv.subcommand}" if inv.subcommand else ""
        for flag in inv.flags:
            if flag not in supported:
                errors.append(f"{inv.source}: unknown flag '{flag}' for scripts/{inv.script}{sub}")
    return errors


@pytest.mark.story("ORC-03")
@pytest.mark.parametrize(
    ("script", "subcommand", "expected_flags"),
    [
        (
            "agent_check.py",
            "fixer-guard",
            (
                "--story",
                "--check",
                "--record-dispatch",
                "--record-outcome",
                "--success",
                "--failure",
                "--reset",
                "--operator-ack",
            ),
        ),
        (
            "agent_check.py",
            "gate",
            (
                "--profile",
                "--story-id",
                "--base-rev",
                "--skip-docs-site",
                "--skip-coverage",
                "--auto-format",
            ),
        ),
        (
            "agent_check.py",
            "phase0",
            ("--story", "--root", "--max-files", "--allow-oversize", "--reason", "--out"),
        ),
        (
            "agent_check.py",
            "fmt-check",
            ("--root", "--max-lines", "--no-format", "--json"),
        ),
        (
            "agent_check.py",
            "fmt-fix",
            ("--root", "--max-lines", "--json"),
        ),
        (
            "agent_token_report.py",
            None,
            ("--conv", "--project-id", "--summaries-db", "--strict"),
        ),
        (
            "agent_check.py",
            "close-story",
            (
                "--plan",
                "--story",
                "--domain",
                "--conv",
                "--transcripts-dir",
                "--mutmut-results",
                "--base-rev",
                "--date",
                "--root",
            ),
        ),
        ("scout_pack.py", None, ("--story", "--targets", "--query", "--out")),
        (
            "run_mutmut_gate.py",
            None,
            (
                "--batch",
                "--package",
                "--story-id",
                "--results-out",
                "--min-score",
                "--only-mutate",
                "--test-path",
            ),
        ),
        (
            "generate_story_tlr.py",
            None,
            (
                "--story",
                "--plan",
                "--mutmut-results",
                "--triage-json",
                "--scout-pack",
                "--sync-index",
            ),
        ),
        ("agent_search.py", None, ("--pattern", "--regex", "--path", "--fixed-strings")),
    ],
)
def test_wave_a_cli_help_surfaces_expose_contract_flags(
    script: str, subcommand: str | None, expected_flags: tuple[str, ...]
) -> None:
    supported = set(_HELP_FLAG_RE.findall(_capture_help(script, subcommand)))
    missing = [flag for flag in expected_flags if flag not in supported]
    assert not missing, f"{script} {subcommand or ''} missing flags in --help: {missing}"


@pytest.mark.story("ORC-03")
def test_bmad_custom_tomls_have_zero_cli_subcommand_or_flag_drift() -> None:
    toml_paths = sorted(
        p for p in BMAD_CUSTOM_DIR.glob("*.toml") if not p.name.endswith(".user.toml")
    )
    assert toml_paths
    invocations: list[CliInvocation] = []
    for path in toml_paths:
        parsed = tomllib.loads(path.read_text(encoding="utf-8"))
        for text in _iter_toml_strings(parsed):
            invocations.extend(scan_cli_invocations(text, source=path.name))
    assert invocations
    errors = validate_cli_invocations(invocations)
    assert not errors, "BMAD custom TOML CLI drift detected:\n" + "\n".join(errors)


@pytest.mark.story("ORC-03")
def test_cli_drift_scanner_fails_closed_on_unknown_flag_or_subcommand() -> None:
    bad_flag_errors = validate_cli_invocations(
        scan_cli_invocations("scripts/scout_pack.py --bogus-flag", source="neg-flag")
    )
    assert len(bad_flag_errors) == 1 and "--bogus-flag" in bad_flag_errors[0]

    bad_sub_errors = validate_cli_invocations(
        scan_cli_invocations("scripts/agent_check.py bogus-stage", source="neg-sub")
    )
    assert len(bad_sub_errors) == 1 and "bogus-stage" in bad_sub_errors[0]


@cache
def _resolve_workflow(skill: str) -> dict[str, Any]:
    config_utils_path = REPO_ROOT / "_bmad" / "scripts" / "config_utils.py"
    spec = importlib.util.spec_from_file_location("bmad_cli_drift_cfg", config_utils_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parsed = module.load_customization_for_roots(
        (REPO_ROOT,), (REPO_ROOT / ".agents" / "skills" / skill).resolve()
    )
    assert isinstance(parsed, dict) and isinstance(parsed["workflow"], dict)
    return cast(dict[str, Any], parsed["workflow"])


@pytest.mark.story("ORC-03")
def test_orc03_wave_b_contracts_in_bmad_tomls_and_ssot() -> None:
    rules_text = (BMAD_CUSTOM_DIR / "rules.toml").read_text(encoding="utf-8")
    build_text = (BMAD_CUSTOM_DIR / "bmad-build.toml").read_text(encoding="utf-8")
    auto_text = (BMAD_CUSTOM_DIR / "bmad-build-auto.toml").read_text(encoding="utf-8")
    ssot_text = SSOT_PATH.read_text(encoding="utf-8")

    shared = (
        "mypy --strict",
        "ruff check",
        "run_mutmut_gate.py",
        "scout_pack.py --story",
        "<= 10",
        "fixer-guard --story",
        "exit 2",
        "HALT",
        "run_mutmut_gate.py --batch",
    )
    for doc in (rules_text, ssot_text):
        assert all(tok in doc for tok in shared)
    assert "never run `scripts/run_mutmut_gate.py`" in rules_text
    assert "never runs `scripts/run_mutmut_gate.py`" in rules_text
    assert "Approve and stop" not in rules_text and "Approve and stop" not in auto_text
    assert "Approve and stop" in build_text

    wave_tokens = ("> 3", "> 25", "Checkpoint 1 artifact-write KV-cache hygiene")
    assert all(tok in rules_text for tok in wave_tokens)
    for skill in ("bmad-build", "bmad-build-auto"):
        resolved_facts = "\n".join(str(x) for x in _resolve_workflow(skill)["persistent_facts"])
        assert all(tok in resolved_facts for tok in wave_tokens)

    closure_tokens = ("agent_check.py close-story --plan", "--mutmut-results", "status: built")
    for doc in (build_text, auto_text):
        assert all(tok in doc for tok in closure_tokens)
    assert all(
        tok in auto_text for tok in ("fixer-guard --story", "exit 2", "HALT", "wave-boundary stop")
    )
    assert all(tok in ssot_text for tok in wave_tokens)


def test_always_on_tooling_in_agents_md_and_vitest_debug_print_limit() -> None:
    agents_bytes = (REPO_ROOT / "AGENTS.md").read_bytes()
    assert len(agents_bytes) <= 4096
    agents_text = agents_bytes.decode("utf-8")
    assert "scripts/scout_pack.py" in agents_text
    assert "agent_check.py close-story" in agents_text

    rules_text = (BMAD_CUSTOM_DIR / "rules.toml").read_text(encoding="utf-8")
    assert "DEBUG_PRINT_LIMIT" not in rules_text

    pkg = json.loads((REPO_ROOT / "apps" / "web" / "package.json").read_text(encoding="utf-8"))
    assert "DEBUG_PRINT_LIMIT=1000" in str(pkg["scripts"]["test"])

    vitest_cfg = (REPO_ROOT / "apps" / "web" / "vitest.config.ts").read_text(encoding="utf-8")
    assert "DEBUG_PRINT_LIMIT" in vitest_cfg and "1000" in vitest_cfg


def test_wave3_req06_req09_contracts_in_bmad_tomls_and_ssot() -> None:
    build_text = (BMAD_CUSTOM_DIR / "bmad-build.toml").read_text(encoding="utf-8")
    auto_text = (BMAD_CUSTOM_DIR / "bmad-build-auto.toml").read_text(encoding="utf-8")
    rules_text = (BMAD_CUSTOM_DIR / "rules.toml").read_text(encoding="utf-8")
    ssot_text = SSOT_PATH.read_text(encoding="utf-8")
    for doc in (build_text, auto_text, ssot_text):
        assert "Exec-A" in doc and "Exec-B" in doc
        assert "220k tokens" in doc or "220k` tokens" in doc
        assert "65 turns" in doc or "65` turns" in doc
        assert "gate --profile post-worker" in doc
    for doc in (build_text, rules_text):
        assert "<= 12 turns and <= 15 `read_file` calls" in doc
    assert "<= 12` turns, `<= 15` `read_file` calls" in ssot_text
    for doc in (build_text, rules_text, ssot_text):
        assert all(tok in doc for tok in ("deep <= 7%", "diff-<short_sha>-signatures.md"))

    for forbidden in ("Approve and stop", "Tiered Reviewer Model Routing", "R-READ-05"):
        assert forbidden not in auto_text
    auto_wf = _resolve_workflow("bmad-build-auto")
    auto_facts = [str(x) for x in auto_wf["persistent_facts"]]
    assert len(auto_facts) == len(set(auto_facts))
    auto_merged = "\n".join(auto_facts) + "\n" + str(auto_wf["on_complete"])
    for tok in (
        "Exec-A",
        "Exec-B",
        "FIN-01",
        "Q-08b",
        "> 200k",
        "idle > 5 min",
        "0.35M WtU",
        "<plan_uuid>,<exec_a_uuid>,<exec_b_uuid>",
        "NotificationTimeoutSeconds",
        "600",
        "150k",
    ):
        assert tok in auto_merged, f"Missing '{tok}' in merged bmad-build-auto"
