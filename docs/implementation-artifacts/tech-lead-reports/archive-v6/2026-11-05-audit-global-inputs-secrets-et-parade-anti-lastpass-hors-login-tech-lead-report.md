# Tech Lead Implementation Report: Global Audit of Input Fields & Secrets (`@orcia/ui` / `apps/web`) and Anti-LastPass / Password Manager Guard (Outside `/login`)

**Date**: 2026-11-05
**Scope**: `packages/ui` (`@orcia/ui`) & `apps/web` — Exhaustive audit of the 35 components containing forms (`<form>`), input fields (`<input>`), and text areas (`<textarea>`), neutralization of LastPass / 1Password / Bitwarden / Dashlane DOM injection outside the login screen (`/login`), and normalization of AI model family display (`family-a` / `family-b`)
**Authors**: **Sally** (`bmad-agent-ux-designer`, UX/UI Specialist) & **Winston** (`bmad-agent-architect`, System Architect & Tech Lead)
**Status**: 🟢 COMPLETED & VERIFIED (`9/9` Turbo `lint` / `typecheck` / `test` tasks green, `0` `lint_spine.py` findings)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement (Sally & Winston Dialogue)

When configuring an AI model provider in **`/settings` $\rightarrow$ AI Models** ([`SettingsAiModelsSection.tsx`](../../../../apps/web/src/routes/SettingsAiModelsSection.tsx)), the **LastPass** browser extension (as well as third-party password managers: 1Password, Bitwarden, Dashlane) injects its `[...|]` icon to the right of these fields:
1. **`2. Primary model identifier`** (`<input type="text" data-testid="llm-primary-model-input" />`);
2. **`API key / Secret token`** (`<input type="password" data-testid="llm-api-key-input" />`).

Moreover, when submitting the form (`Save AI routing rule`), the browser and LastPass prompt to save the pair *(Primary model = username, API key = password)* into the user's personal password vault.

In addition, in the **"Registered AI routing rules"** table at the bottom of the same page, when an entry from an initial state has `modelFamily: "family-a"` or `"family-b"`, the **Provider** column still displays the raw technical string `family-a` instead of a readable business label (`Fournisseur principal` / `Fournisseur secondaire`).

#### Analysis Dialogue between Sally (UX/UI) and Winston (Architect)

> **🎨 Sally (UX Designer)**:
> "Winston, look at what is happening on the *AI Models* screen (`/settings`) and potentially across all our admin screens (`Connectors`, `MCP Tokens`, `Day-0 Onboarding`, `Process Studio`, `My Agents`, `My Spaces`):
> 1. Whenever a form contains an `<input type="password">` — like `API key / Secret token` in [`SettingsAiModelsSection.tsx`](../../../../apps/web/src/routes/SettingsAiModelsSection.tsx), [`SecretField.tsx`](../../../../packages/ui/src/primitives/SecretField.tsx), [`ProgressiveDay0AccostageBanner.tsx`](../../../../packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx), or the Day-0 bootstrap modal in [`ShellContainer.tsx`](../../../../apps/web/src/components/ShellContainer.tsx) — LastPass's heuristic scans the entire parent `<form>`.
> 2. It detects `<input type="password">`, treats it as a user account password, then walks up the DOM to find the preceding `<input type="text">` (`2. Primary model identifier`, or the connector URI, or the technical identifier) and labels it *"Username"*!
> 3. Worse yet: LastPass frequently ignores `autocomplete="off"` whenever `type="password"` is present in the DOM, and injects its floating `div[data-lastpass-icon-root]` containers over our Direction C fields.
> 4. On the other hand, on our authentication screen [`/login`](../../../../apps/web/src/routes/login.tsx) ([`BiModeLoginView.tsx`](../../../../packages/ui/src/primitives/BiModeLoginView.tsx)), the user **must** be able to use LastPass / 1Password / Bitwarden to autofill their work email address and local password!"

