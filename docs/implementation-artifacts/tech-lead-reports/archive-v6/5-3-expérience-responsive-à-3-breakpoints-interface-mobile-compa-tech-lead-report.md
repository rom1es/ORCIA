# Story 5.3 — 3-Breakpoint Responsive Experience, Restricted Mobile Companion Interface (3 Tabs) & WCAG 2.2 AA Accessibility Compliance

- **Date**: `2026-10-30`
- **Story / Sprint Key**: `5-3-expérience-responsive-à-3-breakpoints-interface-mobile-compa` (`Epic 5`)
- **Author / Context**: Implementation of the 3 responsive tiers (`Desktop >= 1280px`, `Laptop 768px - 1279px`, `Mobile Companion < 768px`), the 3-bottom-tab Mobile Companion interface (`🔔 Inbox`, `💬 Arbitration/Chat`, `📄 Briefing`), explicit blocking of heavy features on mobile (`Fonctionnalité réservée au poste Desktop`, `UX-DR16`), and WCAG 2.2 AA multi-signal semantic badges (`NFR-A11Y-1`, `NFR-TEST-1`, `AD-17`).
- **Associated Commits**: `working-tree`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- An on-the-go reviewer or Tech Lead must be able to unblock their team in under 10 minutes from a smartphone (`390x844`) on critical actions (Claim, Arbitration, 4-block Briefing) while being protected against heavy operations unsuitable for mobile (YAML editing, multi-page co-editing, administration).

### 1.2 Exploration, Factorization & Volume Control
- Creation of the isolated `<MobileCompanionView />` component and the pure function `resolveResponsiveBreakpoint(viewportWidthPx)` in `packages/ui/src/primitives/MobileCompanionView.tsx` (`231` lines), zero hardcoded hex colors, 100% driven by the FR/EN i18n dictionary.

---

## 2. Implementation Plan

### 2.1 User Interface & WCAG 2.2 AA Compliance (`packages/ui/src/primitives/MobileCompanionView.tsx`)
- **Responsive tiers**: `DESKTOP` (`>= 1280px`), `LAPTOP` (`768–1279px`), `MOBILE` (`< 768px`).
- **Mobile Companion bottom tab bar (3 entries)**: `🔔 Inbox`, `💬 Arbitration/Chat`, `📄 Briefing` with chunk-based approval.
- **Desktop-Only restriction (`UX-DR16`)**: `role="alert"` banner `Fonctionnalité réservée au poste Desktop` displayed whenever a heavy feature (`YAML_EDITOR`, `HEAVY_CO_EDITING`, `ADMIN_MODULE`) is requested on mobile.
- **WCAG 2.2 AA compliance (`NFR-A11Y-1`)**:
  - Badges combining **Semantic color + Dedicated icon + Explicit label**: `✍️ Ancrage Humain`, `⚖️ Arbitrage IA`, `🛡️ Gate`, `🚨 Obsolète`.
  - `aria-live="polite"` region announcing SSE notifications and locks.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/MobileCompanionView.tsx` | Created | 3-tab Mobile Companion view, Desktop-only restriction, and WCAG 2.2 AA badges |
| `apps/web/src/i18n/locales/epic5_labels.ts` | Created | Complete FR/EN translations for Mobile Companion and WCAG badges |
| `packages/ui/src/__tests__/epic5-primitives.test.tsx` | Created | Vitest tests for the 3 breakpoints, Desktop-only banner, and WCAG badges |

### 3.2 Quantitative Results, Metrics & Quality
- **Vitest `@orcia/ui` tests**: `22 passed` (`0` TypeScript errors, `0` hardcoded hex values).
