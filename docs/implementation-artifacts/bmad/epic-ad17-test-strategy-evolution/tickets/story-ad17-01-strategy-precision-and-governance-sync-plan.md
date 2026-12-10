---
ticket: 1
story: "AD17-01"
status: done
route: full
review: quick
risk: medium
baseline_revision: "5fd8b63bb60b638a6daa4be0effa7c163df653f2"  # pragma: allowlist secret
review_loop_iteration: 0
context:
  - docs/testing-strategy.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/agent-playbooks/layers/backend.md
  - docs/agent-playbooks/layers/frontend.md
  - docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md
  - AGENTS.md
  - _bmad/custom/rules.toml
  - tests/unit/tooling/test_agent_rules_and_fixture_index.py
---

# Plan: AD17-01 — Refine AD-17 strategy precision, proportional consolidation, and governance companion docs

<!-- frozen-after-approval -->
## Intent

Align `docs/testing-strategy.md` (`AD-17`) and all companion governance documents (`AGENTS.md`, `GOVERNANCE-SSOT.md`, `docs/agent-playbooks/layers/backend.md`, `docs/agent-playbooks/layers/frontend.md`, `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, and `_bmad/custom/rules.toml`) with the AD-17 audit precision updates (`REQ-01`..`REQ-04`) and extend the canonical tooling unit test suite (`tests/unit/tooling/test_agent_rules_and_fixture_index.py`).

## Boundaries & Constraints

- **Invariants:** `INV-1` (Strict Anti-Bloat Guardrails), `INV-3` (Lightweight Capability Traceability), `INV-4` (Existing L1-L5 Directory Taxonomy), `INV-5` (Zero-Dollar PR LLM Cost).
- **Budgets & Drift:** Keep `AGENTS.md <= 4,096 B` and cumulative always-on rules `<= 20,480 B`. Preserve `80%` threshold wording without introducing `70%` per-module floor wording (`AD17-02`). Do not modify `scripts/lint_tests.py` or weaken mock/assertion caps.
- **Preserved Tokens:** Retain all existing tokens checked by `test_bmad_cli_drift.py`, `test_bmad_tickets_layout.py`, `test_preflight_and_governance_lint.py`, and `test_stage_diff_and_bmad_overrides.py`.

## Acceptance Criteria

- **AC1 (`REQ-01`):** `docs/testing-strategy.md` replaces all *Bijective*/*Bijection* terminology with *Complete (N:N)* capability traceability and explicitly permits distinct cross-boundary verification while banning same-layer mirror matrices.
- **AC2 (`REQ-02`):** `docs/testing-strategy.md` and `docs/agent-playbooks/layers/frontend.md` classify `F5` UI states into `Persistent`, `Session`, and `Ephemeral`, and expand `L5` triggers across Explicit Story ACs, Technical Risk, and Business / Critical-Journey Risk.
- **AC3 (`REQ-03`):** `docs/testing-strategy.md` §5.1, `GOVERNANCE-SSOT.md`, and `_bmad/custom/rules.toml` distinguish Tier A (Tier-1 / Security / semantics-changing `Consolidate/Delete` requiring Architect `pro` + `mutmut` proof) from Tier B (non-critical parametrization preserving 100% of assertions, delegated to Tech Lead / `quick`), and `docs/testing-strategy.md` §8.1 documents the exact `full-pg18` receipt truth table matching `scripts/agent_check_lib/stages.py`.
- **AC4 (`REQ-04`, `OKR-1`):** `AGENTS.md` (`<= 4,096 B`), `TECH-LEAD-REPORT-TEMPLATE.md`, `docs/agent-playbooks/layers/{backend,frontend}.md`, and `tests/unit/tooling/test_agent_rules_and_fixture_index.py` are synced with zero stale `OPT-12`/`OPT-13` references and pass `check_agent_rules.py`, `lint_agent_governance.py`, `check_implementation_docs.py`, and `pnpm site:check`.

## Code Map

| File | Role | Planned Action |
| :--- | :--- | :--- |
| `docs/testing-strategy.md` | Canonical AD-17 strategy | Modify §1, §2, §4.4, §5.1, §6, §8.1 |
| `docs/agent-playbooks/GOVERNANCE-SSOT.md` | Agent governance SSOT | Modify §1 & §3 consolidation/boundary wording |
| `docs/agent-playbooks/layers/backend.md` | Backend layer playbook | Remove stale `OPT-12`/`OPT-13` refs, align validator & consolidation rules |
| `docs/agent-playbooks/layers/frontend.md` | Frontend layer playbook | Add `F5` state classes and expanded `L5` risk triggers |
| `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` | TLR template | Sync §1.4 multi-boundary note, §2.5 `L4a`/`L4b` & `L5` triggers, consolidation guidance |
| `AGENTS.md` | Core always-on rules | Concise `N:N` & `L4a` `$0` sync (`<= 4,096 B`) |
| `_bmad/custom/rules.toml` | BMAD v7.2 custom rules | Refine `T-D3 Upgrade Rule` for proportional consolidation |
| `tests/unit/tooling/test_agent_rules_and_fixture_index.py` | L1a tooling contract suite | Extend with `@pytest.mark.story("AD17-01")` governance sync assertions |
<!-- /frozen-after-approval -->

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/tooling/test_agent_rules_and_fixture_index.py` | Verifies `AGENTS.md <= 4,096 B`, zero `Biject`/`OPT-12`/`OPT-13` drift, `F5`/`L5`/§5.1/§8.1 truth table & governance sync | `< 100 ms` target (`<= 1.0 s`), `0` mocks, `@pytest.mark.story("AD17-01")` |
| **L1b — TS / Vitest** | `N/A` | — | Pure documentation and governance configuration changes with zero frontend source changes | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No SQL, schema, worker, or container runtime change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No FastAPI route, OpenAPI schema, or connector port change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt assembly, cassette, or eval harness code change | `N/A` |
| **Security / Red-Team** | `N/A` | — | No runtime security boundary or authorization logic change | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow or E2E spec change | `N/A` |

**Verification Commands:**
- `.venv/bin/python scripts/agent_search.py --path docs/testing-strategy.md --pattern "Biject"`
- `.venv/bin/python scripts/agent_search.py --path docs/agent-playbooks --pattern "OPT-12|OPT-13"`
- `.venv/bin/pytest tests/unit/tooling/test_agent_rules_and_fixture_index.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_bmad_cli_drift.py tests/unit/tooling/test_bmad_tickets_layout.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py --no-cov -q`
- `.venv/bin/python scripts/check_agent_rules.py`
- `.venv/bin/python scripts/lint_agent_governance.py`
- `.venv/bin/python scripts/agent_check.py static`
- `.venv/bin/python scripts/agent_check.py full --base-rev 5fd8b63bb60b638a6daa4be0effa7c163df653f2 --skip-docs-site`
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 5fd8b63bb60b638a6daa4be0effa7c163df653f2 --skip-docs-site`
- `.venv/bin/python scripts/agent_check.py budget`
- `.venv/bin/python scripts/check_implementation_docs.py`
- `pnpm site:check`

## Tasks & Acceptance

- [x] Phase 0 artifacts generated (`scout_pack`, `.agent_check/story_intent.md`, plan file)
- [x] Update `docs/testing-strategy.md` (§1, §2, §4.4, §5.1, §6, §8.1)
- [x] Sync `docs/agent-playbooks/GOVERNANCE-SSOT.md`, `layers/backend.md`, `layers/frontend.md`
- [x] Sync `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, `AGENTS.md`, `_bmad/custom/rules.toml`
- [x] Extend `tests/unit/tooling/test_agent_rules_and_fixture_index.py` with `@pytest.mark.story("AD17-01")`
- [x] Pass targeted tooling pytest, `check_agent_rules.py`, `lint_agent_governance.py`, `static`, `post-worker` gate, `quick` review
- [x] Pass `full`, `pre-merge` gate, `budget`, `tickets.py mark done`, TLR generation, `site:sync`, `check_implementation_docs.py`, `site:check`