> **🏗️ Winston (System Architect)**:
> "100% accurate diagnosis, Sally. To permanently eradicate this behavior across ORCIA while preserving `/login`, a simple local `autocomplete="off"` is not enough. We must deploy a **defense-in-depth with 4 complementary locks** across **100% of `.tsx` components** in `packages/ui/src` and `apps/web/src`:
> 1. **Lock 1 — Explicit anti-password-manager attributes on all `<form>`, `<input>`, and `<textarea>` elements outside `/login`**:
>    - On every `<form>` outside `/login`: `autoComplete="off" data-lpignore="true" data-form-type="other"`.
>    - On every `<input>` and `<textarea>` outside `/login`: `autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"`.
> 2. **Lock 2 — Complete removal of `type="password"` outside `/login` in favor of `type="text"` + CSS disc masking (`.orcia-masked-secret-input`)**:
>    - The 4 technical secret fields outside `/login` (`llm-api-key-input` in `SettingsAiModelsSection.tsx`, `secret-field-write-only-input` in `SecretField.tsx`, `welcome-setup-bootstrap-token-input` in `ProgressiveDay0AccostageBanner.tsx`, and `first-boot-admin-password-input` in `ShellContainer.tsx`) switch to `type="text"` with class `.orcia-masked-secret-input` (`-webkit-text-security: disc; text-security: disc;` + inline style `WebkitTextSecurity: "disc"` and `spellCheck={false}`).
>    - Without `<input type="password">` in the DOM outside `/login`, the credential capture heuristic of LastPass/Chrome/Firefox/Safari never triggers—neither on the secret, nor on the preceding text field (`2. Primary model identifier`), nor on form submission.
> 3. **Lock 3 — Global CSS neutralization of the LastPass DOM overlay in [`tokens.css`](../../../../packages/ui/src/styles/tokens.css)**:
>    - Forced hiding (`display: none !important; visibility: hidden !important; pointer-events: none !important;`) of `div[data-lastpass-icon-root]` and `div[data-lastpass-root]` everywhere except inside `[data-allow-password-manager="true"]`, `[data-testid="bi-mode-login-view"]`, and `[data-testid="login-page-container"]`.
> 4. **Lock 4 — Explicit sanctuarization of `/login` ([`BiModeLoginView.tsx`](../../../../packages/ui/src/primitives/BiModeLoginView.tsx) & [`login.tsx`](../../../../apps/web/src/routes/login.tsx))**:
>    - `data-allow-password-manager="true"` on the `/login` page container, the `BiModeLoginView`, and the local authentication form.
>    - `autoComplete="username"` on `login-local-email`, `type="password"` + `autoComplete="current-password"` on `login-local-password` (without `data-lpignore`), and `autoComplete="one-time-code"` on `login-local-totp`."

---

### 1.2 GitNexus Impact Analysis

In accordance with the ORCIA Tech Lead protocol, we ran `gitnexus_impact` (`direction: "upstream"`, `repo: "/home/romain/Documents/Projects/ORCIA"`) on impacted primitives:

| Target Symbol | File | `impactedCount` | GitNexus Risk | Direct (`d=1`) & Indirect (`d=2`) Callers |
| :--- | :--- | :---: | :---: | :--- |
| `SecretField` | `packages/ui/src/primitives/SecretField.tsx` | `4` | `LOW` | `SettingsHubView` (`apps/web/src/routes/settings.tsx`), unit tests `epic8_primitives.test.tsx`, `i18n-and-shell.test.tsx` |
| `BiModeLoginView` | `packages/ui/src/primitives/BiModeLoginView.tsx` | `3` | `LOW` | `LoginRouteComponent` (`apps/web/src/routes/login.tsx`), unit tests `epic5_primitives.test.tsx`, `i18n-and-shell.test.tsx` |

No public API contract (`@orcia/ui` TypeScript component props or `@orcia/api-client` OpenAPI schemas) is broken: the added HTML attributes (`autoComplete`, `data-lpignore`, `data-1p-ignore`, `data-bwignore`, `data-form-type`, `className="orcia-masked-secret-input"`) are 100% backward-compatible.

---

### 1.3 Exhaustive Inventory of the 35 Audited `.tsx` Files (`packages/ui/src` & `apps/web/src`)

The full static audit of all `.tsx` files in the monorepo reveals **35 files** containing `<form`, `<input`, or `<textarea` tags (including **5 occurrences** of `type="password"` across the entire repository):

#### A. Audit of the 5 `type="password"` occurrences in the repository

