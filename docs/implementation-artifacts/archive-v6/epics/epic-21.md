## Epic 21: Complete Coverage by User Journeys (UJ-1..UJ-20), End-to-End Campaign with PostgreSQL 18 Truth, Final-State Captures, Cross-Audit UX/Architecture & Epic 22 Preparation

Guarantee that **100% of business features (`kind: feature`, i.e., the `62` functional capabilities out of `65` entries in `docs/product/capabilities.yaml`)** of ORCIA are described by complete User Journeys (`UJ-1` through `UJ-20`) in the PRD (`prd.md`) and `EXPERIENCE.md`, enforceably checked in CI by `pnpm site:check`, and covered by Playwright End-to-End tests systematically verifying UI rendering and interactions, `F5` reload survival (`page.reload()`), **AND** real persistence in the PostgreSQL 18 database (`orcia_e2e`, zero validation on state held only in Python RAM). The Epic then organizes execution of the full campaign with a PNG screenshot of each test's final state (both passes and failures), its cross-analysis by **Sally (UX)** and **Winston (Architecture)**, production of individual pre-implementation Tech Lead reports, and complete initialization of the remediation **Epic 22**.

> **Strict non-cosmetic rule for Epic 21:** E2E tests must neither omit PostgreSQL 18 `SELECT` assertions, nor weaken `F5` survival checks, nor suppress (`test.skip` / `test.fixme`) failures revealing persistence still living in Python RAM, incomplete vertical wiring, or a UI defect; honest failures observed during the campaign form the official input to the Sally × Winston audit and Epic 22.

### Story 21.1: Classification of the 65 Capabilities (`kind: feature | foundation`, `e2e_exempt_reason`, `uj`, `db_tables`, `read_only_surface`) & Schema Validation in `capabilities_registry.py`

As a Product Manager / Tech Lead (`John` / `Amelia`),
I want to exhaustively classify the 65 capabilities listed in `docs/product/capabilities.yaml` into `kind: feature` (62 business capabilities) or `kind: foundation` (3 architecture/hygiene foundation capabilities: `CAP-006`, `CAP-100`, `CAP-202`) with structured fields `e2e_exempt_reason`, `uj`, `db_tables`, and `read_only_surface`, and strengthen schema validation in `infra/scripts/capabilities_registry.py`,
So that the exact scope to be covered by User Journeys and End-to-End tests with PostgreSQL 18 truth is formally traced and controlled with zero blind spots (`FR-1`..`FR-36`, `AD-17`, `NFR-TEST-1`).

**Dependencies:** None (documentation foundation and steering schema for Epic 21). Precedes Story 21.2, Story 21.3, and Stories 21.5..21.7.
**References:** `docs/product/capabilities.yaml`, `infra/scripts/capabilities_registry.py`, `AD-17`, `NFR-TEST-1`, `GEMINI.md` §5.
**Impacted files:** `docs/product/capabilities.yaml`, `infra/scripts/capabilities_registry.py`, `tests/unit/test_capabilities_registry.py`.

**Acceptance Criteria:**

**Given** the 65 capabilities (`CAP-001` through `CAP-203`) present in `docs/product/capabilities.yaml`
**When** each entry's schema is completed and audited
**Then** each capability explicitly declares `kind: feature` (62 business entries) or `kind: foundation` (3 infrastructure/hygiene entries: `CAP-006`, `CAP-100`, `CAP-202`); every `foundation` capability has a non-empty `e2e_exempt_reason` justifying its coverage outside E2E, and every `feature` capability populates `uj: [UJ-...]` as well as either `db_tables: [...]` (target PostgreSQL 18 tables for SQL assertions) or `read_only_surface: true` when the surface is strictly read/view-only with no SQL writes of its own.

**Given** the validation rules added in `infra/scripts/capabilities_registry.py` (`validate_registry`)
**When** registry validation runs
**Then** it rejects with an explicit message: any capability missing `kind` in `{feature, foundation}`, any `foundation` capability missing `e2e_exempt_reason`, any `feature` capability missing a valid `uj` (`UJ-1`..`UJ-20`), and any `feature` capability lacking both non-empty `db_tables` and `read_only_surface: true`.

