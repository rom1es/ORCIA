---
id: 5
type: story
title: "E2E Coverage for Source Code RAG URI Authorization and Governed CodeGraph"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-10]
okrs: [OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
context:
  - apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts
  - packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py
  - apps/api/src/orcia_api/routers/workspace_datasources.py
  - apps/api/src/orcia_api/routers/codegraph_mcp.py
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
after: [2]
refined: true
hitl: false
risk: high
---

# E2E Coverage for Source Code RAG URI Authorization and Governed CodeGraph

## Description

Creates `apps/web/e2e/33-source-code-rag-uri-auth-and-codegraph.spec.ts` (`@uj UJ-17, UJ-18` | `@cap CAP-180, CAP-260, CAP-330`) verifying cross-workspace URI authorization boundaries (`403`), deterministic local fixture repository doc+AST indexing sync state, governed CodeGraph/RAG tool execution from My Assistant using the `$0` cassette LLM with verified `[S1]`/`[G1]` citations across cold F5 reload, and promotes `CAP-330` from `verification: docs` (`e2e_remediation_ref`) to `verification: runtime`.

## Requirements

- **REQ-10 (OKR-3) — Source Code RAG, URI Auth & CodeGraph E2E:** `33-source-code-rag-uri-auth-and-codegraph.spec.ts` shall verify cross-workspace URI authorization (`403`), deterministic local doc+AST indexing sync state, governed CodeGraph/RAG Assistant tool call with `$0` cassette LLM and verified `[S1]`/`[G1]` citations across cold F5, and promote `CAP-330` to `verification: runtime`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size, DAG & No-Padding Discipline).
- Use a local deterministic fixture repository and the local `$0` cassette LLM server (`localLlmCassetteServer.ts`) — zero external API calls or paid tokens.
- Keep spec `33` `<= 400` lines.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-10a | Workspace A attaches fixture Git source; Workspace B attempts to query Workspace A's URI | Workspace B rejected with HTTP `403` / unauthorized scope; Workspace A succeeds | Playwright E2E |
| REQ-10b | Trigger doc+AST indexing on local fixture repository | Truthful sync state shown in `/spaces/$wsA/sources` and persisted in PG18 | Playwright E2E + PG18 assertion |
| REQ-10c | Ask My Assistant a code question invoking governed read-only CodeGraph/RAG tool | Returns verified `[S1]`/`[G1]` citations from fixture repo and survives cold F5 reload | Playwright E2E |
| REQ-10d | Promote `CAP-330` in `capabilities.yaml` | `verification: runtime`, `e2e_remediation_ref` removed, spec `33` linked; `capabilities-index.md` & `pnpm site:check` pass | `uj_e2e_coverage.py` + `agent_check.py gate --profile pre-merge` |

Verify: Targeted Playwright run on `33-source-code-rag-uri-auth-and-codegraph.spec.ts`, `.venv/bin/python scripts/generate_capabilities_index.py`, `pnpm site:sync && pnpm site:check`, `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py -q`, and `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` pass.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- related epic — `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/epic-source-code-rag-codegraph.md`
- connectors — `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py`
- api — `apps/api/src/orcia_api/routers/workspace_datasources.py` & `apps/api/src/orcia_api/routers/codegraph_mcp.py`

## Notes

- Link spec `33` in `CAP-180`, `CAP-260`, and `CAP-330` in `capabilities.yaml` so Story 1's header↔YAML parity gate remains green.
