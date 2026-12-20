import React from "react";
import { OrciaIcon } from "../components/icons";
import { ContextualSidebarPlatformMode } from "./ContextualSidebarPlatformMode";
import { ContextualSidebarSpaceMode } from "./ContextualSidebarSpaceMode";
import { FourZoneLegacySidebarNav } from "./FourZoneLegacySidebarNav";
import type {
  ContextualShellLabels,
  DoubleScopeSelectorLabels,
  EightFixedMenuKey,
  FourZoneDirectionCShellLabels,
  PlatformSectionKey,
  ScopeOptionItem,
  ShellContextMode,
  ShellSpaceSummaryItem,
  SpaceSectionKey,
  UnifiedScopeOptionGroup,
} from "./FourZoneShellTypes";

export interface FourZoneSidebarRailProps {
  readonly railCollapsed: boolean;
  readonly onToggleRailCollapsed?: () => void;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly activePackKey: string;
  readonly availablePacks: readonly string[];
  readonly labels: FourZoneDirectionCShellLabels;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly hiddenMenuKeys?: readonly EightFixedMenuKey[];
  readonly onSelectMenu: (key: EightFixedMenuKey, route: string) => void;
  readonly onSelectPack?: (packKey: string) => void;
  readonly teamBuOptions?: readonly ScopeOptionItem[];
  readonly activeTeamBuId?: string;
  readonly onSelectTeamBu?: (scopeId: string) => void;
  readonly workspaceSelectorOptions?: readonly ScopeOptionItem[];
  readonly activeWorkspaceSelectorId?: string;
  readonly onSelectWorkspaceFromSidebar?: (scopeId: string) => void;
  readonly unifiedScopeGroups?: readonly UnifiedScopeOptionGroup[];
  readonly unifiedAllSpacesOption?: ScopeOptionItem;
  readonly unifiedScopeLabel?: string;
  readonly activeUnifiedScopeId?: string;
  readonly onSelectUnifiedScope?: (scopeId: string) => void;
  readonly doubleSelectorLabels?: DoubleScopeSelectorLabels;
  readonly sidebarSecondarySlot?: React.ReactNode;
  readonly renderSidebarFooter?: (railCollapsed: boolean) => React.ReactNode;
  readonly shellMode?: ShellContextMode;
  readonly activePlatformSection?: PlatformSectionKey | null;
  readonly activeSpaceSection?: SpaceSectionKey | null;
  readonly activeSpace?: ShellSpaceSummaryItem | null;
  readonly spaces?: readonly ShellSpaceSummaryItem[];
  readonly showAdminNav?: boolean;
  readonly onNavigatePlatform?: (section: PlatformSectionKey) => void;
  readonly onEnterSpace?: (workspaceId: string, section?: SpaceSectionKey) => void;
  readonly onSelectSpaceSection?: (section: SpaceSectionKey) => void;
  readonly onOpenNewSpaceModal?: () => void;
  readonly isDrawerVariant?: boolean;
}

