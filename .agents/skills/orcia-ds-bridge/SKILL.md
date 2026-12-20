---
name: orcia-ds-bridge
description: Lightweight two-way bridge between ORCIA (packages/ui and apps/web) and the Google AI Studio prototype repository (../ORCIA-DS). Trigger when the user asks to sync ORCIA's design system to ORCIA-DS (--ds-only), pull/import prototypes or proposals from ORCIA-DS into ORCIA, or port AI Studio UI changes into production ORCIA code.
---

# ORCIA <-> ORCIA-DS Bridge

Use this skill for fast, low-friction synchronization between local `ORCIA` and the sibling Google AI Studio repository `ORCIA-DS`, letting AI Studio prototype freely while Antigravity handles production translation (`AD-22`, i18n, RGAA, tests).

## Default Repository Path

- Default path: `../ORCIA-DS` (`/home/romain/Documents/Projects/ORCIA-DS`), overridable if the user specifies another directory.
- If the directory does not exist, stop and ask the user to clone `https://github.com/rom1es/ORCIA-DS` to that path first (do not clone automatically without asking).

## Direction 1 — `ORCIA -> ORCIA-DS` (Sync Design System)

Pushes the latest `@orcia/ui` primitives, flattened CSS tokens, and `DESIGN.md` contract without touching prototype screens, `src/App.tsx`, `src/proposals/`, or `package.json`.

1. Check working tree state in `<dir>`:
   ```bash
   git -C <dir> status --short
   ```
   If dirty, **stop and warn the user** before overwriting or pulling.
2. Pull latest AI Studio commits to avoid divergence:
   ```bash
   git -C <dir> pull --ff-only
   ```
3. Run the DS-only exporter (use `--dry-run` first if the user asks for a preview):
   ```bash
   node scripts/export_aistudio_starter.mjs --ds-only --out <dir>
   ```
4. Inspect and report the resulting diff:
   ```bash
   git -C <dir> status --short
   git -C <dir> diff --stat
   ```
   Commit and push inside `<dir>` **only** if explicitly requested by the user.

> **New primitives note:** `export_aistudio_starter.mjs` exports only the explicit `SEED_FILES` closure. When promoting a brand-new primitive into `packages/ui/src/primitives/`, also register it in:
> - `SEED_FILES` in `scripts/export_aistudio_starter.mjs`
> - the barrel export in `scripts/aistudio_starter_lib/starterApp.mjs`
> - the component catalog in `scripts/aistudio_starter_lib/designDoc.mjs`

## Direction 2 — `ORCIA-DS -> ORCIA` (Import Prototypes & Proposals)

Translates AI Studio screens, layout updates, or `src/proposals/` into production-ready ORCIA code.

1. Pull latest changes (unless the user asks to skip):
   ```bash
   git -C <dir> pull --ff-only
   ```
2. Inspect what changed since the last sync:
   ```bash
   git -C <dir> log -n 10 --oneline
   git -C <dir> status --short
   ```
   Inspect targeted commits (`git -C <dir> diff <range>`) and/or any files under `<dir>/src/proposals/`.
3. Place translated code in the right layer:
   - **Reusable UI primitives, icons, and tokens** -> `packages/ui/src/` (`primitives/`, `components/icons/iconRegistry.ts`, `styles/`, `index.ts`).
   - **Screens, flows, and API wiring** -> `apps/web/src/` (`features/`, `routes/`, `@orcia/api-client`, TanStack Query/Router, Zustand).
4. Apply ORCIA production guardrails during translation:
   - **`AD-22` styling & tokens:** Zero raw hex colors outside `packages/ui/src/styles/`; replace raw Tailwind palette classes (`bg-blue-500`, `text-slate-*`, etc.) with `var(--color-*)`, `.orcia-ds-*`, or mapped `@theme` utilities; preserve `data-theme="light" | "dark"` and keep `--color-human-led-violet` exclusive to `HumanLedAnchorCard`.
   - **Icons & dependencies (`R-CORE-06`):** Replace `lucide-react` or other unapproved icon libraries with `<OrciaIcon />`. Add monochrome wireframe SVG entries to `packages/ui/src/components/icons/iconRegistry.ts` when missing; never add dependencies outside `ARCHITECTURE-SPINE.md`.
   - **i18n:** Extract hardcoded UI text into `apps/web/src/i18n/locales/{fr,en}.ts` and inject copy through typed `*Labels` props.
   - **RGAA 4.1 & file hygiene (`R-CORE-11`):** Keep keyboard/ARIA semantics, `RgaaModalDialog` / `OrciaDialog`, anti-password-manager defaults, zero forbidden imports inside `packages/ui`, and every file `<= 400` lines (split by subdomain when needed).
5. Add or update targeted tests (`packages/ui` and/or `apps/web`) and verify with:
   ```bash
   .venv/bin/python scripts/agent_check.py static
   ```
   (plus `impact` / `full` when appropriate for the change scope).
6. If new primitives were promoted into `packages/ui`, offer to run **Direction 1** (`--ds-only`) so `ORCIA-DS` stays aligned with `@orcia/ui`.
