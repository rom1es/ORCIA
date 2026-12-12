---
story: story-capabilities-registry-index-and-site-sync
epic: epic-markdown-english-translation
covers: [REQ-06]
invariants: [INV-2, INV-3, INV-4, INV-5]
---

# Plan — Story 4: Capabilities Registry Index and Site Sync

## Scope
- Translate all French prose in `docs/product/capabilities.yaml` in-place (line-preserving, without `yaml.dump`):
  - Header comments, 16 section banner comments, `proposed_fr` (`FR-31..FR-36`), `coverage_exemptions` reasons, 65 capability `title:` values (`CAP-260` already English), 6 French `notes:` entries, and 3 `e2e_exempt_reason:` entries.
- Preserve all structural/contract fields verbatim (`id`, `fr`, `origin`, `origin_ref`, `status`, `verification`, `verified_at`, `kind`, `uj`, `db_tables`, `read_only_surface`, `surfaces`, `tests`).
- Deterministically regenerate `docs/product/capabilities-index.md` via `scripts/generate_capabilities_index.py` and showcase outputs (`orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html`) via `pnpm site:sync`.

## Guardrails
- Never hand-edit generated files or `docs/implementation-artifacts/tech-lead-reports/README.md` (`[R-CORE-11]`, `INV-3`).
- Never modify `infra/scripts/capabilities_registry.py` or `help/fr/` i18n assets (`INV-1`).

## Verification
- Structural diff check confirming valid YAML, 66 capabilities in order, and 100% invariance of non-prose fields.
- `.venv/bin/python scripts/check_markdown_english.py --strict --path docs/product` -> `0` hits.
- `pnpm site:check` -> exits `0` (`66/66`, `E2E: 63/63`, `UJ: 20/20`).
- `.venv/bin/pytest tests/unit/test_capabilities_registry.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_uj_prd_experience_consistency.py tests/unit/tooling/test_generate_capabilities_index.py` -> all pass.
- `.venv/bin/python scripts/lint_spine.py` -> exits `0`.
