---
date: 2026-12-10
story: "4"
domain: "TLR Archive Split, ORC-01/02 Reconciliation & Showcase Sync (chore)"
summary: "Reconcile ORC-01 and ORC-02 TLR status to done, move 303 pre-v7 TLRs (< 2026-12-05) into tech-lead-reports/archive-v6/, and maintain dual TLR indices merged in sync_site_catalog.py."
status: done
route: dispatch
baseline_commit: "0fe9fa31132397a5f5f6210c05a7cea3981c6967" # pragma: allowlist secret
review_loop_iteration: 0
---

# 4 — TLR Archive Split, ORC-01 and ORC-02 Reconciliation, and Showcase Sync

- **Date**: 2026-12-10
- **Story / Sprint Key**: `4`
- **Capability(ies)**: `REQ-12`, `REQ-13`, `REQ-14`
- **Author / Context**: Reconcile ORC-01 and ORC-02 TLR status to done, move 303 pre-v7 TLRs (< 2026-12-05) into tech-lead-reports/archive-v6/, and maintain dual TLR indices merged in sync_site_catalog.py. | Risk: Standard (`medium`)
- **Associated Commits**: `008b3b68`, `895aa011`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-12, REQ-13, REQ-14, OKR-1, OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** `303` pre-v7 Tech Lead Reports (`date < 2026-12-05`) still live in flat `docs/implementation-artifacts/tech-lead-reports/` alongside `16` active v7.2+ reports; `ORC-01` and `ORC-02` TLR frontmatter still record `status: built`; and `generate_tlr_index.py`, `check_implementation_docs.py`, and `sync_site_catalog.py` assume a single flat `README.md`.

**Approach:** Execute in two bounded lots: Lot 1 reconciles `ORC-01`/`ORC-02` frontmatter (`status: done`), moves the `303` pre-v7 TLRs via `git mv` into `tech-lead-reports/archive-v6/`, and adds `tech-lead-reports/archive-v6/` exclusions to `.rgignore` and `_bmad/custom/eng-guardrails.toml`; Lot 2 adds automatic dual-index generation/verification (`README.md` + `archive-v6/README.md`), merges both indices in `sync_site_catalog.py`, extends canonical unit tests, and syncs `/showcase`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History via `git mv`), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene); preserve `render_tlr_index()` flat non-recursive directory contract and Process 6 archive exclusion (`_help_orcia_docs_workflow.py`); keep `.pre-commit-config.yaml` working with zero flag changes; keep edited Python files `<= 400` L and `diff-cover >= 80%`.

**Never:** Edit historical content inside the `303` archived TLRs, `scripts/tlr_index_legacy.json`, `prd-ORCIA-2026-10-24/`, or `ux-ORCIA-2026-10-24/`; modify non-target TLR statuses (`Story 1`/`Story 2` of this epic stay untouched unless requested); full-read `tech-lead-reports/README.md` or `archive-v6/` (`R-READ-02`); push to remote.

### 1.3 Acceptance Criteria
- REQ-12: WHEN inspecting `ORC-01` and `ORC-02` TLR frontmatter, both files shall record `status: done`.
- REQ-13: WHEN `generate_tlr_index.py` and `check_implementation_docs.py` run after moving `303` pre-v7 TLRs (`< 2026-12-05`) into `archive-v6/`, `README.md` shall index `16+` active v7.2+ TLRs, `archive-v6/README.md` shall index `303` archived TLRs, `render_tlr_index()` shall remain non-recursive, and `.pre-commit-config.yaml` hook shall exit `0`.
- REQ-14: WHEN `pnpm site:sync` and `pnpm site:check` run, `sync_site_catalog.py` shall merge active and archive indices with `techLeadReportsCount >= 316` and exit `0`.
- INV-1 / OKR-1: WHEN `agent_check.py static`, `agent_check.py full`, `gate --profile pre-merge`, `tickets.py status`, and `tickets.py trace` run, all checks shall exit `0` with `tech-lead-reports/archive-v6/` excluded from `agent_search.py` and `diff_excludes`.

