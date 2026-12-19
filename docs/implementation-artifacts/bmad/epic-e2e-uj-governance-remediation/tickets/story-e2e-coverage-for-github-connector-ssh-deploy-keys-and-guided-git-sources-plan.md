---
title: 'E2E Coverage for GitHub Connector SSH Deploy Keys and Guided Git Sources'
type: feature
ticket: '4'
created: '2026-12-19'
status: done
baseline_revision: '74071f5674610b7f3f0f003fb4498ef8df4f7538'  # pragma: allowlist secret
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts
  - apps/web/e2e/support/localGitStubServer.ts
  - apps/web/e2e/support/workspaceAndCatalogHelpers.ts
  - packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py
  - apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-09 (REQ-09a..d), OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** `CAP-320` (native `GITHUB` connector, Ed25519 SSH deploy keys, SSRF/probe guard, and guided Git sources onboarding) is tracked as `verification: docs` with `e2e_remediation_ref: epic-e2e-uj-governance-remediation/story-4` and lacks a dedicated deterministic Playwright E2E spec.

**Approach:** Add a `$0` loopback Git Smart HTTP v1 stub (`apps/web/e2e/support/localGitStubServer.ts`) and dedicated E2E spec (`apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts`) covering native `GITHUB` connector creation, Ed25519 deploy key generation (public-only display, zero private-key leakage), SSRF/scheme-downgrade rejection, deterministic Git probe with Basic auth header assertion, guided Git repository onboarding (`PLATFORM_CONNECTOR` and `SSH_DEPLOY_KEY` modes, URI guard, auto-detect, unified health badge), cold F5 reload persistence, and PG18 assertions. Link spec `32` across `CAP-054`, `CAP-180`, and `CAP-320`, promote `CAP-320` to `verification: runtime`, regenerate `capabilities-index.md`, and run `pnpm site:sync && pnpm site:check`.

## Boundaries & Constraints

**Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline).

