#!/usr/bin/env python3
"""Generate or verify root THIRD_PARTY_LICENSES deterministically.

Invokes ``uvx pip-licenses`` against the project's Python interpreter and
``pnpm licenses list --json --long`` for Node.js packages, then filters Python
entries against ``uv export --frozen --all-packages --extra dev`` so the output
is reproducible across both developer proxy venvs and clean CI environments.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "THIRD_PARTY_LICENSES"
DEFAULT_PYTHON = REPO_ROOT / ".venv" / "bin" / "python"

WORKSPACE_PY_PACKAGES = frozenset(
    {
        "orcia-monorepo",
        "orcia-core",
        "orcia-connectors",
        "orcia-api",
        "orcia-worker",
    }
)

# Concise canonical labels for packages whose pip-licenses metadata embeds
# full multi-kilobyte license texts instead of an SPDX identifier.
LICENSE_OVERRIDES: dict[str, str] = {
    "certifi": "MPL-2.0",
    "dramatiq": "LGPL-3.0-or-later",
    "libcst": "MIT AND PSF-2.0 AND Apache-2.0",
    "pathspec": "MPL-2.0",
    "scipy": "BSD-3-Clause",
}

_PEP503_RE = re.compile(r"[-_.]+")
_REQ_LINE_RE = re.compile(r"^([A-Za-z0-9._-]+)==([^\s;\\]+)")


def _normalize_pkg_name(name: str) -> str:
    return _PEP503_RE.sub("-", name).lower()


def _normalize_license(name: str, raw_license: str) -> str:
    norm_name = _normalize_pkg_name(name)
    if norm_name in LICENSE_OVERRIDES:
        return LICENSE_OVERRIDES[norm_name]
    cleaned = " ".join(line.strip() for line in raw_license.splitlines() if line.strip())
    if not cleaned:
        return "UNKNOWN"
    if len(cleaned) > 120:
        first_line = next(
            (line.strip() for line in raw_license.splitlines() if line.strip()),
            cleaned[:120],
        )
        return first_line[:120]
    return cleaned


def _clean_url(url: str | None) -> str:
    if not url:
        return ""
    stripped = url.strip()
    if stripped.upper() in {"UNKNOWN", "NONE", "N/A"}:
        return ""
    return stripped


def _run_command(cmd: list[str], *, cwd: Path) -> str:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout


def _load_locked_python_versions(repo_root: Path) -> dict[str, str]:
    """Return canonical third-party ``{pep503_name: version}`` from ``uv.lock``."""
    raw = _run_command(
        [
            "uv",
            "export",
            "--frozen",
            "--all-packages",
            "--extra",
            "dev",
            "--no-emit-workspace",
            "--no-hashes",
            "--format",
            "requirements-txt",
        ],
        cwd=repo_root,
    )
    versions: dict[str, str] = {}
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _REQ_LINE_RE.match(stripped)
        if not match:
            continue
        norm_name = _normalize_pkg_name(match.group(1))
        if norm_name in WORKSPACE_PY_PACKAGES:
            continue
        versions[norm_name] = match.group(2)
    return versions


def _collect_python_entries(repo_root: Path, python_bin: Path) -> list[tuple[str, str, str, str]]:
    if not python_bin.exists():
        raise FileNotFoundError(f"Python interpreter not found: {python_bin}")

    locked_versions = _load_locked_python_versions(repo_root)
    raw = _run_command(
        [
            "uvx",
            "pip-licenses",
            "--python",
            str(python_bin),
            "--format=json",
            "--with-urls",
            "--order=name",
        ],
        cwd=repo_root,
    )
    parsed: Any = json.loads(raw)
    if not isinstance(parsed, list):
        raise ValueError("Expected JSON list from pip-licenses")

    seen: dict[str, tuple[str, str, str, str]] = {}
    for item in parsed:
        if not isinstance(item, dict):
            continue
        name = str(item.get("Name", "")).strip()
        if not name:
            continue
        norm_name = _normalize_pkg_name(name)
        if norm_name in WORKSPACE_PY_PACKAGES:
            continue
        if norm_name not in locked_versions:
            continue
        version = locked_versions[norm_name]
        license_label = _normalize_license(name, str(item.get("License", "")))
        url = _clean_url(item.get("URL"))
        seen[norm_name] = (name, version, license_label, url)

    return sorted(seen.values(), key=lambda row: (_normalize_pkg_name(row[0]), row[1]))


def _collect_node_entries(repo_root: Path) -> list[tuple[str, str, str, str]]:
    raw = _run_command(["pnpm", "licenses", "list", "--json", "--long"], cwd=repo_root)
    parsed: Any = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object from pnpm licenses list")

    entries: set[tuple[str, str, str, str]] = set()
    for license_name, packages in parsed.items():
        if not isinstance(packages, list):
            continue
        lic = _normalize_license("", str(license_name))
        for pkg in packages:
            if not isinstance(pkg, dict):
                continue
            name = str(pkg.get("name", "")).strip()
            if not name:
                continue
            versions = pkg.get("versions")
            if isinstance(versions, list) and versions:
                version = ", ".join(sorted(str(v).strip() for v in versions if str(v).strip()))
            else:
                version = str(pkg.get("version", "")).strip()
            url = _clean_url(pkg.get("homepage"))
            entries.add((name, version, lic, url))

    return sorted(entries, key=lambda row: (row[0].lower(), row[1], row[2]))


def _format_table(rows: list[tuple[str, str, str, str]]) -> list[str]:
    lines = ["| Package | Version | License | Upstream |", "| --- | --- | --- | --- |"]
    for name, version, lic, url in rows:
        safe_lic = lic.replace("|", "/")
        upstream = url.replace("|", "/") if url else "-"
        lines.append(f"| {name} | {version} | {safe_lic} | {upstream} |")
    return lines


def render_document(
    py_rows: list[tuple[str, str, str, str]],
    node_rows: list[tuple[str, str, str, str]],
) -> str:
    lines: list[str] = [
        "# THIRD-PARTY LICENSES",
        "",
        "Machine-generated inventory of third-party Python and Node.js dependencies",
        "declared by ORCIA (default + dev lockfiles; optional `orcia-worker[indexing-cuda]`",
        "is excluded from default installs — see `NOTICE` for details).",
        "",
        "Regenerate:",
        "    .venv/bin/python scripts/generate_third_party_licenses.py",
        "",
        "Verify:",
        "    .venv/bin/python scripts/generate_third_party_licenses.py --check",
        "",
        f"## Python Dependencies ({len(py_rows)} packages)",
        "",
        *_format_table(py_rows),
        "",
        f"## Node.js Dependencies ({len(node_rows)} packages)",
        "",
        *_format_table(node_rows),
        "",
    ]
    return "\n".join(lines)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate or verify root THIRD_PARTY_LICENSES deterministically.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that the existing output file matches regenerated content.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Destination path for the generated license inventory.",
    )
    parser.add_argument(
        "--python",
        type=Path,
        default=DEFAULT_PYTHON,
        help="Python interpreter passed to uvx pip-licenses.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    py_rows = _collect_python_entries(REPO_ROOT, args.python)
    node_rows = _collect_node_entries(REPO_ROOT)
    expected = render_document(py_rows, node_rows)

    if args.check:
        if not args.output.exists():
            print(f"ERROR: {args.output} does not exist. Run without --check.", file=sys.stderr)
            return 1
        actual = args.output.read_text(encoding="utf-8")
        if actual != expected:
            diff = list(
                difflib.unified_diff(
                    actual.splitlines(keepends=True),
                    expected.splitlines(keepends=True),
                    fromfile=str(args.output),
                    tofile=f"{args.output} (generated)",
                    n=2,
                )
            )
            print(f"ERROR: {args.output} is out of date.", file=sys.stderr)
            sys.stderr.writelines(diff[:60])
            return 1
        print(f"OK: {args.output} is up to date ({len(py_rows)} Python, {len(node_rows)} Node).")
        return 0

    args.output.write_text(expected, encoding="utf-8")
    print(f"Wrote {args.output} ({len(py_rows)} Python, {len(node_rows)} Node).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
