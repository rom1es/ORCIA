"""Static impact selection: AST import graph, FastAPI router prefixes, audits, Vitest, PG18."""

from __future__ import annotations

import ast
import re
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

from scripts.agent_check_lib.env import load_pyproject_pythonpath
from scripts.agent_check_lib.guardrails_config import (
    DEFAULT_BARREL_HUB_MODULES as BARREL_HUB_MODULES,
)
from scripts.agent_check_lib.guardrails_config import load_guardrails_config

DEFAULT_ALWAYS_RUN_AUDITS: tuple[str, ...] = (
    "tests/unit/test_integration_no_manual_app_state_audit.py",
    "tests/unit/test_capabilities_registry.py",
    "tests/unit/test_e2e_stack_config.py",
    "tests/unit/test_e2e_sql_coverage_audit.py",
    "tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py",
    "tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py",
)

CONNECTOR_PROTOCOL_TESTS: tuple[str, ...] = (
    "tests/unit/connectors/test_connector_protocol_and_write_preview.py",
)

_LIFESPAN_HUB_MODULES: frozenset[str] = frozenset(
    {
        "orcia_api.dependencies.core_and_lifespan",
        "orcia_api.dependencies._lifespan_infra",
        "orcia_api.dependencies._lifespan_services",
    }
)

COMPOSITION_HUB_MODULES: frozenset[str] = BARREL_HUB_MODULES | _LIFESPAN_HUB_MODULES

HUB_WIRING_SMOKE_TESTS: tuple[str, ...] = (
    "tests/unit/tooling/test_shared_test_infra.py",
    "tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py",
    "tests/unit/test_openapi_security.py",
)

LIFESPAN_PG18_SMOKE_TESTS: tuple[str, ...] = (
    "tests/integration/db/test_shared_topology_pg18.py",
    "tests/integration/api/test_epic_7_composition_root_postgres18.py",
    "tests/integration/test_composition_root_zero_ram_silo_postgres18.py",
    "tests/integration/test_http_vertical_day0_and_agents_postgres18.py",
)

ROUTER_PREFIX_RE = re.compile(r'APIRouter\([^)]*prefix\s*=\s*["\']([^"\']+)["\']')
APIROUTER_INSTANTIATION_RE = re.compile(r"\bAPIRouter\s*\(")
ROUTE_DECORATOR_RE = re.compile(
    r'@[A-Za-z_][A-Za-z0-9_]*\.(?:get|post|put|patch|delete|options|head)\(\s*["\']([^"\']+)["\']'
)
GENERIC_ROUTER_PREFIXES: frozenset[str] = frozenset({"/", "/api", "/api/v1", "/api/v2"})


@dataclass(frozen=True, slots=True)
class ImpactPlan:
    """Selected Python tests, Vitest workspace inputs, PG18 tests, and `--explain` reasons."""

    python_tests: list[str]
    vitest_files_by_pkg: dict[str, list[str]]
    reasons: dict[str, list[str]]
    integration_tests: list[str] = field(default_factory=list)


def _module_name_for_path(path: Path, roots: list[Path]) -> str | None:
    resolved = path.resolve()
    for root in roots:
        try:
            rel = resolved.relative_to(root.resolve())
        except ValueError:
            continue
        parts = list(rel.parts)
        if not parts:
            continue
        if parts[-1] == "__init__.py":
            parts = parts[:-1]
        elif parts[-1].endswith(".py"):
            parts[-1] = parts[-1][:-3]
        else:
            continue
        if parts:
            return ".".join(parts)
    return None


def _extract_imported_modules(py_file: Path) -> set[str]:
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
            for alias in node.names:
                if alias.name != "*":
                    imported.add(f"{node.module}.{alias.name}")
    return imported


def _build_reverse_import_graph(
    repo_root: Path, roots: list[Path]
) -> tuple[dict[str, set[str]], dict[str, str]]:
    """Build `(reverse_graph: module -> importing_modules, module_to_rel_path)`."""
    reverse_graph: dict[str, set[str]] = defaultdict(set)
    module_to_rel: dict[str, str] = {}
    scan_dirs = [p for p in [*roots, repo_root / "tests"] if p.is_dir()]
    seen_files: set[Path] = set()

    for scan_dir in scan_dirs:
        for py_file in scan_dir.rglob("*.py"):
            resolved = py_file.resolve()
            if resolved in seen_files:
                continue
            if any(
                part in {".venv", "__pycache__", "node_modules", ".git"} for part in resolved.parts
            ):
                continue
            seen_files.add(resolved)
            mod_name = _module_name_for_path(resolved, [*roots, repo_root])
            if not mod_name:
                continue
            try:
                rel = resolved.relative_to(repo_root.resolve()).as_posix()
            except ValueError:
                continue
            module_to_rel[mod_name] = rel
            for imp in _extract_imported_modules(resolved):
                reverse_graph[imp].add(mod_name)
                if "." in imp:
                    reverse_graph[imp.rsplit(".", 1)[0]].add(mod_name)
    return reverse_graph, module_to_rel