**Never:** Depend on live GitHub.com connectivity or real SSH credentials; expose private keys or plaintext PATs in DOM, API responses, or PG18 columns; edit `tech-lead-reports/README.md` manually; modify unrelated production code.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-09a | Native `GITHUB` connector + Ed25519 deploy key | Create `SSH_DEPLOY_KEY` connector, click generate key, cold F5 reload | Public `ssh-ed25519 ...` & `SHA256:...` shown; zero `PRIVATE KEY` in API/DOM; PG18 stores encrypted key | `assertNoPrivateKeyLeak` + `expectDbRowExists` |
| REQ-09b | SSRF, scheme downgrade & local Smart HTTP probe | `169.254.169.254` on create/probe; `http://github.com/...` downgrade; `127.0.0.1:<port>` Git stub probe | Metadata host & downgrade return `422` + banner; stub probe returns `200`, `OK`, matching `head_sha`, Basic auth observed | `assertVisibleErrorBannerOnHttpError` + `queryDbRows` (`length === 0`) |
| REQ-09c | Guided Git sources onboarding | Flag-injection & metadata URI guards; HTTPS GitHub URL (`PLATFORM_CONNECTOR`); SCP `git@github.com:` URL (`SSH_DEPLOY_KEY`); cold F5 | Guard disables save; provider/alias auto-detected; single access selector; datasource SSH key public-only; unified health badge; PG18 persisted | `watchUnexpectedPageAndApiErrors` (`[]`) + `expectDbRowExists` |
| REQ-09d | Promote `CAP-320` & sync artifacts | Link spec `32` in `CAP-054`/`CAP-180`/`CAP-320`; `verification: runtime`; remove `e2e_remediation_ref` | `capabilities-index.md` shows 69 runtime; `pnpm site:check` & parity gate pass | `test_uj_e2e_coverage_gate.py` + `pnpm site:check` |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-e2e-coverage-for-github-connector-ssh-deploy-keys-and-guided-git-sources.md`

- `apps/web/e2e/support/localGitStubServer.ts` (`117` L) -- `$0` loopback Git Smart HTTP v1 stub + `assertNoPrivateKeyLeak` + `registerGithubConnectorViaUi`.
- `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts` (`354` L) -- dedicated E2E spec (`@uj UJ-15, UJ-18 | @cap CAP-054, CAP-180, CAP-320`).
- `tests/unit/test_e2e_sql_coverage_audit.py` -- registers spec `32` domain tables (`enterprise_connectors`, `workspace_datasources`, `audit_ledger`).
- `docs/product/capabilities.yaml` -- links spec `32` in `CAP-054`, `CAP-180`, and `CAP-320`; promotes `CAP-320` to `verification: runtime`.
- `docs/product/capabilities-index.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` -- regenerated via `generate_capabilities_index.py` & `pnpm site:sync`.

## Tasks & Acceptance

**Execution:**
- [x] Create `apps/web/e2e/support/localGitStubServer.ts` (`117` L) with deterministic pkt-line Smart HTTP v1 stub and helper utilities.
- [x] Create `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts` (`354` L) covering `REQ-09a`, `REQ-09b`, and `REQ-09c`.
- [x] Update `tests/unit/test_e2e_sql_coverage_audit.py` with `SPEC_ALLOWED_DOMAIN_TABLES` entry for spec `32`.
- [x] Update `docs/product/capabilities.yaml` (`CAP-054`, `CAP-180`, `CAP-320` promoted to `verification: runtime`), regenerate `capabilities-index.md`, and run `pnpm site:sync && pnpm site:check`.

## Implementation Notes

- Created `apps/web/e2e/support/localGitStubServer.ts` (`117` L) binding a deterministic Git Smart HTTP v1 server to `127.0.0.1:0` and extracting `assertNoPrivateKeyLeak` and `registerGithubConnectorViaUi` so spec `32` stays comfortably under the `400` L ceiling (`354` L).
- Created `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts` (`354` L) with line-1 `@uj UJ-15, UJ-18 | @cap CAP-054, CAP-180, CAP-320` header, covering zero secret/private-key leakage across DOM, API responses, and PG18 ciphertext columns.
- Promoted `CAP-320` from `verification: docs` (`e2e_remediation_ref`) to `verification: runtime` (`verified_at: "2026-12-19"`), linked spec `32` in `CAP-054`, `CAP-180`, and `CAP-320`, regenerated `docs/product/capabilities-index.md`, and synced site manifest/catalog (`69` runtime, `66/67` functional E2E, `21/21` UJ).
- Zero production runtime files modified.

## Plan Change Log

- Extracted `assertNoPrivateKeyLeak` and `registerGithubConnectorViaUi` into `localGitStubServer.ts` to keep `32-github-connector-ssh-keys-and-git-sources.spec.ts` at `354` L (`<= 400` L ceiling).

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**: Verdict **PASS** — `high: 0` | `medium: 0` | `low: 2` | `false: 0`.
  - `REQ-09a/b/c/d` & `OKR-2`/`OKR-3`: **PASS**.
  - `INV-1`, `INV-2`, `INV-3`, `INV-4`, detect-secrets, and SQL audit hygiene: **PASS**.
  - Low 1 (`spec:453` redundant `page.goto` before `reloadColdFromPg`): deferred (matches `17-workspace-sources-codegraph-dna-and-ontology.spec.ts:142-143` convention).
  - Low 2 (`source-unified-health-badge-${id}` checks visibility only): deferred (single `StatusBadge` component renders unified status; avoids churn after green Playwright run).

## Verification

**Commands:**
- `timeout -k 10s 300s pnpm --filter @orcia/web exec playwright test e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts --project=desktop-cockpit` -- exit `0` (`2 passed` in `52.6s`).
- `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_e2e_sql_coverage_audit.py -q` -- exit `0` (`26 passed`).
- `.venv/bin/python scripts/generate_capabilities_index.py` -- exit `0`.
- `pnpm site:sync && pnpm site:check` -- exit `0` (`70/70` live caps, `69` runtime, `66/67` functional E2E, `21/21` UJ).
- `wc -l apps/web/e2e/support/localGitStubServer.ts apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts` -- `117` L and `354` L (`<= 400` L).
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 74071f5674610b7f3f0f003fb4498ef8df4f7538 --skip-coverage` -- exit `0` (`PASS [gate:pre-merge]: 15/15 checks`).
- Note on `close-story` step 4/11 (`budget`): halted solely on the pre-existing `main` failure (`tests/unit/tooling/test_agent_rules_and_fixture_index.py:317`, `test_ad17_strategy_precision_and_governance_sync_contracts`, log `.agent_check/logs/budget-tests_unit-20261219T095945Z.log`). Untouched as out-of-scope for Story 4.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_e2e_sql_coverage_audit.py` | Registers spec `32` domain tables (`enterprise_connectors`, `workspace_datasources`, `audit_ledger`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI component code changed. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no backend or schema changes (real PG18 exercised via L5 Playwright). |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: no LLM prompts or agent flows changed. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF runtime changes (SSRF & zero-leakage asserted in L5 Playwright). |
| **L5 — Playwright E2E** | Create | `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts`, `apps/web/e2e/support/localGitStubServer.ts` | Dedicated deterministic `$0` E2E coverage for `REQ-09a..c` promoting `CAP-320` to `verification: runtime`. |
