"""Ephemeral `mutmut` workspace staging and survivor report helpers."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

from scripts.agent_check_lib.tier1_risk import match_tier1_domain

if TYPE_CHECKING:
    from scripts.agent_check_lib.mutmut_gate import MutmutSummary

_WORKSPACE_SRC_DIRS: tuple[str, ...] = (
    "packages/orcia-core/src",
    "packages/orcia-connectors/src",
    "apps/api/src",
    "apps/worker/src",
)


class MutmutValidationError(ValueError):
    """Raised when mutmut scope, manifest, or baseline validation fails (exit 2)."""


def normalize_only_mutate(raw_paths: list[str], package_dir: str) -> list[str]:
    """Normalize `--only-mutate` entries to `src/...` relative to `package_dir`."""
    if not raw_paths:
        raise MutmutValidationError(
            f"missing mutmut scope for {package_dir}: only_mutate must be non-empty"
        )
    pkg_prefix = package_dir.strip("/").replace("\\", "/") + "/"
    normalized: list[str] = []
    for raw in raw_paths:
        if not isinstance(raw, str) or not raw.strip():
            raise MutmutValidationError(
                f"empty only_mutate entry for {package_dir}: entries must be non-blank"
            )
        item = raw.strip().replace("\\", "/").lstrip("./")
        if item.startswith(pkg_prefix):
            item = item[len(pkg_prefix) :]
        if not item.startswith("src/"):
            raise MutmutValidationError(
                f"only_mutate path {raw!r} must start with 'src/' or '{pkg_prefix}src/'"
            )
        normalized.append(item)
    return normalized


def load_pkg_mutmut_config(pkg_dir: Path) -> dict[str, object]:
    """Load `[tool.mutmut]` table from `<pkg>/pyproject.toml` if present."""
    pyproject = pkg_dir / "pyproject.toml"
    if not pyproject.is_file():
        return {}
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    tool = data.get("tool")
    if isinstance(tool, dict) and isinstance(tool.get("mutmut"), dict):
        return dict(tool["mutmut"])
    return {}


def stage_ephemeral_workspace(
    repo_root: Path,
    pkg_dir: Path,
    package_dir: str,
    only_mutate: list[str] | None,
    test_paths: list[str] | None,
) -> tuple[Path, list[str]]:
    """Stage an isolated `.agent_check/tmp/mutmut-*` workspace for `<pkg>/pyproject.toml`."""
    if not package_dir.strip():
        raise MutmutValidationError("package_dir must be non-empty")
    src_dir = (pkg_dir / "src").resolve()
    if not src_dir.is_dir():
        raise MutmutValidationError(f"missing src directory in {pkg_dir}")

    if not only_mutate:
        raise MutmutValidationError(
            f"missing mutmut scope for {package_dir}: only_mutate must be non-empty"
        )
    if not test_paths:
        raise MutmutValidationError(
            f"missing mutmut scope for {package_dir}: test_selection must be non-empty"
        )
    for tp in test_paths:
        if not isinstance(tp, str) or not tp.strip() or not (repo_root / tp).exists():
            raise MutmutValidationError(f"invalid test_path: {tp!r}")
    resolved_only_mutate = normalize_only_mutate(only_mutate, package_dir)

    tmp_root = repo_root / ".agent_check" / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    ephemeral_dir = Path(tempfile.mkdtemp(prefix="mutmut-", dir=tmp_root))
    try:
        (ephemeral_dir / "src").symlink_to(src_dir, target_is_directory=True)
        mutants_dir = ephemeral_dir / "mutants"
        test_selection = [os.path.relpath(repo_root / tp, mutants_dir) for tp in test_paths]
        if (
            not resolved_only_mutate
            or not test_selection
            or any(not item.strip() for item in test_selection)
        ):
            raise MutmutValidationError(
                f"missing mutmut scope for {package_dir}: "
                "both only_mutate and test_selection must be non-empty"
            )

        other_srcs = [d for d in _WORKSPACE_SRC_DIRS if (repo_root / d).resolve() != src_dir]
        pythonpath_str = " ".join([str(mutants_dir / "src"), *other_srcs, "."])
        cli_args = [
            "-q",
            "--no-cov",
            "-c",
            str(repo_root / "pyproject.toml"),
            f"--rootdir={repo_root}",
            "-p",
            "scripts.agent_check_lib.mutmut_pytest_plugin",
            "-o",
            f"pythonpath={pythonpath_str}",
        ]
        toml_lines = [
            "[tool.mutmut]",
            'source_paths = ["src"]',
            f"only_mutate = {json.dumps(resolved_only_mutate)}",
            "also_copy = []",
            "max_stack_depth = 8",
            "mutate_only_covered_lines = true",
            f"pytest_add_cli_args = {json.dumps(cli_args)}",
            f"pytest_add_cli_args_test_selection = {json.dumps(test_selection)}",
        ]
        (ephemeral_dir / "pyproject.toml").write_text(
            "\n".join(toml_lines) + "\n", encoding="utf-8"
        )
    except Exception:
        shutil.rmtree(ephemeral_dir, ignore_errors=True)
        raise
    return ephemeral_dir, resolved_only_mutate


def load_baseline_survivors(
    path: Path,
    *,
    expected_package: str | None = None,
    expected_only_mutate: list[str] | None = None,
) -> set[str]:
    """Load and validate baseline survivor names from JSON, failing closed on bad schema."""
    if not path.is_file():
        raise MutmutValidationError(f"baseline survivors file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MutmutValidationError(f"invalid baseline survivors JSON in {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("survivors"), list):
        raise MutmutValidationError(
            f"invalid baseline survivors schema in {path}: expected 'survivors' list"
        )
    survivors_raw = data["survivors"]
    if not all(isinstance(item, str) for item in survivors_raw):
        raise MutmutValidationError(
            f"invalid baseline survivors schema in {path}: non-string entry"
        )
    if expected_package is not None:
        pkg_val = data.get("package")
        if not isinstance(pkg_val, str) or not pkg_val.strip() or pkg_val != expected_package:
            raise MutmutValidationError(
                f"baseline survivors package mismatch in {path}: "
                f"expected {expected_package!r}, got {pkg_val!r}"
            )
    if expected_only_mutate is not None:
        raw_om = data.get("only_mutate")
        if (
            not isinstance(raw_om, list)
            or not all(isinstance(x, str) and x.strip() for x in raw_om)
            or sorted(str(x) for x in raw_om) != sorted(expected_only_mutate)
        ):
            raise MutmutValidationError(
                f"baseline survivors only_mutate mismatch in {path}: "
                f"expected {sorted(expected_only_mutate)!r}, got {raw_om!r}"
            )
    return set(survivors_raw)


def write_survivors_report(
    path: Path,
    *,
    package_dir: str,
    only_mutate: list[str],
    test_paths: list[str],
    summary: MutmutSummary,
    survivors: list[str],
) -> None:
    """Persist structured `mutmut` summary and sorted survivor list as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "package": package_dir,
        "only_mutate": only_mutate,
        "test_paths": test_paths,
        "killed": summary.killed,
        "survived": summary.survived,
        "suspicious": summary.suspicious,
        "score_percent": round(summary.score_percent, 2),
        "survivors": survivors,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _resolve_mutant_module(mutant_name: str, *, only_mutate: list[str]) -> str:
    """Map a `mutmut` mutant identifier back to its relative source module path."""
    candidates: list[tuple[str, str]] = []
    for raw in only_mutate:
        rel_mod = raw.strip().replace("\\", "/").lstrip("./")
        if rel_mod.startswith("src/"):
            rel_mod = rel_mod[len("src/") :]
        if not rel_mod.endswith(".py"):
            continue
        dotted = rel_mod.removesuffix(".py").replace("/", ".")
        if dotted.endswith(".__init__"):
            dotted = dotted.removesuffix(".__init__")
        if dotted:
            candidates.append((dotted, rel_mod))
    candidates.sort(key=lambda item: len(item[0]), reverse=True)
    for dotted, rel_mod in candidates:
        if mutant_name == dotted or mutant_name.startswith(f"{dotted}."):
            return rel_mod
    if "__mutmut_" in mutant_name:
        prefix = mutant_name.split("__mutmut_", 1)[0]
        if "." in prefix:
            return prefix.rsplit(".", 1)[0].replace(".", "/") + ".py"
    return "<unknown>"


