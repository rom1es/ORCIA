---
title: "Establish Perennial ORCIA to ORCIA-DS Sync and Drift Guardrails"
type: feature
ticket: '6'
created: '2026-12-20'
status: done
baseline_revision: '8412e6d4ea393564db83830f63ee561195809350' # pragma: allowlist secret
risk: low
context:
  - scripts/export_aistudio_starter.mjs
  - scripts/aistudio_starter_lib/starterApp.mjs
  - scripts/aistudio_starter_lib/designDoc.mjs
  - .agents/skills/orcia-ds-bridge/SKILL.md
---

# S1.6 — Establish Perennial ORCIA to ORCIA-DS Sync and Drift Guardrails

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

Provide deterministic SHA-256 drift detection between ORCIA (`packages/ui/src/`) and Google AI Studio (`../ORCIA-DS`) via `.sync-manifest.json`, export an English `AI_STUDIO_RULES.md` contract during `--ds-only` (and full starter) exports outside `--dry-run`, document the perennial 4-step sync workflow in English, and cover all drift scenarios with hermetic temp-dir tests.

## Boundaries

- **Always:** Keep `INV-2`, `INV-3`, `INV-5` (`<= 400L` per file, new files `<= 250L`, `<= 15` touched files), and `INV-6` (`../ORCIA-DS` strictly untouched). Use only Node built-ins (`node:fs`, `node:path`, `node:crypto`, `node:child_process`, `node:url`, `node:test`, `node:assert`). Keep `.sync-manifest.json` deterministic (no timestamps).
- **Never:** Mutate `../ORCIA-DS` or `main`, copy-paste `ORCIA-DS` views, add external dependencies, or write French prose in tracked Markdown / exported rules.
- **Ask first:** None expected.

## I/O & Interface Contract

| Surface | Input / Flags | Output / Behavior |
| --- | --- | --- |
| `scripts/export_aistudio_starter.mjs` | `[--out <dir>] [--ds-only] [--dry-run]` | Exports `DESIGN.md`, `AI_STUDIO_RULES.md`, `src/design-system/*`, and `src/design-system/.sync-manifest.json` (schema v1, `orciaCommit`, sorted SHA-256 map); `--dry-run` writes nothing; exports `collectDsExportEntries()` |
| `scripts/check_ds_drift.mjs` | `--ds-dir <dir> [--strict-proposals] [--write-manifest] [--json]` | Exits `0` (`CLEAN`) when mirror matches manifest & ORCIA; exits `1` (`DRIFT_DETECTED`) on `tampered`, `missing`, `untracked`, `stale`, missing/invalid manifest, or `pendingProposals` with `--strict-proposals` |
| `src/design-system/.sync-manifest.json` | Generated JSON | `{ schemaVersion: 1, orciaCommit, sourcePackage: "@orcia/ui", generatedBy, files: { [rel]: sha256 } }` (deterministic, excludes self) |
| `AI_STUDIO_RULES.md` | Generated Markdown | English AI Studio rules (read-only mirror, `src/proposals/`, zero raw hex, `data-theme`, RGAA 4.1, drift check) |

</frozen-after-approval>

## Code Map

- `scripts/aistudio_starter_lib/aiStudioRules.mjs` (new, `<= 250L`) — `SYNC_MANIFEST_REL_PATH`, `AI_STUDIO_RULES_REL_PATH`, `computeSha256`, `resolveOrciaCommit`, `buildAiStudioRulesMd`, `buildSyncManifest`.
- `scripts/export_aistudio_starter.mjs` (update, `<= 400L`) — export `collectDsExportEntries()` and `REPO_ROOT`; guard direct CLI execution; include `AI_STUDIO_RULES.md` and `.sync-manifest.json` in output & dry-run listings while preserving them from `pruneStaleFiles`.
- `scripts/check_ds_drift.mjs` (new, `<= 250L`) — zero-dependency CLI reusing `collectDsExportEntries()` to verify manifest, disk hashes, untracked files, stale source entries, and `src/proposals/` under `--strict-proposals`.
- `scripts/__tests__/check_ds_drift.test.mjs` (new, `<= 250L`) — hermetic `node --test` suite in `os.tmpdir()` cleaned up in `t.after`.
- `docs/design-system/orcia-ds-sync-workflow.md` (new, `<= 250L`) — English 4-step sync workflow, manifest schema v1, drift matrix, and CLI reference.

## Tasks & Acceptance

- [x] `scripts/__tests__/check_ds_drift.test.mjs` — write failing TDD tests for `--dry-run`, export determinism, clean, tampered, missing, untracked, stale (changed/added/removed), `--strict-proposals`, `--write-manifest`, `--json`, and missing dir.
- [x] `scripts/aistudio_starter_lib/aiStudioRules.mjs` — add manifest and English `AI_STUDIO_RULES.md` builders + SHA-256/git helpers.
- [x] `scripts/export_aistudio_starter.mjs` — integrate rules/manifest export and export `collectDsExportEntries()`.
- [x] `scripts/check_ds_drift.mjs` — implement deterministic drift checker CLI (`<= 250L`).
- [x] `docs/design-system/orcia-ds-sync-workflow.md` — write English 4-step sync workflow doc.
- [x] Verify: `node --test scripts/__tests__/check_ds_drift.test.mjs`, temp-dir smoke export + drift check, `check_markdown_english.py`, `agent_check.py static`, quick flash diff review, `agent_check.py close-story`.

## Verification

- `node --test scripts/__tests__/check_ds_drift.test.mjs` — `10/10` passed in temp dirs (`os.tmpdir()`).
- Temp-dir smoke export + drift check — `CLEAN` exit `0`; `../ORCIA-DS` untouched.
- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/design-system/orcia-ds-sync-workflow.md --path /tmp/orcia-ds-smoke/AI_STUDIO_RULES.md` — `0` French prose hits.
- `.venv/bin/python scripts/agent_check.py static` — `PASS [static]: 11 gates in 23.27s`.
- Quick flash diff review (`diff-8412e6d4ea39.diff`) — 1 Low finding (`manifest.files` path-traversal key validation) fixed and covered by unit test.

### AD-17 Test Delta

| Layer | Status | Targets | Rationale / Invariant |
| --- | --- | --- | --- |
| L1a | create | `scripts/__tests__/check_ds_drift.test.mjs` | Covers `E01-REQ-13`, `E01-REQ-14` (`clean`, `tampered`, `missing`, `untracked`, `stale`, `--strict-proposals`, `--write-manifest`, `--json`, invalid path-traversal key), `CAP-1` in temp dirs |
| L1b | N/A | None | No domain models, persistence, or Python/backend services touched |
| L2 | N/A | None | No HTTP API routes, OpenAPI schema, or database migrations touched |
| L3 | N/A | None | No Dramatiq/DBOS workers or external connectors touched |
| L4 | N/A | None | No LLM/agent prompts, cassettes, or RAG pipelines touched |
| Security | N/A | None | Local dev/CI CLI using built-in `node:*` APIs and strict manifest-key path validation within `--ds-dir`; no auth/RBAC/tenant surface touched (`agent_check.py static` covers `detect-secrets` and English docs) |
| L5 | N/A | None | No runtime `apps/web` or `@orcia/ui` components/routes touched; existing Playwright Shell specs remain unaffected |
