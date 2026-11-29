#!/usr/bin/env python3
"""Audit déterministe des suites pytest :
- Tests sans assertion ou à assertions faibles (smoke-only)
- Tests sur-mockés / tautologiques (ne vérifiant que des mocks)
- Clones structurels AST (candidats à @pytest.mark.parametrize ou suppression)
- Redondance de couverture (couverture unique nulle et subsomption C(T1) ⊆ C(T2))
  à partir de la base SQLite `.coverage` générée avec `--cov-context=test`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sqlite3
import sys
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".gitnexus",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".agent",
    ".agents",
    ".bmad-archive",
    ".claude",
    "generated",
    "dist",
    "build",
    ".orcia-run",
    "mutants",
}

MOCK_CREATORS = {
    "patch",
    "MagicMock",
    "Mock",
    "AsyncMock",
    "NonCallableMock",
    "PropertyMock",
    "create_autospec",
    "setattr",  # filtré sur monkeypatch.setattr
}

MOCK_ASSERT_METHODS = {
    "assert_called",
    "assert_called_once",
    "assert_called_with",
    "assert_called_once_with",
    "assert_any_call",
    "assert_has_calls",
    "assert_not_called",
    "assert_awaited",
    "assert_awaited_once",
    "assert_awaited_with",
    "assert_awaited_once_with",
    "assert_any_await",
    "assert_has_awaits",
    "assert_not_awaited",
}

MOCK_ATTR_PROBES = {"call_count", "called", "await_count", "call_args", "call_args_list"}

PYTEST_ASSERT_CALLS = {"raises", "warns", "fail"}


@dataclass
class TestMetrics:
    node_id: str
    file: str
    line: int
    real_assertions: int = 0
    weak_assertions: int = 0
    mock_assertions: int = 0
    mock_setups: int = 0
    is_parametrized: bool = False
    ast_nodes: int = 0
    structure_hash: str = ""
    flags: list[str] = field(default_factory=list)


@dataclass
class CloneGroup:
    file: str
    structure_hash: str
    tests: list[str]


@dataclass
class CoverageAudit:
    mode: str  # "arc" (branches) ou "line_bits" (lignes)
    total_tests_in_db: int
    zero_unique_tests: list[dict]
    exact_duplicates: list[list[str]]
    strict_subsumptions: list[dict]


def _dotted_name(node: ast.AST) -> str:
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _contains_mock_probe(expr: ast.AST) -> bool:
    for sub in ast.walk(expr):
        if isinstance(sub, ast.Attribute) and sub.attr in MOCK_ATTR_PROBES:
            return True
    return False


def _is_weak_assert(test_expr: ast.AST) -> bool:
    """Détecte les assertions triviales (smoke-only)."""
    if isinstance(test_expr, ast.Constant) and bool(test_expr.value):
        return True
    if isinstance(test_expr, ast.Name):
        return True
    if isinstance(test_expr, ast.Compare) and len(test_expr.ops) == 1:
        op = test_expr.ops[0]
        comp = test_expr.comparators[0]
        # `assert x is not None`
        if isinstance(op, ast.IsNot) and isinstance(comp, ast.Constant) and comp.value is None:
            return True
    if isinstance(test_expr, ast.Call):
        name = _dotted_name(test_expr.func)
        if name == "isinstance":
            return True
    return False


def _is_mock_setup_call(call: ast.Call) -> bool:
    dotted = _dotted_name(call.func)
    if not dotted:
        return False
    tail = dotted.split(".")[-1]
    if tail in {
        "MagicMock",
        "Mock",
        "AsyncMock",
        "NonCallableMock",
        "PropertyMock",
        "create_autospec",
    }:
        return True
    if tail == "patch" or ".patch." in dotted or dotted.startswith("patch."):
        return True
    return dotted in {"monkeypatch.setattr", "monkeypatch.delattr"}


def _is_parametrize_decorator(dec: ast.AST) -> bool:
    target = dec.func if isinstance(dec, ast.Call) else dec
    return _dotted_name(target).endswith("parametrize")


class _StructureNormalizer(ast.NodeTransformer):
    """Normalise un corps de test pour détecter les clones structurels."""

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        return ast.copy_location(ast.Constant(value=f"<{type(node.value).__name__}>"), node)

    def visit_Name(self, node: ast.Name) -> ast.AST:
        # Préserve les appels connus/globaux en contexte Load s'ils sont appelés,
        # mais normalise les variables locales pour repérer les copier-coller.
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            return ast.copy_location(ast.Name(id="_var", ctx=node.ctx), node)
        return node


def _compute_structure_hash(func: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    body = list(func.body)
    # Ignore la docstring en tête
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    clone_mod = ast.Module(
        body=ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])).body, type_ignores=[]
    )
    # Clone profond via dump/parse impossible directement -> re-transform sur copie
    copied = _copy_ast(clone_mod)
    normalized = _StructureNormalizer().visit(copied)
    dumped = ast.dump(normalized, include_attributes=False)
    return hashlib.sha1(dumped.encode("utf-8")).hexdigest()[:12]


def _copy_ast(node: ast.AST) -> ast.AST:
    """Copie profonde légère d'un sous-arbre AST."""
    if isinstance(node, list):
        return [_copy_ast(x) for x in node]  # type: ignore[return-value]
    if not isinstance(node, ast.AST):
        return node
    kwargs = {}
    for field_name in node._fields:
        val = getattr(node, field_name)
        kwargs[field_name] = (
            [_copy_ast(x) for x in val] if isinstance(val, list) else _copy_ast(val)
        )
    return type(node)(**kwargs)


