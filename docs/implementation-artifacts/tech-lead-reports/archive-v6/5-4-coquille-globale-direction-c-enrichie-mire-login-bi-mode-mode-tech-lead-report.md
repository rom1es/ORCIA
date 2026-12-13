# Story 5.4 — Enriched Direction C Global Shell (Bi-Mode /login Screen, Collapsible Rail Mode, DBOS/Outbox Health Header & Scoped Anti-Empty-State Home)

- **Date**: `2026-10-30`
- **Story / Sprint Key**: `5-4-coquille-globale-direction-c-enrichie-mire-login-bi-mode-mode` (`Epic 5`)
- **Author / Context**: Implementation of the bi-mode `/login` screen (primary OIDC PKCE SSO + secondary Argon2id/TOTP accordion + RFC 9457 errors + `beforeLoad` guard), the collapsible Sidebar in Rail Mode (`240px <-> 72px`, `[` shortcut, `orcia-pack-sdlc` badge), the `TopHeaderBar` (Workspace/Pack + Active Sprint + `DBOS/PG18` and `Outbox` health), and the Anti-Empty-State home (`/`) with `<SprintContextWidget />` and `<ScopedPromptBox />` (`FR-1`, `AD-15`, `AD-19`, `AD-21`, `UX-DR1`, `UX-DR2`).
- **Associated Commits**: `working-tree`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Daily landing in ORCIA must avoid the "blank page" effect (Anti-Empty-State) while clearly separating Enterprise SSO authentication from local break-glass administration, and making orchestrator health (`DBOS/PG18`, `Outbox`) and the queried RAG document scope immediately visible.

### 1.2 Factorization & Volume Control
- 5 modular primitives `< 250` lines created in `@orcia/ui` (`packages/ui/src/primitives/`):
  - `BiModeLoginView.tsx` (`233` lines)
  - `CollapsibleAppRail.tsx` (`120` lines)
  - `TopHeaderBar.tsx` (`97` lines)
  - `SprintContextWidget.tsx` (`98` lines)
  - `ScopedPromptBox.tsx` (`182` lines)

---

## 2. Implementation Plan

### 2.1 Bi-Mode `/login` Screen & TanStack Router Guard (`apps/web/src/routes/login.tsx` & `routes/index.tsx`)
- Primary button **Enterprise SSO (OIDC PKCE)**.
- Secondary accordion collapsed by default (`Connexion locale / Administrateur de secours`) with email, Argon2id password, and 2FA TOTP code fields + structured **RFC 9457** error banner (`errorCode`, `detail`, `traceId`).
- `beforeLoad` guard on `/` redirecting to `/login` when `search.auth === "unauthenticated"`.

### 2.2 Collapsible Rail Mode, TopHeaderBar & Anti-Empty-State Home
- `<CollapsibleAppRail />`: toggles `240px <-> 72px` via click or `[` key, `orcia-pack-sdlc` badge in footer, and real-time status pills.
- `<TopHeaderBar />`: Workspace/Pack selector + active Sprint/PI + `DBOS/PG18` and `Outbox (DLQ=0)` health pills.
- `<SprintContextWidget />`: active Sprint summary and 1-click CTA `Auditer les risques du sprint / lot avec l'IA`.
- `<ScopedPromptBox />`: explicit selection of authorized RAG sources (`Permission Broker`) and cognitive Tier (`TIER_1_FAST`, `TIER_2_STANDARD`, `TIER_3_DEEP`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/BiModeLoginView.tsx` | Created | Bi-mode `/login` screen (OIDC SSO + Argon2id/TOTP accordion + RFC 9457) |
| `packages/ui/src/primitives/CollapsibleAppRail.tsx` | Created | Collapsible sidebar `240px <-> 72px` (`[`) + `orcia-pack-sdlc` badge |
| `packages/ui/src/primitives/TopHeaderBar.tsx` | Created | Top bar with Workspace/Pack, active Sprint & DBOS/Outbox health |
| `packages/ui/src/primitives/SprintContextWidget.tsx` | Created | Active Sprint widget with 1-click AI risk audit |
| `packages/ui/src/primitives/ScopedPromptBox.tsx` | Created | Prompt box scoped to authorized RAG sources & cognitive Tier |
| `apps/web/src/routes/login.tsx` | Created | `/login` TanStack Router route |
| `apps/web/src/routes/index.tsx` | Modified | Anti-Empty-State home & `beforeLoad` guard |

### 3.2 Quantitative Results, Metrics & Quality
- **Vitest `@orcia/ui` & `@orcia/web` tests**: `31 passed` (`22` in `@orcia/ui` + `9` in `@orcia/web`).