| # | File | `data-testid` | Field Role | Architectural & UX Decision |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `packages/ui/src/primitives/BiModeLoginView.tsx:185` | `login-local-password` | User login password on `/login` | ✅ **KEEP `type="password"`** + `autoComplete="current-password"` + `data-allow-password-manager="true"` (no `data-lpignore`) |
| 2 | `apps/web/src/routes/SettingsAiModelsSection.tsx:455` | `llm-api-key-input` | AI provider API key / Secret token (`/settings`) | 🔒 **CONVERT to `type="text"`** + `.orcia-masked-secret-input` (`WebkitTextSecurity: "disc"`) + anti-LastPass attributes |
| 3 | `packages/ui/src/primitives/SecretField.tsx:160` | `secret-field-write-only-input` | Write-only connector secret (`/settings` Connectors) | 🔒 **CONVERT to `type="text"`** + `.orcia-masked-secret-input` (`WebkitTextSecurity: "disc"`) + anti-LastPass attributes |
| 4 | `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx:188` | `welcome-setup-bootstrap-token-input` | Day-0 technical bootstrap token (`ORCIA_BOOTSTRAP_TOKEN`) | 🔒 **CONVERT to `type="text"`** + `.orcia-masked-secret-input` (`WebkitTextSecurity: "disc"`) + anti-LastPass attributes |
| 5 | `apps/web/src/components/ShellContainer.tsx:406` | `first-boot-admin-password-input` | Bootstrap secret in the Day-0 initialization modal | 🔒 **CONVERT to `type="text"`** + `.orcia-masked-secret-input` (`WebkitTextSecurity: "disc"`) + anti-LastPass attributes |

#### B. Complete inventory of the 23 files in `packages/ui/src`

1. [`packages/ui/src/primitives/BiModeLoginView.tsx`](../../../../packages/ui/src/primitives/BiModeLoginView.tsx) — **`/login` exception**: added `data-allow-password-manager="true"`, `autoComplete="username"` on `login-local-email`, `type="password"` + `autoComplete="current-password"` on `login-local-password`, `autoComplete="one-time-code"` on `login-local-totp`.
2. [`packages/ui/src/primitives/SecretField.tsx`](../../../../packages/ui/src/primitives/SecretField.tsx) — 1 write-only secret `<input>` (`type="text"`, `.orcia-masked-secret-input`, `WebkitTextSecurity: "disc"`, anti-LastPass attributes).
3. [`packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx`](../../../../packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx) — 2 `<input>` (Day-0 email + bootstrap token converted to masked `type="text"` `.orcia-masked-secret-input`, anti-LastPass attributes).
4. [`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`](../../../../packages/ui/src/components/AgentsAndSkillsManagerView.tsx) — 2 `<form>`, 10 `<input>`, 2 `<textarea>` (Agent and Skill creation and execution).
5. [`packages/ui/src/primitives/ArbitrationTieBreakCard.tsx`](../../../../packages/ui/src/primitives/ArbitrationTieBreakCard.tsx) — 1 `<input>` (human arbitration justification).
6. [`packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx`](../../../../packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx) — 2 `<input>`, 1 `<textarea>` (folder notes, artifact title, collaborative message).
7. [`packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx`](../../../../packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx) — 2 `<input>`, 2 `<textarea>` (business role, personal instructions, team rules, response format).
8. [`packages/ui/src/primitives/AssistantGovernanceStudioModeB.tsx`](../../../../packages/ui/src/primitives/AssistantGovernanceStudioModeB.tsx) — 1 `<input>` (Assistant graph node label).
9. [`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`](../../../../packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx) — 1 `<input>` (`@Agent` or `/Skill` target).
10. [`packages/ui/src/primitives/ChunkValidationCard.tsx`](../../../../packages/ui/src/primitives/ChunkValidationCard.tsx) — 1 `<input>` (section challenge reason).
11. [`packages/ui/src/primitives/CommandPaletteModal.tsx`](../../../../packages/ui/src/primitives/CommandPaletteModal.tsx) — 1 `<input>` (`⌘K` command palette search).
12. [`packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx`](../../../../packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx) — 1 `<input>` (DNA business rule statement).
13. [`packages/ui/src/primitives/HumanLedAnchorCard.tsx`](../../../../packages/ui/src/primitives/HumanLedAnchorCard.tsx) — 1 `<textarea>`, 1 `<input>` (human strategic intent and confirmation).
14. [`packages/ui/src/primitives/PackBuilderProcessesStudioView.tsx`](../../../../packages/ui/src/primitives/PackBuilderProcessesStudioView.tsx) — 1 `<textarea>` (human framing of Business Pack).
15. [`packages/ui/src/primitives/RemoteServiceTestBenchAndMcpExposureView.tsx`](../../../../packages/ui/src/primitives/RemoteServiceTestBenchAndMcpExposureView.tsx) — 1 `<input>` (MCP / A2A remote service URL).
16. [`packages/ui/src/primitives/ScopedPromptBox.tsx`](../../../../packages/ui/src/primitives/ScopedPromptBox.tsx) — 1 `<input>` (Assistant quick query).
17. [`packages/ui/src/primitives/StreamlinedCockpitView.tsx`](../../../../packages/ui/src/primitives/StreamlinedCockpitView.tsx) — 1 `<input>` (custom arbitration decision).
18. [`packages/ui/src/primitives/TopHeaderSearchCommand.tsx`](../../../../packages/ui/src/primitives/TopHeaderSearchCommand.tsx) — 1 `<input>` (`⌘K` header global search).
19. [`packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx`](../../../../packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx) — 1 `<textarea>` (upstream rewind reason).
20. [`packages/ui/src/primitives/UserSettingsModalTabs.tsx`](../../../../packages/ui/src/primitives/UserSettingsModalTabs.tsx) — 4 `<input>` (full name, time zone, MCP token name, allowed scope).
21. [`packages/ui/src/shell/AppShellTopbar.tsx`](../../../../packages/ui/src/shell/AppShellTopbar.tsx) — 1 `<input>` (workspace filter).
22. [`packages/ui/src/shell/AssistantDock.tsx`](../../../../packages/ui/src/shell/AssistantDock.tsx) — 1 `<form>`, 1 `<input>` (Assistant dock message).
23. [`packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx`](../../../../packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx) — 1 `<input>` (document search).

