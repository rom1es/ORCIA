"""Deterministic Markdown renderer for `scripts/generate_story_tlr.py`."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from scripts.tlr_generator_lib.lineage import GitLineage
from scripts.tlr_generator_lib.mutmut_render import format_mutmut_table
from scripts.tlr_generator_lib.parsers import (
    PlanDocument,
    demote_embedded_headings,
    extract_acceptance_block,
    sanitize_story_slug,
)
from scripts.tlr_generator_lib.parsers import (
    route_execution_tasks as route_execution_tasks,
)

_FILENAME_RE = re.compile(r"^[\w\-]+-tech-lead-report\.md$", re.UNICODE)
_PCT_EXCERPT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")


@dataclass(frozen=True, slots=True)
class TlrInputs:
    """Normalized inputs required to render a complete ORCIA Tech Lead Report."""

    date: str
    story_key: str
    domain: str
    plan: PlanDocument
    ticket_entry: dict[str, Any]
    scout_pack_text: str | None
    gate_verdict: dict[str, Any] | None
    token_report: dict[str, Any] | None
    rules_bytes: dict[str, Any] | None
    lineage: GitLineage
    base_rev: str
    mutmut_results: dict[str, Any] | None = None
    triage_fallback_md: str | None = None


def _slugify(raw: str) -> str:
    tokens = re.findall(r"[a-z0-9]+", raw.lower())
    return "-".join(tokens)[:64].strip("-") or "update"


def derive_tlr_filename(*, date: str, story_ref: str, title: str, plan_stem: str) -> str:
    """Derive canonical `{date}-story-{id}-{slug}-tech-lead-report.md` (or backlog) filename."""
    clean_stem = plan_stem.removesuffix("-plan")
    slug = _slugify(title or clean_stem)
    ref_raw = sanitize_story_slug(story_ref)
    is_story = bool(
        re.fullmatch(r"\d+(?:[.\-]\d+)+", ref_raw)
        or ref_raw.isdigit()
        or clean_stem.startswith("story-")
        or ref_raw.lower().startswith("story-")
    )
    if is_story and ref_raw:
        id_raw = re.sub(r"^story(?:[-_\s]+|$)", "", ref_raw, flags=re.IGNORECASE)
        id_kebab = _slugify(id_raw) if id_raw else "story"
        for prefix in (f"story-{id_kebab}-", f"{id_kebab}-"):
            if slug.startswith(prefix):
                slug = slug.removeprefix(prefix)
                break
        if slug in {id_kebab, f"story-{id_kebab}"}:
            name = f"{date}-story-{id_kebab}-tech-lead-report.md"
        else:
            name = f"{date}-story-{id_kebab}-{slug or 'story'}-tech-lead-report.md"
    else:
        name = f"{date}-{slug}-tech-lead-report.md"
    if not _FILENAME_RE.match(name):
        raise ValueError(f"Derived invalid TLR filename: {name!r}")
    return name


def _sanitize_cell(value: str, *, max_len: int | None = None) -> str:
    cleaned = " ".join(value.replace("|", " / ").split())
    if max_len is not None and len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1].rstrip() + "…"
    return cleaned or "—"


def _format_gate_metrics(verdict: dict[str, Any] | None) -> list[str]:
    if not verdict:
        return [
            "- **Gate Verdict**: `—` (partial/unverified run; "
            "`.agent_check/gate_verdict.json` unavailable)"
        ]
    checks = {
        str(c.get("name", "")): c
        for c in verdict.get("checks", [])
        if isinstance(c, dict) and c.get("name")
    }

    def _fmt(name: str, *, show_pct: bool = False) -> str:
        chk = checks.get(name)
        if not chk:
            return "`N/A (not run)`"
        status = "PASS" if chk.get("passed") else "FAIL"
        code = chk.get("exit_code", "?")
        excerpt = str(chk.get("excerpt") or "")
        pct = ""
        if show_pct and (m := _PCT_EXCERPT_RE.search(excerpt)):
            pct = f", {m.group(1)}%"
        return f"`{status}` (exit `{code}`{pct})"

    return [
        f"- **Gate Profile & Status**: `profile={verdict.get('profile', 'unknown')}`, "
        f"`passed={str(bool(verdict.get('passed'))).lower()}`, "
        f"`worker_claim_contradicted={str(bool(verdict.get('worker_claim_contradicted'))).lower()}`",
        f"- **Executable Diff Coverage (`diff-cover`)**: {_fmt('diff-cover', show_pct=True)}",
        f"- **Tier-1 Branch Coverage (`coverage-gate`)**: {_fmt('coverage-gate', show_pct=True)}",
        f"- **Test Hygiene (`lint-tests`)**: {_fmt('lint-tests')}",
        "- **Static Quality & Contracts**:",
        f"  - `ruff-check`: {_fmt('ruff-check')} | `ruff-format`: {_fmt('ruff-format')}",
        f"  - `mypy`: {_fmt('mypy')} | `lint-imports`: {_fmt('lint-imports')}",
        f"  - `lint-spine`: {_fmt('lint-spine')} | `openapi-check`: {_fmt('openapi-check')} | "
        f"`vitest-openapi-mocks`: {_fmt('vitest-openapi-mocks')}",
        f"  - `rules-lint`: {_fmt('rules-lint')} | `governance-lint`: {_fmt('governance-lint')} | "
        f"`fixture-index`: {_fmt('fixture-index')} | `site-check`: {_fmt('site-check')}",
    ]


def _format_verification_commands(verdict: dict[str, Any] | None, lineage: GitLineage) -> list[str]:
    lines = [
        f"- **Test File Delta**: `+{lineage.test_files_added}` added test files | "
        f"`-{lineage.test_files_removed}` removed test files",
    ]
    if lineage.test_diff_stat:
        lines.extend(
            [
                "- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:",
                "```text",
                lineage.test_diff_stat,
                "```",
            ]
        )
    if verdict and isinstance(verdict.get("checks"), list) and verdict["checks"]:
        lines.extend(
            [
                "",
                "| Gate Check | Outcome | Exit | Duration (s) | Command |",
                "| :--- | :--- | ---: | ---: | :--- |",
            ]
        )
        for chk in verdict["checks"]:
            if not isinstance(chk, dict):
                continue
            outcome = "PASS" if chk.get("passed") else "FAIL"
            cmd = _sanitize_cell(" ".join(str(x) for x in chk.get("command", [])), max_len=110)
            lines.append(
                f"| `{chk.get('name', '?')}` | `{outcome}` | {chk.get('exit_code', '?')} | "
                f"{float(chk.get('duration_s', 0.0)):.2f} | `{cmd}` |"
            )
    else:
        lines.append("- **Executed Gate Commands**: `—` (no gate verdict checks recorded)")
    return lines


def _format_token_kpis(
    token_report: dict[str, Any] | None, rules_bytes: dict[str, Any] | None
) -> list[str]:
    agents_b = rules_bytes.get("agents_md_bytes") if rules_bytes else None
    always_b = rules_bytes.get("always_on_total_bytes") if rules_bytes else None
    rules_val = (
        f"`AGENTS.md={agents_b} B`, `always-on={always_b} B`" if agents_b is not None else "`—`"
    )

    if not token_report or int(token_report.get("conversations_matched", 0)) == 0:
        reason = (
            "ORCIA_TRANSCRIPTS_DIR unset" if token_report is None else "0 conversations matched"
        )
        return [
            "| Metric | Value |",
            "| :--- | :--- |",
            f"| Billed Input / Test-Related Tokens | — ({reason}) |",
            f"| Cache Hit / Duplicate `read_file` Rate | — ({reason}) |",
            f"| `R-READ-02` Full Reads / Matched Convs | — ({reason}) |",
            f"| Always-On Rule Bytes | {rules_val} |",
        ]

    total_in = int(token_report.get("total_input_tokens", 0))
    test_in = int(token_report.get("test_related_input_tokens", 0))
    cache_pct = f"{float(token_report.get('cache_hit_rate', 0.0)) * 100:.1f}%"
    dup_pct = f"{float(token_report.get('duplicate_read_rate', 0.0)) * 100:.1f}%"
    r_read_02 = int(token_report.get("r_read_02_full_read_count", 0))
    convs = ", ".join(str(c) for c in token_report.get("matched_conv_ids", [])) or "—"

    lines = [
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Billed Input / Test-Related Tokens | `{total_in:,}` / `{test_in:,}` |",
        f"| Cache Hit / Duplicate `read_file` Rate | `{cache_pct}` / `{dup_pct}` |",
        f"| `R-READ-02` Full Reads | `{r_read_02}` |",
        f"| Matched Conversations | `{_sanitize_cell(convs, max_len=140)}` |",
        f"| Always-On Rule Bytes | {rules_val} |",
    ]
    has_weighted = "weighted_cost_units" in token_report
    if has_weighted:
        total_units = float(token_report.get("weighted_cost_units", 0.0))
        by_tier = token_report.get("weighted_cost_by_tier") or {}
        pro_units = float(by_tier.get("deep", by_tier.get("pro", 0.0)))
        pro_pct = (pro_units / total_units * 100.0) if total_units > 0 else 0.0
        lines.insert(
            3,
            f"| Weighted Cost / Pro Share | `{total_units:,.2f}` units / `{pro_pct:.1f}%` |",
        )
    if unrec := token_report.get("unrecognized_models"):
        rendered_unrec = ", ".join(f"`{m}`" for m in unrec)
        lines.append(f"| Unrecognized Models (`unknown` tier) | {_sanitize_cell(rendered_unrec)} |")
    if models := token_report.get("model_breakdown"):
        if has_weighted:
            lines.extend(
                [
                    "",
                    "| Model | Turns | Billed Input | Cache Hit | Output | "
                    "Weighted Units | Cost Share |",
                    "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
        else:
            lines.extend(
                [
                    "",
                    "| Model | Turns | Billed Input | Cache Hit | Output |",
                    "| :--- | ---: | ---: | ---: | ---: |",
                ]
            )
        for name, mv in sorted(models.items()):
            hit = f"{float(mv.get('cache_hit_rate', 0.0)) * 100:.1f}%"
            row = (
                f"| `{name}` | {mv.get('turns', 0)} | {int(mv.get('total_input_tokens', 0)):,} | "
                f"{hit} | {int(mv.get('output_tokens', 0)):,} |"
            )
            if has_weighted:
                m_units = float(mv.get("weighted_cost_units", 0.0))
                m_share = float(mv.get("cost_share_pct", 0.0))
                row += f" {m_units:,.2f} | {m_share:.1f}% |"
            lines.append(row)
    if acts := token_report.get("activity_breakdown"):
        lines.extend(["", "| Activity | Turns | Input Tokens |", "| :--- | ---: | ---: |"])
        for act_name, av in sorted(acts.items()):
            turns_n = av.get("turns", 0)
            in_tok = int(av.get("input_tokens", 0))
            lines.append(f"| `{act_name}` | {turns_n} | {in_tok:,} |")
    return lines


def render_tlr_markdown(inputs: TlrInputs) -> str:
    """Render check_implementation_docs & generate_tlr_index compliant TLR Markdown."""
    fm = inputs.plan.frontmatter
    entry = inputs.ticket_entry
    raw_title = entry.get("title") or fm.get("title") or inputs.plan.path.stem.removesuffix("-plan")
    title = str(raw_title).strip()
    summary_src = str(entry.get("description") or title)
    summary = _sanitize_cell(summary_src, max_len=200)
    raw_route = str(fm.get("route") or "full").strip().lower()
    tlr_route = "oneshot" if raw_route == "oneshot" else "dispatch"
    status = str(fm.get("status") or "built").strip()
    review_iter = int(fm.get("review_loop_iteration") or 0)
    risk_raw = str(entry.get("risk") or fm.get("risk") or "medium").strip().lower()
    risk_label = "Tier-1 (`high`)" if risk_raw == "high" else f"Standard (`{risk_raw or 'medium'}`)"

    covers = [str(c) for c in entry.get("covers", [])]
    cap_items = [c for c in covers if c.startswith("CAP-")]
    cap_line = ", ".join(f"`{c}`" for c in covers) if covers else "`none`"
    if cap_items:
        cap_line += (
            " — **Checklist:** sync `docs/product/capabilities.yaml` and verify `pnpm site:check`"
        )
    commits_str = (
        ", ".join(f"`{c}`" for c in inputs.lineage.commits)
        if inputs.lineage.commits
        else "`uncommitted / local`"
    )

    sec = inputs.plan.sections
    intent_txt = sec.get("Intent", "").strip() or "_No intent section recorded._"
    boundaries_txt = sec.get("Boundaries & Constraints", "").strip()
    ac_txt = extract_acceptance_block(sec.get("Tasks & Acceptance", ""))
    verify_txt = str(entry.get("verify") or "").strip()
    io_txt = sec.get("I/O & Edge-Case Matrix", "").strip()
    design_txt = sec.get("Design Notes", "").strip()
    scout_txt = (
        demote_embedded_headings(inputs.scout_pack_text.strip())
        if inputs.scout_pack_text
        else "_No `.agent_check/scout_pack.md` artifact present._"
    )

    routed = route_execution_tasks(sec.get("Tasks & Acceptance", ""))
    files_rows = [
        f"| `{fc.path}` | {fc.action} | `+{fc.added} / -{fc.deleted}` |"
        for fc in inputs.lineage.files
    ] or ["| — | No committed diff from baseline | — |"]

    lenses_ran = fm.get("lenses_ran") or []
    lenses_line = (
        ", ".join(f"`{x}`" for x in lenses_ran)
        if isinstance(lenses_ran, list) and lenses_ran
        else "`none`"
    )
    plan_log = sec.get("Plan Change Log", "").strip() or "_None._"
    triage_log = (
        sec.get("Review Triage Log", "").strip()
        or (inputs.triage_fallback_md or "").strip()
        or "_None._"
    )
    ctx_summary = _sanitize_cell(str(entry.get("description") or title))

    parts = [
        "---",
        f"date: {inputs.date}",
        f'story: "{_sanitize_cell(inputs.story_key)}"',
        f'domain: "{_sanitize_cell(inputs.domain)}"',
        f'summary: "{summary}"',
        f"status: {status}",
        f"route: {tlr_route}",
        f'baseline_commit: "{inputs.base_rev}" # pragma: allowlist secret',
        f"review_loop_iteration: {review_iter}",
        "---",
        "",
        f"# {inputs.story_key} — {title}",
        "",
        f"- **Date**: {inputs.date}",
        f"- **Story / Sprint Key**: `{inputs.story_key}`",
        f"- **Capability(ies)**: {cap_line}",
        f"- **Author / Context**: {ctx_summary} | Risk: {risk_label}",
        f"- **Associated Commits**: {commits_str}",
        "",
        "---",
        "",
        "<!-- frozen-after-approval:start -->",
        "## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)",
        "",
        "### 1.1 Context & Problem Statement",
        f"- **Risk Tier**: {risk_label}",
        intent_txt,
        "",
        "### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt",
        scout_txt,
        *(["", boundaries_txt] if boundaries_txt else []),
        "",
        "### 1.3 Acceptance Criteria",
        ac_txt or "_See story verify contract._",
        *(["", f"- **Ticket `verify`**: {verify_txt}"] if verify_txt else []),
        "",
        "### 1.4 I/O, Edge Cases & Design Notes",
        io_txt or "_No I/O matrix recorded in plan._",
        *(["", design_txt] if design_txt else []),
        "<!-- frozen-after-approval:end -->",
        "",
        "---",
        "",
        "## 2. Implementation Plan",
        "",
        "### 2.1 Data Schema & Alembic Migrations",
        *(routed["2.1"] or ["- _None._"]),
        "",
        "### 2.2 Hexagonal Core, Orchestration, Workers & Tooling",
        *(routed["2.2"] or ["- _None._"]),
        "",
        "### 2.3 Backend API, Security & Contracts",
        *(routed["2.3"] or ["- _None._"]),
        "",
        "### 2.4 User Interface & Experience",
        *(routed["2.4"] or ["- _None._"]),
        "",
        "### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)",
        inputs.plan.ad17_table_md or "_No AD-17 Test Delta table found._",
        "",
        "---",
        "",
        "## 3. Summary of Changes & Results (Post-Implementation)",
        "",
        "### 3.1 Created & Modified Files",
        "| File | Action | Diff (`+/-`) |",
        "| :--- | :--- | :--- |",
        *files_rows,
        "",
        "### 3.2 Quantitative Metrics, Honest Coverage & Static Quality",
        *_format_gate_metrics(inputs.gate_verdict),
        *format_mutmut_table(inputs.mutmut_results),
        "",
        "### 3.3 Scoped AD-17 Verification & Test Delta",
        *_format_verification_commands(inputs.gate_verdict, inputs.lineage),
        "",
        "### 3.4 Token, Test-Efficiency KPIs & Flake Log",
        *_format_token_kpis(inputs.token_report, inputs.rules_bytes),
        "",
        "### 3.5 Spec Change Log & Review Triage",
        f"- **Lenses Ran**: {lenses_line}",
        f"- **Plan Change Log**:\n{plan_log}",
        f"- **Review Triage Log**:\n{triage_log}",
        "",
    ]
    return "\n".join(parts)