def _extract_static_path_chunks(path: str) -> list[str]:
    """Split a route path into contiguous static `/` segments without `{param}` chunks."""
    chunks: list[str] = []
    cur: list[str] = []
    for part in path.strip().split("/"):
        if not part:
            continue
        if "{" in part or "}" in part:
            if cur:
                chunks.append("/" + "/".join(cur))
                cur = []
        else:
            cur.append(part)
    if cur:
        chunks.append("/" + "/".join(cur))
    return chunks


def _collect_router_paths(router_file: Path) -> set[str]:
    try:
        text = router_file.read_text(encoding="utf-8")
    except OSError:
        return set()
    prefixes = [m.group(1).strip().rstrip("/") or "/" for m in ROUTER_PREFIX_RE.finditer(text)]
    dec_paths = [m.group(1).strip() for m in ROUTE_DECORATOR_RE.finditer(text)]
    literals: set[str] = set()

    non_generic_prefixes = [p for p in prefixes if p not in GENERIC_ROUTER_PREFIXES]
    all_decs_param_subresource = bool(dec_paths) and all(
        (d if d.startswith("/") else f"/{d}").startswith("/{")
        and "}" in d
        and any(len(c) > 4 for c in _extract_static_path_chunks(d.split("}", 1)[1])[:1])
        for d in dec_paths
    )

    for p in non_generic_prefixes:
        if all_decs_param_subresource:
            continue
        if "{" in p:
            if "}" in p:
                for chunk in _extract_static_path_chunks(p.split("}", 1)[1]):
                    if len(chunk) > 4:
                        literals.add(chunk)
        else:
            literals.add(p)

    for raw_dec in dec_paths:
        has_param = "{" in raw_dec
        static_before = raw_dec.split("{", 1)[0].rstrip("/")
        if static_before and not static_before.startswith("/"):
            static_before = "/" + static_before

        if static_before and not static_before.startswith("/api/"):
            for p in prefixes:
                if "{" not in p:
                    combined = (p.rstrip("/") + static_before) if p != "/" else static_before
                    if combined not in GENERIC_ROUTER_PREFIXES and len(combined) > 4:
                        literals.add(combined)
                elif "}" in p:
                    trailing_chunks = _extract_static_path_chunks(p.rsplit("}", 1)[1])
                    if trailing_chunks:
                        combined = trailing_chunks[-1] + static_before
                        if len(combined) > 4:
                            literals.add(combined)

        if (
            static_before
            and len(static_before) > 4
            and static_before not in GENERIC_ROUTER_PREFIXES
            and (not non_generic_prefixes or static_before.startswith("/api/"))
        ):
            literals.add(static_before)

        if has_param and "}" in raw_dec:
            sub_chunks = _extract_static_path_chunks(raw_dec.split("}", 1)[1])
            if (
                sub_chunks
                and (not static_before or all_decs_param_subresource)
                and len(sub_chunks[0]) > 4
            ):
                literals.add(sub_chunks[0])

    return literals


def _is_unit_or_fast_test_rel(rel: str) -> bool:
    return (
        rel.startswith(("tests/unit/", "tests/contract/", "tests/evals/", "tests/security/"))
        and Path(rel).name.startswith("test_")
        and rel.endswith(".py")
    )


def _is_integration_test_rel(rel: str) -> bool:
    return (
        rel.startswith("tests/integration/")
        and Path(rel).name.startswith("test_")
        and rel.endswith(".py")
    )


def _defines_api_router(file_path: Path) -> bool:
    try:
        return bool(APIROUTER_INSTANTIATION_RE.search(file_path.read_text(encoding="utf-8")))
    except OSError:
        return False


def _is_public_router_rel(rel: str, repo_root: Path | None = None) -> bool:
    if not (_is_router_rel(rel) and not Path(rel).name.startswith("_")):
        return False
    if repo_root is None:
        return True
    return _defines_api_router(repo_root / rel)


def _is_router_rel(rel: str) -> bool:
    return "/routers/" in rel or rel.endswith("_router.py")


