---
ticket: 2
story: "AD17-02"
status: done
route: full
review: quick
risk: medium
baseline_revision: "56360e339f8a6d6f880c8d9913f7946e0ec53572"  # pragma: allowlist secret
review_loop_iteration: 0
context:
  - pyproject.toml
  - scripts/agent_check_lib/tier1_risk.py
  - scripts/agent_check_lib/coverage_gate.py
  - scripts/lint_tests.py
  - scripts/lint_tests_lib/anti_padding.py
  - scripts/lint_tests_lib/no_throw_marker.py
  - docs/testing-strategy.md
  - tests/unit/test_api_schemas_validators.py
  - tests/unit/tooling/test_stage3_coverage_and_impact_recall.py
  - tests/unit/tooling/test_lint_tests_ratchet.py
  - tests/unit/test_assistant_workspace_guards_and_sanitization.py
  - tests/unit/test_story_22_3_folders_notifications_and_broker.py
  - tests/unit/test_story_3_2c_outbox_and_plugins.py
---

# Plan: AD17-02 — Schema Validator Coverage, >=70% Per-Module Floor & Narrow No-Throw Marker

<!-- frozen-after-approval -->
## Intent

Eliminate coverage blind spots in `apps/api/src/orcia_api/schemas/` (`REQ-05`), enforce an explicit `>= 70%` absolute per-module branch floor (`TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0`) alongside `>= 80%` Tier-1 target enforcement while expanding `TIER1_DOMAIN_SPECS` to agent tool-security, `permissions/broker.py`, and `orcia_worker/{outbox_relay,dbos_workflow_runner}.py` (`REQ-06`), and add a narrow, strictly reasoned `@pytest.mark.no_throw_invariant(reason=..., category=...)` exception in `scripts/lint_tests.py` (`REQ-07`).

## Boundaries & Constraints

- **Invariants:** `INV-1` (Strict Anti-Bloat Guardrails), `INV-4` (Existing L1-L5 Directory Taxonomy).
- **Coverage Vigilance:** Keep `TIER1_MODULE_RATCHET_FLOORS == {}` by adding targeted behavioral unit tests so all newly exposed Tier-1 modules measure `>= 80%` branch coverage.
- **No-Throw Guardrail:** `@pytest.mark.no_throw_invariant` MUST be a function-level decorator with explicit non-empty `reason=` and `category` in `{"idempotence", "parser_acceptance"}` and zero positional arguments.

## Acceptance Criteria

- **AC1 (`REQ-05`):** `pyproject.toml` replaces blanket `apps/api/src/orcia_api/schemas/*` omit with `apps/api/src/orcia_api/schemas/e2e_test_hooks.py` and registers `no_throw_invariant` in `[tool.pytest.ini_options] markers`; `tests/unit/test_api_schemas_validators.py` exercises executable schema helpers/validators and proves they appear in `coverage xml`.
- **AC2 (`REQ-06`, `OKR-1`):** `scripts/agent_check_lib/tier1_risk.py` enforces `TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0` (clamping any ratchet floor and failing enforced modules below `70.0%` even if a higher-coverage module raises the domain mean or a lower ratchet is passed) and adds `permissions/broker.py`, `orcia_worker/{outbox_relay,dbos_workflow_runner}.py`, and the 6 `orcia_core/agents/` tool-security modules to `TIER1_DOMAIN_SPECS`; `coverage_gate.py` exposes `--absolute-module-floor`.
- **AC3 (`REQ-07`):** `scripts/lint_tests.py` and `scripts/lint_tests_lib/{anti_padding,no_throw_marker}.py` exempt zero-assertion tests ONLY when decorated with valid `@pytest.mark.no_throw_invariant(reason=..., category="idempotence"|"parser_acceptance")` and fail with `[no-throw-marker]` on malformed usage.

## Code Map

