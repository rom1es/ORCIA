---
id: 6
type: story
title: "Establish Perennial ORCIA to ORCIA-DS Sync and Drift Guardrails"
parent: epic-01-ui-foundation-and-shell-chrome
covers: [E01-REQ-13, E01-REQ-14, E01-REQ-15]
okrs: [OKR-1]
invariants: [INV-2, INV-3, INV-5, INV-6]
context: [scripts/export_aistudio_starter.mjs, scripts/aistudio_starter_lib/starterApp.mjs, scripts/aistudio_starter_lib/designDoc.mjs, .agents/skills/orcia-ds-bridge/SKILL.md]
after: [1]
refined: true
hitl: false
risk: low
---

# Establish Perennial ORCIA to ORCIA-DS Sync and Drift Guardrails

## Description

Creates deterministic SHA-256 drift checking via `.sync-manifest.json` (supporting `--write-manifest`, `--strict-proposals`, and `--json`), exports English `AI_STUDIO_RULES.md` during `export_aistudio_starter.mjs --ds-only` (outside `--dry-run`), documents the 4-step sync workflow in English, and covers every drift scenario with temporary-directory unit tests without mutating `../ORCIA-DS` prior to Epic 1 merge.

## Requirements

- **E01-REQ-13 — Manifest & AI Studio Rules Export:** WHEN `export_aistudio_starter.mjs --ds-only --out <dir>` runs without `--dry-run`, the exporter shall write `<dir>/src/design-system/.sync-manifest.json` (`orciaCommit` plus SHA-256 per mirrored file) and English `<dir>/AI_STUDIO_RULES.md`.
- **E01-REQ-14 — Deterministic Drift Checker CLI:** New `scripts/check_ds_drift.mjs --ds-dir <dir>` (`<= 250` lines, zero external deps) shall exit `0` (`CLEAN`) when mirrored files match manifest and `packages/ui/src/`, exit `1` (`DRIFT_DETECTED`) on tampered/missing/untracked/stale files or pending proposals under `--strict-proposals`, and support `--write-manifest` and `--json`.
- **E01-REQ-15 — Hermetic Temp-Dir Tests & Sync Workflow Doc:** New `scripts/__tests__/check_ds_drift.test.mjs` shall test clean, tampered, stale, `--strict-proposals`, and `--json` cases in temporary directories without mutating `../ORCIA-DS`, and new `docs/design-system/orcia-ds-sync-workflow.md` shall document the 4-step sync workflow in English.

## Invariants & Boundaries

- Binding invariants: `INV-2`, `INV-3`, `INV-5`, `INV-6`.
- Must not change: `../ORCIA-DS` working tree contents while Epic 1 is in development (all writes target temporary directories).
- Planned new files (all `<= 250` lines, English-only): `scripts/check_ds_drift.mjs`, `scripts/aistudio_starter_lib/aiStudioRules.mjs`, `scripts/__tests__/check_ds_drift.test.mjs`, and `docs/design-system/orcia-ds-sync-workflow.md`.
- Updated existing file: `scripts/export_aistudio_starter.mjs` (writes `.sync-manifest.json` and `AI_STUDIO_RULES.md` outside `--dry-run`).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-13 | Run `node scripts/export_aistudio_starter.mjs --ds-only --out /tmp/orcia-ds-smoke` | Writes `.sync-manifest.json` (schema v1, `orciaCommit`, SHA-256 map) and English `AI_STUDIO_RULES.md`; `--dry-run` writes nothing | CLI smoke check |
| E01-REQ-14a | Run drift check on clean temp mirror with `--json` | Exits `0` with `CLEAN` status and empty tamper/stale lists | `node --test` |
| E01-REQ-14b | Tamper mirrored file or modify source without resync | Exits `1` reporting `DRIFT_DETECTED` distinguishing tamper vs stale mirror | `node --test` |
| E01-REQ-14c | Run `--strict-proposals` with a file inside the proposals folder | Exits `1` listing pending proposals | `node --test` |
| E01-REQ-15 | Run `check_markdown_english.py` and `agent_check.py static` | Zero French findings across new files and all static gates pass; `../ORCIA-DS` untouched | Static gate |

Verify: Temp-dir unit tests pass for clean, tampered, stale, `--strict-proposals`, and `--json` cases; temp-dir `--ds-only` export plus drift check exits `0`; English Markdown and static gates pass without mutating `../ORCIA-DS`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/epic-01-ui-foundation-and-shell-chrome.md`
- bridge — `.agents/skills/orcia-ds-bridge/SKILL.md`
- exporter — `scripts/export_aistudio_starter.mjs`
