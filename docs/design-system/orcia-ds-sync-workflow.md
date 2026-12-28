# ORCIA and ORCIA-DS Design System Sync & Drift Workflow

This document is the single canonical reference for how **ORCIA** (`packages/ui`) and **ORCIA-DS** (`../ORCIA-DS`) interact, how changes move in both directions, and how deterministic guardrails prevent drift.

For the binding design-system rules and accessibility mandate, see [`AD-22`](../architecture/adr/AD-22-socle-design-system-open-source-separation.md). For optional `eng-guardrails` tooling and CI tiers, see [`docs/contributor-workflow-bmad-guardrails.md`](../contributor-workflow-bmad-guardrails.md).

---

## 1. Architecture & Ownership Boundaries

**ORCIA** (`packages/ui`) is the sole Single Source of Truth (SSOT) for production design tokens, monochrome wireframe SVG icons, and Radix UI / `shadcn/ui` primitives. **ORCIA-DS** (`../ORCIA-DS`) is a downstream Google AI Studio prototyping repository separated into two strict zones:

- **Read-only synced mirror (generated and overwritten by ORCIA):** `src/design-system/` (primitives, components, icons, hooks, `index.ts`, flattened `styles/orcia-tokens.css`, `.sync-manifest.json`), `DESIGN.md`, and `AI_STUDIO_RULES.md`. Never edit, rename, add, or delete files inside these paths inside `ORCIA-DS`.
- **Prototyping & experimental sandbox (untouched by `--ds-only` syncs):** `src/App.tsx`, prototype views, mock data, `package.json`, `index.html`, and `src/proposals/{primitives,icons}/`. Place new candidate primitives or icons under `src/proposals/` until promoted into `packages/ui/src/`.

```mermaid
flowchart LR
    subgraph ORCIA["ORCIA Monorepo (SSOT)"]
        UI["packages/ui/src (tokens, icons, Radix primitives)"]
        Web["apps/web/src (logic, routing, FR/EN i18n)"]
        Exporter["scripts/export_aistudio_starter.mjs"]
        Drift["scripts/check_ds_drift.mjs"]
    end

    subgraph DS["ORCIA-DS Sibling Repo (../ORCIA-DS)"]
        Mirror["Read-only mirror (src/design-system/, DESIGN.md, AI_STUDIO_RULES.md, .sync-manifest.json)"]
        Proposals["Experimental sandbox (src/proposals/primitives/, src/proposals/icons/)"]
        Proto["Prototype screens (src/App.tsx, views, mock data)"]
    end

    Studio["Google AI Studio (GitHub-connected UI builder)"]

    UI -->|"--ds-only export (Direction 1)"| Exporter
    Exporter -->|"SHA-256 manifest + prune stale"| Mirror
    Drift -.->|"verify manifest, hashes & proposals"| Mirror
    Drift -.->|"detect pending & promoted proposals"| Proposals

    Mirror --> Proto
    Proposals --> Proto
    Proto <-->|"GitHub pull / push"| Studio

    Proposals -->|"Manual AD-22 promotion (Direction 2)"| UI
    Proto -.->|"UX reference only, no copy-paste"| Web
```

### Post-Merge Sync Cadence

- **During active feature or epic branches:** Preview exports with `--dry-run` or write to a temporary directory outside `../ORCIA-DS`. Do not update `../ORCIA-DS` from unmerged branches.
- **After merging to `main`:** Run Direction 1 (`--ds-only --out ../ORCIA-DS`), rewire any promoted proposal imports, purge promoted files from `src/proposals/`, verify `CLEAN`, and commit/push `ORCIA-DS`.

---

## 2. End-to-End Bidirectional Lifecycle

### Direction 1 — `ORCIA -> ORCIA-DS` (Sync Production DS to AI Studio)

Run these steps from the ORCIA repository root after a UI/DS PR or epic merges to `main`:

1. **Pre-flight status and pull:**
   ```bash
   git -C ../ORCIA-DS status --short
   git -C ../ORCIA-DS pull --ff-only
   node scripts/check_ds_drift.mjs --ds-dir ../ORCIA-DS
   ```
2. **Dry-run preview (writes nothing):**
   ```bash
   node scripts/export_aistudio_starter.mjs --ds-only --dry-run --out ../ORCIA-DS
   ```