- **Ticket `verify`**: ORC-01 and ORC-02 TLRs show status done, active README.md holds 13+ v7.2+ TLRs, archive-v6/README.md holds 303 pre-v7 TLRs, and check_implementation_docs.py, agent_check.py static, and pnpm site:check (316 reports) exit 0.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-12 | `ORC-01`/`ORC-02` status reconciliation | `2026-12-06-story-1-orc-01-...md` & `2026-12-06-story-2-orc-02-...md` frontmatter | Both record `status: done` on line 6; rest of content unchanged | Non-`done` status fails unit/doc check |
| REQ-13 | Pre-v7 TLR split & flat `render_tlr_index()` | `303` TLRs (`< 2026-12-05`) in `archive-v6/`, `16+` active (`>= 2026-12-05`) in root | `render_tlr_index(root)` stays flat; `run()` generates/checks both `README.md` and `archive-v6/README.md` with legacy JSON metadata | Missing/stale active or archive `README.md` returns exit `1` |
| REQ-13 | Dual-dir validation in `check_implementation_docs.py` | Active reports + `archive-v6/` reports (valid vs malformed filename/section) | Validates both directories and both indices; skips `README.md` and `_*` annexes | Malformed archive file or index drift returns exit `1` citing `archive-v6/` |
| REQ-14 | Showcase dual-index merge | Active `README.md` + `archive-v6/README.md` (and absent archive fallback) | `load_all_tech_lead_reports()` merges & deduplicates by `reportFile` sorted by `(date, reportFile)`; `techLeadReportsCount >= 316` | Missing/stale manifest or index fails `site:check` cleanly with exit `1` |
| OKR-1 / INV-1 | Cold TLR archive search/scope isolation | `.rgignore` + `eng-guardrails.toml` include `tech-lead-reports/archive-v6/` | `agent_search.py`, `preflight_story_scope.py`, and `scout_pack.py` exclude `tech-lead-reports/archive-v6/` | Unexcluded archive hit fails `test_agent_search.py` |

