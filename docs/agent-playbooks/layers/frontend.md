# ORCIA Frontend & SDK Layer Rules (`apps/web`, `packages/ui`, `packages/api-client`)

Load before editing frontend routes, `@orcia/ui` primitives, i18n dictionaries, or the generated API SDK.

- **[R-CORE-05]** Never hand-edit `packages/api-client/src/generated/` or write untyped `fetch()` in `apps/web`; regenerate the OpenAPI 3.1 SDK (`0-diff` gate).
- **[R-CORE-10]** UI & Bilingual policy: keep Direction C tokens (`tokens.css`) and components in `@orcia/ui` (no router/API imports, `#6D28D9` reserved for `HumanLedAnchorCard`); zero internal jargon, `< 2 s` labels, systematic `ⓘ` contextual help; keep all chat, docs, commits, and code comments in **English** while keeping the web app and RFC 9457 errors 100% bilingual `fr`/`en` via typed `i18n` dicts (never inline `locale === "fr"` ternaries).

## Frontend Unit (`L1b`) & Playwright E2E (`L5`) Testing Hygiene
- **Vitest (`L1b`)**:
  - Name test files and `describe`/`it` blocks by domain and behavior (zero Epic, Story, AC, or UJ identifiers).
  - Zero ad-hoc `isJsdom` checks (centralized in `apps/web/src/lib/runtimeEnv.ts`); keep fail-closed OpenAPI transport mocks (`vitest.setup.ts`); classify `F5` UI state strictly: **Persistent** (server-backed -> verify `unmount()` -> `render()` / `page.reload()` survival), **Session** (URL params, `sessionStorage`/`localStorage`, auth session -> verify session-scoped reload survival), **Ephemeral** (transient UI chrome like hover/tooltips/unsubmitted modal chrome -> verify clean reset on remount without artificial persistence tests).
  - Measure TS coverage across all 3 packages (`@orcia/web`, `@orcia/ui`, `@orcia/api-client`, excluding `packages/api-client/src/generated/`) via `pnpm turbo run test -- --coverage` (or `pnpm --filter <pkg> exec vitest run --coverage`); never write padding tests for generated code or static dictionaries.
  - Keep test files maintainable: split monolithic UI test files exceeding `1,000` lines by feature area when touched.
- **Playwright E2E (`L5`)**:
  - Create, modify, or execute Playwright E2E specs when triggered by **Explicit Story ACs** (new user journey), **Technical Risk** (SSE/streaming transport, auth/RBAC/session cookie/reload boundaries, cross-route router/SDK wiring), or **Business / Critical-Journey Risk** (destructive ops, approval gates, export/closure flows) — and scoped in TLR `§2.5`, not `N/A`.
  - **Zero `waitForTimeout(...)`**: wait strictly on locators, API responses, or DOM assertions.
  - **Zero `.only` and zero untracked `.skip` / `.fixme`**.
  - **Explicit Mobile Scoping**: run `mobile-companion` ONLY on specs tagged `@mobile` or matched by `testMatch` in `apps/web/playwright.config.ts` — never run desktop-only specs on mobile to skip them internally.
  - **No Repeated Day-0 / Shell Smoke**: do not duplicate Day-0 admin boot or global shell smoke assertions in feature specs; test only the incremental user journey.
