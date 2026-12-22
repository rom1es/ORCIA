---
title: "Refactor Mon Assistant Full-Height Split Compact Header History Drawer and 2x2 Empty State"
type: feature
ticket: '3.1'
created: '2026-12-22'
status: done
baseline_revision: 'd479d7a3eaaaa23f4c06e01a07f008a4d0fba44f'  # pragma: allowlist secret
plan_conv_id: '1cb24ffa-c449-41a2-ad95-a9981ef1fa3b'
risk: medium
context:
  - apps/web/src/routes/__root.tsx
  - apps/web/src/components/ModuleWorkspaceView.tsx
  - apps/web/src/features/inbox/index.tsx
  - apps/web/src/features/inbox/AssistantTopToolbar.tsx
  - apps/web/src/features/inbox/AssistantEmptyStateCards.tsx
  - apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx
  - packages/ui/src/primitives/AssistantSpeedSelectorTypes.ts
  - packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx
  - apps/web/src/i18n/locales/feature_inbox_assistant_labels.ts
  - apps/web/src/i18n/locales/feature_inbox_assistant_labels_fr.ts
  - apps/web/src/i18n/locales/feature_inbox_assistant_labels_en.ts
---

# S3.1 — Refactor Mon Assistant Full-Height Split Compact Header History Drawer and 2x2 Empty State

<frozen-after-approval>

## Intent
Refactor `/spaces/$workspaceId/assistant` (`InboxFeaturePanel`, `AssistantTopToolbar`, `AssistantHistoryDrawer`, and `AssistantSpeedSelectorAndStreamView`) into a flush full-height split layout with a `240px` collapsible History Drawer (Cobalt active tint, `nav.collapse` icon, hover-revealed crimson `trash` icon with `OrciaTooltip`), a compact `OrciaIntegratedPageHeader` right pane without nested card borders, `max-w-3xl mx-auto` feed/composer centering, and an actionable empty state showing either a role-aware 0-pack onboarding banner or a 2x2 `@agent` starter prompt grid that prefills the composer.

## Boundaries
- **In scope**:
  - Enable `integratedLayout` in `apps/web/src/routes/__root.tsx` for `/spaces/$workspaceId/assistant`.
  - Remove outer gap on full-canvas inbox wrapper in `apps/web/src/components/ModuleWorkspaceView.tsx` so the split view sits flush edge-to-edge.
  - Upgrade `AssistantTopToolbar.tsx` to `OrciaIntegratedPageHeader` with `compact={true}`, `plus` icon on the primary CTA, and `aria-pressed` + `aria-expanded` on the History toggle button, preserving `assistant-page-header*`, `assistant-history-drawer-toggle-btn`, `assistant-open-governance-btn`, and `assistant-new-conversation-btn` testids.
  - Refactor `apps/web/src/features/inbox/index.tsx` into a flush split layout (`AssistantHistoryDrawer` on the left, compact header + stream pane on the right) without nested `rounded-xl border` chrome, preserving 100% of SSE streaming, plugins, attachments, `@`/`/` autocomplete, `SourceLineInspectorDrawer`, `PermissionBrokerCard`, and Mode A `AssistantGovernanceModalAndStudio`.
  - Update `AssistantHistoryDrawer` and `ConversationHistoryList` in `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` to use Cobalt active token tint, `nav.collapse` icon on close button, and hover-revealed crimson `trash` icon button wrapped in `OrciaTooltip`.
  - Create `apps/web/src/features/inbox/AssistantEmptyStateCards.tsx` with pure `buildAssistantStarterCards` helper, role-aware 0-pack onboarding banner (`canManagePacks` -> navigate to `/spaces/:id/packs`; non-manager -> copy activation request), and 2x2 `@agent` starter grid prefilling the composer.
  - Add optional `welcomeHeroSlot?: React.ReactNode` prop to `AssistantSpeedSelectorAndStreamViewProps` and apply `mx-auto w-full max-w-3xl` centering in `fullHeightCanvas` mode.
  - Add FR/EN i18n keys in `feature_inbox_assistant_labels{,_fr,_en}.ts`.
  - Add L1a Vitest coverage in `apps/web/src/__tests__/story-s3-1-mon-assistant-split-header-empty-state.test.tsx`.
