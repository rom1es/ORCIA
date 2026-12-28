/**
 * Compact AI-ready DESIGN.md contract builder distilled from ORCIA DESIGN.md and AD-22.
 */

export function buildAiStudioDesignMd() {
  return `# ORCIA Design System — Google AI Studio Contract (Direction C)

Distilled from \`DESIGN.md\` and \`AD-22\`. Follow every rule below when generating or editing UI code in this repository.

## 1. Non-Negotiable Rules

1. **Treat \`src/design-system/\` as read-only and reuse \`./design-system\` first.** Never edit files inside \`src/design-system/\` — that folder and \`DESIGN.md\` are overwritten whenever ORCIA syncs updates via \`--ds-only\`. Always reuse primitives from \`./design-system\` and \`var(--color-*)\` tokens first; never re-implement buttons, tabs, dialogs, selects, badges, or cards from scratch, and never import \`@radix-ui/*\` directly in app code. If a new experimental primitive or missing icon is needed, create it inside \`src/proposals/\` (e.g. \`src/proposals/primitives/\` or \`src/proposals/icons/\`) so it stays safe across syncs and easy to promote back to \`@orcia/ui\`.
2. **Keep \`./design-system/styles/orcia-tokens.css\` imported once in \`src/main.tsx\`.** It is the single flattened source of truth for all CSS variables and \`.orcia-ds-*\` classes.
3. **Zero raw hex colors outside \`orcia-tokens.css\`.** Use semantic CSS variables (\`var(--color-*)\`, \`var(--radius-*)\`, \`var(--shadow-*)\`, \`var(--font-*)\`) everywhere in \`.ts\` / \`.tsx\` / custom CSS.
4. **Preserve the unified blue tab hierarchy.** Every \`OrciaTabBar\` / \`.orcia-ds-tab\` / \`[role="tab"]\` uses:
   - Active / focused (\`aria-selected="true"\`, \`:focus-visible\`): \`--color-tab-active-bg\` (#2563EB), white text (#FFFFFF), border #1D4ED8.
   - Inactive (\`aria-selected="false"\`): \`--color-tab-inactive-bg\` (#DBEAFE), hover #BFDBFE, text #1E3A8A, border #93C5FD.
5. **Reserve \`--color-human-led-violet\` (#6D28D9) exclusively for \`HumanLedAnchorCard\`.** Never apply violet to autonomous badges, buttons, headers, or charts.
6. **Preserve \`data-theme="light" | "dark"\` support.** The bootstrap script in \`index.html\` initializes \`document.documentElement.dataset.theme\` from \`localStorage("orcia_theme")\`. Never override theme variables with hardcoded light-only backgrounds.
7. **Zero raw Unicode emojis.** Use monochrome wireframe SVG icons via \`<OrciaIcon name="..." size={16} />\`.
8. **Respect RGAA 4.1 & anti-password-manager defaults.** Modals support \`Escape\` / unsaved-change confirmation (\`RgaaModalDialog\`). Inputs outside login keep \`autoComplete="off"\` and password-manager ignore attributes built into \`OrciaInput\`, \`OrciaSelect\`, \`OrciaTextarea\`, and \`OrciaPasswordInput\`.
9. **Max two font families:** \`--font-sans\` (UI & headings) and \`--font-mono\` (IDs, URIs, hashes, keyboard hints).
10. **Strict isolation:** No backend SDKs, API clients, Zustand, or router imports inside \`src/design-system/\`. Keep copy in app code and pass labels via props.

## 2. Layout Grammar (Direction C)

- Wrap screens in \`<main className="orcia-ds-page">\`.
- Start every screen with \`<OrciaPageHeader />\`, containing at most **one** primary Cobalt CTA (\`<OrciaButton variant="primary">\`).
- Group content inside \`<OrciaDataCard />\` (white card on soft sky/dark canvas with subtle border & shadow).
- Keep loading states on \`<OrciaSpinner />\` and errors/status callouts on \`<OrciaAlertBanner />\`.
- Note: \`orcia-tokens.css\` locks \`html, body, #root\` to \`100dvh\` on desktop (\`>= 768px\`). Put page scrolling on an inner container (\`height: "100%", overflowY: "auto"\`).

## 3. Core CSS Tokens

| Category | Key Variables |
| --- | --- |
| Surfaces | \`--color-surface-bg\`, \`--color-surface-card\`, \`--color-surface-muted\`, \`--color-surface-hover\`, \`--color-dock-bg\` |
| Text & Borders | \`--color-foreground\`, \`--color-muted-foreground\`, \`--color-border\`, \`--color-border-strong\`, \`--color-border-focus\` |
| Brand & Actions | \`--color-primary-cobalt\`, \`--color-primary-foreground\`, \`--color-action-primary-hover\`, \`--color-action-primary-subtle\` |
| Tabs | \`--color-tab-active-bg\`, \`--color-tab-active-fg\`, \`--color-tab-active-border\`, \`--color-tab-inactive-bg\`, \`--color-tab-inactive-hover-bg\`, \`--color-tab-inactive-fg\`, \`--color-tab-inactive-border\` |
| Semantic Status | \`--color-gate-emerald\` / \`-bg\`, \`--color-arbitration-amber\` / \`-bg\`, \`--color-ontology-cyan\` / \`-bg\`, \`--color-stale-crimson\` / \`-bg\`, \`--color-badge-cobalt-bg\` / \`-fg\` / \`-border\` |
| Human Anchor Only | \`--color-human-led-violet\`, \`--color-human-led-bg\` *(only inside \`HumanLedAnchorCard\`)* |
| Typography | \`--font-sans\`, \`--font-mono\`, \`--font-size-body\` (13.5px), \`--font-size-h3\` (15px), \`--font-size-h2\` (18px), \`--font-size-display\` (22px), \`--font-size-mono\` (12px) |
| Radii & Elevation | \`--radius-sm\` (6px), \`--radius-md\` (10px), \`--radius-lg\` (14px), \`--radius-full\` (9999px), \`--shadow-card\`, \`--shadow-dropdown\` |
| Spacing & Layers | \`--card-padding\` (20px), \`--btn-padding-y\` / \`-x\`, \`--z-overlay\`, \`--z-dialog\`, \`--z-popover\`, \`--z-tooltip\` |

## 4. Key \`.orcia-ds-*\` Utility Classes

- **Layout:** \`.orcia-ds-page\`, \`.orcia-ds-row\`, \`.orcia-ds-header\`, \`.orcia-ds-card\`, \`.orcia-bento-card\`, \`.orcia-bento-grid\`
- **Buttons:** \`.orcia-ds-btn\`, \`.orcia-ds-btn-primary\`, \`.orcia-ds-btn-secondary\`, \`.orcia-ds-btn-danger\`, \`.orcia-ds-btn-ghost\`, \`.orcia-ds-btn-sm\`, \`.orcia-ds-btn-cobalt-outline\`
- **Tabs & Pills:** \`.orcia-ds-tabs\`, \`.orcia-ds-tab\`, \`.orcia-ds-tab-panel\`, \`.orcia-ds-tab-strip\`, \`.orcia-ds-filter-pill\`
- **Forms:** \`.orcia-ds-label\`, \`.orcia-ds-input\`, \`.orcia-ds-select\`, \`.orcia-ds-textarea\`
- **Alerts:** \`.orcia-ds-alert\`, \`.orcia-ds-alert-{info|success|warning|error|cobalt|emerald|amber|crimson}\`

## 5. Component Import Catalog (\`import { ... } from "./design-system"\`)

### Layout & Navigation
- **\`OrciaPageHeader\`**: \`title\`, \`subtitle?\`, \`icon?\`, \`contextBadge?\`, \`secondaryActions?\`, \`primaryAction?\`, \`actions?\`, \`tabs?\`, \`scopeBar?\`, \`alertSlot?\`, \`testId?\`, \`className?\`
- **\`OrciaIntegratedPageHeader\`**: \`title\`, \`subtitle?\`, \`icon?\`, \`contextBadge?\`, \`secondaryActions?\`, \`actions?\`, \`primaryAction?\`, \`tabs?\`, \`scopeBar?\`, \`alertSlot?\`, \`compact?\`, \`testId?\`, \`titleTestId?\`, \`subtitleTestId?\`, \`className?\`
- **\`OrciaDataCard\`**: \`title?\`, \`subtitle?\`, \`icon?\`, \`metaBadge?\`, \`actions?\`, \`footer?\`, \`testId?\`, \`className?\`, \`children\`
- **\`OrciaSectionCard\`**: \`title\`, \`subtitle?\`, \`helpSectionId?\`, \`helpLabel?\`, \`onOpenHelpSection?\`, \`actions?\`, \`testId?\`, \`children\`
- **\`OrciaTabBar<T>\`**: \`tabs: { key, label, testId? }[]\`, \`activeTab\`, \`onSelectTab\`, \`ariaLabel\`, \`panels?\`, \`testIdPrefix?\`
- **\`OrciaTabStrip<T>\`**: \`tabs: { key, label, count?, icon?, disabled?, tooltip? }[]\`, \`activeTabId\`, \`onSelectTab\`, \`ariaLabel\`, \`variant?\`

### Controls & Inputs
- **\`OrciaButton\`**: \`variant?: "primary" | "secondary" | "danger" | "ghost"\`, \`size?: "sm" | "md"\`, \`disabledReason?\`, \`testId?\` + standard button attrs
- **\`OrciaInput\` / \`OrciaSelect\` / \`OrciaTextarea\`**: \`testId?\`, \`allowPasswordManager?\` + standard HTML element attrs
- **\`OrciaPasswordInput\`**: password field with anti-password-manager defaults & visibility toggle
- **\`OrciaSearchableSelect\`**: searchable combobox (\`options: OrciaSearchableSelectOption[]\`)
- **\`OrciaRadixSelect<T>\`**: \`value\`, \`onValueChange\`, \`options: { value, label }[]\`, \`ariaLabel\`, \`placeholder?\`, \`disabled?\`
- **\`OrciaDropdownMenu\`**: \`triggerLabel\`, \`items: { key, label, onSelect, disabled? }[]\`
- **\`OrciaSwitch\`**: \`checked\`, \`onCheckedChange\`, \`ariaLabel\`, \`disabled?\`
- **\`OrciaTooltip\`**: \`content\`, \`children\`

### Overlays & Modals
- **\`OrciaDialog\`**: \`open\`, \`onOpenChange\`, \`title\`, \`description?\`, \`closeLabel?\`, \`headerExtra?\`, \`contentClassName?\`, \`modal?\`, \`children\`
- **\`OrciaDrawer\`**: \`open\`, \`onOpenChange\`, \`title\`, \`closeLabel\`, \`side?: "left" | "right"\`, \`mode?: "overlay" | "docked"\`, \`headerActions?\`, \`footer?\`, \`children\`
- **\`RgaaModalDialog\`**: \`testId\`, \`isOpen\`, \`title\`, \`isDirty?\`, \`submitDisabled?\`, \`disabledReason?\`, \`labels: RgaaModalGuardLabels\`, \`onClose\`, \`onSubmit?\`, \`children\`

### Feedback, Governance & Utilities
- **\`StatusBadge\`**: \`label\`, \`tone?: "cobalt" | "amber" | "emerald" | "cyan" | "crimson" | "neutral"\`, \`monospace?\`, \`pill?\`
- **\`OrciaAlertBanner\`**: accessible \`[role="alert"]\` / status banner
- **\`OrciaToastContainer\`**: \`toasts\`, \`onDismiss\`, \`dismissLabel?\`, \`maxVisible?\` (\`3\`), \`autoDismissMs?\` (\`5000\`), \`testId?\`, \`className?\`
- **\`OrciaSpinner\`**: \`size?\`, \`label?\`, \`testId?\`
- **\`SecretField\`**: \`status: UiSecretStatus\`, \`labels: SecretFieldLabels\`, \`readOnly?\`, \`onSecretAction\`
- **\`HumanLedAnchorCard\`**: *exclusive owner of \`--color-human-led-violet\`* (\`sectionKey\`, \`sectionTitle\`, \`authorName\`, \`value\`, \`labels\`, \`onSignAnchor?\`)
- **\`AutonomousExecutionBadge\`**: cyan/cobalt autonomous execution pill (\`labels\`, \`runId?\`, \`triggerLabel?\`, \`runStatus?\`)
- **\`WorkflowPortAnchor\`**: circular workflow canvas port handle (\`anchorRef?\`, \`tone?: "cobalt" | "emerald" | "amber" | "crimson" | "neutral"\`, \`connected?\`, \`active?\`, \`validTarget?\`, \`ariaLabel\`, \`title?\`, \`className?\`, \`testId?\`)
- **\`ContextualInfoTriggerButton\`**: \`sectionId\`, \`label\`, \`onOpenHelpSection?\`
- **\`OrciaIcon\`**: \`name: OrciaIconName\`, \`size?\`, \`className?\` (monochrome wireframe SVG registry)
- **\`useResponsiveBreakpoint()\`**: returns \`{ viewportWidthPx, tier, isMobile, isLaptop, isDesktop }\` (\`DESKTOP >= 1280\`, \`LAPTOP 768..1279\`, \`MOBILE < 768\`)
`;
}
