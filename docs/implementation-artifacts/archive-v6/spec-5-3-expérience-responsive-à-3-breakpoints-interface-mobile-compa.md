# Technical Specification — Story 5.3 (`5-3-expérience-responsive-à-3-breakpoints-interface-mobile-compa`)

## 1. Scope & Covered Requirements
- **User Story**: `5-3-expérience-responsive-à-3-breakpoints-interface-mobile-compa`
- **Functional & Architectural Requirements**: `UX-DR16`, `NFR-A11Y-1`, `NFR-TEST-1`, `AD-17`.
- **Delivered Components**:
  1. **3-Breakpoint Responsive System (`packages/ui/src/primitives/MobileCompanionView.tsx`)**:
     - **Desktop (`>= 1280px`)**: full 3-column Bento layout.
     - **Laptop (`768px - 1279px`)**: adaptive 2-column layout.
     - **Mobile Companion (`< 768px`, e.g., `390x844`)**: single-column view driven by a 3-entry bottom tab bar:
       - `🔔 Inbox` (notification sorting & atomic *Claim*)
       - `💬 Arbitration/Chat` (human arbitration resolution & interaction with the Assistant Agent)
       - `📄 Briefing` (reading the 4-Block Review Briefing & granular chunked approval)
  2. **Explicit Restriction of Desktop-Only Features on Mobile (`UX-DR16`)**:
     - Explicit blocking of *Workflow-as-Code* YAML manifest editing, heavy multi-page artifact co-editing, and the *7. Administration* module on viewports `< 768px`, displaying the dedicated banner *"Desktop-only feature"*.
  3. **WCAG 2.2 AA Accessibility Compliance (`NFR-A11Y-1`)**:
     - Multi-signal semantic badges (**Semantic color + Dedicated icon + Explicit text label**: `✍️ Human Anchor`, `⚖️ AI Arbitration`, `🛡️ Gate`, `🚨 Stale`).
     - Real-time announcements via `aria-live="polite"` regions for notifications, SSE *Claims*, and Assistant Agent streaming.