def select_impacted_targets(
    repo_root: Path,
    *,
    touched_files: list[str],
    always_run_audits: tuple[str, ...] = DEFAULT_ALWAYS_RUN_AUDITS,
    precomputed_graph: tuple[dict[str, set[str]], dict[str, str]] | None = None,
    barrel_hub_modules: frozenset[str] | None = None,
) -> ImpactPlan:
    """Select fast Python tests, impacted PG18 integration tests, and Vitest inputs."""
    reasons: dict[str, list[str]] = defaultdict(list)
    effective_barrel_hubs = (
        barrel_hub_modules
        if barrel_hub_modules is not None
        else load_guardrails_config(repo_root).barrel_hub_modules
    )
    effective_comp_hubs = effective_barrel_hubs | _LIFESPAN_HUB_MODULES
    roots = load_pyproject_pythonpath(repo_root)
    reverse_graph, module_to_rel = (
        precomputed_graph
        if precomputed_graph is not None
        else _build_reverse_import_graph(repo_root, roots)
    )

    for audit_rel in always_run_audits:
        if (repo_root / audit_rel).is_file():
            reasons[audit_rel].append("always_run_audit")

    seed_modules: list[str] = []
    router_literals: dict[str, set[str]] = {}
    vitest_by_pkg: dict[str, list[str]] = defaultdict(list)
    migration_touched = [f for f in touched_files if f.startswith("infra/migrations/")]
    lifespan_touched = [f for f in touched_files if "lifespan" in f]
    connector_touched = [f for f in touched_files if "connector" in f.lower()]

    for rel in touched_files:
        abs_path = repo_root / rel
        if (_is_unit_or_fast_test_rel(rel) or _is_integration_test_rel(rel)) and abs_path.is_file():
            reasons[rel].append(f"touched_test:{rel}")
        if rel.endswith(".py") and abs_path.is_file():
            mod = _module_name_for_path(abs_path, [*roots, repo_root])
            if mod in effective_comp_hubs:
                for smoke_rel in HUB_WIRING_SMOKE_TESTS:
                    if (repo_root / smoke_rel).is_file():
                        reasons[smoke_rel].append(f"hub_wiring_smoke:{mod}")
            if mod and mod not in effective_barrel_hubs:
                seed_modules.append(mod)
            if _is_router_rel(rel):
                lits = _collect_router_paths(abs_path)
                if lits:
                    router_literals[rel] = lits

        for pkg_prefix in ("apps/web", "packages/ui", "packages/api-client"):
            if rel.startswith(f"{pkg_prefix}/") and rel.endswith((".ts", ".tsx", ".css", ".json")):
                pkg_rel = rel[len(pkg_prefix) + 1 :]
                vitest_by_pkg[pkg_prefix].append(pkg_rel)
                reasons[f"vitest:{pkg_prefix}"].append(f"vitest_related:{rel}")

    for mig_rel in migration_touched:
        for rel in sorted(module_to_rel.values()):
            if rel.startswith("tests/integration/db/test_alembic_migrations_") and rel.endswith(
                ".py"
            ):
                reasons[rel].append(f"migration_impact:{mig_rel}")

    for lifespan_rel in lifespan_touched:
        for smoke_rel in LIFESPAN_PG18_SMOKE_TESTS:
            if (repo_root / smoke_rel).is_file():
                reasons[smoke_rel].append(f"lifespan_pg18_smoke:{lifespan_rel}")

    for conn_rel in connector_touched:
        for test_rel in CONNECTOR_PROTOCOL_TESTS:
            if (repo_root / test_rel).is_file():
                reasons[test_rel].append(f"connector_protocol:{conn_rel}")

    seed_set = set(seed_modules)
    visited: set[str] = set(seed_modules)
    queue: deque[str] = deque(seed_modules)
    public_router_cache: dict[str, bool] = {}
    while queue:
        current = queue.popleft()
        for importer in sorted(reverse_graph.get(current, ())):
            rel = module_to_rel.get(importer, "")
            if rel and (_is_unit_or_fast_test_rel(rel) or _is_integration_test_rel(rel)):
                reasons[rel].append(f"reverse_import:{current}")
            if rel and _is_router_rel(rel) and rel not in router_literals:
                lits = _collect_router_paths(repo_root / rel)
                if lits:
                    router_literals[rel] = lits
            if importer in effective_comp_hubs and importer not in seed_set:
                continue
            if rel and importer not in seed_set:
                is_pub_router = public_router_cache.get(rel)
                if is_pub_router is None:
                    is_pub_router = _is_public_router_rel(rel, repo_root)
                    public_router_cache[rel] = is_pub_router
                if is_pub_router:
                    for test_imp in sorted(reverse_graph.get(importer, ())):
                        trel = module_to_rel.get(test_imp, "")
                        if trel and (
                            _is_unit_or_fast_test_rel(trel) or _is_integration_test_rel(trel)
                        ):
                            reasons[trel].append(f"reverse_import:{importer}")
                    continue
            if importer not in visited:
                visited.add(importer)
                queue.append(importer)

    if router_literals:
        for rel in sorted(module_to_rel.values()):
            if not (_is_unit_or_fast_test_rel(rel) or _is_integration_test_rel(rel)):
                continue
            try:
                content = (repo_root / rel).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for router_rel, lits in router_literals.items():
                if any(lit in content for lit in lits):
                    reasons[rel].append(f"router_prefix:{router_rel}")

    python_tests = sorted(k for k in reasons if _is_unit_or_fast_test_rel(k))
    integration_tests = sorted(k for k in reasons if _is_integration_test_rel(k))
    return ImpactPlan(
        python_tests=python_tests,
        vitest_files_by_pkg={k: sorted(set(v)) for k, v in sorted(vitest_by_pkg.items())},
        reasons={k: sorted(set(v)) for k, v in sorted(reasons.items())},
        integration_tests=integration_tests,
    )