def build_survivor_triage_report(
    *,
    package_dir: str,
    only_mutate: list[str],
    test_paths: list[str],
    summary: MutmutSummary,
    survivors: list[str],
    new_survivors: list[str],
    passed: bool,
) -> dict[str, object]:
    """Group surviving mutants by module, prioritizing Tier-1/Security boundaries first."""
    grouped: dict[str, list[str]] = {}
    for mutant in survivors:
        grouped.setdefault(_resolve_mutant_module(mutant, only_mutate=only_mutate), []).append(
            mutant
        )
    modules: list[dict[str, object]] = []
    tier1_survived = 0
    for mod, mod_survivors in grouped.items():
        domain = match_tier1_domain(mod)
        tier1_survived += len(mod_survivors) if domain is not None else 0
        modules.append(
            {
                "module": mod,
                "tier1_domain": domain,
                "risk_tier": "tier1" if domain is not None else "standard",
                "survived": len(mod_survivors),
                "survivors": sorted(mod_survivors),
            }
        )
    modules.sort(
        key=lambda item: (
            item["tier1_domain"] is None,
            str(item["tier1_domain"] or ""),
            -len(item["survivors"]) if isinstance(item["survivors"], list) else 0,
            str(item["module"]),
        )
    )
    return {
        "schema_version": 1,
        "package": package_dir,
        "only_mutate": list(only_mutate),
        "test_paths": list(test_paths),
        "passed": passed,
        "killed": summary.killed,
        "survived": summary.survived,
        "suspicious": summary.suspicious,
        "score_percent": round(summary.score_percent, 2),
        "tier1_survived": tier1_survived,
        "standard_survived": len(survivors) - tier1_survived,
        "new_survivors": list(new_survivors),
        "modules": modules,
    }


