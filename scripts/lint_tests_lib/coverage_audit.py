"""SQLite `.coverage` per-test redundancy and subsumption analysis."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CoverageAudit:
    """Summary of coverage redundancy across recorded pytest contexts."""

    mode: str
    total_tests_in_db: int
    zero_unique_tests: list[dict[str, object]]
    exact_duplicates: list[list[str]]
    strict_subsumptions: list[dict[str, object]]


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
    """Normalize `test_x[param1]|run` -> `test_x` to skip parametrized sibling comparisons."""
    clean = context_name.rsplit("|", 1)[0]
    return clean.split("[", 1)[0]


def run_coverage_audit(db_path: Path, ignore_same_parametrize: bool = True) -> CoverageAudit:
    """Analyze `.coverage` SQLite DB for zero-unique, duplicate, and subsumed tests."""
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    contexts = {row[0]: row[1] for row in cur.execute("SELECT id, context FROM context")}
    has_run_suffix = any(c.endswith("|run") for c in contexts.values())

    valid_ctx_ids = {
        cid: cname.rsplit("|", 1)[0]
        for cid, cname in contexts.items()
        if cname and (not has_run_suffix or cname.endswith("|run"))
    }

    arc_count = int(cur.execute("SELECT COUNT(*) FROM arc").fetchone()[0])
    test_footprints: dict[str, set[tuple[int, ...]]] = defaultdict(set)

    if arc_count > 0:
        mode = "arc"
        for file_id, ctx_id, fromno, tono in cur.execute(
            "SELECT file_id, context_id, fromno, tono FROM arc"
        ):
            tname = valid_ctx_ids.get(ctx_id)
            if tname:
                test_footprints[tname].add((int(file_id), int(fromno), int(tono)))
    else:
        mode = "line_bits"
        for file_id, ctx_id, numbits in cur.execute(
            "SELECT file_id, context_id, numbits FROM line_bits"
        ):
            tname = valid_ctx_ids.get(ctx_id)
            if tname and numbits:
                for lineno in _decode_numbits(numbits):
                    test_footprints[tname].add((int(file_id), lineno))

    conn.close()

    item_to_tests: dict[tuple[int, ...], set[str]] = defaultdict(set)
    for tname, items in test_footprints.items():
        for item in items:
            item_to_tests[item].add(tname)

    zero_unique: list[dict[str, object]] = []
    footprint_buckets: dict[frozenset[tuple[int, ...]], list[str]] = defaultdict(list)
    strict_subsumptions: list[dict[str, object]] = []

    for tname, items in sorted(test_footprints.items()):
        if not items:
            continue
        unique_count = sum(1 for x in items if len(item_to_tests[x]) == 1)
        if unique_count == 0:
            zero_unique.append({"test": tname, "covered_items": len(items)})
            footprint_buckets[frozenset(items)].append(tname)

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

    zero_unique.sort(key=lambda d: int(d["covered_items"]), reverse=True)  # type: ignore[call-overload]
    strict_subsumptions.sort(key=lambda d: int(d["subsumed_items"]), reverse=True)  # type: ignore[call-overload]
    exact_duplicates.sort(key=len, reverse=True)

    return CoverageAudit(
        mode=mode,
        total_tests_in_db=len(test_footprints),
        zero_unique_tests=zero_unique,
        exact_duplicates=exact_duplicates,
        strict_subsumptions=strict_subsumptions,
    )
