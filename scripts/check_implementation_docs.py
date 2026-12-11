#!/usr/bin/env python3
"""Validation script for Tech Lead implementation reports in ORCIA.

Ensures:
1. Each report in docs/implementation-artifacts/tech-lead-reports/ (excluding README.md
   and underscore-prefixed annexes) matches *-tech-lead-report.md
2. Contains the 3 mandatory sections (in English or legacy French for immutable historical reports):
   - Needs Analysis / Analyse du Besoin
   - Implementation Plan / Plan d'Implémentation
   - Summary of Changes / Bilan des Modifications
3. Is indexed in docs/implementation-artifacts/tech-lead-reports/README.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.tlr_generator_lib.parsers import parse_yaml_frontmatter  # noqa: E402

DOCS_DIR = (
    Path(__file__).resolve().parent.parent
    / "docs"
    / "implementation-artifacts"
    / "tech-lead-reports"
)

_V7_TELEMETRY_CUTOFF = "2026-12-11"
_DATE_VALUE_RE = re.compile(r"^20\d{2}-\d{2}-\d{2}$")
_DATE_BODY_RE = re.compile(r"^\s*-\s*\*\*Date\*\*\s*:\s*(20\d{2}-\d{2}-\d{2})\b", re.MULTILINE)
_DATE_FILE_RE = re.compile(r"^(20\d{2}-\d{2}-\d{2})-")
_PRE_MERGE_RE = re.compile(r"\bprofile=pre-merge\b")
_SEC_34_RE = re.compile(r"^###\s+3\.4\b", re.MULTILINE)
_NEXT_HEADING_RE = re.compile(r"^#{2,3}\s+", re.MULTILINE)

MANDATORY_SECTIONS = [
    re.compile(
        r"^##\s+1\.\s+.*(analyse\s+du\s+besoin|needs\s+analysis)",
        re.IGNORECASE | re.MULTILINE,
    ),
    re.compile(
        r"^##\s+2\.\s+.*(plan\s+d['’]impl[ée]mentation|implementation\s+plan)",
        re.IGNORECASE | re.MULTILINE,
    ),
    re.compile(
        r"^##\s+3\.\s+.*(bilan\s+des\s+modifications|summary\s+of\s+changes)",
        re.IGNORECASE | re.MULTILINE,
    ),
]


_NAME_PATTERN = re.compile(r"^[\w\-]+-tech-lead-report\.md$", re.UNICODE)


def _extract_report_date(file_path: Path, fm: dict[str, Any], body: str) -> str | None:
    fm_date = str(fm.get("date") or "").strip()
    if _DATE_VALUE_RE.fullmatch(fm_date):
        return fm_date
    if body_m := _DATE_BODY_RE.search(body):
        return body_m.group(1)
    if file_m := _DATE_FILE_RE.match(file_path.name):
        return file_m.group(1)
    return None


def _has_sec_34_table(body: str) -> bool:
    sec_m = _SEC_34_RE.search(body)
    if not sec_m:
        return False
    tail = body[sec_m.end() :]
    next_h = _NEXT_HEADING_RE.search(tail)
    section = tail[: next_h.start()] if next_h else tail
    pipe_rows = [
        ln.strip()
        for ln in section.splitlines()
        if ln.strip().startswith("|") and ln.strip().endswith("|")
    ]
    return len(pipe_rows) >= 2


def _validate_dir_reports(
    report_dir: Path,
    *,
    prefix: str = "",
    enforce_v7_telemetry: bool = True,
) -> tuple[int, list[str]]:
    """Validate TLR filenames, mandatory sections, and v7 telemetry inside one directory."""
    files = [
        f
        for f in report_dir.glob("*.md")
        if f.name not in ("README.md",) and not f.name.startswith("_")
    ]
    errors: list[str] = []
    for file_path in sorted(files):
        label = f"{prefix}{file_path.name}"
        if not _NAME_PATTERN.match(file_path.name):
            errors.append(
                f"[{label}] Filename does not follow convention '<story-key>-tech-lead-report.md'"
            )

        content = file_path.read_text(encoding="utf-8")
        for section_pattern in MANDATORY_SECTIONS:
            if not section_pattern.search(content):
                errors.append(
                    f"[{label}] Missing mandatory section matching: {section_pattern.pattern}"
                )

        if not enforce_v7_telemetry:
            continue
        fm, body = parse_yaml_frontmatter(content)
        exempt_raw = fm.get("telemetry_exempt")
        is_exempt = exempt_raw is True or str(exempt_raw or "").strip().lower() == "true"
        report_date = _extract_report_date(file_path, fm, body)
        if not is_exempt and report_date is not None and report_date >= _V7_TELEMETRY_CUTOFF:
            if not _PRE_MERGE_RE.search(content):
                errors.append(
                    f"[{label}] Missing required 'profile=pre-merge' gate verdict "
                    f"for active report dated {report_date} (>= {_V7_TELEMETRY_CUTOFF})"
                )
            if not _has_sec_34_table(body):
                errors.append(
                    f"[{label}] Missing required '### 3.4' telemetry table "
                    f"for active report dated {report_date} (>= {_V7_TELEMETRY_CUTOFF})"
                )
    return len(files), errors


def check_docs(
    docs_dir: Path = DOCS_DIR,
    *,
    legacy_path: Path | None = None,
) -> int:
    if not docs_dir.exists():
        print(f"❌ Directory not found: {docs_dir}")
        return 1

    scripts_dir = Path(__file__).resolve().parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import generate_tlr_index  # type: ignore[import-not-found]

    archive_subdir = str(getattr(generate_tlr_index, "ARCHIVE_SUBDIR_NAME", "archive-v6"))
    root_count, errors = _validate_dir_reports(docs_dir, enforce_v7_telemetry=True)
    archive_dir = docs_dir / archive_subdir
    archive_count = 0
    if archive_dir.is_dir():
        archive_count, archive_errors = _validate_dir_reports(
            archive_dir, prefix=f"{archive_subdir}/", enforce_v7_telemetry=False
        )
        errors.extend(archive_errors)

    total_files = root_count + archive_count
    if total_files == 0:
        print("⚠️ No Tech Lead implementation reports found.")
        return 0

    gen_kwargs: dict[str, Any] = {"legacy_path": legacy_path} if legacy_path is not None else {}
    if generate_tlr_index.run(docs_dir, check=True, **gen_kwargs) != 0:
        index_targets = (
            f"{docs_dir / 'README.md'} or {archive_dir / 'README.md'}"
            if archive_dir.is_dir()
            else f"{docs_dir / 'README.md'}"
        )
        errors.append(
            f"{index_targets} is out of sync "
            "(run `.venv/bin/python scripts/generate_tlr_index.py` or `pnpm site:sync`)"
        )

    if errors:
        print("❌ Tech Lead Implementation Documentation Check Failed:")
        for err in errors:
            print(f"   - {err}")
        return 1

    print(
        f"✅ All {total_files} Tech Lead report(s) ({root_count} active, {archive_count} archived) "
        "comply with standards and README indices are in sync."
    )
    return 0


if __name__ == "__main__":
    sys.exit(check_docs())
