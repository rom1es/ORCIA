"""Fail-closed artifact parsers and Git lineage collectors for `generate_story_tlr.py`."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.tlr_generator_lib.lineage import TlrValidationError

AD17_REQUIRED_LAYERS: tuple[str, ...] = ("L1a", "L1b", "L2", "L3", "L4", "Security", "L5")
AD17_VALID_STATUSES: frozenset[str] = frozenset(
    {"extend", "create", "consolidate/delete", "consolidate", "n/a"}
)
_FROZEN_RE = re.compile(
    r"<!--\s*frozen-after-approval\b[^>]*-->(.*?)<!--\s*/?frozen-after-approval\s*-->|"
    r"<frozen-after-approval\b[^>]*>(.*?)</frozen-after-approval>",
    re.DOTALL | re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class PlanDocument:
    """Parsed frontmatter and sections from `<leaf-stem>-plan.md`."""

    path: Path
    frontmatter: dict[str, Any]
    frozen_body: str
    sections: dict[str, str]
    ad17_table_md: str
    ad17_errors: tuple[str, ...]


def _strip_inline_comment(raw: str) -> str:
    in_quote: str | None = None
    for idx, ch in enumerate(raw):
        if ch in ("'", '"') and (idx == 0 or raw[idx - 1] != "\\"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].strip()
    return raw.strip()


def _parse_scalar(raw: str) -> Any:
    val = _strip_inline_comment(raw)
    if not val:
        return ""
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part) for part in inner.split(",") if part.strip()]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    return val


def parse_yaml_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse leading YAML frontmatter into `(mapping, body)` without external YAML deps."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    meta: dict[str, Any] = {}
    current_list_key: str | None = None
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            existing = meta.get(current_list_key)
            if not isinstance(existing, list):
                existing = []
                meta[current_list_key] = existing
            existing.append(_parse_scalar(stripped[2:]))
            continue
        current_list_key = None
        if ":" not in line:
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        val_clean = _strip_inline_comment(raw_val)
        if not val_clean:
            meta[key] = ""
            current_list_key = key
        else:
            meta[key] = _parse_scalar(raw_val)
    body = "\n".join(lines[end_idx + 1 :])
    return meta, body


def _split_h2_sections(body: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    in_fence = False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def parse_and_validate_ad17_table(verification_text: str) -> tuple[str, list[str]]:
    """Extract `### AD-17 Test Delta` table and verify all 7 canonical layers."""
    lines = verification_text.splitlines()
    in_sub = False
    table_lines: list[str] = []
    for line in lines:
        s = line.strip()
        if re.match(r"^###\s+AD-17\s+Test\s+Delta\b", s, re.IGNORECASE):
            in_sub = True
            continue
        if in_sub and (
            s.startswith("### ") or s.startswith("## ") or s.startswith("**Commands:**")
        ):
            break
        if in_sub and s.startswith("|"):
            table_lines.append(line)

    if len(table_lines) < 3:
        return "", ["Missing or empty `### AD-17 Test Delta` 7-layer table in `## Verification`."]

    data_rows: list[list[str]] = []
    for row_line in table_lines[2:]:
        cells = [c.strip() for c in row_line.strip().strip("|").split("|")]
        if len(cells) >= 4:
            data_rows.append(cells)

    errors: list[str] = []
    matched_layers: set[str] = set()
    for row in data_rows:
        layer_cell, status_cell, _targets, rationale_cell = row[0], row[1], row[2], row[3]
        for req in AD17_REQUIRED_LAYERS:
            if req.lower() in layer_cell.lower():
                matched_layers.add(req)
        status_norm = status_cell.strip("`*_ ").lower()
        if status_norm not in AD17_VALID_STATUSES:
            errors.append(f"Invalid AD-17 status {status_cell!r} in layer row {layer_cell!r}.")
        if not rationale_cell or rationale_cell in {"—", "-", "..."}:
            errors.append(f"Missing AD-17 justification/invariant in layer row {layer_cell!r}.")

    missing = [layer for layer in AD17_REQUIRED_LAYERS if layer not in matched_layers]
    if missing:
        errors.append(
            f"Incomplete `### AD-17 Test Delta` table; missing layers: {', '.join(missing)}."
        )
    return "\n".join(table_lines), errors


_BACKTICK_PATH_RE = re.compile(r"`([^`\s]+)`")
_EXEC_HEADING_RE = re.compile(r"^\*\*Execution\b[^*]*:\*\*$", re.IGNORECASE)
_FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
_HEADING_DEMOTE_RE = re.compile(r"^(#{1,3})\s+(.*)$")
_ROUTE_PREFIXES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("2.1", ("infra/migrations/",)),
    (
        "2.2",
        (
            "packages/orcia-core/",
            "packages/orcia-kernel/",
            "packages/orcia-connectors/",
            "apps/worker/",
            "infra/sandbox/",
        ),
    ),
    ("2.3", ("apps/api/", "packages/api-client/")),
    ("2.4", ("apps/web/", "packages/ui/")),
)


def route_execution_tasks(tasks_section: str) -> dict[str, list[str]]:
    """Route `**Execution...:**` bullets (with `### Lot ...` subsections) into TLR `§2.1–§2.4`."""
    buckets: dict[str, list[str]] = {"2.1": [], "2.2": [], "2.3": [], "2.4": []}
    in_exec = False
    for line in tasks_section.splitlines():
        s = line.strip()
        if _EXEC_HEADING_RE.match(s):
            in_exec = True
            continue
        if in_exec and (s.startswith("**Acceptance Criteria:**") or s.startswith("## ")):
            break
        if in_exec and re.match(r"^-\s+\[[ xX]\]\s+", s):
            m = _BACKTICK_PATH_RE.search(s)
            path = m.group(1) if m else ""
            target = "2.2"
            for sec_key, prefixes in _ROUTE_PREFIXES:
                if path.startswith(prefixes):
                    target = sec_key
                    break
            buckets[target].append(s)
    return buckets


def extract_acceptance_block(tasks_section: str) -> str:
    """Extract the `**Acceptance Criteria:**` block from `## Tasks & Acceptance`."""
    out: list[str] = []
    in_ac = False
    for line in tasks_section.splitlines():
        s = line.strip()
        if s.startswith("**Acceptance Criteria:**"):
            in_ac = True
            continue
        if in_ac:
            if s.startswith("## "):
                break
            out.append(line)
    return "\n".join(out).strip()


def demote_embedded_headings(text: str) -> str:
    """Demote `#`/`##` -> `####` and `###` -> `#####` outside code fences inside TLR `§1.2`."""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            out.append(line)
            continue
        if not in_fence and (m := _HEADING_DEMOTE_RE.match(line)):
            hashes, rest = m.group(1), m.group(2)
            new_level = "#####" if len(hashes) == 3 else "####"
            out.append(f"{new_level} {rest}")
        else:
            out.append(line)
    return "\n".join(out)


def sanitize_story_slug(raw: str | None) -> str:
    """Strip directory prefixes, `.md`, and `-plan` suffixes from a story identifier."""
    if raw is None or not raw.strip():
        return ""
    segment = raw.strip().replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].strip()
    if segment in {"", ".", ".."}:
        return ""
    cleaned = re.sub(r"\.md$", "", segment, flags=re.IGNORECASE)
    cleaned = re.sub(r"-plan$", "", cleaned, flags=re.IGNORECASE).strip()
    return "" if cleaned in {"", ".", ".."} else cleaned


def parse_plan_document(plan_path: Path) -> PlanDocument:
    """Read and parse `<leaf-stem>-plan.md`."""
    if not plan_path.is_file():
        raise TlrValidationError(f"Missing plan file: {plan_path}")
    text = plan_path.read_text(encoding="utf-8")
    fm, body = parse_yaml_frontmatter(text)
    frozen_m = _FROZEN_RE.search(body)
    frozen_body = (frozen_m.group(1) or frozen_m.group(2) or "").strip() if frozen_m else ""
    cleaned_body = _FROZEN_RE.sub(lambda m: m.group(1) or m.group(2) or "", body)
    sections = _split_h2_sections(cleaned_body)
    verif = sections.get("Verification", "")
    ad17_table_md, ad17_errors = parse_and_validate_ad17_table(verif)
    return PlanDocument(
        path=plan_path,
        frontmatter=fm,
        frozen_body=frozen_body,
        sections=sections,
        ad17_table_md=ad17_table_md,
        ad17_errors=tuple(ad17_errors),
    )


def _match_entry(entries: list[dict[str, Any]], ref: str) -> dict[str, Any] | None:
    tail = ref.rsplit(".", 1)[-1]
    for entry in entries:
        eid = str(entry.get("id", ""))
        if eid and eid in {ref, tail}:
            return entry
        if str(entry.get("file", "")) == ref or str(entry.get("stem", "")) == ref:
            return entry
    return None


def _epic_id_from_dir(ticket_dir: Path) -> str | None:
    container_md = ticket_dir / f"{ticket_dir.name}.md"
    if container_md.is_file():
        fm, _ = parse_yaml_frontmatter(container_md.read_text(encoding="utf-8"))
        if fm.get("id") not in (None, ""):
            return str(fm["id"])
    m = re.match(r"^(?:epic|initiative)-([0-9]+)\b", ticket_dir.name)
    return m.group(1) if m else None


def resolve_plan_and_ticket(
    *,
    plan_path: Path | None,
    ticket_dir: Path | None,
    ref: str | None,
) -> tuple[Path, dict[str, Any], str | None]:
    """Resolve `(plan_path, ticket_entry, story_key)` from `--plan` or `--ticket-dir`+`--ref`."""
    if plan_path is not None:
        if not plan_path.is_file():
            raise TlrValidationError(f"Missing plan file: {plan_path}")
        entry: dict[str, Any] = {}
        story_key: str | None = None
        fm, _ = parse_yaml_frontmatter(plan_path.read_text(encoding="utf-8"))
        ticket_ref = str(fm.get("ticket", "")).strip()
        toml_path = plan_path.parent / "tickets.toml"
        if toml_path.is_file():
            data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            entries = [e for e in data.get("entry", []) if isinstance(e, dict)]
            lookup = ticket_ref or plan_path.stem.removesuffix("-plan")
            if matched := _match_entry(entries, lookup):
                entry = matched
        parent_dir = (
            plan_path.parent.parent if plan_path.parent.name == "tickets" else plan_path.parent
        )
        epic_id = _epic_id_from_dir(parent_dir)
        raw_id = str(entry.get("id", "") or ticket_ref).strip()
        if raw_id and epic_id and "." not in raw_id and raw_id.isdigit():
            story_key = f"{epic_id}.{raw_id}"
        elif raw_id:
            story_key = raw_id
        return plan_path, entry, story_key

    if ticket_dir is None or not ref:
        raise TlrValidationError("Either `--plan` or both `--ticket-dir` and `--ref` are required.")
    t_dir = ticket_dir / "tickets" if (ticket_dir / "tickets").is_dir() else ticket_dir
    if not t_dir.is_dir():
        raise TlrValidationError(f"Ticket directory not found: {ticket_dir}")

    entry = {}
    toml_path = t_dir / "tickets.toml"
    if toml_path.is_file():
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
        entries = [e for e in data.get("entry", []) if isinstance(e, dict)]
        matched = _match_entry(entries, ref)
        if matched is None:
            raise TlrValidationError(f"Ticket ref {ref!r} not found in {toml_path}")
        entry = matched

    eid = str(entry.get("id", "") or ref.rsplit(".", 1)[-1])
    etype = str(entry.get("type", "story") or "story")
    patterns = [
        f"{etype}-{eid}-*-plan.md",
        f"story-{eid}-*-plan.md",
        f"{ref}-plan.md",
        f"{eid}-*-plan.md",
    ]
    found_plan: Path | None = None
    for pat in patterns:
        matches = sorted(t_dir.glob(pat))
        if matches:
            found_plan = matches[0]
            break
    if found_plan is None:
        raise TlrValidationError(f"Missing leaf plan `*-plan.md` for ref {ref!r} in {t_dir}")

    epic_id = _epic_id_from_dir(ticket_dir)
    if epic_id and "." not in eid and eid.isdigit():
        story_key = f"{epic_id}.{eid}"
    else:
        story_key = ref if "." in ref else eid
    return found_plan, entry, story_key