def _is_fixture_function(func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in func.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        name = _dotted_name(target)
        if name == "fixture" or name.endswith(".fixture"):
            return True
    return False


def analyze_test_function(
    func: ast.FunctionDef | ast.AsyncFunctionDef,
    rel_file: str,
    class_name: str | None,
    min_mocks: int,
    mock_ratio: float,
) -> TestMetrics:
    node_id = f"{rel_file}::{class_name}::{func.name}" if class_name else f"{rel_file}::{func.name}"
    m = TestMetrics(node_id=node_id, file=rel_file, line=func.lineno)
    m.ast_nodes = sum(1 for _ in ast.walk(func))
    m.structure_hash = _compute_structure_hash(func)

    # Décorateurs (@patch, @pytest.mark.parametrize)
    for dec in func.decorator_list:
        if _is_parametrize_decorator(dec):
            m.is_parametrized = True
        if (
            isinstance(dec, ast.Call)
            and _is_mock_setup_call(dec)
            or _dotted_name(dec).endswith(".patch")
            or _dotted_name(dec) == "patch"
        ):
            m.mock_setups += 1

    # Parcours du corps
    for node in ast.walk(func):
        if isinstance(node, ast.Assert):
            if _contains_mock_probe(node.test):
                m.mock_assertions += 1
            elif _is_weak_assert(node.test):
                m.weak_assertions += 1
            else:
                m.real_assertions += 1

        elif isinstance(node, ast.Call):
            dotted = _dotted_name(node.func)
            tail = dotted.split(".")[-1] if dotted else ""

            if _is_mock_setup_call(node):
                m.mock_setups += 1
            elif tail in MOCK_ASSERT_METHODS:
                m.mock_assertions += 1
            elif dotted in {f"pytest.{c}" for c in PYTEST_ASSERT_CALLS} or tail in {
                "assertRaises",
                "assertWarns",
            }:
                m.real_assertions += 1
            elif tail.startswith(("assert", "_assert", "verify_", "check_")) or tail == "expect":
                # Exclut les appels de mock déjà comptés au-dessus
                m.real_assertions += 1

    # Classification des anomalies
    total_asserts = m.real_assertions + m.weak_assertions + m.mock_assertions
    if total_asserts == 0:
        m.flags.append("NO_ASSERTION")
    elif m.real_assertions == 0 and m.mock_assertions == 0 and m.weak_assertions > 0:
        m.flags.append("WEAK_ASSERTION_ONLY")

    if m.mock_setups >= min_mocks and m.real_assertions == 0 and m.mock_assertions > 0:
        m.flags.append("TAUTOLOGICAL_MOCK_TEST")
    elif m.mock_setups >= min_mocks and (
        m.real_assertions == 0 or (m.mock_setups / m.real_assertions) >= mock_ratio
    ):
        m.flags.append("OVER_MOCKED")

    return m


def iter_test_files(root: Path, excluded_dirs: set[str]) -> Iterable[Path]:
    for path in sorted(root.rglob("*.py")):
        if any(part in excluded_dirs for part in path.parts):
            continue
        name = path.name
        if name.startswith("test_") or name.endswith("_test.py"):
            yield path


def run_static_audit(
    root: Path, excluded_dirs: set[str], min_mocks: int, mock_ratio: float
) -> tuple[list[TestMetrics], list[CloneGroup]]:
    all_metrics: list[TestMetrics] = []
    clones_by_file: dict[tuple[str, str], list[str]] = defaultdict(list)

    for file_path in iter_test_files(root, excluded_dirs):
        rel = file_path.relative_to(root).as_posix()
        try:
            tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            print(f"[WARN] Impossible de parser {rel}: {exc}", file=sys.stderr)
            continue

        for node in tree.body:
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name.startswith("test_")
                and not _is_fixture_function(node)
            ):
                tm = analyze_test_function(node, rel, None, min_mocks, mock_ratio)
                all_metrics.append(tm)
                if tm.ast_nodes >= 12:
                    clones_by_file[(rel, tm.structure_hash)].append(tm.node_id)
            elif isinstance(node, ast.ClassDef):
                for item in node.body:
                    if (
                        isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and item.name.startswith("test_")
                        and not _is_fixture_function(item)
                    ):
                        tm = analyze_test_function(item, rel, node.name, min_mocks, mock_ratio)
                        all_metrics.append(tm)
                        if tm.ast_nodes >= 12:
                            clones_by_file[(rel, tm.structure_hash)].append(tm.node_id)

    clone_groups = [
        CloneGroup(file=f, structure_hash=h, tests=tests)
        for (f, h), tests in sorted(clones_by_file.items())
        if len(tests) >= 3
    ]
    return all_metrics, clone_groups