**Given** the registry unit test suite (`tests/unit/test_capabilities_registry.py`)
**When** `.venv/bin/pytest tests/unit/test_capabilities_registry.py` runs
**Then** nominal cases across all 65 capabilities and schema rejection cases (missing `kind`, `foundation` without exemption, `feature` without `db_tables` or `read_only_surface`) pass 100%, and `pnpm site:check` stays green.

---

### Story 21.2: Complete User Journeys Reference (`UJ-1` to `UJ-20`) in `prd.md` & `Key Flows` in `EXPERIENCE.md` with Automated Consistency Test

As a Product Manager (`John`) & UX Designer (`Sally`),
I want to complete the User Journeys reference (`UJ-1` to `UJ-20`) in `prd.md` (§2.3 and §4.10) by annotating `AIOPS-INCIDENT-LOOP-01` on `UJ-12` and authoring `UJ-13` through `UJ-20`, then enrich `Key Flows` in `EXPERIENCE.md` (§9) and lock alignment with an automated consistency test,
So that every `feature` capability and every requirement `FR-1`..`FR-36` has a named, end-to-end, unambiguously scoped user scenario (`FR-1`..`FR-36`, `UX-DR1`..`UX-DR17`).

**Dependencies:** Depends on Story 21.1 (target `UJ` assignment in `capabilities.yaml`). Precedes Story 21.3 and Stories 21.5..21.7.
**References:** `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` (§2.3, §4.10), `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` (§9, §1.2), `docs/implementation-artifacts/sprint-status.yaml` (`AIOPS-INCIDENT-LOOP-01`).
**Impacted files:** `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`, `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md`, `tests/unit/test_uj_prd_experience_consistency.py`.

**Acceptance Criteria:**

**Given** `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` (§2.3 and §4.10)
**When** the User Journeys reference is completed
**Then** `UJ-12` includes the explicit `AIOPS-INCIDENT-LOOP-01` annotation bounding the incident loop without code writing or Git mutation, the 8 new journeys `UJ-13` through `UJ-20` are written in the PRD's standard format (`Persona + context`, `Entry state`, `Path`, `Climax`, `Resolution`, `Edge case`) to cover all post-MVP capabilities (`Auth/2FA/Account/Profile`, `My Organization/IAM/SecOps/Observer`, `AI Models Hub/Reindexing/Connectors`, `Preferences/MCP Keys`, `Assistant Citations/V5/Background Audit`, `Multi-Nature Sources/codegraph-mcp/Starlark DNA/ONTOLOGY_LEAD Glossary Promotions`, `RBAC Catalog/Packs/Process Studio v2/Wizards/MCP Bench`, `Contextual Help /help & /showcase`), and every `FR-31`..`FR-36` (§4.10) explicitly references its `UJ-*` (`Réalise UJ-...`).

**Given** `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` (§9)
**When** the `Key Flows` section is updated
**Then** the behavioral flows cover `UJ-1`..`UJ-20` while honoring the 3 user microcopy invariants free of internal technical jargon (`EXPERIENCE.md` §1.2).

**Given** the automated consistency test `tests/unit/test_uj_prd_experience_consistency.py`
**When** `.venv/bin/pytest tests/unit/test_uj_prd_experience_consistency.py` runs
**Then** it automatically verifies: the existence of all 20 headings `UJ-1` through `UJ-20` in `prd.md` (§2.3), absence of numbering gaps, `UJ-*` referencing on `FR-1`..`FR-36` (including `§4.10`), coverage of `UJ-1`..`UJ-20` in `EXPERIENCE.md` (§9), and absence of any `UJ` referenced in `capabilities.yaml` that is missing from the PRD or `EXPERIENCE.md`.

---

### Story 21.3: Modular Refactoring of `sync_site_catalog.py` (`< 350` Lines) & Blocking CI Lock `CAP ↔ UJ ↔ E2E Spec` (`pnpm site:check`)

As a Tech Lead / Platform Engineer (`Amelia` / `Karim`),
I want to split `infra/scripts/sync_site_catalog.py` under `< 350` lines via `_site_repo_parsers.py` and `_site_html_renderer.py`, and implement the blocking CI check `CAP ↔ UJ ↔ E2E Spec` in `infra/scripts/uj_e2e_coverage.py` and `infra/scripts/capabilities_registry.py`,
So that `pnpm site:check` automatically blocks any `feature` capability without a `UJ`, any `live` `feature` capability without a functional E2E spec (excluding smoke `11-*`), and any improper `verification: runtime` claim without a passing E2E spec, while eliminating the size debt on `sync_site_catalog.py` (`GEMINI.md` § Policy & §5, `AD-17`).

