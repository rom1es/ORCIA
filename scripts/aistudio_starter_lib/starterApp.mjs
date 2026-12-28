/**
 * Generated barrel (`src/design-system/index.ts`) and starter demonstrator (`src/App.tsx`).
 */

export function buildDesignSystemBarrel() {
  return `export {
  OrciaAlertBanner,
  OrciaButton,
  OrciaDialog,
  OrciaDropdownMenu,
  OrciaInput,
  OrciaRadixSelect,
  OrciaSectionCard,
  OrciaSelect,
  OrciaSwitch,
  OrciaTabBar,
  OrciaTextarea,
  OrciaTooltip,
  type OrciaAlertBannerProps,
  type OrciaAlertTone,
  type OrciaButtonProps,
  type OrciaButtonVariant,
  type OrciaDialogProps,
  type OrciaDropdownMenuItem,
  type OrciaDropdownMenuProps,
  type OrciaInputProps,
  type OrciaRadixSelectOption,
  type OrciaRadixSelectProps,
  type OrciaSectionCardProps,
  type OrciaSelectProps,
  type OrciaSwitchProps,
  type OrciaTabBarProps,
  type OrciaTabItem,
  type OrciaTextareaProps,
  type OrciaTooltipProps,
} from "./primitives/DesignSystemControls";
export {
  OrciaDrawer,
  type OrciaDrawerProps,
} from "./primitives/OrciaDrawer";
export {
  OrciaDataCard,
  type OrciaDataCardProps,
} from "./primitives/OrciaDataCard";
export {
  OrciaPageHeader,
  type OrciaPageHeaderProps,
} from "./primitives/OrciaPageHeader";
export {
  OrciaIntegratedPageHeader,
  type OrciaIntegratedPageHeaderProps,
} from "./primitives/OrciaIntegratedPageHeader";
export {
  OrciaToastContainer,
  type OrciaToastContainerProps,
  type OrciaToastItem,
  type OrciaToastTone,
} from "./primitives/OrciaToastContainer";
export {
  OrciaTabStrip,
  type OrciaTabStripItem,
  type OrciaTabStripProps,
  type OrciaTabStripVariant,
} from "./primitives/OrciaTabStrip";
export {
  OrciaSearchableSelect,
  type OrciaSearchableSelectOption,
  type OrciaSearchableSelectProps,
} from "./primitives/OrciaSearchableSelect";
export {
  OrciaPasswordInput,
  type OrciaPasswordInputProps,
} from "./primitives/OrciaPasswordInput";
export {
  OrciaSpinner,
  type OrciaSpinnerProps,
  type OrciaSpinnerSize,
} from "./primitives/OrciaSpinner";
export {
  StatusBadge,
  type StatusBadgeProps,
  type StatusBadgeTone,
} from "./primitives/StatusBadge";
export {
  SecretField,
  type SecretFieldLabels,
  type SecretFieldProps,
  type UiSecretAction,
  type UiSecretInputValue,
  type UiSecretStatus,
} from "./primitives/SecretField";
export {
  HumanLedAnchorCard,
  type HumanLedAnchorCardLabels,
  type HumanLedAnchorCardProps,
} from "./primitives/HumanLedAnchorCard";
export {
  AutonomousExecutionBadge,
  type AutonomousExecutionBadgeLabels,
  type AutonomousExecutionBadgeProps,
} from "./primitives/AutonomousExecutionBadge";
export {
  WorkflowPortAnchor,
  type WorkflowPortAnchorProps,
  type WorkflowPortAnchorTone,
} from "./primitives/WorkflowPortAnchor";
export {
  AccessibleModalDialog,
  handleRgaaSubmitKeyDown,
  RgaaDialogFooterActions,
  RgaaModalDialog,
  RgaaModalFrame,
  RgaaUnsavedChangesAlert,
  useUnsavedChangesDialogGuard,
  type RgaaDialogFooterActionsProps,
  type RgaaModalDialogLabels,
  type RgaaModalDialogProps,
  type RgaaModalGuardLabels,
  type RgaaUnsavedChangesAlertProps,
  type UseUnsavedChangesDialogGuardOptions,
  type UseUnsavedChangesDialogGuardResult,
} from "./components/RgaaModalDialog";
export {
  ContextualInfoTriggerButton,
  type ContextualInfoTriggerButtonProps,
} from "./components/ContextualInfoTriggerButton";
export {
  getOrciaIconDefinition,
  getOrciaIconGlyph,
  hasCustomGlyphOverride,
  ORCIA_ICON_SVG_PATHS,
  ORCIA_ICONS,
  OrciaIcon,
  type OrciaIconCategory,
  type OrciaIconDefinition,
  type OrciaIconName,
  type OrciaIconProps,
} from "./components/icons";
export {
  resolveResponsiveBreakpoint,
  useResponsiveBreakpoint,
  type ResponsiveBreakpointTier,
  type UseResponsiveBreakpointResult,
} from "./hooks/useResponsiveBreakpoint";
`;
}

