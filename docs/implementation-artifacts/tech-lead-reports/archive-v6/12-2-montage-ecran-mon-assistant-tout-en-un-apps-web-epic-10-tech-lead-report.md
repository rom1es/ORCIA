# Tech Lead Analysis & Implementation Plan — `Story 12.2`: Mounting the All-in-One `Mon Assistant` Screen in `apps/web` (`Epic 10`: 3 Speeds, `📁` Folders, `[S1]/[G1]/[O1]` Citations & 4-Level Governance)

- **Story Key**: `12-2-montage-ecran-mon-assistant-tout-en-un-apps-web-epic-10`
- **Epic**: `Epic 12` — End-to-End SPA Portal Integration (`apps/web`)
- **Date**: `2026-10-31`
- **Author**: Tech Lead / Senior Dev Agent (Antigravity)
- **Status**: `done`
- **Architecture & UX References**: `AD-6`, `AD-10`, `AD-15`, `FR-5`, `UX-DR6`, `draft-ux-principes-et-architecture-2026-10-30.md` (Section 2 — `Mon Assistant`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
When a user clicks the `💬 Mon Assistant` (`/assistant`) entry in the Direction C 4-zone shell (`FourZoneDirectionCShell`), the `apps/web` portal renders `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`). Previously, this panel only displayed the run notifications inbox (`inbox-feature-panel`) without mounting the 4 building blocks of the All-in-One `Mon Assistant` screen delivered in `@orcia/ui` during Epic 10:
1. **`AssistantFoldersAndCollaborativeThreadView`** (Story 10.4): 3-tab bar (`💬 Discussion active`, `📁 Dossiers (N)`, `🕘 Historique & Recherche`), Layer 5 memory continuity (`📌 Notes du dossier`), gateway `☍ Lancer un Processus à partir de ce dossier →`, collaborative sharing (`🔒 Privé | 👥 Partagé | 📦 Espace`), and Redis turn-lock banner (`✍️ {Prénom} interroge l'assistant...`).
2. **`AssistantSpeedSelectorAndStreamView`** (Story 10.2): 3-speed conversational selector (`⚡ Rapide`, `@Agent / /Skill`, `🧠 Approfondi`), 5-layer Redis cache (`TTL 300s`, `< 5 ms`), and real-time progress log (`TTFT < 1.2s`).
3. **`AssistantCitationPillsAndArtifactCard`** (Story 10.3): deterministic citation pills (`[S1]`, `[G1]`, `[O1]`), dynamic `READ_SOURCE` filtering (`🔒 Source restreinte — Demander l'accès`), and structured artifact card protected by Lock V5 (`AD-15`).
4. **`AssistantGovernanceModalAndStudio`** (Story 10.1): Mode A modal with 3 tabs (`👤 Mes préférences`, `📦 Réglages de l'Espace`, `👁️ Assemblage complet`) and Mode B Graphic Studio under the immutable bounds `🔒 AssistantHarness` (`AD-15`).

### 1.2 GitNexus Impact Analysis (Symbols, Call Sites & Risks)
- **`gitnexus_impact` query (`InboxFeaturePanel`, `direction: "upstream"`)**:
  - Direct caller: `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx`) when `moduleKey === "inbox"` (routes `/assistant` and `/inbox`).
  - Existing tests in `apps/web/src/__tests__/i18n-and-shell.test.tsx` verify `inbox-feature-panel`, `inbox-amber-counter`, `inbox-uri-badge`, `inbox-filter-*`, `inbox-empty-state`, and `inbox-go-cockpit-btn`. We preserve 100% of these `data-testid` attributes while mounting the complete All-in-One `Mon Assistant` screen.

### 1.3 Refactoring Opportunities & Size Control (< 350 Lines)
- Extension of [`apps/web/src/i18n/locales/epic10_labels.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/i18n/locales/epic10_labels.ts) with `assistantSpeedStream`, `assistantCitations`, and `assistantFolders` (100% recursive FR/EN parity).
- Modular mounting in [`apps/web/src/features/inbox/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx) (`< 300` lines, zero hex colors, zero cross-feature imports).

---

## 2. Implementation Plan

### 2.1 Bilingual i18n Dictionary (`apps/web/src/i18n/locales/epic10_labels.ts`)
- Added typed sections `assistantSpeedStream` (`AssistantSpeedSelectorAndStreamViewLabels`), `assistantCitations` (`AssistantCitationPillsAndArtifactCardLabels`), and `assistantFolders` (`AssistantFoldersAndCollaborativeThreadViewLabels`) to `EPIC10_FR_LABELS` and `EPIC10_EN_LABELS`.

### 2.2 Mounting All-in-One `Mon Assistant` (`apps/web/src/features/inbox/index.tsx`)
- Interactive integration of the 4 `@orcia/ui` primitives:
  - `AssistantFoldersAndCollaborativeThreadView` (`📁` folder navigation, Layer 5 pinned notes editing, `PRIVATE | SHARED_SELECTED | WORKSPACE_OPEN` sharing, gateway to `/processes`),
  - `AssistantSpeedSelectorAndStreamView` (`⚡ Rapide` / `@Agent` / `🧠 Approfondi` toggle, prompt submission updating the cited answer),
  - `AssistantCitationPillsAndArtifactCard` (open source `[S1]` and restricted `READ_SOURCE=false` source `[S2]`, glossary `[G1]`, tool `[O1]`, Lock V5 artifact card with gateway to `/processes`),
  - `⚙ Réglages de l'assistant (4 niveaux)` button to show/hide `AssistantGovernanceModalAndStudio` (Mode A 3 tabs + Mode B Graphic Studio under `🔒 AssistantHarness` bounds).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created or Modified
| File | Type | Role |
|---|---|---|
| `apps/web/src/i18n/locales/epic10_labels.ts` | Modified | Bilingual FR/EN dictionaries for the 4 Epic 10 building blocks |
| `apps/web/src/features/inbox/index.tsx` | Modified | Mounting of the All-in-One `Mon Assistant` screen (`/assistant` & `/inbox`) |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | Vitest integration test verifying rendering and interactions of `Mon Assistant` (`/assistant`) |

### 3.2 Test Layer Validation (`AD-17`) & Quality
- **FR/EN i18n parity**: `100%` (`collectNestedKeys`).
- **Zero hex colors & Feature-Sliced isolation (`M11`, `AD-19`)**: `PASS`.
- **`@orcia/ui` & `@orcia/web` suite**: `pnpm turbo run lint typecheck test` `0` errors.