def write_triage_report(path: Path, payload: dict[str, object]) -> None:
    """Persist Tier-1-grouped surviving-mutant triage payload as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def format_triage_lines(payload: dict[str, object]) -> list[str]:
    """Format Tier-1-leading stdout triage lines from a triage payload."""
    modules = payload.get("modules")
    if not isinstance(modules, list):
        return []
    lines: list[str] = []
    for m in modules:
        if not isinstance(m, dict):
            continue
        dom = m.get("tier1_domain")
        tag = f"[TIER-1:{dom}]" if isinstance(dom, str) and dom else "[STANDARD]"
        surv = [str(s) for s in m["survivors"]] if isinstance(m.get("survivors"), list) else []
        mod_name, cnt = m.get("module", "<unknown>"), m.get("survived", 0)
        lines.append(f"  triage {tag} {mod_name} ({cnt}): {', '.join(surv)}")
    return lines


def prepare_gate_workspace(
    repo_root: Path,
    pkg_dir: Path,
    package_dir: str,
    only_mutate: list[str] | None,
    test_paths: list[str] | None,
    baseline_path: Path | None,
    keep_mutants: bool,
) -> tuple[Path, Path | None, list[str], set[str] | None]:
    """Resolve ephemeral or legacy workspace and validate optional baseline JSON."""
    ephemeral_dir: Path | None = None
    normalized_om: list[str] = []
    is_ephemeral = only_mutate is not None or test_paths is not None
    if is_ephemeral:
        ephemeral_dir, normalized_om = stage_ephemeral_workspace(
            repo_root, pkg_dir, package_dir, only_mutate, test_paths
        )
        work_dir = ephemeral_dir
    else:
        raw_om = load_pkg_mutmut_config(pkg_dir).get("only_mutate", [])
        if isinstance(raw_om, list):
            normalized_om = [str(p) for p in raw_om]
        work_dir = pkg_dir

    baseline_set: set[str] | None = None
    if baseline_path is not None:
        expected_om = normalized_om if is_ephemeral else (normalized_om or None)
        try:
            baseline_set = load_baseline_survivors(
                baseline_path, expected_package=package_dir, expected_only_mutate=expected_om
            )
        except Exception:
            if ephemeral_dir is not None and not keep_mutants:
                shutil.rmtree(ephemeral_dir, ignore_errors=True)
            raise
    return work_dir, ephemeral_dir, normalized_om, baseline_set
