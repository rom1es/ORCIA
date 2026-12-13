# Technical Specification — Story 5.4 (`5-4-coquille-globale-direction-c-enrichie-mire-login-bi-mode-mode`)

## 1. Scope & Covered Requirements
- **User Story**: `5-4-coquille-globale-direction-c-enrichie-mire-login-bi-mode-mode`
- **Functional & Architectural Requirements**: `FR-1`, `AD-15`, `AD-19`, `AD-21`, `UX-DR1`, `UX-DR2`.
- **Delivered Components**:
  1. **Bi-Mode Authentication Screen (`/login`, `packages/ui/src/primitives/BiModeLoginView.tsx` & `apps/web/src/routes/login.tsx`)**:
     - Primary action: **Enterprise SSO (OIDC PKCE)** button.
     - Secondary action collapsed by default (*"Local sign-in / Break-glass administrator"*): email + Argon2id password + 2FA TOTP code form with structured display of **RFC 9457 Problem Details** errors (`trace_id`, `error_code`, localized FR/EN message).
     - TanStack Router `beforeLoad` guard redirecting to `/login` when the user is unauthenticated.
  2. **Collapsible Rail Sidebar & Health Header (`packages/ui/src/primitives/CollapsibleAppRail.tsx` & `TopHeaderBar.tsx`)**:
     - `<CollapsibleAppRail />`: smooth toggle between expanded mode (`240px`) and **Rail Mode (`72px`)** via button or `[` shortcut, displaying at the bottom the **active Business Pack** badge (`orcia-pack-sdlc`) and real-time status pills (required actions, Outbox health).
     - `<TopHeaderBar />`: Workspace/Pack switcher coupled with active Sprint/PI + `DBOS/PG18` and `Outbox DLQ` health pills.
  3. **Anti-Empty-State Home Dashboard (`/`, `packages/ui/src/primitives/SprintContextWidget.tsx` & `ScopedPromptBox.tsx`)**:
     - `<SprintContextWidget />`: summary of the active Sprint/Batch with 1-click CTA *"Audit sprint / batch risks with AI"*.
     - `<ScopedPromptBox />`: explicit selection of the authorized RAG source scope (filtered by the *Permission Broker*) and cognitive Tier (`Tier 1 Fast`, `Tier 2 Standard`, `Tier 3 Deep Reasoning`) before sending to the Assistant Agent.