#### C. Complete inventory of the 12 files in `apps/web/src`

1. [`apps/web/src/routes/login.tsx`](../../../../apps/web/src/routes/login.tsx) — **`/login` exception**: added `data-testid="login-page-container"` and `data-allow-password-manager="true"`.
2. [`apps/web/src/routes/SettingsAiModelsSection.tsx`](../../../../apps/web/src/routes/SettingsAiModelsSection.tsx) — 1 `<form>`, 5 `<input>` (`llm-custom-family-input`, `llm-primary-model-input`, `llm-fallback-model-input`, `llm-endpoint-url-input`, and `llm-api-key-input` converted to masked `type="text"` `.orcia-masked-secret-input`) + normalization of `family-a` / `family-b` via `formatModelFamilyDisplay()`.
3. [`apps/web/src/components/ShellContainer.tsx`](../../../../apps/web/src/components/ShellContainer.tsx) — 1 `<form>`, 3 `<input>` in the Day-0 initialization modal (`first-boot-admin-email-input`, `first-boot-admin-name-input`, `first-boot-admin-password-input` converted to masked `type="text"` `.orcia-masked-secret-input`).
4. [`apps/web/src/components/SimplifiedProcessBuilderSection.tsx`](../../../../apps/web/src/components/SimplifiedProcessBuilderSection.tsx) — 1 `<form>`, 4 `<input>`, 1 `<textarea>` (process studio).
5. [`apps/web/src/features/cockpit/index.tsx`](../../../../apps/web/src/features/cockpit/index.tsx) — 1 `<form>`, 1 `<input>` (process launch).
6. [`apps/web/src/features/ontology/index.tsx`](../../../../apps/web/src/features/ontology/index.tsx) — 1 `<form>`, 2 `<input>` (add term to business glossary).
7. [`apps/web/src/features/workspaces/index.tsx`](../../../../apps/web/src/features/workspaces/index.tsx) — 1 `<form>`, 2 `<input>` (workspace creation).
8. [`apps/web/src/routes/SettingsIamOrganizationSection.tsx`](../../../../apps/web/src/routes/SettingsIamOrganizationSection.tsx) — 1 `<form>`, 5 `<input>` (IAM permission rules).
9. [`apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx`](../../../../apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx) — 1 `<form>`, 2 `<input>` (BU organization unit creation).
10. [`apps/web/src/routes/SettingsPacksSection.tsx`](../../../../apps/web/src/routes/SettingsPacksSection.tsx) — 1 `<form>` (Business Pack activation).
11. [`apps/web/src/routes/SettingsSecondaryTabsSection.tsx`](../../../../apps/web/src/routes/SettingsSecondaryTabsSection.tsx) — 3 `<form>`, 8 `<input>` + normalization of `family-a` / `family-b`.
12. [`apps/web/src/routes/wizards.tsx`](../../../../apps/web/src/routes/wizards.tsx) — 5 `<input>` (guided configuration wizards).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No PostgreSQL 18 SQL schema change required (API keys remain hashed/encrypted server-side and are never transmitted in plaintext on read).