export function buildStarterAppTsx() {
  return `import React, { useState } from "react";
import {
  OrciaButton,
  OrciaDataCard,
  OrciaPageHeader,
  OrciaTabBar,
  StatusBadge,
  type OrciaTabItem,
} from "./design-system";

type StarterTabKey = "overview" | "tokens" | "components";

const STARTER_TABS: readonly OrciaTabItem<StarterTabKey>[] = [
  { key: "overview", label: "Overview" },
  { key: "tokens", label: "Tokens" },
  { key: "components", label: "Components" },
];

export function App(): React.ReactElement {
  const [activeTab, setActiveTab] = useState<StarterTabKey>("overview");
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    if (typeof document !== "undefined" && document.documentElement.dataset.theme === "dark") {
      return "dark";
    }
    return "light";
  });

  const handleToggleTheme = (): void => {
    const nextTheme = theme === "light" ? "dark" : "light";
    setTheme(nextTheme);
    document.documentElement.dataset.theme = nextTheme;
    try {
      window.localStorage.setItem("orcia_theme", nextTheme);
    } catch {
      // Ignore storage failures in restricted preview sandboxes.
    }
  };

  return (
    <div style={{ height: "100%", overflowY: "auto", padding: "24px" }}>
      <main
        className="orcia-ds-page"
        style={{ maxWidth: "1080px", margin: "0 auto", gap: "20px" }}
      >
        <OrciaPageHeader
          title="ORCIA Design System Starter"
          subtitle="Direction C primitives and tokens exported for Google AI Studio prototypes."
          icon="brandLogo"
          contextBadge={<StatusBadge label={theme === "dark" ? "Dark" : "Light"} tone="cobalt" pill />}
          secondaryActions={
            <OrciaButton variant="secondary" onClick={handleToggleTheme}>
              {theme === "light" ? "Switch to dark theme" : "Switch to light theme"}
            </OrciaButton>
          }
          primaryAction={
            <OrciaButton variant="primary" onClick={() => setActiveTab("components")}>
              Explore primitives
            </OrciaButton>
          }
        />

        <OrciaTabBar
          ariaLabel="Starter sections"
          tabs={STARTER_TABS}
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          panels={{
            overview: (
              <OrciaDataCard
                title="Ready for prototyping"
                subtitle="Strict look-and-feel separation aligned with AD-22."
                icon="sparkles"
                metaBadge={<StatusBadge label="AD-22" tone="emerald" monospace />}
              >
                <p style={{ margin: 0, color: "var(--color-muted-foreground)" }}>
                  Import all primitives from <code>./design-system</code> and rely solely on{" "}
                  <code>var(--color-*)</code> tokens and <code>.orcia-ds-*</code> classes.
                </p>
                <div className="orcia-ds-row">
                  <OrciaButton variant="primary" onClick={() => setActiveTab("tokens")}>
                    View token rules
                  </OrciaButton>
                  <OrciaButton variant="secondary" onClick={handleToggleTheme}>
                    Toggle theme
                  </OrciaButton>
                </div>
              </OrciaDataCard>
            ),
            tokens: (
              <OrciaDataCard
                title="Semantic palette and theming"
                subtitle="Raw hex colors stay strictly inside src/design-system/styles/orcia-tokens.css."
                icon="dna"
              >
                <div className="orcia-ds-row">
                  <StatusBadge label="Cobalt Primary" tone="cobalt" />
                  <StatusBadge label="Gate Emerald" tone="emerald" />
                  <StatusBadge label="Arbitration Amber" tone="amber" />
                  <StatusBadge label="Ontology Cyan" tone="cyan" />
                  <StatusBadge label="Stale Crimson" tone="crimson" />
                  <StatusBadge label="Neutral" tone="neutral" />
                </div>
              </OrciaDataCard>
            ),
            components: (
              <OrciaDataCard
                title="Button hierarchy"
                subtitle="Use one primary action per page header."
                icon="tools"
              >
                <div className="orcia-ds-row">
                  <OrciaButton variant="primary">Primary</OrciaButton>
                  <OrciaButton variant="secondary">Secondary</OrciaButton>
                  <OrciaButton variant="danger">Danger</OrciaButton>
                  <OrciaButton variant="ghost">Ghost</OrciaButton>
                </div>
              </OrciaDataCard>
            ),
          }}
        />
      </main>
    </div>
  );
}
`;
}
