#!/usr/bin/env python3
"""Deterministic static audit of the ORCIA monorepo (SLOC, complexity, dependencies)."""

from __future__ import annotations

import argparse
import ast
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import TypedDict

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.audit_code_analyzers import (  # noqa: E402
    CODE_PY_EXTS,
    CODE_TS_EXTS,
    EXCLUDED_DIRS,
    EXCLUDED_EXTS,
    EXCLUDED_FILES,
    HASH_FILENAME_RE,
    INTERNAL_PY_PREFIXES,
    PYTHON_STDLIB,
    FunctionMetric,
    PythonAnalyzer,
    analyze_ts_file,
    count_lines_by_lang,
    is_excluded_dir,
    is_test_path,
)

__all__ = [
    "EXCLUDED_DIRS",
    "EXCLUDED_EXTS",
    "EXCLUDED_FILES",
    "PythonAnalyzer",
    "analyze_ts_file",
    "cli_main",
    "count_lines_by_lang",
    "is_excluded_dir",
    "is_test_path",
    "main",
    "parse_args",
]


class _ExtStat(TypedDict):
    files: int
    total: int
    sloc: int
    comments: int
    blank: int


def print_top_files(title: str, files_list: list[tuple[str, str, int, int, bool]]) -> None:
    """Print Markdown table of top 5 longest files by SLOC."""
    print(f"\n### {title}")
    print("| Rank | Scope | File | SLOC | Total Lines |")
    print("| :---: | :---: | :--- | :---: | :---: |")
    for idx, (path, _ext, tot, sloc, is_test) in enumerate(
        sorted(files_list, key=lambda x: x[3], reverse=True)[:5], 1
    ):
        tag = "TEST" if is_test else "PROD"
        print(f"| {idx} | `{tag}` | `{path}` | **{sloc:,}** | {tot:,} |")


def print_top_funcs_length(title: str, funcs_list: list[FunctionMetric]) -> None:
    """Print Markdown table of top 5 longest functions."""
    print(f"\n### {title}")
    print("| Rank | Scope | Function / Component | Lines | Cyclomatic Complexity | Nesting |")
    print("| :---: | :---: | :--- | :---: | :---: | :---: |")
    for idx, fn in enumerate(sorted(funcs_list, key=lambda x: x["length"], reverse=True)[:5], 1):
        tag = "TEST" if fn["is_test"] else "PROD"
        print(
            f"| {idx} | `{tag}` | `{fn['name']}` | **{fn['length']}** | "
            f"{fn['complexity']} | {fn['max_depth']} |"
        )


def print_top_funcs_complexity(title: str, funcs_list: list[FunctionMetric]) -> None:
    """Print Markdown table of top 5 highest-complexity functions."""
    print(f"\n### {title}")
    print("| Rank | Scope | Function / Component | Cyclomatic Complexity | Max Nesting | Lines |")
    print("| :---: | :---: | :--- | :---: | :---: | :---: |")
    for idx, fn in enumerate(
        sorted(funcs_list, key=lambda x: (x["complexity"], x["max_depth"]), reverse=True)[:5], 1
    ):
        tag = "TEST" if fn["is_test"] else "PROD"
        print(
            f"| {idx} | `{tag}` | `{fn['name']}` | **{fn['complexity']}** | "
            f"{fn['max_depth']} | {fn['length']} |"
        )


