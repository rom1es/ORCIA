---
title: "Promote OrciaIntegratedPageHeader, OrciaToastContainer, Dark Tokens & Icons"
type: feature
ticket: '1'
created: '2026-12-20'
status: done
baseline_revision: 'b0c98a91fcc6f850d5ab171cc5df3f963d485eef'  # pragma: allowlist secret
risk: medium
context:
  - docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/tickets/story-promote-orciaintegratedpageheader-orciatoastcontainer-dark-t.md
  - packages/ui/src/primitives/OrciaPageHeader.tsx
  - packages/ui/src/styles/tokens-dark.css
  - packages/ui/src/styles/tokens-shell.css
  - packages/ui/src/styles/tokens-headers.css
  - packages/ui/src/components/icons/iconRegistry.ts
  - packages/ui/src/components/icons/iconSvgPaths.ts
  - packages/ui/src/index.ts
  - scripts/export_aistudio_starter.mjs
  - scripts/aistudio_starter_lib/starterApp.mjs
  - scripts/aistudio_starter_lib/designDoc.mjs
---

# S1.1 — Promote OrciaIntegratedPageHeader, OrciaToastContainer, Dark Tokens & Icons

<frozen-after-approval>

## Intent

Promote `OrciaIntegratedPageHeader` and `OrciaToastContainer` into `@orcia/ui` primitives, add `ORCIA-DS` dark-mode derived tints, scrollbar styling, and missing monochrome `OrciaIcon` glyphs (`slidersHorizontal`, `cornerDownLeft`, `menu`), register both primitives in the AI Studio DS exporter, and verify `--ds-only --dry-run` without mutating `../ORCIA-DS`.

## Boundaries

- **Must NOT modify:** `OrciaPageHeader.tsx`, `../ORCIA-DS`, `main`, or any `apps/web` route/component (shell adoption happens in S1.2–S1.5).
- **Must preserve:** Zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react`, `--color-human-led-violet` exclusive to `HumanLedAnchorCard.tsx` (TS/TSX) and `styles/` CSS variable definitions, zero unapproved dependencies, every touched file `<= 400` lines, story `<= 15` touched files.
- **No copy-paste:** Author `@orcia/ui` primitives idiomatically using semantic `.orcia-ds-*` classes and prop-injected accessible labels.

## I/O Contract

| Primitive / Target | Inputs / Props | Observable Output |
| --- | --- | --- |
| `OrciaIntegratedPageHeader` | `title`, `subtitle?`, `icon?`, `contextBadge?`, `secondaryActions?`, `primaryAction?`, `actions?`, `tabs?`, `scopeBar?`, `alertSlot?`, `compact?`, `testId?`, `titleTestId?`, `subtitleTestId?`, `className?` | Flush `<header>` with `h1`, optional icon/badge/actions, bottom-hairline Tier-2 `tabs`/`scopeBar`, external `alertSlot` beneath `<header>`, and deterministic `data-testid`s |
| `OrciaToastContainer` | `toasts` (`id`, `message`, `tone`, `durationMs?`), `onDismiss`, `dismissLabel?`, `maxVisible?` (`3`), `autoDismissMs?` (`5000`), `testId?`, `className?` | `aria-live="polite"` stack capped at `maxVisible`, rendering dismissible `<OrciaAlertBanner>` items with per-toast auto-dismiss timers |
| `ORCIA_ICONS` / `ORCIA_ICON_SVG_PATHS` | `slidersHorizontal`, `cornerDownLeft`, `menu` | Monochrome 24x24 wireframe SVG `<OrciaIcon />` paths |
| `tokens-dark.css` / `tokens-shell.css` / `tokens-headers.css` | `[data-theme="dark"]` & `.orcia-ds-*` | `color-mix()` dark tints, dark form controls, subtle scrollbars, integrated header & toast classes (zero raw hex) |
| `export_aistudio_starter.mjs` | `--ds-only --dry-run --out ../ORCIA-DS` | Exits `0`, lists new primitives and barrel exports, leaves `../ORCIA-DS` untouched |

</frozen-after-approval>

## Code Map

- **New:** `packages/ui/src/primitives/OrciaIntegratedPageHeader.tsx`, `packages/ui/src/primitives/OrciaToastContainer.tsx`, `packages/ui/src/__tests__/story-s1-1-foundation-primitives.test.tsx`.
- **Edit:** `packages/ui/src/styles/{tokens-dark,tokens-shell,tokens-headers}.css`, `packages/ui/src/components/icons/{iconRegistry.ts,iconSvgPaths.ts}`, `packages/ui/src/index.ts`, `scripts/export_aistudio_starter.mjs`, `scripts/aistudio_starter_lib/{starterApp,designDoc}.mjs`.

## Tasks & Acceptance

1. **TDD tests (`story-s1-1-foundation-primitives.test.tsx`):** Cover `OrciaIntegratedPageHeader` (`compact`, `tabs`, `scopeBar`, `alertSlot`, `data-testid` overrides), `OrciaToastContainer` (cap at 3 of 5 items, `aria-live="polite"`, dismiss button, timer auto-dismiss without resetting existing timers), new `OrciaIcon` glyphs, and dark/scrollbar CSS token rules.
2. **Styles & icons:** Update `tokens-dark.css` (`color-scheme: dark`, `color-mix()` tints, dark form inputs), `tokens-shell.css` (scrollbars + `.orcia-ds-toast-*`), `tokens-headers.css` (`.orcia-ds-integrated-page-header*`), and add `slidersHorizontal`, `cornerDownLeft`, `menu` to `iconRegistry.ts` and `iconSvgPaths.ts`.
3. **Primitives & barrel:** Implement `OrciaIntegratedPageHeader.tsx` and `OrciaToastContainer.tsx`, export both from `packages/ui/src/index.ts`.
4. **DS exporter:** Register both primitives in `SEED_FILES` (`export_aistudio_starter.mjs`), `buildDesignSystemBarrel()` (`starterApp.mjs`), and `buildAiStudioDesignMd()` (`designDoc.mjs`).
5. **Verify:** Run `@orcia/ui` Vitest (including new tests, `ui-isolation`, `icon-registry-centralization`, `orcia-page-header-tab-strip-card`), `apps/web` `css-class-integrity-audit`, `--ds-only --dry-run` (verifying `git -C ../ORCIA-DS status --short` empty), `agent_check.py static`, flash diff review, and `close-story`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Rationale / Invariant |
| --- | --- | --- | --- |
| L1a | N/A | None | No Python backend/kernel/core code touched; pure `@orcia/ui` TypeScript/CSS and Node exporter script changes. |
| L1b | Create | `packages/ui/src/__tests__/story-s1-1-foundation-primitives.test.tsx` | Covers `OrciaIntegratedPageHeader`, `OrciaToastContainer`, new `OrciaIcon` glyphs, and dark/scrollbar CSS tokens (`E01-REQ-01..03`). |
| L2 | N/A | None | No database schema, repository, or PG18/Redis integration surface touched. |
| L3 | N/A | None | No API routes, DTOs, or FastAPI contracts modified. |
| L4 | N/A | None | No LLM agent, prompt, or cassette pipeline touched. |
| Security | Extend | `ui-isolation.test.ts`, `css-class-integrity-audit.test.ts`, `export_aistudio_starter.mjs` | Verifies zero raw hex outside `styles/`, `--color-human-led-violet` isolation, zero forbidden imports/deps (`E01-REQ-04`). |
| L5 | N/A | None | Primitives promoted for downstream adoption in S1.2–S1.5; no mounted route changed in S1.1. CLI `--ds-only --dry-run` verified directly. |