- **Out of scope**:
  - S3.2 items (elevated reply cards, in-bubble citations, all-turn toolbar, process picker modal).
  - S3.3 items (interactive capability pill popover, auto-growing `<textarea>` pill composer).
  - Modifying `useServerAssistantThreads` persistence, thread selection/resume, backend APIs, DB schemas, or `../ORCIA-DS`.
  - Adding `lucide-react` imports or raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`.

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `apps/web/src/routes/__root.tsx` | `/spaces/:id/(packs\|agents\|sources\|deliverables\|settings\|glossary\|reviews)` | Adds `assistant` to `INTEGRATED_LAYOUT_ROUTE_RE` for `integratedLayout`. |
| `AssistantSpeedSelectorAndStreamViewProps` | Default centered `<h2>` hero above uncentered stream | Adds optional `welcomeHeroSlot?: React.ReactNode` and applies `mx-auto w-full max-w-3xl` centering on stream/composer in `fullHeightCanvas` mode. |
| `AssistantTopToolbar` | Floating `OrciaPageHeader` above split card | Flush `OrciaIntegratedPageHeader compact` inside right pane preserving all existing `data-testid`s and `orcia-ds-page-header` class. |
| `AssistantHistoryDrawer` | Close glyph `×`, text `Supprimer` button, `border-action-primary` | Flush `240px` drawer with Cobalt active tint (`--color-badge-cobalt-*`), `nav.collapse` icon, and hover-revealed crimson `trash` icon wrapped in `OrciaTooltip`. |
| `AssistantEmptyStateCards` | N/A (new) | Role-aware 0-pack banner (`assistant-zero-packs-banner`) when `activePacksCount === 0` or 2x2 `@agent` starter grid (`assistant-empty-state-grid`) prefilling composer via `onSelectStarter`. |

</frozen-after-approval>

## Code Map
- `apps/web/src/routes/__root.tsx`: add `assistant` to `INTEGRATED_LAYOUT_ROUTE_RE`.
- `apps/web/src/components/ModuleWorkspaceView.tsx`: flush `gap-0` for full-canvas assistant inbox view.
- `packages/ui/src/primitives/AssistantSpeedSelectorTypes.ts`: add optional `welcomeHeroSlot?: React.ReactNode`.
- `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`: render `welcomeHeroSlot` inside centered `max-w-3xl mx-auto` feed and center footer in `fullHeightCanvas` mode.
- `apps/web/src/i18n/locales/feature_inbox_assistant_labels{,_fr,_en}.ts`: add empty state, 0-pack onboarding, and delete tooltip FR/EN keys.
- `apps/web/src/features/inbox/AssistantEmptyStateCards.tsx` (new): pure `buildAssistantStarterCards` helper, 0-pack role-aware banner, and 2x2 `@agent` starter cards.
- `apps/web/src/features/inbox/AssistantTopToolbar.tsx`: switch to `OrciaIntegratedPageHeader compact`.
- `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`: Cobalt active thread item, `nav.collapse` close icon, and `OrciaTooltip` + crimson `trash` delete button.
- `apps/web/src/features/inbox/index.tsx`: flush full-height split layout without nested card border, wiring `AssistantEmptyStateCards` and `activeSpacePacksCount`.
- `apps/web/src/__tests__/story-s3-1-mon-assistant-split-header-empty-state.test.tsx` (new): L1a Vitest coverage for `E03-REQ-01..03`, `INV-2..4`.

## Tasks & Acceptance
1. Write failing TDD Vitest tests in `apps/web/src/__tests__/story-s3-1-mon-assistant-split-header-empty-state.test.tsx`.
2. Add FR/EN i18n keys in `feature_inbox_assistant_labels{,_fr,_en}.ts`.
3. Update `AssistantSpeedSelectorTypes.ts` and `AssistantSpeedSelectorAndStreamView.tsx`.
4. Create `apps/web/src/features/inbox/AssistantEmptyStateCards.tsx` and update `AssistantTopToolbar.tsx`, `SavedConversationsAndThreadView.tsx`, `index.tsx`, `ModuleWorkspaceView.tsx`, and `apps/web/src/routes/__root.tsx`.
5. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + quick flash review lens, update plan status to `done`, run `agent_check.py close-story`, verify TLR, and commit atomically.

## Verification
Targeted Vitest suites passed:
- `@orcia/web`: `story-s3-1-mon-assistant-split-header-empty-state.test.tsx`, `assistant-space-canvas-and-ux-fixes.test.tsx`, `story-29-5-core-screens-header-convergence.test.tsx`, `story-22-3-assistant-inbox-and-broker.test.tsx`, `story-23-5-sobriety-and-citations-wiring.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `page-header-structure-and-visual-grammar-audit.test.tsx` (all 7 suites green; 48/48 existing regression tests + 5/5 new S3.1 tests; final post-review re-run of 3 targeted suites: 14/14 passed).
- `@orcia/ui`: `assistant-workspace-core.test.tsx`, `assistant-workspace-citations-and-tools.test.tsx`, `assistant-workspace-governance.test.tsx`, `assistant-workspace-history-and-stream.test.tsx`, `story-26-9-assistant-ui-primitives.test.tsx`, `icon-registry-centralization.test.tsx` (6/6 suites, 21/21 tests passed).
All created/modified files stay `<= 400` lines (`index.tsx`: 348, `SavedConversationsAndThreadView.tsx`: 338, `AssistantSpeedSelectorAndStreamView.tsx`: 333, `AssistantEmptyStateCards.tsx`: 182, `AssistantTopToolbar.tsx`: 82, `story-s3-1-mon-assistant-split-header-empty-state.test.tsx`: 363). Quick flash review lens caught an important RBAC issue (`governancePrefs.defaultHat` passed to `resolveCanManageWorkspacePacks` — fixed to pass `sessionActiveHat` only), inline `borderColor` overriding Tailwind `:hover` border on starter cards (fixed), missing `aria-current="true"` on the active conversation button (fixed), and unused `emptyState.title` (wired as fallback on `AssistantEmptyStateCardsProps`). `agent_check.py static` passed (16/16 gates in 47.33s).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s3-1-mon-assistant-split-header-empty-state.test.tsx` | Verifies `E03-REQ-01..03`, `INV-2..4`: flush full-height split without nested card borders, compact `OrciaIntegratedPageHeader`, History Drawer Cobalt tint + `nav.collapse` + tooltip trash deletion, `max-w-3xl` centering, 0-pack role-aware banner, and 2x2 `@agent` starter card prefill. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`02, 12, 21, 22, 29, 30`) runs at Epic 3 completion (`INV-7`). |