def _decode_numbits(numbits: bytes) -> list[int]:
    lines: list[int] = []
    for byte_i, byte in enumerate(numbits):
        if byte == 0:
            continue
        base = byte_i * 8
        for bit_i in range(8):
            if byte & (1 << bit_i):
                lines.append(base + bit_i)
    return lines


def _base_test_name(context_name: str) -> str:
    """Normalise `test_x[param1]|run` -> `test_x` pour éviter de comparer deux cas parametrizés."""
    clean = context_name.rsplit("|", 1)[0]
    return clean.split("[", 1)[0]


def run_coverage_audit(db_path: Path, ignore_same_parametrize: bool = True) -> CoverageAudit:
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    contexts = {row[0]: row[1] for row in cur.execute("SELECT id, context FROM context")}
    has_run_suffix = any(c.endswith("|run") for c in contexts.values())

    valid_ctx_ids = {
        cid: cname.rsplit("|", 1)[0]
        for cid, cname in contexts.items()
        if cname and (not has_run_suffix or cname.endswith("|run"))
    }

    # Privilégie la table `arc` (couverture de branches) si alimentée, sinon `line_bits`
    arc_count = cur.execute("SELECT COUNT(*) FROM arc").fetchone()[0]
    test_footprints: dict[str, set[tuple]] = defaultdict(set)

    if arc_count > 0:
        mode = "arc"
        for file_id, ctx_id, fromno, tono in cur.execute(
            "SELECT file_id, context_id, fromno, tono FROM arc"
        ):
            tname = valid_ctx_ids.get(ctx_id)
            if tname:
                test_footprints[tname].add((file_id, fromno, tono))
    else:
        mode = "line_bits"
        for file_id, ctx_id, numbits in cur.execute(
            "SELECT file_id, context_id, numbits FROM line_bits"
        ):
            tname = valid_ctx_ids.get(ctx_id)
            if tname and numbits:
                for lineno in _decode_numbits(numbits):
                    test_footprints[tname].add((file_id, lineno))

    conn.close()

    # Index inversé : élément couvert -> ensemble des tests qui l'exécutent
    item_to_tests: dict[tuple, set[str]] = defaultdict(set)
    for tname, items in test_footprints.items():
        for item in items:
            item_to_tests[item].add(tname)

    zero_unique: list[dict] = []
    footprint_buckets: dict[frozenset[tuple], list[str]] = defaultdict(list)
    strict_subsumptions: list[dict] = []

    for tname, items in sorted(test_footprints.items()):
        if not items:
            continue
        unique_count = sum(1 for x in items if len(item_to_tests[x]) == 1)
        if unique_count == 0:
            zero_unique.append({"test": tname, "covered_items": len(items)})
            footprint_buckets[frozenset(items)].append(tname)

            # Recherche rapide de subsomption via l'élément le plus rare de `items`
            rarest = min(items, key=lambda x: len(item_to_tests[x]))
            t_base = _base_test_name(tname)
            candidates = [
                other
                for other in item_to_tests[rarest]
                if other != tname
                and len(test_footprints[other]) > len(items)
                and (not ignore_same_parametrize or _base_test_name(other) != t_base)
                and items.issubset(test_footprints[other])
            ]
            if candidates:
                # Ne garde que le plus petit sur-ensemble (couverture la plus proche)
                best = min(candidates, key=lambda o: len(test_footprints[o]))
                strict_subsumptions.append(
                    {
                        "subsumed_test": tname,
                        "subsumed_items": len(items),
                        "covered_by": best,
                        "superset_items": len(test_footprints[best]),
                    }
                )

    exact_duplicates = [
        sorted(group)
        for group in footprint_buckets.values()
        if len(group) >= 2
        and (not ignore_same_parametrize or len({_base_test_name(t) for t in group}) >= 2)
    ]

    zero_unique.sort(key=lambda d: d["covered_items"], reverse=True)
    strict_subsumptions.sort(key=lambda d: d["subsumed_items"], reverse=True)
    exact_duplicates.sort(key=len, reverse=True)

    return CoverageAudit(
        mode=mode,
        total_tests_in_db=len(test_footprints),
        zero_unique_tests=zero_unique,
        exact_duplicates=exact_duplicates,
        strict_subsumptions=strict_subsumptions,
    )