3. **Apply the deterministic `--ds-only` export:**
   ```bash
   node scripts/export_aistudio_starter.mjs --ds-only --out ../ORCIA-DS
   ```
   What the exporter guarantees deterministically:
   - Crawls the transitive closure of `SEED_FILES` inside `packages/ui/src/` (currently 21 seeds / 30 closure files; 35 total managed files in `--ds-only` mode).
   - Applies decoupling transforms in `scripts/aistudio_starter_lib/fsHelpers.mjs` for `components/icons/iconRegistry.ts`, `components/icons/index.ts`, and `hooks/useResponsiveBreakpoint.ts` so the mirror stays independent of ORCIA shell modules.
   - Flattens `packages/ui/src/styles/tokens.css`, inlining all 8 CSS partials (`tokens-palette.css`, `tokens-dark.css`, `tokens-shell.css`, `tokens-trace.css`, `tokens-components.css`, `tokens-headers.css`, `tokens-actions.css`, `tokens-overlays.css`) into `src/design-system/styles/orcia-tokens.css` with zero residual `@import` statements.
   - Generates `DESIGN.md` (`scripts/aistudio_starter_lib/designDoc.mjs`), `AI_STUDIO_RULES.md` (`scripts/aistudio_starter_lib/aiStudioRules.mjs`), `src/design-system/index.ts` (`scripts/aistudio_starter_lib/starterApp.mjs`), and `src/design-system/.sync-manifest.json` (schema v1).
   - Prunes obsolete files and empty directories inside `src/design-system/` via `pruneStaleFiles`. Never modifies `src/App.tsx`, `src/proposals/`, `index.html`, or `package.json`.
   - **Fail-closed export guards:** exits non-zero if it detects forbidden imports (`@tanstack/react-router`, `next/*`, `zustand`, `@orcia/api-client`), non-allowlisted external packages (allowed: `react`, `react-dom`, `@radix-ui/react-{dialog,dropdown-menu,select,switch,tabs,tooltip}`), raw hex colors outside `styles/`, or `--color-human-led-violet` outside `primitives/HumanLedAnchorCard.tsx`.
4. **Rewire prototype imports & purge promoted proposals:**
   - For any proposal promoted to `@orcia/ui` in the merged ORCIA changes, update `../ORCIA-DS` prototype imports from `./proposals/...` to `./design-system`.
   - Delete the promoted file from `../ORCIA-DS/src/proposals/`.
5. **Verify `CLEAN`, commit, push, and pull in AI Studio:**
   ```bash
   node scripts/check_ds_drift.mjs --ds-dir ../ORCIA-DS --strict-proposals --check-promoted-proposals
   git -C ../ORCIA-DS status --short
   git -C ../ORCIA-DS diff --stat
   ```
   Exit code `0` (`Status: CLEAN`) confirms the mirror matches both `.sync-manifest.json` and ORCIA's current export closure with zero pending or overlapping proposals. Commit and push `ORCIA-DS`, then pull the update inside Google AI Studio (see Section 4).

### Direction 2 — `ORCIA-DS -> ORCIA` (Promote Validated Prototypes)

Do **not** copy-paste monolithic mock views, hardcoded demo datasets, or prototype app shells from `ORCIA-DS` into ORCIA. Translate validated UX into production code under [`AD-22`](../architecture/adr/AD-22-socle-design-system-open-source-separation.md):

1. **Pull and inspect proposals in `../ORCIA-DS`:**
   ```bash
   git -C ../ORCIA-DS pull --ff-only
   ls -la ../ORCIA-DS/src/proposals/primitives ../ORCIA-DS/src/proposals/icons
   ```
2. **Enforce `AD-22` architectural boundaries during translation:**
   - **Primitives in `packages/ui/src/`:** Pure reusable components encapsulating `@radix-ui/*` (`apps/web` never imports `@radix-ui/*` directly). Zero backend, router, Zustand, or `@orcia/api-client` imports.
   - **Logic & state in `apps/web/src/`:** TanStack Router v1, TanStack Query, stores, and typed `@orcia/api-client` calls stay strictly in `apps/web`.
   - **Semantic tokens only:** Use `var(--color-*)` and `.orcia-ds-*` classes. Zero raw hex colors outside `packages/ui/src/styles/`, zero raw Tailwind palette utilities, and reserve `--color-human-led-violet` strictly for `HumanLedAnchorCard`.
   - **Icons:** Use monochrome wireframe `<OrciaIcon name="..." />` only — zero `lucide-react` imports and zero raw Unicode emojis.
   - **Bilingual FR/EN i18n:** Place user-facing copy in `apps/web/src/i18n/locales/{fr,en}.ts` and pass labels via typed props into `@orcia/ui`.
   - **RGAA 4.1 & modularity:** Preserve keyboard focus, `Escape` / unsaved-change guards (`RgaaModalDialog`), anti-password-manager defaults outside `/login`, and source files `<= 400` lines.
