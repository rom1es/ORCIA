# Tech Lead Report — Renaming the Documentation Icon ("Documentation") & Simplifying the HTML Export Message (`docs/site-catalog/index.html`)

- **Identifier** : `2026-11-05-renommage-icone-documentation-et-message-export-html-tech-lead-report`
- **Date** : `2026-11-05`
- **Author** : Tech Lead / Senior Dev (Antigravity)
- **Scope** : `packages/ui` (`OrciaProductShowcaseSiteView.tsx`), `apps/web` (`ShellContainer.tsx`, `features/ontology/index.tsx`), `infra/scripts/sync_site_catalog.py`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Stated Need
1. **Short label for the documentation icon / button** : The ORCIA documentation entry / button (`open-orcia-showcase-site-btn` in the left sidebar and on the `/help` screen) must be named **`Documentation`** only (instead of `"Site de Présentation ORCIA (Vision, Fonctionnalités & Architecture)"`). <!-- markdown-english-ignore -->
2. **Simplified standalone HTML opening message** : In the export banner (`showcase-standalone-export-banner` in `OrciaProductShowcaseSiteView.tsx`), state **`open \`docs/site-catalog/index.html\` directly.`** (FR: **`ouvrez directement \`docs/site-catalog/index.html\`.`**) rather than `"ouvrez directement \`docs/site-catalog/index.html\` ou \`dist/orcia-site/index.html\` dans n'importe quel navigateur (zéro serveur requis, synchronisé via \`pnpm site:sync\`)."`. <!-- markdown-english-ignore -->

### 1.2 GitNexus Impact Analysis (`repo: /home/romain/Documents/Projects/ORCIA`)
- `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`) : upstream impact `LOW` (called only by `ShellContainer`). Contains the sidebar button `open-orcia-showcase-site-btn` (lines 282-308).
- `OntologyFeaturePanel` (`apps/web/src/features/ontology/index.tsx`) : upstream impact `LOW` (mounted on `/ontology` and `/help`). Contains the button `open-orcia-showcase-site-btn` (lines 74-83).
- `OrciaProductShowcaseSiteView` (`packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx`) : called only by `ShowcaseRouteView` (`apps/web/src/routes/showcase.tsx`). Contains the banner `showcase-standalone-export-banner` (lines 358-367).
- Associated tests: `apps/web/src/__tests__/orcia-showcase-site.test.tsx`.

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations
- No SQL schema changes required.

### 2.2 Hexagonal Core & Tooling (`infra/scripts/sync_site_catalog.py`)
- Run `pnpm site:sync` after updating the Tech Lead report in `docs/implementation-artifacts/tech-lead-reports/README.md` to regenerate `apps/web/src/generated/orciaSiteManifest.ts` and `docs/site-catalog/index.html`.

### 2.3 FastAPI Backend & OpenAPI SDK
- No HTTP endpoint changes required.

### 2.4 Vite + TanStack Router SPA & `@orcia/ui` Design System
1. `apps/web/src/components/ShellContainer.tsx` :
   - On `open-orcia-showcase-site-btn`, replace the label `"Site de Présentation ORCIA (Vision, Fonctionnalités & Architecture)"` / `"ORCIA Product & Architecture Site"` with `"Documentation"`. <!-- markdown-english-ignore -->
2. `apps/web/src/features/ontology/index.tsx` :
   - On `open-orcia-showcase-site-btn`, replace the label `"🌐 Site de Présentation ORCIA (Vision, Fonctionnalités & Architecture)"` / `"🌐 ORCIA Product & Architecture Site"` with `"🌐 Documentation"`. <!-- markdown-english-ignore -->
3. `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx` :
   - On `showcase-standalone-export-banner`, replace the text with:
     - FR : `"Export HTML5 autonome prêt : ouvrez directement \`docs/site-catalog/index.html\`."` <!-- markdown-english-ignore -->
     - EN : `"Standalone HTML5 export ready: open \`docs/site-catalog/index.html\` directly."`
4. `apps/web/src/__tests__/orcia-showcase-site.test.tsx` :
   - Verify that `open-orcia-showcase-site-btn` displays `"Documentation"` and that clicking `showcase-export-standalone-btn` displays `"ouvrez directement \`docs/site-catalog/index.html\`."` in `showcase-standalone-export-banner`. <!-- markdown-english-ignore -->

---

## 3. Summary of Changes & Results

### 3.1 Modified Files
| File | Type of Modification |
| :--- | :--- |
| `apps/web/src/components/ShellContainer.tsx` | Renamed sidebar button `open-orcia-showcase-site-btn` to `🌐 Documentation` only. |
| `apps/web/src/features/ontology/index.tsx` | Renamed button `open-orcia-showcase-site-btn` to `🌐 Documentation` only. |
| `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx` | Simplified `showcase-standalone-export-banner` message to `Export HTML5 autonome prêt : ouvrez directement \`docs/site-catalog/index.html\`.` (FR) / `Standalone HTML5 export ready: open \`docs/site-catalog/index.html\` directly.` (EN). <!-- markdown-english-ignore --> |
| `apps/web/src/__tests__/orcia-showcase-site.test.tsx` | Updated test assertions for the `Documentation` label and simplified HTML export message. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Registered Tech Lead report (`72` indexed reports). |
| `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` | Automatic regeneration via `pnpm site:sync`. |

### 3.2 Verification Gate Results
- `.venv/bin/python infra/scripts/sync_site_catalog.py --check` : **OK** (`72 reports, 20 routes, 66 UI primitives`).
- `pnpm turbo run lint typecheck test` : **9/9 tasks succeeded** (`@orcia/ui`, `@orcia/api-client`, `@orcia/web` — `28/28` Vitest tests passed including `orcia-showcase-site.test.tsx`).
- `.venv/bin/pytest tests/unit/test_site_catalog_sync.py -q` : **3 passed**.