| File | Role | Planned Action |
| :--- | :--- | :--- |
| `pyproject.toml` | Coverage & pytest config | Replace blanket schema omit; register `no_throw_invariant` marker |
| `scripts/agent_check_lib/tier1_risk.py` | Tier-1 SSOT & evaluator | Add `TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0` & expand `TIER1_DOMAIN_SPECS` |
| `scripts/agent_check_lib/coverage_gate.py` | Coverage gate CLI | Wire `TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT` & `--absolute-module-floor` |
| `scripts/lint_tests_lib/no_throw_marker.py` | Marker AST validator | Validate `reason=` and `category=` on `@pytest.mark.no_throw_invariant` |
| `scripts/lint_tests_lib/anti_padding.py` | Anti-padding checks | Exempt only valid `no_throw_invariant` in `find_no_assertion_tests` |
| `scripts/lint_tests.py` | Test linter entrypoint | Report `[no-throw-marker]` violations |
| `docs/testing-strategy.md` | Canonical AD-17 strategy | Sync §3.1, §3.2, §4.1 with AD17-02 rules |
| `tests/unit/test_api_schemas_validators.py` | Schema helper L1a tests | Create unit + `coverage xml` visibility tests |
| `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` | Tier-1 gate tests | Verify `>= 70%` floor and expanded `TIER1_DOMAIN_SPECS` |
| `tests/unit/tooling/test_lint_tests_ratchet.py` | Test linter tests | Verify valid/invalid `no_throw_invariant` behavior |
| `tests/unit/test_assistant_workspace_guards_and_sanitization.py` | Sanitization L1a tests | Cover `wrap_untrusted_tool_output` `dict` and `str` branches |
| `tests/unit/test_story_22_3_folders_notifications_and_broker.py` | Broker L1a tests | Cover `PermissionBrokerService` guard/policy branches |
| `tests/unit/test_story_3_2c_outbox_and_plugins.py` | Outbox L1a tests | Cover `publish_idempotent_async` and post-publish dedup branches |
<!-- /frozen-after-approval -->

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Create` / `Extend` | `tests/unit/test_api_schemas_validators.py`, `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`, `tests/unit/tooling/test_lint_tests_ratchet.py`, `tests/unit/test_assistant_workspace_guards_and_sanitization.py`, `tests/unit/test_story_22_3_folders_notifications_and_broker.py`, `tests/unit/test_story_3_2c_outbox_and_plugins.py` | Schema helper execution & `coverage xml` exposure, `>= 70%` per-module floor masking guard, `no_throw_invariant` strict validation, and `>= 80%` branch coverage on newly enforced Tier-1 modules | `< 100 ms` target (`<= 1.0 s`), `0` padding, `@pytest.mark.story("AD17-02")` |
| **L1b — TS / Vitest** | `N/A` | — | Python coverage and pytest lint scope only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | No SQL, schema, or container persistence change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route or OpenAPI payload change | `N/A` |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt or LLM eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | Covered by `L1a` tooling & sanitization tests; full matrices in `AD17-05` | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |

**Verification Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_stage3_coverage_and_impact_recall.py tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/test_api_schemas_validators.py tests/unit/test_assistant_workspace_guards_and_sanitization.py tests/unit/test_story_22_3_folders_notifications_and_broker.py tests/unit/test_story_3_2c_outbox_and_plugins.py tests/unit/tooling/test_agent_rules_and_fixture_index.py tests/unit/tooling/test_scout_pack.py --no-cov -q`
- `.venv/bin/python scripts/lint_tests.py`
- `.venv/bin/python scripts/agent_check.py static`
- `.venv/bin/python scripts/agent_check.py impact`
- `.venv/bin/python scripts/agent_check.py full --base-rev 56360e339f8a6d6f880c8d9913f7946e0ec53572 --skip-docs-site`
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker --story-id AD17-02`
- `.venv/bin/python scripts/agent_check.py budget`
- `.venv/bin/python scripts/check_implementation_docs.py`
- `pnpm site:check`

## Tasks & Acceptance

- [x] Phase 0 artifacts generated (`scout_pack`, `.agent_check/story_intent.md`, plan file)
- [x] Update `pyproject.toml` and create `tests/unit/test_api_schemas_validators.py` (`REQ-05`)
- [x] Enforce `TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0`, expand `TIER1_DOMAIN_SPECS`, and add unit coverage for newly enforced Tier-1 modules (`REQ-06`)
- [x] Implement strict `@pytest.mark.no_throw_invariant` validation in `scripts/lint_tests.py` + `tests/unit/tooling/test_lint_tests_ratchet.py` (`REQ-07`)
- [x] Sync `docs/testing-strategy.md` (§3.1, §3.2, §4.1)
- [x] Pass coverage vigilance check (`>= 80%` on all newly added Tier-1 modules), `lint_tests.py`, `static`, `impact`, `full`, `post-worker` gate, `budget`, TLR generation, and `site:check`