### 2.2 Hexagonal Core & Python Workers
- No changes required in `packages/orcia-core` or `apps/worker`.

### 2.3 FastAPI Backend & OpenAPI Contracts
- No changes to HTTP routes or the `@orcia/api-client` SDK.

### 2.4 Design System (`@orcia/ui`) & SPA Interface (`apps/web`)
1. **Global CSS ([`packages/ui/src/styles/tokens.css`](../../../../packages/ui/src/styles/tokens.css))**:
   - Added `.orcia-masked-secret-input` class (`-webkit-text-security: disc; text-security: disc; font-family: var(--font-mono); letter-spacing: 0.08em;`).
   - Added selectors neutralizing LastPass DOM overlays (`div[data-lastpass-icon-root]`, `div[data-lastpass-root]`) outside `[data-allow-password-manager="true"]`, `[data-testid="bi-mode-login-view"]`, and `[data-testid="login-page-container"]`.
2. **`@orcia/ui` Components (23 files)**:
   - Sanctuarized [`BiModeLoginView.tsx`](../../../../packages/ui/src/primitives/BiModeLoginView.tsx) for `/login` (`data-allow-password-manager="true"`, `autoComplete="username"`, `type="password"` + `autoComplete="current-password"`, `autoComplete="one-time-code"`).
   - Converted `SecretField.tsx` and `ProgressiveDay0AccostageBanner.tsx` to `type="text"` + `.orcia-masked-secret-input` + `WebkitTextSecurity: "disc"`.
   - Systematically applied anti-LastPass/1Password/Bitwarden attributes to all `<form>`, `<input>`, and `<textarea>` elements across the 22 files outside `/login`.
3. **`apps/web` Screens & Components (12 files)**:
   - Sanctuarized [`apps/web/src/routes/login.tsx`](../../../../apps/web/src/routes/login.tsx) (`data-testid="login-page-container" data-allow-password-manager="true"`).
   - Converted `llm-api-key-input` in [`SettingsAiModelsSection.tsx`](../../../../apps/web/src/routes/SettingsAiModelsSection.tsx) and `first-boot-admin-password-input` in [`ShellContainer.tsx`](../../../../apps/web/src/components/ShellContainer.tsx) to `type="text"` + `.orcia-masked-secret-input` + `WebkitTextSecurity: "disc"`.
   - Normalized `modelFamily` display (`"family-a"` $\rightarrow$ `"Fournisseur principal"` / `"Primary provider"`, `"family-b"` $\rightarrow$ `"Fournisseur secondaire"` / `"Secondary provider"`) in `SettingsAiModelsSection.tsx` and `SettingsSecondaryTabsSection.tsx`. <!-- markdown-english-ignore -->
   - Systematically applied anti-LastPass/1Password/Bitwarden attributes to all `<form>`, `<input>`, and `<textarea>` elements across the 11 files outside `/login`.
4. **Automated Non-Regression Tests ([`apps/web/src/__tests__/i18n-and-shell.test.tsx`](../../../../apps/web/src/__tests__/i18n-and-shell.test.tsx))**:
   - Static AST/source audit test scanning 100% of `.tsx` files in `packages/ui/src` and `apps/web/src` to enforce:
     - `0` occurrences of `type="password"` outside `BiModeLoginView.tsx`;
     - presence of `data-lpignore="true"` and `autoComplete="off"` on every `<input`, `<textarea`, and `<form` outside `BiModeLoginView.tsx`.
   - DOM tests on `/settings` (`AI Models`), `/login` (`BiModeLoginView`), and `family-a` normalization.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Modified Files (`37` files)

