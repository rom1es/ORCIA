"""Ephemeral `mutmut` workspace staging and survivor report helpers."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scripts.agent_check_lib.mutmut_gate import MutmutSummary

_WORKSPACE_SRC_DIRS: tuple[str, ...] = (
    "packages/orcia-core/src",
    "packages/orcia-connectors/src",
    "apps/api/src",
    "apps/worker/src",
)


def normalize_only_mutate(raw_paths: list[str], package_dir: str) -> list[str]:
    """Normalize `--only-mutate` entries to `src/...` relative to `package_dir`."""
    pkg_prefix = package_dir.strip("/").replace("\\", "/") + "/"
    normalized: list[str] = []
    for raw in raw_paths:
        item = raw.strip().replace("\\", "/").lstrip("./")
        if item.startswith(pkg_prefix):
            item = item[len(pkg_prefix) :]
        if not item.startswith("src/"):
            raise ValueError(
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
    src_dir = (pkg_dir / "src").resolve()
    if not src_dir.is_dir():
        raise ValueError(f"missing src directory in {pkg_dir}")

    pkg_mutmut = load_pkg_mutmut_config(pkg_dir)
    if test_paths:
        for tp in test_paths:
            if not tp.strip() or not (repo_root / tp).exists():
                raise ValueError(f"invalid test_path: {tp!r}")
    if only_mutate:
        resolved_only_mutate = normalize_only_mutate(only_mutate, package_dir)
    else:
        raw_om = pkg_mutmut.get("only_mutate", [])
        resolved_only_mutate = [str(p) for p in raw_om] if isinstance(raw_om, list) else []

    tmp_root = repo_root / ".agent_check" / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    ephemeral_dir = Path(tempfile.mkdtemp(prefix="mutmut-", dir=tmp_root))
    try:
        (ephemeral_dir / "src").symlink_to(src_dir, target_is_directory=True)
        mutants_dir = ephemeral_dir / "mutants"
        if test_paths:
            test_selection = [os.path.relpath(repo_root / tp, mutants_dir) for tp in test_paths]
        else:
            raw_ts = pkg_mutmut.get("pytest_add_cli_args_test_selection", [])
            pkg_mutants_dir = pkg_dir / "mutants"
            test_selection = (
                [
                    os.path.relpath((pkg_mutants_dir / str(tp)).resolve(), mutants_dir)
                    for tp in raw_ts
                ]
                if isinstance(raw_ts, list)
                else []
            )
        if not resolved_only_mutate or not test_selection:
            raise ValueError(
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
        raise ValueError(f"baseline survivors file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid baseline survivors JSON in {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("survivors"), list):
        raise ValueError(f"invalid baseline survivors schema in {path}: expected 'survivors' list")
    survivors_raw = data["survivors"]
    if not all(isinstance(item, str) for item in survivors_raw):
        raise ValueError(f"invalid baseline survivors schema in {path}: non-string entry")
    if expected_package is not None and "package" in data and data["package"] != expected_package:
        raise ValueError(
            f"baseline survivors package mismatch in {path}: "
            f"expected {expected_package!r}, got {data['package']!r}"
        )
    if expected_only_mutate and "only_mutate" in data:
        raw_om = data["only_mutate"]
        if (
            not isinstance(raw_om, list)
            or not all(isinstance(x, str) for x in raw_om)
            or sorted(str(x) for x in raw_om) != sorted(expected_only_mutate)
        ):
            raise ValueError(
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