- `scripts/tlr_index_legacy.json` keys entries by bare filename (`path.name`), so passing `legacy_path` to `archive-v6/` preserves 100% of legacy v6 metadata with zero edits to `tlr_index_legacy.json`.
- **T-D3 Review Tier:** Because Story 4 is the final story of `epic-bmad-v6-to-v7-artifacts-cleanup`, Step 4 upgrades review to `thorough` (`arch-orcia` [`pro`] + `edge-case-hunter` [`flash`] + `verification-gap` [`flash`]).
- `packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py` stays untouched (`tl_reports_dir.glob("*-tech-lead-report.md")` naturally excludes `archive-v6/` while keeping `tech_lead_reports_count > 0` on active v7.2+ reports).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/test_generate_tlr_index.py`, `tests/unit/test_site_catalog_sync.py`, `tests/unit/tooling/test_agent_search.py` | Covers dual-index generation/drift, `check_docs` archive validation, `load_all_tech_lead_reports()` merge/dedup/fallback, `>= 316` showcase parity, `ORC-01`/`ORC-02` `status: done`, and `.rgignore` archive exclusion (`diff-cover >= 80%`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime logic changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic tooling and showcase catalog scripts only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI route or component behavior changed. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `.rgignore` | Modified | `+1 / -0` |
| `_bmad/custom/eng-guardrails.toml` | Modified | `+1 / -0` |
| `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/deferred-work.md` | Created | `+3 / -0` |
| `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/tickets/story-tlr-archive-split-orc-01-and-orc-02-reconciliation-and-showc-plan.md` | Created | `+127 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-1-orc-01-fail-closed-blind-diff-shared-path-normalizer-agent-searc-tech-lead-report.md` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-2-orc-02-bmad-v7-stateless-fixer-precedence-reviewer-guardrails-r-tech-lead-report.md` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | `+0 / -303` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/1-1-amor\303\247age-du-monorepo-hybride-coquille-ui-direction-c-7-modul-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/1-2-authentification-hybride-bi-mode-oidc-locale-arbre-hi\303\251rarchi-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/1-3-catalogue-f\303\251d\303\251r\303\251-multi-sources-n-git-n-jira-n-confluence-db-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/1-4-ex\303\251cution-passthrough-service-principal-permission-broker-ia-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/1-5-workflows-syst\303\250me-d-amor\303\247age-gouvern\303\251-jour-0-onboarding-auto-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/10-1-gouvernance-personnalisation-4-niveaux-mon-assistant-mode-a-m-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/10-2-garantie-de-latence-ttft-1-2s-cache-redis-prompt-assembl\303\251-3-v-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/10-3-citation-d\303\251terministe-v\303\251rification-sources-s1-g1-o1-filtrage-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/10-4-dossiers-th\303\251matiques-continuit\303\251-m\303\251moire-couche-5-partage-verr-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/11-1-refonte-mes-espaces-5-sous-onglets-cascade-localisation-artef-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/11-2-cycle-de-vie-glossaire-r\303\250gles-m\303\251tiers-\303\240-valider-extraction-2-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/11-3-d\303\251claration-services-mcp-agents-distants-a2a-banc-de-test-\303\240-c-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/11-4-pack-m\303\251tier-syst\303\250me-orcia-pack-builder-processus-1-\303\240-4-what-i-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/11-5-processus-5-generate-and-attach-help-validateur-validate_help-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/12-1-bascule-apps-web-shell-4-zones-direction-c-8-entrees-cockpit-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/12-2-montage-ecran-mon-assistant-tout-en-un-apps-web-epic-10-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/12-3-montage-mes-espaces-5-onglets-adn-starlark-mcp-pack-builder-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/12-4-epuration-ux-zero-donnee-fictive-modale-admin-jour-0-grisage-et-purge-nfr-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/16-1-quatre-primitives-exploration-chirurgicale-et-ports-hexagonaux-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/16-2-moteur-reflexif-non-deterministe-asyncio-sse-et-suspend-resume-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/16-3-double-mode-processus-objectif-vs-jalons-dispatcher-et-packs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/16-4-trace-execution-ui-et-inspecteur-chirurgical-lignes-bout-en-bout-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/17-1-coquille-ui-direction-c-reset-boutons-icones-svg-filaires-et-5-onglets-configuration-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/17-2-organigramme-hierarchique-indente-modales-edition-membres-et-facturation-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/17-3-annuaire-comptes-matrice-roles-delegues-secops-et-suppression-secrets-exposes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/17-4-connecteurs-sso-socle-compte-utilisateur-passthrough-et-repli-referent-rag-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/17-5-refonte-hub-modeles-ia-table-sante-modale-secrets-aes256-et-drainage-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/18-1-deport-sources-espaces-url-wsid-filtres-multi-nature-et-modale-rattachement-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/18-2-moteur-fraicheur-webhooks-outbox-sha256-sonde-24h-et-gouvernance-gitnexus-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/18-3-contrat-outils-normalise-codegraph-mcp-lecture-seule-et-rayon-impact-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/18-4-infrastructure-docker-compose-gitnexus-mcp-volume-dedie-et-registre-capacites-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-1-modale-ui-champs-vides-placeholders-fournisseurs-et-suppression-puces-en-dur-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-2-decouverte-dynamique-modeles-0-token-combobox-filtrable-et-saisie-libre-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-3-test-connexion-reel-chat-max-tokens-1-embedding-dim-1024-latence-reelle-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-4-suppression-noms-modeles-en-dur-backend-tier-mappings-vides-et-amorcage-jour-0-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-5-usage-embedding-hub-port-hexagonal-embedding-port-et-adaptateurs-httpx-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-6-migration-alembic-suppression-hachage-sha256-prod-et-blocage-sans-modele-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/19-7-reindexation-bloquante-idempotente-suivi-progression-et-verrouillage-assistant-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/2-1-mod\303\251lisation-relationnelle-graphe-de-l-ontologie-\303\240-4-niveaux-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/2-2-extraction-ontologique-temps-r\303\251el-isol\303\251e-par-branche-l4-simu-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/2-3-indexation-diff\303\251renci\303\251e-incr\303\251mentale-multi-sources-n-conflue-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2-4-graphe-tripartite-multi-sources-confluence-1-n-jira-1-n-git-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/20-1-menu-mon-organisation-delegation-bu-team-lead-invitation-iam-et-audit-scope-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/20-2-menu-glossaire-persistance-ontologie-pg18-role-ontology-lead-et-promotions-l4-l1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/20-3-suppression-login-top-right-popup-compte-utilisateur-bas-gauche-et-modale-parametres-pg18-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/20-4-page-profil-utilisateur-kpis-tokens-series-populaires-et-telemetrie-assistant-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-04-audit-et-cablage-vertical-epics-1-a-7-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-04-audit-et-factorisation-popups-rgaa-echap-annuler-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-04-cablage-vertical-persistance-epics-8-a-12-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-04-persistance-admin-jour0-et-reinit-bdd-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-audit-et-purge-integrale-donnees-fictives-et-mocks-hors-tests-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-audit-global-inputs-secrets-et-parade-anti-lastpass-hors-login-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-audit-separation-design-system-look-and-feel-logique-et-contenus-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-audit-textes-ux-ui-zero-jargon-et-aide-contextuelle-icone-i-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-cablage-reel-llm-envoyer-a-mon-assistant-et-feedback-ui-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-dialogue-sally-winston-correction-ecran-habilitations-iam-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-gestion-creation-et-execution-agents-et-competences-skills-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-journal-activite-menu-dedie-auteurs-horodatage-et-filtres-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-modeles-ia-authentification-test-connexion-et-scroll-independant-aide-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-reecriture-readme-clair-public-it-sans-jargon-interne-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-refonte-atelier-processus-clair-aide-contextuelle-et-menu-processus-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-renommage-icone-documentation-et-message-export-html-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-simplification-ecran-packs-metiers-catalogue-backend-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-site-presentation-orcia-3-piliers-human-led-anti-hallucination-et-sync-auto-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-unification-activation-unique-packs-metiers-sally-winston-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-05-unification-ux-onglets-bleu-intense-actif-bleu-pale-inactif-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-06-audit-global-zero-bouton-muet-cablage-callbacks-et-garde-fous-ci-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-06-centre-notifications-equipes-org-et-boutons-grises-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-06-documentation-faq-lien-workspace-org-unit-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-06-rattachement-equipe-facturation-espaces-prives-et-selecteur-contexte-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-06-refonte-assistant-minimaliste-routage-llm-et-sauvegarde-conversations-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-06-streaming-assistant-bouton-stop-et-sous-fenetre-reflexion-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-assistant-bulle-droite-actions-autosave-autocomplete-et-citations-rag-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-assistant-dossiers-notes-reglages-et-contexte-multi-tours-llm-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-assistant-icones-seules-sources-reelles-reflexion-minimaliste-et-pieces-jointes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-assistant-reflexion-progressive-par-etape-collapse-et-flux-unifie-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-correction-triplon-reponse-markdown-et-boutons-redondants-assistant-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-processus-generation-documentation-orcia-pack-builder-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-refactorisation-agnostique-async-llm-ontologie-et-vrai-streaming-sse-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-refonte-menu-mes-agents-visibilite-packs-et-pont-assistant-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-07-refonte-mes-espaces-et-integration-glossaire-ontologie-option-a-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-bugs-p1-e2e-et-socle-radix-ui-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-cap-act-1-a-4-gouvernance-registre-capacites-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-centralisation-icones-ui-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-coherence-sprint-status-et-bugs-p0-e2e-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-distinction-equipes-espaces-et-sync-sql-org-units-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-documentation-strategie-tests-et-gouvernance-anti-dette-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-epics-14-15-process-studio-v2-et-packs-declaratifs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-integration-gemini-argon-configuration-et-assistant-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-refonte-complete-ecran-agents-skills-et-mcp-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-refonte-creation-configuration-agent-6-blocs-gouvernes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-refonte-ux-mes-processus-et-studio-metier-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-registre-capacites-fonctionnelles-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-01-socle-e2e-bi-serveur-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-01b-workflow-ci-e2e-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-02-reparation-shell-spec-e2e-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-03-centralisation-garde-jsdom-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-04-e2e-p0-specs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-05-e2e-p1-specs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-06-e2e-p2-specs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-08-test-07-a-10-pyramide-integration-evals-securite-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-14-suppression-org-unit-garde-pg-et-modale-dependances-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-adr-journalisation-puits-de-logs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-anti-lastpass-matrice-roles-modale-sync-secops-et-hierarchie-bu-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-correction-blocage-chargement-session-port-3100-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-correction-erreur-mot-de-passe-actuel-et-repli-ui-post-modification-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-correction-erreur-ouverture-login-session-anonyme-et-gardes-e2e-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-epic-19-correctifs-revue-architecture-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-epic-19-hub-modeles-ia-et-embeddings-semantiques-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-epic-19-non-regression-tests-et-couverture-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-epuration-annuaire-iam-equipes-foncees-et-co-responsables-bu-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-modale-jour0-jeton-admin-alertes-unifiees-et-espacement-2fa-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-politique-authentification-exclusive-2fa-et-isolation-locale-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-15-resilience-auth-pg18-miss-ram-uvicorn-reload-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-16-cadrage-delegation-hierarchique-bu-equipe-et-invitation-comptes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-16-epic-6-analyse-architecture-et-ux-winston-sally-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-17-epic-6-correctifs-revue-architecture-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-17-epic-7-correctifs-revue-architecture-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-17-epic-7-rebasage-sans-agent-codeur-et-action-item-incident-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-17-fusion-branches-epics-6-7-16-et-harmonisation-main-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-18-epic-20-validate-fixes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-18-rca-epic-21-enrichissement-22-8-et-story-22-8a-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-20-audit-i18n-chaines-codees-en-dur-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-21-audit-harnais-assistant-et-plan-remediation-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-23-ai-model-edit-api-key-and-fr-en-locale-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-23-gemini-interactions-api-et-fallback-secours-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-27-action-item-32-1-unguarded-routes-hardening-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-27-agent-token-diet-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-27-e2e-campaign-debris-cleanup-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-27-sprint-status-archive-and-capabilities-index-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-28-action-item-32-2-legacy-pg18-integration-fixes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-28-action-item-32-3-gates-e2e-and-prehydration-fix-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-28-wave0-lot1-confidentiality-scrub-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-28-wave0-lot2-privacy-pii-tool-calling-and-32-4-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-29-epic-33-wave1-architecture-and-blueprint-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-29-story-33-1-contextual-shell-and-space-routes-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-29-story-33-2a-soft-pack-activation-and-space-views-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-11-29-story-33-2b-scoped-agents-processes-admin-rbac-and-relocations-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-1-ci-tooling-vitest-coverage-tier1-floors-mobile-m2-and-minio-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-2a-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-2b-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-2c-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-2d-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-3a-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-3b1-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-3b2-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-3c-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-3d-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4a-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4b-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4c-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4d-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4e-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4f-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4g-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4h-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-4i-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-6a1-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-6a2-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-01-story-34-6b-wave1-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-02-story-33-3-assistant-full-canvas-history-drawer-citations-and-capability-pill-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-02-story-33-4-cockpit-decision-hub-cross-role-prereq-and-activity-feed-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-02-story-33-5-e2e-rgaa-governance-sync-and-legacy-shim-retirement-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-03-story-34-5a-playwright-e2e-deduplication-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-03-story-34-5b-ui-test-splits-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-03-story-34-6c-llm-safety-tier1-coverage-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-03-story-34-7-perf-isolation-and-hot-path-sql-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-04-fix-false-security-gates-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-04-fix-test-hermeticity-defects-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/2026-12-04-runtime-hardening-governance-reconciliation-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-1-classification-capacites-kind-uj-et-tables-pg18-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-2-referentiel-user-journeys-uj1-uj20-prd-et-experience-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-3-decoupage-site-sync-et-verrou-ci-uj-e2e-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-4-harnais-playwright-assertions-pg18-et-screenshots-finaux-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-5-e2e-lot-a-auth-org-iam-profil-modeles-ia-et-broker-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-6-e2e-lot-b-sources-codegraph-dna-ontologie-catalogue-packs-wizards-mcp-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-7-e2e-lot-c-orchestration-vsm-finops-citations-et-showcase-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-8-campagne-e2e-captures-bilan-et-analyse-croisee-sally-winston-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/21-9-rapports-tech-lead-echecs-et-initialisation-epic-22-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-1-socle-identite-uuid-workspaces-permissions-admin-et-fin-bypass-pg-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-2-portals-orciadialog-tailwind-purge-display-none-decouplage-routes-et-contrats-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-3-persistance-pg18-assistant-notifications-sse-et-permission-broker-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-4-persistance-pg18-orchestration-gates-et-garde-kill-switch-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-5-persistance-pg18-packs-declaratifs-et-wizards-durables-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-6-coquille-direction-c-8-entrees-mobile-companion-aide-dynamique-et-cockpit-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-7-finitions-ux-ui-erreurs-rfc9457-grilles-devise-euro-et-purge-jargon-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-8-gardes-ci-anti-regression-campagne-e2e-110-vert-et-62-capacites-runtime-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-8a-assainissement-fail-closed-vitest-composition-root-sans-override-et-ci-complete-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/22-9-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-1-reset-jour0-e2e-truncate-cascade-connector-schemes-et-redis-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-2-transport-sse-authentifie-createrequestsse-smoke-00-et-diagnostic-401-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-3-zone-4-aide-contextuelle-fidele-a-la-route-et-4-blocs-design-md-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-4-unification-accostage-x-sur-6-fin-fantomes-jour0-et-modale-admin-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-5-sobriete-cockpit-topbar-sans-doublon-assistant-et-login-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-6-campagne-e2e-integrale-mobile-companion-audit-et-62-capacites-runtime-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-7-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/25-1-espace-personnel-auto-pg18-accostage-unifie-et-degrisage-processus-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/25-2-coquille-9-entrees-mon-organisation-administration-topbar-orcia-et-selecteur-espace-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/25-3-sobriete-cockpit-jour0-purge-run-demo-ram-et-retrait-blocs-attente-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/25-4-hub-modeles-ia-suppression-fiable-spinner-unifie-erreur-locale-et-masquage-reindexation-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/25-5-decouplage-assistant-sans-modele-semantique-blocage-sources-rag-et-cloture-epic-25-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-0-adr-unified-turn-engine-sse-v2-and-ssrf-policy-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-1-immediate-security-hardening-scope-observer-and-ssrf-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-10-golden-evals-red-team-multi-worker-and-epic-26-closure-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-2-core-llm-streaming-extraction-and-unified-prompt-builder-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-3-turn-reliability-redis-registry-async-loop-and-rate-limit-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-4a-redis-thread-locks-outbox-hub-invalidation-and-alembic-ddl-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-4b-pg18-persistence-mode-a-governance-feedback-and-folders-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-5-real-context-ontology-hybrid-rag-blackboard-and-context-budget-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-6a-llm-streaming-port-tool-calls-and-loop-budgets-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-6b-governed-assistant-tool-router-broker-v5-anchors-and-audit-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-7-unified-turn-engine-convergence-direct-cutover-and-citations-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-8-continue-in-process-dbos-pg18-and-human-anchors-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/26-9-ui-and-sdk-wiring-mode-a-citations-history-and-deepen-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-1-deterministic-i18n-ci-guardrails-and-client-error-code-foundation-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-2-category-a-client-error-codes-bridges-stores-and-rfc9457-banner-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-3-category-c-shell-contextual-help-notifications-routes-and-wizards-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-4-category-c-cockpit-assistant-workspaces-gates-catalog-and-admin-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-5-category-c-process-studio-v2-vsm-execution-and-bilingual-catalog-data-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-6-category-c-orcia-ui-design-system-primitives-typed-label-props-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-7-categories-b-and-d-bilingual-rfc9457-backend-catalogs-prompts-and-seeds-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/27-8-zero-baseline-lock-bilingual-e2e-verification-and-epic-27-closure-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/28-1-single-workspace-header-sidebar-scope-sync-and-zero-uuid-leak-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/28-2-canonical-five-tab-container-deduplication-and-tab1-sobriety-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/28-3-scoped-pg18-sources-deliverables-and-members-tabs-consolidation-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/28-4-tab4-glossary-dna-starlark-encapsulation-and-e2e-lock-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-1-multi-workspace-scope-resolution-processes-404-finops-403-and-error-empty-guard-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-2-scoped-workspace-patch-confidential-isolation-rollback-and-single-banner-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-3-assistant-prompt-sanitization-speed-tier-alignment-and-rbac-notices-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-4-canonical-page-header-tab-strip-data-card-and-visual-grammar-tokens-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-5-header-layout-convergence-assistant-processes-agents-and-finops-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-6-header-layout-convergence-workspaces-organization-help-and-secondary-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/29-7-icon-purge-copy-hygiene-contextual-help-ci-guard-and-epic-29-closure-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-1-workflow-as-code-yaml-json-gabarits-d-artefact-multi-audienc-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2-moteur-d-orchestration-durable-checkpoints-immuables-du-blac-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2a-phase-a-socle-du-monolithe-modulaire-packages-orcia-kernel-w-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2b-phase-b-persistance-r\303\251elle-sqlalchemy-2-1-asyncio-asyncpg-in-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2c-phase-c-bus-d-\303\251v\303\251nements-de-domaine-table-outbox-transaction-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2d-phase-d-migration-frontend-spa-pure-vite-6-tanstack-router-v-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2e-s\303\251paration-core-et-pack-sdlc-orcia-pack-sdlc-interface-de-co-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2f-ex\303\251cution-r\303\251elle-des-\303\251tapes-orcia-step_executors-taxonomie-d-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-2s-spike-dbos-transact-sur-postgresql-18-timebox-2-3-jours-vali-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/3-3-agent-assistant-dag-5-n\305\223uds-type-n8n-assistantharness-5-couc-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-4-ancrages-humains-obligatoires-human-led-anchor-card-arbitrag-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/3-5-challenge-amont-inter-steps-avec-simulation-d-impact-what-if-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/30-1-assistant-settings-explicit-save-dirty-guard-and-empty-instructions-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/30-2-assistant-conversational-prompt-cleanup-and-empty-evidence-guard-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/30-3-processes-real-pg18-pending-runs-live-llm-and-coalesced-trace-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/30-4-processes-tabbed-hub-and-focus-review-action-artifact-reasoning-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/30-5-agents-pg18-mcp-sync-clean-modal-save-and-draft-active-lifecycle-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/30-6-epic-30-anti-regression-audits-bilingual-e2e-and-closure-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-1-pack-bundles-v2-ddl-and-native-apm-codec-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-2-transactional-pack-import-day0-seed-and-purge-disk-ts-hardcoding-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-3-qualified-pack-namespacing-and-flat-workspace-pack-ontology-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-4-workspace-pack-activation-slot-bindings-422-guard-and-run-lock-pinning-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-5-pack-composer-anti-hostage-unlink-closure-gate-and-scrubbed-zip-export-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-6-direction-c-bilingual-pack-registry-composer-slot-drawer-and-autocomplete-ui-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/31-7-epic-31-red-team-security-roundtrip-e2e-help-sync-and-closure-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/32-1-token-first-agent-check-runner-receipts-and-suite-quick-wins-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/32-2-agent-protocol-small-context-fixer-and-rules-diet-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/32-3-combined-coverage-diff-cover-shared-pg18-infra-and-ratchet-lint-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/32-4-repo-wide-test-pyramid-pruning-with-coverage-safety-gate-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/32-5-strict-anti-bloat-lint-openapi-vitest-mocks-and-survivor-split-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/4-1-sandbox-d\303\251terministe-isol\303\251e-hors-processus-palier-1-wasmtime-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/4-1a-phase-e-sandbox-bimodale-palier-2-hors-processus-conteneur-i-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/4-2-gates-agentiques-avec-orthogonalit\303\251-des-mod\303\250les-pseudonymisa-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/4-3-gates-humaines-adaptatives-briefing-de-revue-4-blocs-review-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/4-4-actions-transitions-de-workflows-jira-multi-projets-staged-a-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/5-1-centre-de-notifications-unifi\303\251-individuel-\303\251quipe-prise-en-ch-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/5-2-supervision-multi-runs-dynamique-1-s-s\303\251lecteur-de-p\303\251rim\303\250tre-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/5-3-exp\303\251rience-responsive-\303\240-3-breakpoints-interface-mobile-compa-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/5-4-coquille-globale-direction-c-enrichie-mire-login-bi-mode-mode-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/6-1-registre-de-provenance-auditable-immuable-audit_ledger-appen-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/6-2-comptabilit\303\251-finops-compl\303\250te-co\303\273t-de-setup-co\303\273t-de-run-vs-tt-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/6-3-tableau-de-bord-ex\303\251cutif-d-impact-cognitif-anti-rubber-stamp-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/6-4-t\303\251l\303\251m\303\251trie-finops-multi-m\303\251triques-mcp-agents-distants-remoteu-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/7-0a-socle-de-journalisation-unifie-12-factor-json-stdout-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/7-0b-puits-de-logs-parametrable-logsinkqueryport-traces-otel-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/7-0c-conformite-deploiement-openshift-et-clusterlogforwarder-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/7-1-contrat-d-autonomie-sign\303\251-identit\303\251-service-principal-scop\303\251e-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/7-2-d\303\251clencheurs-\303\251v\303\251nementiels-idempotents-webhook-log-sink-aler-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/7-4-supervision-ux-des-runs-autonomes-autonomousexecutionbadge-u-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/8-1-modele-habilitations-rbac-abac-actions-hierarchie-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/8-2-abstraction-llm-tiers-routage-auto-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/8-3-coquille-settings-tanstack-router-permission-guards-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/8-4-hub-connecteurs-et-gestion-des-secrets-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/8-5-studio-workflows-et-registre-des-packs-tech-lead-report.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/8-6-parcours-initialisation-wizards-durables-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/9-1-coquille-4-zones-direction-c-8-menus-non-num\303\251rot\303\251s-cockpit-\303\251p-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/9-2-parcours-d-accostage-progressif-jour-0-accostage-1-6-protecti-tech-lead-report.md` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/9-3-recherche-f\303\251d\303\251r\303\251e-contextuelle-cmd-k-\303\240-2-vitesses-zero-layout-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/9-4-menu-d\303\251roulant-login-useraccountdropdown-modale-usersettingsm-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `"docs/implementation-artifacts/tech-lead-reports/archive-v6/9-5-syst\303\250me-d-aide-contextuelle-hybride-helparticle-catalog_items-tech-lead-report.md"` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md` | Created | `+311 / -0` |
| `infra/scripts/sync_site_catalog.py` | Modified | `+27 / -2` |
| `scripts/check_implementation_docs.py` | Modified | `+48 / -28` |
| `scripts/generate_tlr_index.py` | Modified | `+45 / -13` |
| `tests/unit/test_site_catalog_sync.py` | Modified | `+94 / -2` |
| `tests/unit/tooling/test_agent_search.py` | Modified | `+14 / -14` |
| `tests/unit/tooling/test_generate_tlr_index.py` | Modified | `+109 / -1` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/unit/test_site_catalog_sync.py          |  96 +++++++++++++++++++++-
 tests/unit/tooling/test_agent_search.py       |  28 +++----
 tests/unit/tooling/test_generate_tlr_index.py | 110 +++++++++++++++++++++++++-
 3 files changed, 217 insertions(+), 17 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.85 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/mypy --strict apps/api apps/worker packages/orci…` |
| `lint-tests` | `PASS` | 0 | 10.06 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 17.34 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m pytest tests/unit/test_i18n_backend_ca…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 6.63 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m pytest tests/unit/test_integration_no_…` |
| `lint-imports` | `PASS` | 0 | 0.73 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_spine.py --workspace docs/ar…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.27 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/generate_test_fixture_index.py --…` |
| `openapi-check` | `PASS` | 0 | 18.16 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/generate_vitest_openapi_mocks.py…` |
| `coverage-gate` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/agent_check_lib/coverage_gate.py…` |
| `diff-cover` | `PASS` | 0 | 0.57 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m diff_cover.diff_cover_tool /home/romai…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `16,028,095` / `4,376,589` |
| Weighted Cost / Pro Share | `3,481,526.40` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `92.9%` / `7.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `2783a586-627e-4820-a5e1-390338425bbb, 349a6228-1cc3-42b0-a12d-a51f0541b9ec, 4cc4f688-4caa-4c43-aa13-915af956c278, 9b6352d3-9135-4d21-9721-5…` |
| Always-On Rule Bytes | `AGENTS.md=3736 B`, `always-on=3747 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 62 | 7,817,991 | 94.4% | 31,931 | 1,305,973.10 | 37.5% |
| `gemini-4-hydrogen-tiered-high` | 77 | 5,289,601 | 92.7% | 81,410 | 1,201,839.90 | 34.5% |
| `gemini-4-hydrogen-tiered-xhigh` | 17 | 1,303,515 | 90.4% | 27,022 | 350,944.90 | 10.1% |
| `gemini-4-neon-high` | 17 | 1,616,988 | 88.1% | 20,256 | 622,768.50 | 17.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 29 | 3,435,257 |
| `other_tool` | 17 | 1,923,619 |
| `read_docs` | 8 | 540,921 |
| `read_src` | 41 | 2,631,698 |
| `read_test` | 13 | 719,915 |
| `run_test_or_check` | 30 | 3,271,050 |
| `shell_explore` | 24 | 2,562,585 |
| `write_docs` | 4 | 414,364 |
| `write_src` | 2 | 143,062 |
| `write_test` | 5 | 385,624 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
- **2026-12-10:** Updated local gitignored `.secrets.baseline` for 1 audited historical `Secret Keyword` mention inside an immutable moved v6 TLR (`docs/implementation-artifacts/tech-lead-reports/archive-v6/17-3-annuaire-comptes-matrice-roles-delegues-secops-et-suppression-secrets-exposes-tech-lead-report.md:50`) so `detect-secrets` and `agent_check.py static` pass (`12/12`) without modifying archived TLR content.
- **Review Triage Log**:
- **Pass 1 (`thorough`: `edge-case-hunter` [flash, blind], `verification-gap` [flash], `arch-orcia` [pro])**:
  - `edge-case-hunter`: `[]` (no findings).
  - `verification-gap`: `No verification gaps found.`
  - `low` (`defer`, `arch-orcia`): `scripts/agent_check_lib/static_gates.py:173-190` & `.pre-commit-config.yaml:13-18` — gitignored symlinked `.secrets.baseline` dependency on moved immutable v6 TLR (`archive-v6/17-3-annuaire-comptes-matrice-roles-delegues-secops-et-suppression-secrets-exposes-tech-lead-report.md:50`). Verified real for non-symlinked clones running `pre-commit` on the rename commit; local `agent_check.py static` passes (`12/12`) after updating `.secrets.baseline`, and `.pre-commit-config.yaml` remains unchanged per story boundary (`deferred-work.md` updated).
