"""Unit verification tests for Python supply chain remediation (`BL-04`, `BL-09`).

Verifies:
1. `REQ-04` (`BL-04`): `apps/worker/pyproject.toml` defaults `orcia-worker[indexing]` to
   CPU-only PyTorch wheels via an explicit `pytorch-cpu` index and isolates CUDA wheels
   in an opt-in `indexing-cuda` extra with mutual conflict declared in `[tool.uv].conflicts`.
2. `REQ-09` (`BL-09`): `orjson` is completely removed from root `pyproject.toml`,
   `apps/api/pyproject.toml`, `CANONICAL_SPINE_ALLOWED_DEPENDENCIES`,
   `docs/architecture/ARCHITECTURE-SPINE.md`, and all product Python imports.
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

from orcia_core.gates.models import CANONICAL_SPINE_ALLOWED_DEPENDENCIES

REPO_ROOT = Path(__file__).resolve().parents[2]
ROOT_PYPROJECT = REPO_ROOT / "pyproject.toml"
API_PYPROJECT = REPO_ROOT / "apps" / "api" / "pyproject.toml"
WORKER_PYPROJECT = REPO_ROOT / "apps" / "worker" / "pyproject.toml"
SPINE_PATH = REPO_ROOT / "docs" / "architecture" / "ARCHITECTURE-SPINE.md"
PYTORCH_CPU_INDEX_URL = "https://download.pytorch.org/whl/cpu"


def _load_toml(path: Path) -> dict[str, object]:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _dependency_names(deps: list[str]) -> set[str]:
    names: set[str] = set()
    for raw in deps:
        head = raw.split(";", 1)[0].split("[", 1)[0]
        for sep in (">=", "<=", "==", "~=", "!=", ">", "<"):
            head = head.split(sep, 1)[0]
        names.add(head.strip().lower())
    return names


def test_worker_indexing_defaults_to_cpu_torch_with_opt_in_cuda_extra() -> None:
    """`orcia-worker[indexing]` must route torch/torchvision to explicit CPU-only index."""
    data = _load_toml(WORKER_PYPROJECT)
    project = data["project"]
    assert isinstance(project, dict)
    optional_deps = project["optional-dependencies"]
    assert isinstance(optional_deps, dict)

    assert "indexing" in optional_deps
    assert "indexing-cuda" in optional_deps
    indexing_deps = _dependency_names(optional_deps["indexing"])
    cuda_deps = _dependency_names(optional_deps["indexing-cuda"])

    for pkg in ("docling", "tree-sitter", "torch", "torchvision"):
        assert pkg in indexing_deps, f"Missing {pkg} in orcia-worker[indexing]"
        assert pkg in cuda_deps, f"Missing {pkg} in orcia-worker[indexing-cuda]"

    uv_cfg = data["tool"]["uv"]  # type: ignore[index]
    assert isinstance(uv_cfg, dict)

    indexes = uv_cfg["index"]
    cpu_indexes = [idx for idx in indexes if idx.get("name") == "pytorch-cpu"]
    assert len(cpu_indexes) == 1
    assert cpu_indexes[0]["url"] == PYTORCH_CPU_INDEX_URL
    assert cpu_indexes[0]["explicit"] is True

    sources = uv_cfg["sources"]
    for pkg in ("torch", "torchvision"):
        pkg_sources = sources[pkg]
        assert isinstance(pkg_sources, list)
        assert any(
            entry.get("index") == "pytorch-cpu" and entry.get("extra") == "indexing"
            for entry in pkg_sources
        ), f"{pkg} must route extra='indexing' to pytorch-cpu index"
        assert not any(
            entry.get("index") == "pytorch-cpu" and entry.get("extra") == "indexing-cuda"
            for entry in pkg_sources
        ), f"{pkg} indexing-cuda extra must not be pinned to pytorch-cpu"

    conflicts = uv_cfg["conflicts"]
    assert any(
        {item.get("extra") for item in group} == {"indexing", "indexing-cuda"}
        for group in conflicts
    ), "indexing and indexing-cuda extras must be declared mutually exclusive"


def test_orjson_removed_from_manifests_allowlist_and_spine() -> None:
    """Zero `orjson` declarations may remain in manifests, gates allowlist, or spine."""
    for manifest_path in (ROOT_PYPROJECT, API_PYPROJECT, WORKER_PYPROJECT):
        data = _load_toml(manifest_path)
        project = data["project"]
        assert isinstance(project, dict)
        deps = _dependency_names(project.get("dependencies", []))
        assert "orjson" not in deps, f"orjson still declared in {manifest_path}"
        for extra_name, extra_deps in project.get("optional-dependencies", {}).items():
            assert "orjson" not in _dependency_names(extra_deps), (
                f"orjson still declared in {manifest_path} [{extra_name}]"
            )

    assert "orjson" not in CANONICAL_SPINE_ALLOWED_DEPENDENCIES

    spine_text = SPINE_PATH.read_text(encoding="utf-8")
    assert "orjson" not in spine_text.lower(), "orjson must be removed from ARCHITECTURE-SPINE.md"


def test_product_python_sources_have_zero_orjson_imports() -> None:
    """Confirm no product Python module imports `orjson` before/after removal."""
    source_roots = (
        REPO_ROOT / "apps" / "api" / "src",
        REPO_ROOT / "apps" / "worker" / "src",
        REPO_ROOT / "packages" / "orcia-core" / "src",
        REPO_ROOT / "packages" / "orcia-connectors" / "src",
    )
    offenders: list[str] = []
    for root in source_roots:
        for py_file in root.rglob("*.py"):
            source = py_file.read_text(encoding="utf-8")
            if "orjson" not in source:
                continue
            tree = ast.parse(source, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    if any(alias.name.split(".")[0] == "orjson" for alias in node.names):
                        offenders.append(str(py_file.relative_to(REPO_ROOT)))
                elif (
                    isinstance(node, ast.ImportFrom)
                    and node.module
                    and node.module.split(".")[0] == "orjson"
                ):
                    offenders.append(str(py_file.relative_to(REPO_ROOT)))
    assert offenders == [], f"Unexpected orjson imports: {offenders}"