3. **Register every new exported primitive in all 3 registries:**
   `assertRegistryParity` in `scripts/__tests__/check_ds_drift.test.mjs` enforces strict parity across:
   1. `SEED_FILES` in `scripts/export_aistudio_starter.mjs`
   2. `buildDesignSystemBarrel()` in `scripts/aistudio_starter_lib/starterApp.mjs`
   3. Section 5 (`## 5. Component Import Catalog`) in `scripts/aistudio_starter_lib/designDoc.mjs`
   *(Re-exported internal modules like `RadixDesignSystemPrimitives`, `OrciaDialog`, and `OrciaAlertBanner` flow through `DesignSystemControls`; `components/icons` is pulled transitively.)*
4. **Verify, merge, then clean up `ORCIA-DS`:**
   - Run `pnpm ds:check` (must exit `0`).
   - Merge the owning ORCIA PR/epic to `main`.
   - Run Direction 1 to export the new primitive into `../ORCIA-DS`, rewire prototype imports to `./design-system`, and delete the promoted file from `../ORCIA-DS/src/proposals/`.

---

## 3. Deterministic Guardrails & CLI Reference

### `pnpm ds:check` (Blocking Tier A PR CI)

Defined in root `package.json` and executed on every pull request in `.github/workflows/ci.yml`, `pnpm ds:check` runs three checks in sequence:

1. **Hermetic unit tests (`os.tmpdir()` only, never mutates `../ORCIA-DS`):**
   ```bash
   node --test scripts/__tests__/check_ui_ds_invariants.test.mjs scripts/__tests__/check_ds_drift.test.mjs
   ```
   Covers dry-run safety, deterministic manifest generation, all drift categories, 3-registry parity, decoupling-anchor guards, invariant rules, ratchet ceilings, and route parity.
2. **UI/DS invariant gate (`scripts/check_ui_ds_invariants.mjs` + `scripts/ui_ds_ratchet.json`):**
   - Scans `packages/ui/src` and `apps/web/src` (skips `__tests__`, `styles`, `generated`, `dist`, `node_modules`, and `*.{test,spec}.{ts,tsx}`).
   - **Zero-tolerance bans:** `lucide-react` imports, raw Tailwind palette utilities (`bg-blue-500`, etc.), and raw hex literals.
   - **Non-increasing per-file legacy ratchets (`scripts/ui_ds_ratchet.json`):** `textWhite`, `rgba`, `orciaPageHeader`, `orciaBentoCard`, and `legacyRouteDetours` (temporary detours allowed only when annotated with `TODO(<story-id>)`; bare `TODO` fails).
   - **Route parity:** Verifies `LEGACY_PADDED_ROUTE_ALLOWLIST` (never allowlists `/` or `/spaces/$workspaceId`), `isIntegratedLayoutRoute`, and parity across `apps/web/src/routes/__root.tsx`, `router.tsx`, `SpaceRoutesTree.tsx`, `shellBreadcrumbBuilders.ts`, and `shellPresets.ts`.
3. **Export dry-run:**
   ```bash
   node scripts/export_aistudio_starter.mjs --ds-only --dry-run
   ```

### `pnpm ds:drift` & `scripts/check_ds_drift.mjs`

`pnpm ds:drift` runs read-only, non-blocking sibling verification:

```bash
node scripts/check_ds_drift.mjs --ds-dir ../ORCIA-DS --strict-proposals --check-promoted-proposals --warn-sibling --json
```

In `.guardrails.toml`, the same command is registered under `[[extra_pre_merge_checks]]` (`name = "ds-drift"`, `required_path = "../ORCIA-DS"`), so optional `uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check gate --profile pre-merge` surfaces sibling drift automatically when `../ORCIA-DS` is present without blocking contributors who do not have it checked out.

| Flag | Behavior |
| --- | --- |
| `--ds-dir <dir>` | Path to the `ORCIA-DS` checkout (defaults to `../ORCIA-DS`). |
| `--strict-proposals` | Exit `1` if any file exists under `src/proposals/`. |
| `--check-promoted-proposals` | Exit `1` if any file in `src/proposals/` overlaps an exported `@orcia/ui` mirror path or basename (ignores `index.ts`, `index.tsx`, `types.ts`, `README.md`). |
| `--warn-sibling` | Read-only non-blocking mode: returns `status: "SKIPPED"` (exit `0`) when `<ds-dir>` is absent; otherwise enforces `--strict-proposals` and `--check-promoted-proposals` in the report, ignores `--write-manifest`, and exits `0`. |
| `--write-manifest` | Regenerates `src/design-system/.sync-manifest.json` from ORCIA's export before verifying disk hashes (never masks tampered files; ignored under `--warn-sibling`). |
| `--json` | Emit structured JSON report to stdout. |
| `--help`, `-h` | Print CLI usage. |

