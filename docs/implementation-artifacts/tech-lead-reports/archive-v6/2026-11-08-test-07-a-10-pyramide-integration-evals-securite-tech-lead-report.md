# 2026-11-08 — TEST-07 to TEST-10: HTTP→PG18 Integration, Evals, Security, Test ↔ Capability Traceability

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-07-a-10-pyramide-tests` (`Cross-Cutting Adjustment` — tests, `Epic 13`, tickets `TEST-07`, `TEST-08`, `TEST-09`, `TEST-10`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`; references tests in `capabilities.yaml` (`tests:` field)
- **Dedicated Branch**: `test/e2e-coverage-plan`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)
- `AD-17` pyramid audit: 2 out of 17 integration files went through HTTP (TEST-07); no `tests/evals` directory (TEST-08); Security/Red-Team layer missing (TEST-09); no test ↔ capability traceability (TEST-10).
- GitNexus impact: none (tests + `infra/scripts/capabilities_registry.py`). No application code modified.

## 2. Implementation Plan
- TEST-07: `tests/integration/test_http_vertical_day0_and_agents_postgres18.py` (`AsyncClient` + `ASGITransport` → `SELECT` PG18).
- TEST-08: `tests/evals/golden/citations.jsonl` + `test_citations_golden_dataset.py` ($0, blocking thresholds).
- TEST-09: `tests/security/test_api_security_baseline.py` (SSRF, unknown identity, RFC 9457, BUG-E2E-04 probe).
- TEST-10: `tests:` / `verification: runtime` field validated by `capabilities_registry.py` (TDD, +3 tests); `site:check` displays coverage.

## 3. Summary of Changes & Results (Post-Implementation)

| Ticket | Result | Status |
| :--- | :--- | :--- |
| TEST-07 | ✅ 5 vertical `AsyncClient(ASGITransport)` → `SELECT` PG18 tests passing: first admin (POST → `SELECT users`, Argon2id, 409 on 2nd call); agent creation; `PUT/GET /api/v1/bootstrap/platform-setup-state` (`platform_settings`, `org_units`, `workspaces`, `llm_model_endpoints`); skills & progressive LLM; `pack-builder`, hot help, preferences, Mode A governance, and Assistant folders (`catalog_items` + `domain_events_outbox`) | `review` — HTTP rework remains for legacy files `test_story_9_*`, `10_*`, `11_*` |
| TEST-08 | ✅ 16 eval tests at `$0` (`citations.jsonl` + `assistant_and_ontology.jsonl`: `0` phantom citations retained, constitutional refusal `FR-4` on human anchor, adaptation to human profiles, `AD-10` orthogonality, `ERR_ONTOLOGY_CONFLICT` detection on `L1` axiom) | `done` |
| TEST-09 | ✅ 21 tests in `tests/security/test_api_security_baseline.py`: SSRF (8 blocked / 3 allowed), unknown persona → 404 problem+json, 422 + `trace_id`, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection of observer `claire` on mutation routes, RBAC anti-escalation (`403 ERR_GRANT_ESCALATION_FORBIDDEN`), `CONFIDENTIAL_RESTRICTED` masking, non-leakage of canary secret (`DEC-SEC-01`), and `BUG-E2E-04` probe | `done` |
| TEST-10 & CAP-ACT-5 | ✅ `tests:` field mandatory on every `live` capability (`54/54` `live` capabilities covered, `0` without test), `capabilitiesCount` / `liveCapabilitiesCount` / `verifiedCapabilitiesCount` statistics exposed in `OrciaShowcaseManifestStats` (`@orcia/ui`) and `pnpm site:check` OK | TEST-10 `done`; CAP-ACT-5 `in-progress` — only 3/57 capabilities in `verification: runtime` |

- Finding: `is_safe_llm_endpoint_url` hard-blocks `*.example.com` (undocumented rule) and does not forbid RFC 1918 private ranges — compliant with `AGENTS.md` rule 4 (metadata only), to be qualified.
- Checks: `pytest tests/security tests/evals` 22 passed; `pytest` HTTP→PG18 integration green; `ruff` + `mypy --strict` green on the registry; `pnpm site:check` OK.