| Domain / Package | File | Summary of Changes |
| :--- | :--- | :--- |
| **`@orcia/ui` Styles** | `packages/ui/src/styles/tokens.css` | Added `.orcia-masked-secret-input` (`-webkit-text-security: disc; text-security: disc;`) and global CSS neutralization of `div[data-lastpass-icon-root]` / `div[data-lastpass-root]` outside `/login` (`[data-allow-password-manager="true"]`). |
| **`@orcia/ui` Login** | `packages/ui/src/primitives/BiModeLoginView.tsx` | Sanctuarized `/login`: `data-allow-password-manager="true"` on section, form, and fields; `autoComplete="username"` on email; `type="password"` + `autoComplete="current-password"` on password; `autoComplete="one-time-code"` on TOTP. |
| **`@orcia/ui` Secrets** | `packages/ui/src/primitives/SecretField.tsx` | Converted `secret-field-write-only-input` from `type="password"` to `type="text"` with `.orcia-masked-secret-input`, `WebkitTextSecurity: "disc"`, `spellCheck={false}`, and anti-LastPass/1Password/Bitwarden attributes. |
| **`@orcia/ui` Day 0** | `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` | Converted `welcome-setup-bootstrap-token-input` to `type="text"` + `.orcia-masked-secret-input` + `WebkitTextSecurity: "disc"` and anti-LastPass attributes on both fields. |
| **`@orcia/ui` Components & Primitives (20 files)** | `AgentsAndSkillsManagerView.tsx`, `ArbitrationTieBreakCard.tsx`, `AssistantFoldersAndCollaborativeThreadView.tsx`, `AssistantGovernanceModalAndStudio.tsx`, `AssistantGovernanceStudioModeB.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `ChunkValidationCard.tsx`, `CommandPaletteModal.tsx`, `DnaStarlarkCompilerAndGlossaryLifecycleView.tsx`, `HumanLedAnchorCard.tsx`, `PackBuilderProcessesStudioView.tsx`, `RemoteServiceTestBenchAndMcpExposureView.tsx`, `ScopedPromptBox.tsx`, `StreamlinedCockpitView.tsx`, `TopHeaderSearchCommand.tsx`, `UpstreamChallengeRewindModal.tsx`, `UserSettingsModalTabs.tsx`, `AppShellTopbar.tsx`, `AssistantDock.tsx`, `OntologyAndKbExplorerPanel.tsx` | Systematically added `autoComplete="off" data-lpignore="true" data-form-type="other"` on all `<form>` elements and `autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"` on all `<input>` and `<textarea>` elements. |
| **`apps/web` Login** | `apps/web/src/routes/login.tsx` | Added `data-testid="login-page-container"` and `data-allow-password-manager="true"` on the `/login` route container. |
| **`apps/web` AI Models** | `apps/web/src/routes/SettingsAiModelsSection.tsx` & `SettingsSecondaryTabsSection.tsx` | Converted `llm-api-key-input` to `type="text"` + `.orcia-masked-secret-input` (`WebkitTextSecurity: "disc"`), added anti-LastPass attributes on `<form>` and the 5 `<input>` fields (notably `2. Primary model identifier`), and normalized `family-a` / `family-b` to `Fournisseur principal` / `Fournisseur secondaire` (`Primary provider` / `Secondary provider` in EN). |
| **`apps/web` Day 0** | `apps/web/src/components/ShellContainer.tsx` | Converted `first-boot-admin-password-input` to `type="text"` + `.orcia-masked-secret-input` (`WebkitTextSecurity: "disc"`) and added anti-LastPass attributes on `<form>` and the 3 `<input>` fields. |
| **`apps/web` Screens & Routes (8 files)** | `SimplifiedProcessBuilderSection.tsx`, `features/cockpit/index.tsx`, `features/ontology/index.tsx`, `features/workspaces/index.tsx`, `routes/SettingsIamOrganizationSection.tsx`, `routes/SettingsOrganizationUnitsBlock.tsx`, `routes/SettingsPacksSection.tsx`, `routes/wizards.tsx` | Systematically added anti-LastPass/1Password/Bitwarden attributes on all `<form>`, `<input>`, and `<textarea>` elements. |
| **Automated Tests** | `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Added static audit test covering 100% of `.tsx` files in `packages/ui/src` and `apps/web/src` + DOM tests on `/settings` (`AI Models`), `family-a` normalization, and `/login` preservation. |

---

### 3.2 Quantitative Metrics & Gate Validation

- **Occurrences of `type="password"` outside `BiModeLoginView.tsx` (`/login`)**: **`0`** (down from `4`).
- **Audited and protected tags outside `/login`**:
  - $\ge 14$ `<form>` forms (`autoComplete="off" data-lpignore="true" data-form-type="other"`);
  - $\ge 65$ `<input>` fields (`autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"`);
  - $\ge 8$ `<textarea>` text areas (`autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"`).
- **CI Gate Execution**:
  - `pnpm turbo run lint typecheck test`: **`9/9` tasks succeeded** (`@orcia/api-client`, `@orcia/ui`, `@orcia/web`), `21/21` `i18n-and-shell.test.tsx` test suites green.
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`All checks passed! 518 files already formatted`**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: **`{"ok": true, "total_findings": 0}`**.
  - `gitnexus_detect_changes`: **`risk_level: "none"`**, no cross-module contract breakage.
