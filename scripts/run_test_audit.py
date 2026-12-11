#!/usr/bin/env python3
"""Orchestre l'ensemble des outils d'audit du patrimoine de tests ORCIA."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import time
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VENV_BIN = REPO_ROOT / ".venv" / "bin"

EXCLUDED_DIRS = {
    "node_modules",
    ".git",
    ".gitnexus",
    ".agent",
    ".agents",
    ".bmad-archive",
    ".claude",
    ".orcia-run",
    "mutants",
    "dist",
    "build",
    "generated",
}

CONTAINER_RE = re.compile(
    r"PostgresContainer|RedisContainer|MinioContainer|"
    r"DockerContainer|wait_for_logs|_shared_topology_fixture"
)

GOVERNANCE_FILES = [
    "pyproject.toml",
    "apps/api/pyproject.toml",
    ".github/workflows/ci.yml",
    ".github/workflows/e2e.yml",
    "AGENTS.md",
    "CLAUDE.md",
    "scripts/test_budgets.json",
    "scripts/lint_tests_ratchet.json",
]


@dataclass
class StepResult:
    name: str
    status: str
    returncode: int
    duration_s: float
    artifact: str


@dataclass
class TsFileMetrics:
    file: str
    lines: int
    tests: int
    expects: int
    weak_expects: int
    mocks: int
    skips_or_only: int
    hard_waits: int
    flags: list[str]


def _venv(tool: str) -> str:
    candidate = VENV_BIN / tool
    return str(candidate) if candidate.exists() else tool


def _run_cmd(
    name: str,
    cmd: list[str],
    out_file: Path,
    *,
    env_extra: dict[str, str] | None = None,
    cwd: Path = REPO_ROOT,
) -> StepResult:
    print(f"[RUN]  {name}: {' '.join(cmd)}", flush=True)
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        out_file.write_text(proc.stdout, encoding="utf-8")
        rc = proc.returncode
    except FileNotFoundError as exc:
        out_file.write_text(f"Executable not found: {exc}\n", encoding="utf-8")
        rc = 127
    dt = round(time.monotonic() - t0, 2)
    status = "OK" if rc == 0 else "FAIL"
    print(f"[{status:4s}] {name} ({dt:.2f}s, rc={rc}) -> {out_file.name}", flush=True)
    return StepResult(name, status, rc, dt, out_file.name)


def _collect_py_inventory(out_dir: Path) -> StepResult:
    col_file = out_dir / "pytest-collection.txt"
    res = _run_cmd(
        "pytest-collect",
        [_venv("pytest"), "-o", "addopts=", "--collect-only", "-q", "--no-cov", "tests/"],
        col_file,
        env_extra={"ORCIA_USE_CASSETTE_LLM": "true"},
    )
    items = [
        line.strip()
        for line in col_file.read_text(encoding="utf-8").splitlines()
        if "::" in line and not line.startswith(("=", "-", " "))
    ]
    by_dir = Counter("/".join(item.split("::")[0].split("/")[:2]) for item in items)
    by_file = Counter(item.split("::")[0] for item in items)
    report = [f"Total collected pytest items: {len(items)}", "", "By directory:"]
    report.extend(f"  {cnt:4d}  {name}" for name, cnt in by_dir.most_common())
    report.extend(["", "Top 20 largest test files:"])
    report.extend(f"  {cnt:4d}  {name}" for name, cnt in by_file.most_common(20))
    (out_dir / "test-inventory-py.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return res


def _scan_integration_containers(out_dir: Path) -> StepResult:
    t0 = time.monotonic()
    integ_dir = REPO_ROOT / "tests" / "integration"
    hits: list[str] = []
    if integ_dir.exists():
        for path in sorted(integ_dir.rglob("*.py")):
            rel = path.relative_to(REPO_ROOT).as_posix()
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if CONTAINER_RE.search(line):
                    hits.append(f"{rel}:{lineno}:{line}")
    out_file = out_dir / "integration-containers-inventory.txt"
    out_file.write_text("\n".join(hits) + ("\n" if hits else ""), encoding="utf-8")
    return StepResult(
        "integration-containers", "OK", 0, round(time.monotonic() - t0, 2), out_file.name
    )


def _audit_ts_tests(out_dir: Path) -> StepResult:
    t0 = time.monotonic()
    items: list[TsFileMetrics] = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file() or any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if not re.search(r"\.(test|spec)\.(ts|tsx|js|jsx)$", path.name):
            continue
        txt = path.read_text(encoding="utf-8", errors="ignore")
        tests = len(re.findall(r"\b(?:it|test)\s*\(", txt))
        skips = len(re.findall(r"\b(?:it|test|describe)\.(?:skip|fixme|only)\s*\(", txt))
        expects = len(re.findall(r"\bexpect\s*\(", txt))
        mocks = len(re.findall(r"\b(?:vi|jest)\.(?:mock|fn|spyOn)\s*\(", txt))
        waits = len(re.findall(r"waitForTimeout\s*\(", txt))
        weak = len(re.findall(r"expect\([^)]+\)\.toBe(?:Defined|Truthy)\(\)", txt))
        flags: list[str] = []
        if tests > 0 and expects == 0:
            flags.append("NO_EXPECT")
        if skips > 0:
            flags.append("HAS_SKIP_OR_ONLY")
        if waits > 0:
            flags.append("HARD_SLEEP_WAIT")
        if mocks >= 6 and (expects == 0 or mocks / max(expects, 1) >= 1.5):
            flags.append("OVER_MOCKED_TS")
        if tests > 0 and expects > 0 and weak == expects:
            flags.append("WEAK_EXPECT_ONLY")
        items.append(
            TsFileMetrics(
                file=path.relative_to(REPO_ROOT).as_posix(),
                lines=txt.count("\n") + 1,
                tests=tests,
                expects=expects,
                weak_expects=weak,
                mocks=mocks,
                skips_or_only=skips,
                hard_waits=waits,
                flags=flags,
            )
        )
    payload = {
        "total_ts_test_files": len(items),
        "total_ts_tests": sum(item.tests for item in items),
        "flagged_files": [asdict(item) for item in items if item.flags],
        "top_largest_files": [
            asdict(item) for item in sorted(items, key=lambda x: x.lines, reverse=True)[:20]
        ],
    }
    out_file = out_dir / "ts-tests-audit.json"
    out_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return StepResult("ts-static-audit", "OK", 0, round(time.monotonic() - t0, 2), out_file.name)


def _write_governance_snapshot(out_dir: Path) -> StepResult:
    t0 = time.monotonic()
    chunks: list[str] = []
    for rel in GOVERNANCE_FILES:
        path = REPO_ROOT / rel
        if path.exists():
            chunks.append(f"--- {rel} ---\n{path.read_text(encoding='utf-8')}")
    out_file = out_dir / "ci-and-governance-snapshot.txt"
    out_file.write_text("\n".join(chunks) + "\n", encoding="utf-8")
    return StepResult(
        "governance-snapshot", "OK", 0, round(time.monotonic() - t0, 2), out_file.name
    )


def _write_summary_and_dump(out_dir: Path, steps: list[StepResult]) -> None:
    md_lines = [
        f"# ORCIA Test Audit Summary (`{out_dir.name}`)",
        "",
        "| Step | Status | RC | Duration (s) | Artifact |",
        "|---|---|---:|---:|---|",
    ]
    md_lines.extend(
        f"| `{s.name}` | **{s.status}** | {s.returncode} | {s.duration_s:.2f} | `{s.artifact}` |"
        for s in steps
    )
    summary_md = out_dir / "audit-summary.md"
    summary_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    dump_files = [
        "audit-summary.md",
        "test-inventory-py.txt",
        "lint-tests.txt",
        "test-redundancy-audit.txt",
        "fixture-index-check.txt",
        "agent-rules-check.txt",
        "integration-containers-inventory.txt",
        "ts-tests-audit.json",
        "playwright-list.txt",
        "mutmut-results.txt",
        "test-audit-fast.json",
        "ci-and-governance-snapshot.txt",
    ]
    sections: list[str] = []
    for fname in dump_files:
        path = out_dir / fname
        if path.exists():
            sections.append(f"=== {fname} ===\n{path.read_text(encoding='utf-8')}")
    for log_name, tail_n in (("pytest-fast.log", 300), ("vitest.log", 200), ("mutmut-run.log", 80)):
        path = out_dir / log_name
        if path.exists():
            tail = "\n".join(path.read_text(encoding="utf-8").splitlines()[-tail_n:])
            sections.append(f"=== {log_name} (tail {tail_n}) ===\n{tail}")
    (out_dir / "orcia-full-audit-dump.txt").write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8"
    )


def _update_latest_symlink(base_dir: Path, run_dir: Path) -> None:
    latest = base_dir / "latest"
    if latest.is_symlink():
        latest.unlink()
    elif latest.is_dir():
        shutil.rmtree(latest)
    elif latest.exists():
        latest.unlink()
    latest.symlink_to(run_dir.name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Relance tous les outils d'audit de tests ORCIA.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("audit-artifacts"),
        help="Répertoire racine des rapports d'audit.",
    )
    parser.add_argument(
        "--run-id",
        type=str,
        default=None,
        help="Nom du sous-répertoire (défaut : timestamp UTC YYYYMMDDTHHMMSSZ).",
    )
    parser.add_argument(
        "--reuse-coverage", action="store_true", help="Réutilise .coverage existant"
    )
    parser.add_argument("--include-fuzz", action="store_true", help="Inclut contract_fuzz")
    parser.add_argument("--skip-pytest", action="store_true")
    parser.add_argument("--skip-vitest", action="store_true")
    parser.add_argument("--skip-playwright", action="store_true")
    parser.add_argument("--with-mutmut", action="store_true")
    args = parser.parse_args(argv)

    base_dir = (
        args.out_dir.resolve()
        if args.out_dir.is_absolute()
        else (REPO_ROOT / args.out_dir).resolve()
    )
    run_id = args.run_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out_dir = base_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    _update_latest_symlink(base_dir, out_dir)
    print(f"[INFO] Dossier de sortie : {out_dir}", flush=True)
    py = _venv("python")
    steps: list[StepResult] = []

    # 1. Outils de lint & gouvernance intégrés au dépôt
    for step_name, script_args, artifact in (
        ("lint-tests", ["scripts/lint_tests.py"], "lint-tests.txt"),
        (
            "test-redundancy-audit",
            ["scripts/test_redundancy_audit.py"],
            "test-redundancy-audit.txt",
        ),
        (
            "fixture-index-check",
            ["scripts/generate_test_fixture_index.py", "--check"],
            "fixture-index-check.txt",
        ),
        ("agent-rules-check", ["scripts/check_agent_rules.py"], "agent-rules-check.txt"),
    ):
        if (REPO_ROOT / script_args[0]).exists():
            steps.append(_run_cmd(step_name, [py, *script_args], out_dir / artifact))

    # 2. Inventaires statiques Python & conteneurs d'intégration
    steps.append(_collect_py_inventory(out_dir))
    steps.append(_scan_integration_containers(out_dir))

    # 3. Suite rapide Python avec couverture par test (--cov-context=test)
    cov_db = REPO_ROOT / ".coverage"
    if args.skip_pytest or (args.reuse_coverage and cov_db.exists()):
        steps.append(StepResult("pytest-fast-cov", "SKIP", 0, 0.0, "pytest-fast.log"))
    else:
        pytest_cmd = [
            _venv("pytest"),
            "tests/unit",
            "tests/contract",
            "tests/conformance",
            "tests/evals",
            "tests/security",
            "--cov=apps/api/src",
            "--cov=packages",
            "--cov-branch",
            "--cov-context=test",
            "--cov-report=term-missing",
            f"--cov-report=json:{out_dir / 'cov-fast.json'}",
            "--durations=40",
            f"--junitxml={out_dir / 'junit-fast.xml'}",
        ]
        pytest_cmd.extend(
            ["-m", "not eval_live"]
            if args.include_fuzz
            else ["-m", "not contract_fuzz and not eval_live"]
        )
        steps.append(
            _run_cmd(
                "pytest-fast-cov",
                pytest_cmd,
                out_dir / "pytest-fast.log",
                env_extra={"ORCIA_USE_CASSETTE_LLM": "true"},
            )
        )

    # 4. Audit AST + redondance sur .coverage (scripts/audit_tests.py)
    audit_cmd = [
        py,
        "scripts/audit_tests.py",
        "--root",
        ".",
        "--exclude",
        ".orcia-run",
        "--exclude",
        "mutants",
        "--top",
        "50",
        "--json-out",
        str(out_dir / "test-audit-fast.json"),
    ]
    if cov_db.exists():
        audit_cmd.extend(["--coverage-db", str(cov_db)])
    steps.append(_run_cmd("audit-tests-ast-cov", audit_cmd, out_dir / "test-audit-fast.txt"))

    # 5. Frontend TypeScript, Vitest & Playwright
    steps.append(_audit_ts_tests(out_dir))
    if not args.skip_vitest:
        steps.append(
            _run_cmd("vitest-turbo", ["pnpm", "turbo", "run", "test"], out_dir / "vitest.log")
        )
    if not args.skip_playwright:
        steps.append(
            _run_cmd(
                "playwright-list",
                ["pnpm", "--filter", "@orcia/web", "exec", "playwright", "test", "--list"],
                out_dir / "playwright-list.txt",
            )
        )

    # 6. Mutation testing (opt-in)
    if args.with_mutmut:
        steps.append(_run_cmd("mutmut-run", [_venv("mutmut"), "run"], out_dir / "mutmut-run.log"))
        steps.append(
            _run_cmd("mutmut-results", [_venv("mutmut"), "results"], out_dir / "mutmut-results.txt")
        )

    # 7. Snapshot gouvernance + synthèse finale
    steps.append(_write_governance_snapshot(out_dir))
    _write_summary_and_dump(out_dir, steps)
    print(f"\nSynthèse écrite dans {out_dir / 'audit-summary.md'}")
    print(f"Dump consolidé dans {out_dir / 'orcia-full-audit-dump.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