def main(root_dir: str | Path = ".") -> int:
    """Audit `root_dir` (defaulting to current repository root) and print Markdown summary."""
    root = Path(root_dir).resolve()
    script_name = Path(__file__).name

    ext_stats: defaultdict[str, _ExtStat] = defaultdict(
        lambda: {"files": 0, "total": 0, "sloc": 0, "comments": 0, "blank": 0}
    )
    py_files: list[tuple[str, str, int, int, bool]] = []
    ts_files: list[tuple[str, str, int, int, bool]] = []
    all_functions: list[FunctionMetric] = []
    total_classes = {"Python": 0, "TS/JS": 0}
    py_deps: Counter[str] = Counter()
    ts_deps: Counter[str] = Counter()
    analyzed_files = skipped_artifacts = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not is_excluded_dir(d)]
        for fname in filenames:
            if fname == script_name or fname in EXCLUDED_FILES or fname.startswith(".coverage"):
                skipped_artifacts += 1
                continue
            fpath = Path(dirpath) / fname
            if fpath.is_symlink():
                continue
            ext = fpath.suffix.lower()
            if ext in EXCLUDED_EXTS or (not ext and HASH_FILENAME_RE.match(fname)):
                skipped_artifacts += 1
                continue

            rel_path = str(fpath.relative_to(root))
            ext_label = ext if ext else f"({fname})"
            analyzed_files += 1
            total, sloc, comments, blank = count_lines_by_lang(fpath, ext)
            ext_stats[ext_label]["files"] += 1
            ext_stats[ext_label]["total"] += total
            ext_stats[ext_label]["sloc"] += sloc
            ext_stats[ext_label]["comments"] += comments
            ext_stats[ext_label]["blank"] += blank
            test_flag = is_test_path(rel_path)

            if ext in CODE_PY_EXTS:
                py_files.append((rel_path, ext, total, sloc, test_flag))
                try:
                    tree = ast.parse(fpath.read_text(encoding="utf-8", errors="ignore"))
                    analyzer = PythonAnalyzer(rel_path)
                    analyzer.visit(tree)
                    total_classes["Python"] += analyzer.classes
                    all_functions.extend(analyzer.functions)
                    for imp in analyzer.imports:
                        if (
                            imp not in PYTHON_STDLIB
                            and imp not in INTERNAL_PY_PREFIXES
                            and not imp.startswith("_")
                        ):
                            py_deps[imp] += 1
                except SyntaxError:
                    pass
            elif ext in CODE_TS_EXTS:
                ts_files.append((rel_path, ext, total, sloc, test_flag))
                c_cnt, funcs, imps = analyze_ts_file(fpath, rel_path)
                total_classes["TS/JS"] += c_cnt
                all_functions.extend(funcs)
                for imp in imps:
                    ts_deps[imp] += 1

    print("# Static Audit Report — ORCIA\n")
    tot_sloc = sum(v["sloc"] for v in ext_stats.values())
    tot_comm = sum(v["comments"] for v in ext_stats.values())
    tot_blank = sum(v["blank"] for v in ext_stats.values())
    tot_lines = sum(v["total"] for v in ext_stats.values())
    print("## 1. Volume Summary")
    print(
        f"- **Analyzed source files**: {analyzed_files} *(skipped artifacts: {skipped_artifacts})*"
    )
    print(
        f"- **Total lines**: {tot_lines:,} | **SLOC**: {tot_sloc:,} | "
        f"**Comments**: {tot_comm:,} | **Blank**: {tot_blank:,}\n"
    )
    print("| Extension | Files | Total Lines | SLOC | Comments | Blank |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for ext, st in sorted(ext_stats.items(), key=lambda x: x[1]["sloc"], reverse=True):
        print(
            f"| `{ext}` | {st['files']} | {st['total']:,} | {st['sloc']:,} | "
            f"{st['comments']:,} | {st['blank']:,} |"
        )

    py_funcs = [f for f in all_functions if f["lang"] == "Python"]
    py_prod = [f for f in py_funcs if not f["is_test"]]
    ts_funcs = [f for f in all_functions if f["lang"] == "TS/JS"]
    ts_prod = [f for f in ts_funcs if not f["is_test"]]

    def _avg(lst: list[FunctionMetric]) -> float:
        return (sum(f["length"] for f in lst) / len(lst)) if lst else 0.0

    print("\n## 2. Structure & Modularity")
    print("| Scope | Total Functions | PROD Functions | Classes | Avg Lines | Avg PROD Lines |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: |")
    print(
        f"| **Python** | {len(py_funcs)} | {len(py_prod)} | "
        f"{total_classes['Python']} | {_avg(py_funcs):.1f} | **{_avg(py_prod):.1f}** |"
    )
    print(
        f"| **TypeScript / JS** | {len(ts_funcs)} | {len(ts_prod)} | "
        f"{total_classes['TS/JS']} | {_avg(ts_funcs):.1f} | **{_avg(ts_prod):.1f}** |"
    )
    print(
        f"| **Combined** | **{len(all_functions)}** | **{len(py_prod) + len(ts_prod)}** | "
        f"**{sum(total_classes.values())}** | **{_avg(all_functions):.1f}** | "
        f"**{_avg(py_prod + ts_prod):.1f}** |"
    )

    print("\n## 3. Complexity — Python")
    print_top_files("Top 5 Longest Python PROD Files", [f for f in py_files if not f[4]])
    print_top_funcs_length("Top 5 Longest Python PROD Functions", py_prod)
    print_top_funcs_complexity("Top 5 Highest-Complexity Python PROD Functions", py_prod)

    print("\n## 4. Complexity — TypeScript / React")
    print_top_files("Top 5 Longest TypeScript PROD Files", [f for f in ts_files if not f[4]])
    print_top_funcs_length("Top 5 Longest TypeScript PROD Functions", ts_prod)
    print_top_funcs_complexity("Top 5 Highest-Complexity TypeScript PROD Functions", ts_prod)
    print_top_funcs_complexity(
        "Top 5 Highest-Complexity TEST Functions (Python + TS)",
        [f for f in all_functions if f["is_test"]],
    )

    print("\n## 5. Top External Dependencies")
    for label, counter in (
        ("Python (Top 15)", py_deps),
        ("TypeScript / Frontend (Top 15)", ts_deps),
    ):
        print(f"### {label}\n| Package | Imports |\n| :--- | :---: |")
        for pkg, count in counter.most_common(15):
            print(f"| `{pkg}` | {count} |")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for static repository audit."""
    parser = argparse.ArgumentParser(description="Deterministic static audit for ORCIA monorepo.")
    parser.add_argument(
        "root_dir",
        nargs="?",
        default=".",
        help="Target directory to audit (defaults to current working directory '.').",
    )
    return parser.parse_args(argv)


def cli_main(argv: list[str] | None = None) -> int:
    """CLI entrypoint defaulting to `.` rather than parent directory."""
    args = parse_args(argv)
    return main(args.root_dir)


if __name__ == "__main__":
    raise SystemExit(cli_main())