function sanitizeRailToggleLabel(rawLabel: string): string {
  return rawLabel
    .replace(/\s*\(\[\)\s*$/u, "")
    .replace(/\s*\[\s*$/u, "")
    .replace(/^\]\s*/u, "")
    .trim();
}

function buildFallbackContextualLabels(
  labels: FourZoneDirectionCShellLabels,
): ContextualShellLabels {
  if (labels.contextual) return labels.contextual;
  const orgLabel = labels.menuEntries.organization ?? labels.organizationMenuLabel ?? "";
  return {
    platformGroupLabel: labels.doubleSelector?.globalPlatformLabel ?? labels.brandName ?? "",
    mySpacesGroupLabel: labels.menuEntries.spaces,
    personalSpaceLabel: labels.doubleSelector?.personalGroupLabel ?? labels.workspacePrefix,
    backToPlatformLabel: labels.menuEntries.cockpit,
    newSpaceLabel: labels.workspacePrefix,
    filterSpacesPlaceholder: labels.searchTriggerPlaceholder,
    noSpacesMatchLabel: labels.notificationsEmptyText,
    spaceWorkGroupLabel: labels.menuEntries.processes,
    spaceConfigGroupLabel: labels.menuEntries.configuration,
    switchSpaceAriaLabel: labels.workspacePrefix,
    platformSections: {
      cockpit: labels.menuEntries.cockpit,
      organization: orgLabel,
      glossary: labels.helpColumnTitle,
      finops: labels.menuEntries.finops,
      admin: labels.menuEntries.configuration,
      help: labels.menuEntries.help,
    },
    spaceSections: {
      assistant: labels.menuEntries.assistant,
      processes: labels.menuEntries.processes,
      reviews: labels.notificationsButtonLabel,
      deliverables: labels.menuEntries.spaces,
      sources: labels.workspacePrefix,
      "process-studio": labels.menuEntries.processes,
      agents: labels.menuEntries.agents,
      glossary: labels.helpColumnTitle,
      packs: labels.packSelectorLabel,
      settings: labels.menuEntries.configuration,
    },
  };
}

export function FourZoneSidebarRail({
  railCollapsed,
  onToggleRailCollapsed,
  activeMenuKey,
  activePackKey,
  availablePacks,
  labels,
  disabledMenuKeys,
  hiddenMenuKeys,
  onSelectMenu,
  onSelectPack,
  workspaceSelectorOptions,
  activeWorkspaceSelectorId,
  onSelectWorkspaceFromSidebar,
  unifiedScopeGroups,
  unifiedAllSpacesOption,
  unifiedScopeLabel,
  activeUnifiedScopeId,
  onSelectUnifiedScope,
  doubleSelectorLabels,
  sidebarSecondarySlot,
  renderSidebarFooter,
  shellMode,
  activePlatformSection = null,
  activeSpaceSection = null,
  activeSpace = null,
  spaces = [],
  showAdminNav = false,
  onNavigatePlatform,
  onEnterSpace,
  onSelectSpaceSection,
  onOpenNewSpaceModal,
  isDrawerVariant = false,
}: FourZoneSidebarRailProps): React.ReactElement {
  const effectiveCollapsed = isDrawerVariant ? false : railCollapsed;
  const sidebarWidth = isDrawerVariant
    ? "100%"
    : effectiveCollapsed
      ? "var(--sidebar-collapsed-width, 64px)"
      : "var(--sidebar-expanded-width, 240px)";
  const cleanCollapseLabel = sanitizeRailToggleLabel(labels.railCollapseLabel);
  const cleanExpandLabel = sanitizeRailToggleLabel(labels.railExpandLabel);
  const collapsedTooltip = `${cleanExpandLabel} ([)`;
  const contextualLabels = buildFallbackContextualLabels(labels);

  return (
    <aside
      data-testid={isDrawerVariant ? "mobile-contextual-sidebar" : "four-zone-sidebar"}
      data-shell-mode={shellMode ?? "legacy"}
      data-rail-collapsed={effectiveCollapsed ? "true" : "false"}
      aria-label={labels.sidebarAriaLabel}
      className={`relative flex h-full min-h-0 shrink-0 flex-col justify-between overflow-y-auto p-2 transition-all ${
        isDrawerVariant ? "" : "border-r"
      }`}
      style={{
        width: sidebarWidth,
        overflowY: "auto",
        backgroundColor: "var(--color-sidebar-bg, var(--color-bg-surface))",
        borderColor: "var(--color-sidebar-border, var(--color-border-subtle))",
      }}
    >
      <nav className="flex flex-col gap-1">
        {!isDrawerVariant && onToggleRailCollapsed && shellMode !== "space" && (
          <div
            className="mb-1 flex flex-col gap-1 border-b pb-1.5"
            style={{ borderColor: "var(--color-border-subtle)" }}
          >
            <button
              type="button"
              data-testid="sidebar-rail-toggle-btn"
              aria-label={effectiveCollapsed ? collapsedTooltip : `${cleanCollapseLabel} ([)`}
              title={effectiveCollapsed ? collapsedTooltip : undefined}
              onClick={onToggleRailCollapsed}
              className={`orcia-sidebar-rail-header ${
                effectiveCollapsed ? "justify-center px-0 py-1.5" : "justify-between px-2.5 py-1.5"
              }`}
            >
              {effectiveCollapsed ? (
                <OrciaIcon name="nav.expand" />
              ) : (
                <>
                  <span className="inline-flex items-center gap-2">
                    <OrciaIcon name="nav.collapse" />
                    <span>{cleanCollapseLabel}</span>
                  </span>
                  <kbd data-testid="sidebar-rail-shortcut-kbd" className="orcia-kbd-badge">
                    [
                  </kbd>
                </>
              )}
            </button>
          </div>
        )}

        {shellMode === "platform" && (
          <ContextualSidebarPlatformMode
            railCollapsed={effectiveCollapsed}
            activePlatformSection={activePlatformSection}
            spaces={spaces}
            showAdminNav={showAdminNav}
            disabledSections={disabledMenuKeys ? { organization: disabledMenuKeys.organization, glossary: disabledMenuKeys.organization, finops: disabledMenuKeys.finops, admin: disabledMenuKeys.configuration, help: disabledMenuKeys.help, new_space: disabledMenuKeys.spaces } : undefined}
            labels={contextualLabels}
            onNavigatePlatform={(sec) => onNavigatePlatform?.(sec)}
            onEnterSpace={(wsId) => onEnterSpace?.(wsId, "assistant")}
            onOpenNewSpaceModal={onOpenNewSpaceModal}
          />
        )}

        {shellMode === "space" && (
          <ContextualSidebarSpaceMode
            railCollapsed={effectiveCollapsed}
            activeSpace={activeSpace}
            activeSpaceSection={activeSpaceSection}
            spaces={spaces}
            labels={contextualLabels}
            collapseLabel={cleanCollapseLabel}
            expandLabel={cleanExpandLabel}
            isDrawerVariant={isDrawerVariant}
            onToggleRailCollapsed={onToggleRailCollapsed}
            onBackToPlatform={() => onNavigatePlatform?.("cockpit")}
            onEnterSpace={(wsId, sec) => onEnterSpace?.(wsId, sec)}
            onSelectSpaceSection={(sec) => onSelectSpaceSection?.(sec)}
            onOpenNewSpaceModal={onOpenNewSpaceModal}
          />
        )}

        {!shellMode && (
          <FourZoneLegacySidebarNav
            railCollapsed={effectiveCollapsed}
            activeMenuKey={activeMenuKey}
            labels={labels}
            disabledMenuKeys={disabledMenuKeys}
            hiddenMenuKeys={hiddenMenuKeys}
            onSelectMenu={onSelectMenu}
            workspaceSelectorOptions={workspaceSelectorOptions}
            activeWorkspaceSelectorId={activeWorkspaceSelectorId}
            onSelectWorkspaceFromSidebar={onSelectWorkspaceFromSidebar}
            unifiedScopeGroups={unifiedScopeGroups}
            unifiedAllSpacesOption={unifiedAllSpacesOption}
            unifiedScopeLabel={unifiedScopeLabel}
            activeUnifiedScopeId={activeUnifiedScopeId}
            onSelectUnifiedScope={onSelectUnifiedScope}
            doubleSelectorLabels={doubleSelectorLabels}
          />
        )}

        {!effectiveCollapsed && sidebarSecondarySlot}
      </nav>

      <div className="mt-3 flex flex-col gap-1">
        {renderSidebarFooter && (
          <div
            data-testid="sidebar-footer-actions"
            className="flex flex-col gap-1 border-t pt-2"
            style={{ borderColor: "var(--color-border-subtle)" }}
          >
            {renderSidebarFooter(effectiveCollapsed)}
          </div>
        )}

        {!shellMode && Boolean(onSelectPack) && availablePacks.length > 0 && (
          <div className="border-t pt-2" style={{ borderColor: "var(--color-border-subtle)" }}>
            {!effectiveCollapsed && (
              <label
                htmlFor="sidebar-pack-selector-input"
                className="mb-1 block text-[11px] font-medium"
                style={{ color: "var(--color-text-secondary)" }}
              >
                {labels.packSelectorLabel}
              </label>
            )}
            <select
              id="sidebar-pack-selector-input"
              data-testid="sidebar-pack-selector"
              value={activePackKey}
              onChange={(e) => onSelectPack?.(e.target.value)}
              className="w-full rounded border px-2 py-1 font-mono text-xs"
              style={{
                backgroundColor: "var(--color-bg-elevated)",
                borderColor: "var(--color-border-subtle)",
                color: "var(--color-text-primary)",
              }}
            >
              {availablePacks.map((pack) => (
                <option key={pack} value={pack}>
                  {pack}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>
    </aside>
  );
}