**Dependencies:** Depends on Story 21.1 and Story 21.2. Precedes Stories 21.4..21.8.
**References:** `infra/scripts/sync_site_catalog.py`, `infra/scripts/capabilities_registry.py`, `GEMINI.md` (300–400 line threshold & §5).
**Impacted files:** `infra/scripts/sync_site_catalog.py`, `infra/scripts/_site_repo_parsers.py`, `infra/scripts/_site_html_renderer.py`, `infra/scripts/uj_e2e_coverage.py`, `infra/scripts/capabilities_registry.py`, `tests/unit/test_uj_e2e_coverage_gate.py`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`.

**Acceptance Criteria:**

**Given** the script `infra/scripts/sync_site_catalog.py` (currently > 880 lines)
**When** modular extraction is performed
**Then** repository introspection functions are moved into `infra/scripts/_site_repo_parsers.py` and static HTML rendering into `infra/scripts/_site_html_renderer.py`, bringing `infra/scripts/sync_site_catalog.py` strictly under `< 350` lines, while keeping `parse_active_routes` and the artifacts generated by `pnpm site:sync` fully functional and compliant with `pnpm site:check`.

**Given** the new module `infra/scripts/uj_e2e_coverage.py` integrated into `infra/scripts/capabilities_registry.py` (`run_registry_check`)
**When** `pnpm site:check` runs
**Then** it fails with an explicit diagnostic if:
- a `kind: feature` capability does not have at least one valid `UJ` (`UJ-1`..`UJ-20`) present in `prd.md`;
- a `live` capability of type `feature` does not reference any functional E2E spec under `apps/web/e2e/` (pure smoke specs `11-*` such as `11-screens-smoke-without-server-errors.spec.ts` are explicitly excluded from the functional count), unless a transitional exemption is declared via `e2e_backlog_story` or `e2e_remediation_ref`;
- a capability declares `verification: runtime` without at least one referenced and active functional E2E spec (or while its latest recorded E2E status is failing).

**Given** the unit tests `tests/unit/test_uj_e2e_coverage_gate.py` and Python quality tools
**When** `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py`, `.venv/bin/ruff check infra/scripts`, and `pnpm site:check` execute
**Then** all blocking scenarios (smoke `11-*` alone, `feature` without `UJ`, `runtime` without functional spec, size of `sync_site_catalog.py < 350` lines) and the nominal case pass with zero bypasses.

---

### Story 21.4: Playwright PostgreSQL 18 Truth Harness (`query_db.py` + `dbAssertions.ts`), Systematic PNG Capture Fixture (`e2eCaptureFixture.ts`) & Upgrade of the 16 Existing Specs

As a Tech Lead / QA Automation (`Amelia` / `Winston`),
I want to provide a Playwright harness querying PostgreSQL 18 (`orcia_e2e`) strictly read-only without adding any npm package (`infra/scripts/e2e/query_db.py` + `apps/web/e2e/support/dbAssertions.ts`), a fixture systematically capturing the final PNG screenshot of every test on both pass and fail (`apps/web/e2e/support/e2eCaptureFixture.ts`), and upgrade the 16 existing specs (`00..13` + `shell.spec.ts`) with `@uj`/`@cap` headers, `F5` verification, and PostgreSQL 18 `SELECT` assertions,
So that every E2E test proves real database persistence (zero false positives on Python RAM state) and produces visual proof usable by Sally and Winston (`AD-17`, `GEMINI.md` §3).

**Dependencies:** Depends on Story 21.3. Precedes Stories 21.5..21.8.
**References:** `infra/scripts/e2e/e2e_stack.py`, `infra/scripts/e2e/e2e_stack_config.py`, `apps/web/playwright.config.ts`, `GEMINI.md` §3, Epic 21 non-cosmetic rule.
**Impacted files:** `infra/scripts/e2e/query_db.py`, `apps/web/e2e/support/dbAssertions.ts`, `apps/web/e2e/support/e2eCaptureFixture.ts`, `apps/web/e2e/00-stack-smoke.spec.ts` .. `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts`, `apps/web/e2e/shell.spec.ts`, `tests/unit/test_e2e_query_db_readonly.py`.

**Acceptance Criteria:**

**Given** the script `infra/scripts/e2e/query_db.py` and helpers `apps/web/e2e/support/dbAssertions.ts` (running `.venv/bin/python infra/scripts/e2e/query_db.py` with zero additions to `apps/web/package.json`)
**When** a Playwright test invokes a PostgreSQL 18 assertion (`queryDbRows`, `expectDbRowExists`, `expectDbRowCount`)
**Then** `query_db.py` loads `.orcia-run/e2e-stack-state.json`, verifies `is_isolated_e2e_database_url` (strict refusal outside ephemeral `orcia_e2e` database), rejects any non-strictly read-only query (`SELECT` / `WITH ... SELECT` only, rejection of `INSERT`/`UPDATE`/`DELETE`/`DDL`/multi-statements `;`, PostgreSQL transaction in `READ ONLY` mode), and returns the structured JSON result without error.

**Given** the fixture `apps/web/e2e/support/e2eCaptureFixture.ts`
**When** any E2E test finishes (status `passed`, `failed`, or `timedOut`)
**Then** a full-page final-state PNG capture is systematically saved under `docs/implementation-artifacts/e2e-campaign-epic-21/screenshots/<spec-slug>/<test-slug>--<status>.png` and a corresponding JSONL entry (`spec`, `test_title`, `uj`, `cap`, `status`, `screenshot_path`, `url`, `duration_ms`, `timestamp`) is appended to `docs/implementation-artifacts/e2e-campaign-epic-21/manifest.jsonl`.

**Given** the 16 existing E2E specs (`00` through `13` including `12-finops-*` and `12-epic16-*`, plus `shell.spec.ts`)
**When** they are upgraded
**Then** each file declares its `@uj` and `@cap` header metadata, uses `e2eCaptureFixture`, verifies refresh survival (`await page.reload()`) after every mutation, and executes real PostgreSQL 18 `SELECT` assertions on target tables (`db_tables`) — without ever bypassing, disabling, or marking `test.skip` / `test.fixme` failures revealing a real defect.

---

### Story 21.5: New E2E Specs Batch A (`14` to `16`) — Auth/2FA/Account/Profile (`UJ-13`, `UJ-16`), My Organization/IAM/SecOps/Inbox & `READ_ONLY_OBSERVER` `403` Guard (`UJ-4`, `UJ-14`), AI Models Hub/Reindexing/Connectors & Permission Broker (`UJ-7`, `UJ-15`)

As a User, BU/Team Lead, Platform Administrator & Developer (`UJ-4`, `UJ-7`, `UJ-13`, `UJ-14`, `UJ-15`, `UJ-16`),
I want to cover via three new Playwright specs (`14`, `15`, `16`) the journeys Exclusive Authentication / 2FA / Temporary Password / My Account / `/profile`, Delegated Governance "My Organization" / IAM / SecOps / browser `/inbox` + `READ_ONLY_OBSERVER` `403` guard, and AI Models Hub / Blocking Reindexing / Connectors / Passthrough & Permission Broker with `F5` and PostgreSQL 18 `SELECT` assertions,
So that identity, organizational, and AI foundations are validated end-to-end from UI down to database (`FR-2`, `FR-3`, `FR-21`, `FR-22`, `FR-31`, `FR-32`).

**Dependencies:** Depends on Story 21.3 and Story 21.4.
**References:** `UJ-4`, `UJ-7`, `UJ-13`, `UJ-14`, `UJ-15`, `UJ-16`, `CAP-001`, `CAP-003`, `CAP-040`, `CAP-041`, `CAP-043`, `CAP-050`..`CAP-054`, `CAP-058`, `CAP-063`, `CAP-067`, `CAP-069`, `CAP-190`, `CAP-203`.
**Impacted files:** `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts`, `apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts`, `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts`, `docs/product/capabilities.yaml`.

**Acceptance Criteria:**

**Given** `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts` (`@uj UJ-13 UJ-16`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it tests exclusive authentication policy (`LOCAL` / `OIDC`), two-factor authentication (`TOTP` / `EMAIL_OTP`), temporary password login and mandatory change, the "My Account" popup + 5-tab Settings modal (preferences, IDE/MCP keys), and the `/profile` page (identity, 4 token/streak KPIs, popular items), checks survival after `page.reload()` (`F5`), and verifies via PG18 `SELECT` (`iam_accounts`, `platform_auth_settings`, `user_preferences`, `user_mcp_tokens`, `audit_ledger`).

**Given** `apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts` (`@uj UJ-4 UJ-14`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it tests `/organization` with `BU_LEAD` and `TEAM_LEAD` (sub-BU/team creation, scoped invitation without escalation, `403` prohibition on deleting root BU), `/settings` IAM (role matrix, SecOps exceptions), browser `/inbox` (personal/team/autonomous filters), and the `READ_ONLY_OBSERVER` guard rejecting any mutation (`403`), checks survival across `page.reload()` (`F5`), and verifies via PG18 `SELECT` (`org_units`, `iam_accounts`, `iam_secops_exceptions`, `audit_ledger` with `org_unit_id`, `inbox_notifications`).

**Given** `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` (`@uj UJ-7 UJ-15`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it tests `/settings/ai-models` (initial empty fields, `0`-token discovery, chat/1024-dim embedding connection test, single GLOBAL embedding model, Assistant/RAG blocking without embedding `ERR_NO_ACTIVE_EMBEDDING_MODEL`, and blocking reindexing `503 ERR_RAG_REINDEX_IN_PROGRESS`), core connectors and user Passthrough, and `PermissionBroker` displaying the procedure + Jira link + `Replay Step N`, checks survival across `page.reload()` (`F5`), and executes PG18 `SELECT` queries (`workspace_llm_tier_mappings`, `enterprise_connectors`, `user_passthrough_credentials`, `rag_reindexing_jobs`), without hiding any failure via `test.skip`.

---

### Story 21.6: New E2E Specs Batch B (`17` & `18`) — Multi-Nature Workspace Sources / `SHA-256` Freshness / `codegraph-mcp` / Starlark DNA Chain / `L4 → L1` Glossary Promotions (`UJ-5`, `UJ-18`) & RBAC Federated Catalog / Packs / Wizards / MCP-A2A Test Bench (`UJ-9`, `UJ-19`)

As a Tech Lead, Glossary Lead (`ONTOLOGY_LEAD`), Platform Administrator & Pack Designer (`UJ-5`, `UJ-9`, `UJ-18`, `UJ-19`),
I want to cover via two new Playwright specs (`17` & `18`) multi-nature workspace sources, `SHA-256` freshness, `codegraph-mcp`, the Starlark DNA chain & waivers, `ONTOLOGY_LEAD` Glossary promotions (`L4 → L1`), RBAC Federated Catalog, declarative packs, durable wizards, and the MCP/A2A test bench with `F5` and PostgreSQL 18 `SELECT` assertions,
So that document, semantic, and catalog governance are validated all the way to the PostgreSQL database (`FR-8`, `FR-9`, `FR-10`, `FR-20`, `FR-23`, `FR-28`, `FR-34`, `FR-35`).

**Dependencies:** Depends on Story 21.3 and Story 21.4.
**References:** `UJ-5`, `UJ-9`, `UJ-18`, `UJ-19`, `CAP-002`, `CAP-010`, `CAP-011`, `CAP-055`..`CAP-057`, `CAP-080`..`CAP-084`, `CAP-150`, `CAP-180`.
**Impacted files:** `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts`, `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts`, `docs/product/capabilities.yaml`.

**Acceptance Criteria:**

**Given** `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` (`@uj UJ-5 UJ-18`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it validates adding and managing multi-nature sources in `/workspaces/$wsId/sources`, the `SHA-256` freshness probe and `[STALE_WARNING]`, read-only `codegraph-mcp` invocation, `Text-to-Starlark` compilation of the DNA chain (`Directive → Standard → Mechanism`) + `workspace_exception_waivers` acknowledgment, and the complete `ONTOLOGY_LEAD` Glossary promotion workflow (`L4 → L3 → L2 → L1`) in `/ontology` with collision detection, checks survival across `page.reload()` (`F5`), and verifies via PG18 `SELECT` (`workspace_datasources`, `datasource_webhook_deliveries`, `workspace_exception_waivers`, `ontology_concepts`, `ontology_promotion_proposals`).

**Given** `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` (`@uj UJ-9 UJ-19`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it validates the Federated Catalog (`/catalog`) with its RBAC permissions (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN`) and publication lifecycle, the `/settings/packs` screen (declarative packs `packs/sdlc`, `packs/orcia-docs`, activation, and connector prerequisites), durable onboarding wizards (`/wizards`), and the MCP/A2A test bench (`🔌`), checks survival across `page.reload()` (`F5`), and verifies via PG18 `SELECT` (`catalog_items`, `workflow_definitions`, `declarative_packs`, `workspace_pack_activations`, `wizard_runs`, `audit_ledger`).