def print_report(
    metrics: list[TestMetrics],
    clones: list[CloneGroup],
    cov: CoverageAudit | None,
    top: int,
) -> None:
    by_flag: dict[str, list[TestMetrics]] = defaultdict(list)
    for m in metrics:
        for f in m.flags:
            by_flag[f].append(m)

    print(f"=== AUDIT STATIQUE ({len(metrics)} tests analysés) ===")
    for flag in ("NO_ASSERTION", "WEAK_ASSERTION_ONLY", "TAUTOLOGICAL_MOCK_TEST", "OVER_MOCKED"):
        items = by_flag[flag]
        print(f"\n[{flag}] : {len(items)} test(s)")
        for m in items[:top]:
            print(
                f"  - {m.node_id}:{m.line} "
                f"(real={m.real_assertions}, weak={m.weak_assertions}, "
                f"mock_assert={m.mock_assertions}, mocks={m.mock_setups})"
            )

    print(f"\n[STRUCTURAL_CLONES] : {len(clones)} groupe(s) de >= 3 tests quasi identiques")
    for grp in sorted(clones, key=lambda g: len(g.tests), reverse=True)[:top]:
        sample = ", ".join(t.split("::")[-1] for t in grp.tests[:5])
        suffix = f" (+{len(grp.tests) - 5})" if len(grp.tests) > 5 else ""
        print(f"  - {grp.file} ({len(grp.tests)} tests) : {sample}{suffix}")

    if cov is not None:
        print(f"\n=== AUDIT COUVERTURE ({cov.total_tests_in_db} tests, mode={cov.mode}) ===")
        print(f"  * Tests sans couverture unique : {len(cov.zero_unique_tests)}")
        print(f"  * Groupes à empreinte identique : {len(cov.exact_duplicates)}")
        print(f"  * Tests strictement subsumés (C(T1) ⊂ C(T2)) : {len(cov.strict_subsumptions)}")

        if cov.exact_duplicates:
            print(f"\n[EXACT_COVERAGE_DUPLICATES] (top {top})")
            for grp in cov.exact_duplicates[:top]:
                print("  - " + " == ".join(grp))

        if cov.strict_subsumptions:
            print(f"\n[STRICT_SUBSUMPTIONS] (top {top})")
            for s in cov.strict_subsumptions[:top]:
                print(
                    f"  - {s['subsumed_test']} ({s['subsumed_items']}) "
                    f"⊂ {s['covered_by']} ({s['superset_items']})"
                )


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit de qualité et redondance des tests Python.")
    parser.add_argument("--root", type=Path, default=Path("."), help="Racine du dépôt.")
    parser.add_argument(
        "--coverage-db", type=Path, default=None, help="Chemin vers le fichier .coverage SQLite."
    )
    parser.add_argument("--min-mocks", type=int, default=3, help="Seuil de mocks avant alerte.")
    parser.add_argument(
        "--mock-ratio", type=float, default=2.0, help="Ratio mocks/assertions réelles."
    )
    parser.add_argument(
        "--exclude", action="append", default=[], help="Répertoires supplémentaires à exclure."
    )
    parser.add_argument(
        "--top", type=int, default=25, help="Nombre max d'entrées affichées par catégorie."
    )
    parser.add_argument(
        "--json-out", type=Path, default=None, help="Export JSON complet du rapport."
    )
    args = parser.parse_args()

    excluded = DEFAULT_EXCLUDED_DIRS | set(args.exclude)
    metrics, clones = run_static_audit(
        args.root.resolve(), excluded, args.min_mocks, args.mock_ratio
    )

    cov_audit: CoverageAudit | None = None
    if args.coverage_db is not None:
        if not args.coverage_db.exists():
            print(f"[ERREUR] Base coverage introuvable : {args.coverage_db}", file=sys.stderr)
            return 2
        cov_audit = run_coverage_audit(args.coverage_db)

    print_report(metrics, clones, cov_audit, args.top)

    if args.json_out:
        payload = {
            "summary": {
                "total_tests": len(metrics),
                "flagged_tests": sum(1 for m in metrics if m.flags),
                "clone_groups": len(clones),
            },
            "flagged": [asdict(m) for m in metrics if m.flags],
            "clones": [asdict(c) for c in clones],
            "coverage": asdict(cov_audit) if cov_audit else None,
        }
        args.json_out.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"\nRapport JSON écrit dans : {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
