---
title: "Adapt FourZoneDirectionCShell Full-Width Main Contract and Toast Provider"
type: feature
ticket: '2'
created: '2026-12-20'
status: done
baseline_revision: '5adeb405c31347336b30644aedb8ee4b4eaeee87'  # pragma: allowlist secret
risk: medium
context:
  - packages/ui/src/primitives/FourZoneShellTypes.ts
  - packages/ui/src/primitives/FourZoneDirectionCShell.tsx
  - packages/ui/src/primitives/FourZoneShellWorkspaceBody.tsx
  - apps/web/src/components/ShellContainer.tsx
  - apps/web/src/components/ShellAuthFallbackView.tsx
---

# S1.2 — Adapt FourZoneDirectionCShell Full-Width Main Contract and Toast Provider

<frozen-after-approval>

## Intent
Add an opt-in edge-to-edge `<main>` layout mode (`integratedLayout`) to `FourZoneDirectionCShell` while preserving default `p-6 overflow-y-auto` padding for unmigrated routes, and mount a global `OrciaToastProvider` wrapping `OrciaToastContainer` inside `ShellContainer` alongside persistent RFC 9457 banners.

## Boundaries
- **In scope**:
  - `integratedLayout?: boolean` (default `false`) on `FourZoneDirectionCShellProps`, forwarded through `FourZoneDirectionCShell` -> `FourZoneShellWorkspaceBody`, and opt-in pass-through on `ShellContainer` + `ShellCentralWorkspaceBody`.
  - New `apps/web/src/components/OrciaToastProvider.tsx` exporting `OrciaToastProvider` and `useOrciaToast`, backed by `@orcia/ui`'s `OrciaToastContainer` (`aria-live="polite"`, max 3 visible, FIFO queue, auto-dismiss).
  - Bilingual optional `toastDismissLabel` on `FourZoneDirectionCShellLabels` populated in `shell_and_search_labels_{fr,en}.ts`.
- **Out of scope**:
  - Migrating Space, Assistant, Platform, Process, `/login`, `/bootstrap`, `/profile`, `/showcase`, or `/wizards` routes to `integratedLayout={true}`.
  - Mutating `../ORCIA-DS` or adding unapproved dependencies.
  - Raw hex/`rgba()`/`text-white` or `lucide-react` imports.

## I/O Contract
| Input / Prop | Default | Observable Output |
| --- | --- | --- |
| `FourZoneDirectionCShell` `integratedLayout={true}` | `false` | Desktop `<main>` drops `p-6`, uses `flex flex-col overflow-hidden`, `style.overflowY = "hidden"`, `data-integrated-layout="true"`. Mobile drops `p-3` (keeps `pb-20` in legacy mode). |
| `FourZoneDirectionCShell` default / `integratedLayout={false}` | `false` | Desktop `<main>` retains `p-6 overflow-y-auto`, `style.overflowY = "auto"`, `data-integrated-layout="false"`. |
| `ShellCentralWorkspaceBody` `integratedLayout={true}` | `false` | Persistent RFC 9457 / temp-password banners get `px-6 pt-3` inset padding; child slot remains unpadded `flex-1 min-h-0`. |
| `OrciaToastProvider` `showToast(msg, tone, durationMs)` | `maxVisible=3`, `autoDismissMs=5000` | Enqueues FIFO; displays max 3 dismissible alerts with `aria-live="polite"`; auto-dismisses each after delay and promotes queued toast #4. |

</frozen-after-approval>

## Code Map
- `packages/ui/src/primitives/FourZoneShellTypes.ts`: add optional `integratedLayout?: boolean` and optional `toastDismissLabel?: string`.
- `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`: forward `integratedLayout` to `FourZoneShellWorkspaceBody`.
- `packages/ui/src/primitives/FourZoneShellWorkspaceBody.tsx`: branch `<main>` classes and `style.overflowY` on `integratedLayout`; keep `mobile-desktop-recommended-banner` inset on mobile edge-to-edge.
- `apps/web/src/components/OrciaToastProvider.tsx` (new): React context provider + `useOrciaToast()` hook rendering `OrciaToastContainer`.
- `apps/web/src/components/ShellAuthFallbackView.tsx`: add optional `integratedLayout` banner inset spacing and `min-h-0`.
- `apps/web/src/components/ShellContainer.tsx`: wrap shell with `OrciaToastProvider` and forward optional `integratedLayout`.
- `apps/web/src/i18n/locales/shell_and_search_labels_{en,fr}.ts`: add `toastDismissLabel`.
- `packages/ui/src/__tests__/story-s1-2-shell-integrated-layout.test.tsx` (new): `E01-REQ-05a/b`.
- `apps/web/src/__tests__/story-s1-2-toast-provider-and-shell.test.tsx` (new): `E01-REQ-05c` + `ShellContainer` wiring.

## Tasks & Acceptance
1. Write failing Vitest tests for `E01-REQ-05a`, `E01-REQ-05b`, `E01-REQ-05c`, and `ShellContainer` banner/toast integration.
2. Implement `integratedLayout` across `@orcia/ui` shell types/components, bilingual `toastDismissLabel`, `OrciaToastProvider`, `ShellAuthFallbackView`, and `ShellContainer`.
3. Verify targeted Vitest suites, `agent_check.py static`, flash diff review on `stage-diff`, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification

Targeted Vitest suites (`packages/ui/src/__tests__/story-s1-2-shell-integrated-layout.test.tsx`, `four-zone-shell-contextual-help.test.tsx`, `four-zone-shell-sidebar-and-drawer.test.tsx`, `story-33-1-contextual-shell-and-drawer.test.tsx`, `apps/web/src/__tests__/story-s1-2-toast-provider-and-shell.test.tsx`, `shell-desktop-viewport-scroll-lock-audit.test.tsx`, `auth-logout-incognito-and-temp-password.test.tsx`, `shell-settings-packs-and-activity.test.tsx`) passed; `agent_check.py static` passed (15/15 gates); quick flash review returned LGTM.

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `packages/ui/src/__tests__/story-s1-2-shell-integrated-layout.test.tsx`, `apps/web/src/__tests__/story-s1-2-toast-provider-and-shell.test.tsx` | Verifies `E01-REQ-05a/b/c`, desktop & mobile `integratedLayout`, FIFO max-3 toast queue, auto-dismiss, manual dismiss, `aria-live="polite"`, and `ShellContainer` RFC 9457 banner preservation. |
| L1b | N/A | None | Pure UI layout prop & React toast state; no backend/DB/Python domain changes. |
| L2 | N/A | None | No FastAPI routes, schemas, or API client contracts touched. |
| L3 | N/A | None | No Redis/PG18/worker/SSE integration code changed. |
| L4 | N/A | None | No LLM/cassette/prompt workflow changes. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; existing auth/password banners explicitly preserved. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`00, 11, 23, 29, 30`) runs at Epic 1 completion (`INV-7`); no route defaults change in S1.2. |