---

### Story 21.7: New E2E Specs Batch C (`19` to `21`) — `What-If`/Replay/Orthogonal Gates Orchestration (`UJ-1`..`UJ-3`, `UJ-6`), Process Studio v2/FinOps/Autonomy/`LOG_SINK_ALERT` (`UJ-8`, `UJ-11`, `UJ-12`, `UJ-19`), Assistant Citations `[S1]/[G1]/[O1]`/V5 Lock/Background Audit/`/help`/`/showcase` (`UJ-10`, `UJ-17`, `UJ-20`) — `100%` Coverage of the `62` `feature` Capabilities

As a PM, Architect, Tech Lead, SecOps, BU Director & User (`UJ-1`..`UJ-3`, `UJ-6`, `UJ-8`, `UJ-10`..`UJ-12`, `UJ-17`, `UJ-19`, `UJ-20`),
I want to cover via three new Playwright specs (`19`, `20`, `21`) `What-If` / `[STALE_WARNING]` / Replay Step N / Orthogonal Gates orchestration, Process Studio v2 (11-step Macro-VSM, 5-block Studio, 4-action HITL), cognitive FinOps, autonomy & `LOG_SINK_ALERT` trigger, as well as Assistant `[S1]/[G1]/[O1]` citations & V5 Lock, background audit, `/help` (`ⓘ`) & `/showcase` with `F5` and PostgreSQL 18 `SELECT` assertions,
So that **100% of the `62` `feature` capabilities are covered with `0` residual `e2e_backlog_story`** and verified by `pnpm site:check` (`FR-1`..`FR-36`, `AD-17`).

