"""Tier-1 risk domain SSOT and Cobertura branch coverage evaluation."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from scripts.agent_check_lib.changes import normalize_rel_posix_path

TIER1_TARGET_BRANCH_PERCENT = 80.0
TIER1_DEFAULT_ENFORCED_DOMAINS: frozenset[str] = frozenset(
    {"auth_iam", "destructive_isolation", "core_worker_packs_rag", "llm_safety"}
)
TIER1_ENFORCED_DOMAINS: frozenset[str] = TIER1_DEFAULT_ENFORCED_DOMAINS

# Exact 18 Wave 1 hardened modules (34.6a1 [6], 34.6a2 [6], 34.6b [6]):
# always enforced at hard-blocking >= TIER1_TARGET_BRANCH_PERCENT (80.0%).
TIER1_WAVE1_HARDENED_MODULES: frozenset[str] = frozenset(
    {
        # 34.6a1 (Auth, OIDC, 2FA & PG IAM)
        "orcia_api/routers/_auth_oidc_helpers.py",
        "orcia_api/routers/_auth_pg_helpers.py",
        "orcia_api/routers/_auth_policy_runtime.py",
        "orcia_api/routers/_iam_accounts_pg_cleanup.py",
        "orcia_api/routers/_auth_2fa_helpers.py",
        "orcia_api/routers/auth.py",
        # 34.6a2 (Destructive Ops & Tenant Isolation)
        "orcia_api/routers/_workflows_delete_routes.py",
        "orcia_api/routers/_personal_workspace_sync.py",
        "orcia_core/storage/entity_delete_tx.py",
        "orcia_api/routers/_org_units_helpers.py",
        "orcia_core/permissions/_broker_access_channel.py",
        "orcia_core/permissions/hierarchical_rbac.py",
        # 34.6b (Core/Worker SQL & Daemon)
        "orcia_core/bootstrap/_internal/sql_declarative_packs.py",
        "orcia_core/workflows/_internal/sql_vsm_v2.py",
        "orcia_core/packs/_internal/_sql_pack_composer_scope.py",
        "orcia_worker/trigger_dispatcher_daemon.py",
        "orcia_api/dependencies/finops_and_triggers.py",
        "orcia_core/storage/claim_check.py",
    }
)

# Non-regression branch coverage ratchet floors for the 16 unhardened modules
# (< 80.0%) inside Wave 1 enforced domains: floor(measured_live_branch) - 2.0pp.
TIER1_MODULE_RATCHET_FLOORS: dict[str, tuple[float, str]] = {
    # auth_iam (9 unhardened modules pending dedicated hardening)
    "orcia_api/routers/_auth_bearer_rehydration.py": (69.0, "pending-hardening"),  # live 71.4%
    "orcia_api/routers/_auth_passthrough_routes.py": (48.0, "pending-hardening"),  # live 50.0%
    "orcia_api/routers/_auth_session_routes.py": (70.0, "pending-hardening"),  # live 72.7%
    "orcia_api/routers/_iam_accounts_passwords.py": (66.0, "pending-hardening"),  # live 68.8%
    "orcia_api/routers/_iam_accounts_routes_helpers.py": (66.0, "pending-hardening"),  # live 68.8%
    "orcia_core/bootstrap/_internal/sql_auth_policy.py": (64.0, "pending-hardening"),  # live 66.7%
    "orcia_core/bootstrap/_internal/sql_iam_account_helpers.py": (
        63.0,
        "pending-hardening",
    ),  # live 65.6%
    "orcia_core/bootstrap/_internal/sql_iam_grants.py": (75.0, "pending-hardening"),  # live 77.3%
    "orcia_core/bootstrap/_internal/sql_org_iam_role_sync.py": (
        67.0,
        "pending-hardening",
    ),  # live 69.2%
    # destructive_isolation (4 unhardened; assistant_folders deferred past Epic 33 Story 33.3)
    "orcia_api/routers/_org_units_evaluator_ops.py": (48.0, "pending-hardening"),  # live 50.0%
    "orcia_api/routers/_org_units_users.py": (44.0, "pending-hardening"),  # live 46.7%
    "orcia_core/bootstrap/_internal/sql_org_units_queries.py": (
        70.0,
        "pending-hardening",
    ),  # live 72.2%
    "orcia_core/orchestration/assistant_folders_and_sharing.py": (
        62.0,
        "post-33.3",
    ),  # live 64.3%; must not hard-block before Epic 33 Story 33.3
    # core_worker_packs_rag (3 unhardened export helper modules pending hardening)
    "orcia_core/packs/_internal/_pack_export_infra_loader.py": (
        67.0,
        "pending-hardening",
    ),  # live 69.0%
    "orcia_core/packs/_internal/_pack_export_views.py": (54.0, "pending-hardening"),  # live 56.2%
    "orcia_core/packs/_internal/_pack_export_workflow_scrubber.py": (
        76.0,
        "pending-hardening",
    ),  # live 78.2%
}

TIER1_DOMAIN_SPECS: dict[str, tuple[str, ...]] = {
    "auth_iam": (
        "orcia_api/routers/auth.py",
        "orcia_api/routers/_auth_",
        "orcia_api/routers/_iam_",
        "orcia_api/routers/_finops_auth_guards.py",
        "orcia_core/permissions/hierarchical_rbac.py",
        "orcia_core/bootstrap/_internal/sql_auth_policy.py",
        "orcia_core/bootstrap/_internal/sql_iam_",
        "orcia_core/bootstrap/_internal/sql_org_iam_role_sync.py",
    ),
    "destructive_isolation": (
        "orcia_api/routers/_workflows_delete_routes.py",
        "orcia_api/routers/_personal_workspace_sync.py",
        "orcia_api/routers/_org_units_",
        "orcia_core/storage/entity_delete_tx.py",
        "orcia_core/permissions/_broker_access_channel.py",
        "orcia_core/orchestration/assistant_folders_and_sharing.py",
        "orcia_core/bootstrap/_internal/_sql_org_units_",
        "orcia_core/bootstrap/_internal/sql_org_units_",
    ),
    "core_worker_packs_rag": (
        "orcia_core/packs/_internal/_pack_closure_analyzer.py",
        "orcia_core/packs/_internal/_pack_export_",
        "orcia_core/rag/reindex.py",
        "orcia_core/bootstrap/_internal/sql_declarative_packs.py",
        "orcia_core/workflows/_internal/sql_vsm_v2.py",
        "orcia_core/packs/_internal/_sql_pack_composer_scope.py",
        "orcia_worker/trigger_dispatcher_daemon.py",
        "orcia_api/dependencies/finops_and_triggers.py",
        "orcia_core/storage/claim_check.py",
    ),
    "llm_safety": (
        "orcia_api/routers/assistant_llm_",
        "orcia_api/routers/_assistant_llm_",
        "orcia_api/routers/_assistant_prompt_sanitization.py",
        "orcia_api/routers/_assistant_context_assembly.py",
        "orcia_core/orchestration/assistant_three_speed_steps.py",
    ),
}


@dataclass(frozen=True)
class Tier1ModuleCoverage:
    """Measured branch and line coverage for a single Tier-1 module."""

    filename: str
    branch_percent: float
    line_percent: float


def match_tier1_domain(
    path_str: str, *, domain_specs: dict[str, tuple[str, ...]] | None = None
) -> str | None:
    """Return the Tier-1 domain key matching `path_str`, or `None` if standard risk."""
    specs = TIER1_DOMAIN_SPECS if domain_specs is None else domain_specs
    normalized = normalize_rel_posix_path(path_str)
    for domain, patterns in specs.items():
        if any(pattern in normalized for pattern in patterns):
            return domain
    return None


def _parse_rate_percent(raw_rate: str | None) -> float | None:
    if raw_rate is None:
        return None
    try:
        return float(raw_rate) * 100.0
    except ValueError:
        return None


def _resolve_module_floor(
    filename: str,
    *,
    target_percent: float,
    ratchet_floors: dict[str, tuple[float, str]],
) -> tuple[float, str | None]:
    """Return `(required_branch_floor, ratchet_note)` for `filename`."""
    normalized = filename.replace("\\", "/")
    for suffix, (floor_pct, note) in ratchet_floors.items():
        if normalized.endswith(suffix):
            return min(floor_pct, target_percent), note
    return target_percent, None


def _is_touched_module(module_filename: str, touched_norm: frozenset[str]) -> bool:
    return any(t == module_filename or t.endswith(f"/{module_filename}") for t in touched_norm)


def evaluate_tier1_coverage_xml(
    xml_path: Path,
    *,
    enforce_domains: frozenset[str] = frozenset(),
    target_percent: float = TIER1_TARGET_BRANCH_PERCENT,
    ratchet_floors: dict[str, tuple[float, str]] | None = None,
    domain_specs: dict[str, tuple[str, ...]] | None = None,
    fail_on_missing: bool = False,
    touched_files: Sequence[str] | None = None,
) -> tuple[int, str]:
    """Report Tier-1 per-module branch coverage; fail on `enforce_domains` floor violations."""
    if not xml_path.is_file():
        if fail_on_missing:
            return 1, f"[tier1-coverage] failed: missing coverage XML at {xml_path}"
        return 0, f"[tier1-coverage] skipped: missing coverage XML at {xml_path}"

    specs = TIER1_DOMAIN_SPECS if domain_specs is None else domain_specs
    active_floors = TIER1_MODULE_RATCHET_FLOORS if ratchet_floors is None else ratchet_floors
    tree = ET.parse(xml_path)
    root = tree.getroot()
    by_domain: dict[str, dict[str, Tier1ModuleCoverage]] = {domain: {} for domain in specs}

    for cls_elem in root.findall(".//class"):
        filename = cls_elem.attrib.get("filename", "")
        if not filename:
            continue
        domain = match_tier1_domain(filename, domain_specs=specs)
        if domain is None:
            continue
        normalized = filename.replace("\\", "/")
        line_pct = _parse_rate_percent(cls_elem.attrib.get("line-rate")) or 0.0
        branch_pct = _parse_rate_percent(cls_elem.attrib.get("branch-rate"))
        effective_branch = line_pct if branch_pct is None else branch_pct
        by_domain[domain][normalized] = Tier1ModuleCoverage(
            filename=normalized,
            branch_percent=effective_branch,
            line_percent=line_pct,
        )

    touched_norm: frozenset[str] | None = (
        frozenset(norm for p in touched_files if (norm := normalize_rel_posix_path(p)))
        if touched_files is not None
        else None
    )
    touched_tier1_count = (
        sum(
            1
            for domain_mods in by_domain.values()
            for mod in domain_mods.values()
            if _is_touched_module(mod.filename, touched_norm)
        )
        if touched_norm is not None
        else 0
    )
    scope_note = (
        f", scope=touched-only, touched_tier1={touched_tier1_count}"
        if touched_norm is not None
        else ""
    )

    lines: list[str] = [
        f"[tier1-coverage] target>={target_percent:.1f}% "
        f"(enforce={','.join(sorted(enforce_domains)) or 'none (report-only)'}{scope_note})"
    ]
    failed = False
    for domain in specs:
        modules = sorted(by_domain[domain].values(), key=lambda m: m.filename)
        enforced = domain in enforce_domains
        mode_tag = "ENFORCE" if enforced else "REPORT-ONLY"
        if not modules:
            lines.append(f"  - {domain} [{mode_tag}]: 0 matched modules")
            continue
        mean_branch = sum(m.branch_percent for m in modules) / len(modules)
        min_mod = min(modules, key=lambda m: m.branch_percent)

        hard_failures: list[tuple[Tier1ModuleCoverage, float, str | None]] = []
        ratcheted_gaps: list[tuple[Tier1ModuleCoverage, float, str]] = []
        below_target_count = 0
        for mod in modules:
            req_floor, note = _resolve_module_floor(
                mod.filename,
                target_percent=target_percent,
                ratchet_floors=active_floors,
            )
            if mod.branch_percent < target_percent:
                below_target_count += 1
            if enforced:
                if touched_norm is not None and not _is_touched_module(mod.filename, touched_norm):
                    continue
                if mod.branch_percent < req_floor:
                    hard_failures.append((mod, req_floor, note))
                elif note is not None and mod.branch_percent < target_percent:
                    ratcheted_gaps.append((mod, req_floor, note))
            elif mod.branch_percent < target_percent:
                hard_failures.append((mod, target_percent, note))

        status = "PASS"
        if enforced and hard_failures:
            status = "FAIL"
            failed = True
        elif not enforced and hard_failures:
            status = "BELOW_TARGET"

        lines.append(
            f"  - {domain} [{mode_tag}] {status}: modules={len(modules)}, "
            f"mean_branch={mean_branch:.1f}%, min_branch={min_mod.branch_percent:.1f}% "
            f"({min_mod.filename}), below_floor={len(hard_failures) if enforced else 0}, "
            f"below_target={below_target_count}"
        )
        for mod, req_floor, note in hard_failures:
            if enforced:
                note_suffix = f" [{note}]" if note else ""
                lines.append(
                    f"      * [FAIL]{note_suffix} {mod.filename}: "
                    f"branch={mod.branch_percent:.1f}% < floor={req_floor:.1f}% "
                    f"(line={mod.line_percent:.1f}%)"
                )
            else:
                lines.append(
                    f"      * {mod.filename}: branch={mod.branch_percent:.1f}% "
                    f"(line={mod.line_percent:.1f}%)"
                )
        for mod, req_floor, note in ratcheted_gaps:
            gap = target_percent - mod.branch_percent
            lines.append(
                f"      ~ [RATCHET:{note}] {mod.filename}: "
                f"branch={mod.branch_percent:.1f}% (floor={req_floor:.1f}%, "
                f"gap to {target_percent:.1f}%: -{gap:.1f}pp, line={mod.line_percent:.1f}%)"
            )

    return (1 if failed else 0), "\n".join(lines)