### Sync Manifest Schema (v1)

Generated at `src/design-system/.sync-manifest.json` with lexicographically sorted keys and no timestamps, so repeated exports from the same commit are byte-identical (the manifest excludes itself from `files`):

```json
{
  "schemaVersion": 1,
  "orciaCommit": "<40-char git HEAD sha>",
  "sourcePackage": "@orcia/ui",
  "generatedBy": "scripts/export_aistudio_starter.mjs",
  "files": {
    "AI_STUDIO_RULES.md": "<sha256-hex>",
    "DESIGN.md": "<sha256-hex>",
    "src/design-system/index.ts": "<sha256-hex>"
  }
}
```

### Drift Categories & Remediation

| Category | Meaning | Exit Code | Remediation |
| --- | --- | --- | --- |
| `tampered` | File exists on disk and in the manifest, but its SHA-256 differs from the manifest (edited directly in `ORCIA-DS`). | `1` | Discard direct edits or move intended changes into `src/proposals/`, then re-run `--ds-only`. |
| `missing` | File tracked in the manifest (or expected when manifest is missing) is absent on disk. | `1` | Re-run `node scripts/export_aistudio_starter.mjs --ds-only --out ../ORCIA-DS`. |
| `untracked` | Extra file inside `src/design-system/` not listed in the manifest. | `1` | Move experimental files to `src/proposals/{primitives,icons}/`, or let `--ds-only` prune them. |
| `stale` | ORCIA source changed, added, or removed a file relative to the manifest. | `1` | After merging to `main`, run `--ds-only --out ../ORCIA-DS` to refresh the mirror and prune obsolete files. |
| `pendingProposals` | Files exist inside `src/proposals/` awaiting review/promotion. | `0` (`1` if strict) | Review and promote via Direction 2, or delete if abandoned. |
| `promotedProposals` | Files in `src/proposals/` overlap an already-exported `@orcia/ui` mirror primitive (unpurged promotion). | `0` (`1` with `--check-promoted-proposals`) | Rewire `ORCIA-DS` prototype imports to `./design-system`, then delete the duplicate file from `src/proposals/`. |
| `manifestError` | `.sync-manifest.json` is missing, malformed, or fails schema v1 / path-traversal validation. | `1` | Re-run `--ds-only --out ../ORCIA-DS` (or `--write-manifest` if the mirror files themselves are already clean). |

*(Under `--warn-sibling`, all categories still appear in the report, but the process always exits `0`.)*

---

## 4. Google AI Studio Operator Quickstart

### Sync After a Direction 1 Push

1. Open the `ORCIA-DS` project in Google AI Studio connected to GitHub.
2. Pull/sync the latest commit pushed to `ORCIA-DS` so `src/design-system/`, `DESIGN.md`, and `AI_STUDIO_RULES.md` reflect the merged ORCIA release.
3. Confirm the app preview rebuilds cleanly against the updated `src/design-system/styles/orcia-tokens.css` and `src/design-system/index.ts`.

### Prime a New AI Studio Session

At the start of a prototyping session (or after resetting chat context), paste this priming prompt referencing `AI_STUDIO_RULES.md` and `DESIGN.md`:

```text
Read AI_STUDIO_RULES.md and DESIGN.md before making any edits.
Rules for this session:
1. Treat src/design-system/, DESIGN.md, and AI_STUDIO_RULES.md as strictly read-only. Never edit, add, rename, or delete files inside those paths.
2. Import existing primitives from ./design-system first. Never import @radix-ui/* directly in screens and never re-implement existing buttons, tabs, dialogs, selects, badges, or cards.
3. Use semantic CSS tokens (var(--color-*), var(--radius-*), var(--shadow-*)) and .orcia-ds-* classes only — zero raw hex colors outside orcia-tokens.css, and keep data-theme="light" | "dark" working.
4. Reserve --color-human-led-violet exclusively for HumanLedAnchorCard.
5. Use monochrome wireframe <OrciaIcon name="..." size={16} /> only — zero raw Unicode emojis or external icon libraries.
6. Put any new experimental primitive or icon strictly under src/proposals/primitives/ or src/proposals/icons/ with clean props so engineers can promote it back to ORCIA.
```

### Hand Prototypes Back to Engineering

1. Push the AI Studio changes to GitHub on `ORCIA-DS`.
2. Notify engineering which prototype screens are ready for review and which files live under `src/proposals/`.
3. Engineering reviews and ports the validated patterns into `ORCIA` via **Direction 2**, merges to `main`, and runs **Direction 1** to sync the mirror and purge promoted proposals.