**Dependencies:** Depends on Story 21.3, Story 21.4, Story 21.5, and Story 21.6. Precedes Story 21.8.
**References:** `UJ-1`..`UJ-3`, `UJ-6`, `UJ-8`, `UJ-10`..`UJ-12`, `UJ-17`, `UJ-19`, `UJ-20`, `CAP-020`..`CAP-024`, `CAP-030`..`CAP-033`, `CAP-064`, `CAP-065`, `CAP-066`, `CAP-068`, `CAP-070`..`CAP-076`, `CAP-090`..`CAP-092`, `CAP-140`, `CAP-160`, `CAP-200`, `CAP-201`.
**Impacted files:** `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts`, `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts`, `apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts`, `docs/product/capabilities.yaml`.

**Acceptance Criteria:**

**Given** `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` (`@uj UJ-1 UJ-2 UJ-3 UJ-6`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it tests `Workflow-as-Code`, Upstream Challenge with `What-If` simulation, `[STALE_WARNING]` alert + Replay Step N, Deterministic Sandbox Gate and Orthogonal Agentic Gate (`evaluator_model_family != executor_model_family`) + Human Gate, checks survival across `page.reload()` (`F5`), and validates via PG18 `SELECT` (`workflow_runs`, `step_executions`, `blackboard_snapshots`, `gate_evaluations`, `run_locks`).

**Given** `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts` (`@uj UJ-8 UJ-11 UJ-12 UJ-19`)
**When** the spec runs on `orcia_e2e` with `e2eCaptureFixture`
**Then** it tests the 11-step Macro-VSM (`/processes/vsm/$vsmId`), the 5-block Studio (`/processes/studio/$workflowId`), 4-action HITL review, cognitive FinOps dashboard + connector quotas (`/finops`), and the idempotent `LOG_SINK_ALERT` trigger (`AIOPS-INCIDENT-LOOP-01`) with autonomy contract and `Kill-Switch`/`Rollback`, checks survival across `page.reload()` (`F5`), and validates via PG18 `SELECT` (`workflows_v2`, `autonomy_contracts`, `workflow_triggers`, `finops_cost_entries`, `audit_ledger`).

**Given** `apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts` (`@uj UJ-10 UJ-17 UJ-20`)
**When** the spec runs and `docs/product/capabilities.yaml` is updated
**Then** it tests deterministic `[S1]/[G1]/[O1]` citations, V5 officialization Lock via Gate, background audit (`BACKGROUND_AUDIT`), targeted `/help` (`ⓘ`) redirection, and the `/showcase` showcase site with `F5` and PG18 `SELECT` assertions (`assistant_threads`, `assistant_messages`, `catalog_items`), and **100% of the `62` `feature` capabilities have functional E2E coverage (`0` residual `e2e_backlog_story` in `capabilities.yaml`, `pnpm site:check` passing with `0` errors)**.

---

### Story 21.8: Full E2E Campaign (`00..21` + `shell.spec.ts`, `--retries=0 --max-failures=0`), Archiving of PNG Screenshots & `playwright-results.json`, Execution Summary, Sally × Winston Cross-Audit & Truth in `capabilities.yaml`

As a UX Designer (`Sally`), Architect (`Winston`) & Tech Lead (`Amelia`),
I want to run all E2E specs (`00..21` + `shell.spec.ts`) with zero retries and no early stopping (`--retries=0 --max-failures=0`), archive all final-state PNG screenshots (passes and failures) and `playwright-results.json`, produce the factual execution summary, conduct the Sally × Winston cross-inspection in `synthese-remediation-sally-winston-epic-21.md`, and honestly update `docs/product/capabilities.yaml`,
So that every UI, UX, persistence, or architectural gap is objectified by irrefutable visual and SQL evidence before planning remediation (`AD-17`, `GEMINI.md` §5).

**Dependencies:** Depends on Story 21.7 (100% of specs written). Precedes Story 21.9.
**References:** `apps/web/playwright.config.ts`, `docs/product/capabilities.yaml`, `EXPERIENCE.md`, `DESIGN.md`, `ARCHITECTURE-SPINE.md`.
**Impacted files:** `docs/implementation-artifacts/e2e-campaign-epic-21/playwright-results.json`, `docs/implementation-artifacts/e2e-campaign-epic-21/manifest.jsonl`, `docs/implementation-artifacts/e2e-campaign-epic-21/screenshots/**/*.png`, `docs/implementation-artifacts/e2e-campaign-epic-21/bilan-execution-tests-e2e-epic-21.md`, `docs/implementation-artifacts/e2e-campaign-epic-21/synthese-remediation-sally-winston-epic-21.md`, `docs/product/capabilities.yaml`.

**Acceptance Criteria:**

**Given** all Playwright suites (`00..21` including `12-finops-*` and `12-epic16-*`, plus `shell.spec.ts`) on `desktop-cockpit` (`1440x900`) and `mobile-companion` (`390x844`)
**When** the full campaign runs with `--retries=0 --max-failures=0` and the JSON reporter enabled
**Then** every test executes without any `test.skip` / `test.fixme` hiding a failure, and full artifacts (`playwright-results.json`, `manifest.jsonl`, and all final-state PNG captures for both passes and failures under `screenshots/`) are archived in `docs/implementation-artifacts/e2e-campaign-epic-21/`.

**Given** the archived results and screenshots
**When** `docs/implementation-artifacts/e2e-campaign-epic-21/bilan-execution-tests-e2e-epic-21.md` is written
**Then** it compiles the exact numerical inventory (total tests, green, red, 0 skipped), the `CAP ↔ UJ ↔ Spec ↔ UI/F5/SQL Verification` coverage matrix, the observed root cause of each failure, and links to all corresponding PNG screenshots.

**Given** the cross-review of all PNG captures and failure traces by **Sally (UX)** and **Winston (Architecture)**
**When** they produce `docs/implementation-artifacts/e2e-campaign-epic-21/synthese-remediation-sally-winston-epic-21.md`
**Then** each E2E failure and each visual/ergonomic/architectural anomaly detected on capture (clutter, jargon, missing feedback, RAM state not persisted in PG18, `AD-*` violation) is formalized with severity (`P0`..`P3`), affected `CAP-*` / `UJ-*`, and targeted fix recommendation.

**Given** the real state observed at the end of the campaign
**When** `docs/product/capabilities.yaml` is updated and checked by `pnpm site:check`
**Then** only capabilities whose E2E assertions (UI + `F5` + PG18 `SELECT`) passed 100% retain or receive `verification: runtime` (with `verified_at` date), while every capability touched by at least one failure honestly moves to `verification: failed_e2e`.

---

### Story 21.9: Tech Lead & GitNexus Impact Analysis (`repo: "ORCIA"`), Pre-Implementation Tech Lead Reports (`22-1-...` to `22-N-...`), Master Plan & Complete Initialization of Epic 22

As a Tech Lead (`Amelia`) & Architect (`Winston`),
I want to conduct Tech Lead and GitNexus impact analysis (`repo: "ORCIA"`) for every E2E failure and every point in the Sally × Winston synthesis, write individual pre-implementation Tech Lead Reports (`22-1-...` to `22-N-...`), publish the master plan `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`, and fully initialize **Epic 22** in `epics.md` and `sprint-status.yaml` with an automated test guaranteeing `100%` traceability,
So that every Epic 22 fix starts with a validated architecture, zero blind spots, and full traceability until all capabilities return to green (`GEMINI.md` § Policy, `AD-17`).

**Dependencies:** Depends on Story 21.8. Closes Epic 21.
**References:** `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, `docs/implementation-artifacts/e2e-campaign-epic-21/bilan-execution-tests-e2e-epic-21.md`, `docs/implementation-artifacts/e2e-campaign-epic-21/synthese-remediation-sally-winston-epic-21.md`, `GEMINI.md` (§ Tech Lead Protocol).
**Impacted files:** `docs/implementation-artifacts/tech-lead-reports/22-1-*.md` .. `22-N-*.md`, `docs/implementation-artifacts/tech-lead-reports/README.md`, `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`, `docs/planning-artifacts/epics.md` (Epic 22 addition), `docs/implementation-artifacts/sprint-status.yaml` (`epic-22` and `22-1-...`..`22-N-...` addition), `tests/unit/test_epic21_to_epic22_traceability.py`.

**Acceptance Criteria:**

**Given** all E2E failures from `bilan-execution-tests-e2e-epic-21.md` and remediation points from `synthese-remediation-sally-winston-epic-21.md`
**When** the Tech Lead runs GitNexus impact analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` with `repo: "ORCIA"`) on the affected modules
**Then** all defects are grouped into `N` coherent Stories `Story 22.1` through `Story 22.N`, and each Story has an individual pre-implementation Tech Lead Report (`docs/implementation-artifacts/tech-lead-reports/22-1-...-tech-lead-report.md` .. `22-N-...`) compliant with `TECH-LEAD-REPORT-TEMPLATE.md` (Sections 1 & 2 written, Section 3 prepared) and registered in `docs/implementation-artifacts/tech-lead-reports/README.md`.

**Given** the master plan `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`
**When** it consolidates the remediation roadmap
**Then** it contains the full matrix linking each E2E failure, each Sally × Winston finding (`P0`..`P3`), and each `CAP-*` in `failed_e2e` to a Story `22.k`, the topological execution order, required migrations/refactorings, and the Epic 22 exit condition (`100%` of `feature` capabilities returned to `verification: runtime`).

**Given** the addition of **Epic 22** and its Stories `22.1` through `22.N` in `docs/planning-artifacts/epics.md` and `docs/implementation-artifacts/sprint-status.yaml`, as well as `tests/unit/test_epic21_to_epic22_traceability.py`
**When** `.venv/bin/pytest tests/unit/test_epic21_to_epic22_traceability.py` and `pnpm site:sync` + `pnpm site:check` run
**Then** the automated test proves `100%` bidirectional traceability (zero orphan E2E failures, Sally × Winston findings, or `failed_e2e` capabilities), and `epics.md`, `sprint-status.yaml`, and the Tech Lead reports are ready for the start of Epic 22.

---
