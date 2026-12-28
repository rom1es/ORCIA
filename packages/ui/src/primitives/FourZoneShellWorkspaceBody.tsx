import React from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaButton } from "./DesignSystemControls";
import { FourZoneHelpAsideColumn } from "./FourZoneHelpAsideColumn";
import type {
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
import { FourZoneSidebarRail } from "./FourZoneSidebarRail";

export interface FourZoneShellWorkspaceBodyProps {
  readonly isMobile: boolean;
  readonly railCollapsed: boolean;
  readonly onToggleRailCollapsed: () => void;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly activePackKey: string;
  readonly availablePacks: readonly string[];
  readonly labels: FourZoneDirectionCShellLabels;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly hiddenMenuKeys?: readonly EightFixedMenuKey[];
  readonly onSelectMenu: (key: EightFixedMenuKey, route: string) => void;
  readonly onSelectPack?: (packKey: string) => void;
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
  readonly isDesktopOnlyRoute: boolean;
  readonly mobileDesktopRecommendedText?: string;
  readonly helpColumnOpen: boolean;
  readonly helpColumnContent?: React.ReactNode;
  readonly onCloseHelpColumn: () => void;
  readonly integratedLayout?: boolean;
  readonly children: React.ReactNode;
}

export function FourZoneShellWorkspaceBody({
  isMobile,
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
  activePlatformSection,
  activeSpaceSection,
  activeSpace,
  spaces,
  showAdminNav,
  onNavigatePlatform,
  onEnterSpace,
  onSelectSpaceSection,
  onOpenNewSpaceModal,
  isDesktopOnlyRoute,
  mobileDesktopRecommendedText,
  helpColumnOpen,
  helpColumnContent,
  onCloseHelpColumn,
  integratedLayout = false,
  children,
}: FourZoneShellWorkspaceBodyProps): React.ReactElement {
  const recommendedMsg =
    mobileDesktopRecommendedText ?? labels.mobileDesktopRecommendedText ?? "";
  const mobilePaddingClass = integratedLayout
    ? shellMode
      ? "flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden"
      : "flex min-h-0 min-w-0 flex-1 flex-col overflow-x-hidden pb-20"
    : shellMode
      ? "min-h-0 min-w-0 flex-1 overflow-x-hidden p-3"
      : "min-h-0 min-w-0 flex-1 p-3 pb-20";
  const desktopMainClass = integratedLayout
    ? "relative flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden"
    : "relative h-full min-h-0 min-w-0 flex-1 overflow-y-auto p-6";
  const desktopOverflowY = integratedLayout ? "hidden" : "auto";
  const mobileBannerClass = integratedLayout
    ? "mx-3 mt-3 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium"
    : "mb-3 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium";
  return (
    <div className={isMobile ? "flex min-h-0 flex-1 overflow-x-hidden" : "flex min-h-0 flex-1 overflow-hidden"}>
      {!isMobile && (
        <FourZoneSidebarRail
          railCollapsed={railCollapsed}
          onToggleRailCollapsed={onToggleRailCollapsed}
          activeMenuKey={activeMenuKey}
          activePackKey={activePackKey}
          availablePacks={availablePacks}
          labels={labels}
          disabledMenuKeys={disabledMenuKeys}
          hiddenMenuKeys={hiddenMenuKeys}
          onSelectMenu={onSelectMenu}
          onSelectPack={onSelectPack}
          workspaceSelectorOptions={workspaceSelectorOptions}
          activeWorkspaceSelectorId={activeWorkspaceSelectorId}
          onSelectWorkspaceFromSidebar={onSelectWorkspaceFromSidebar}
          unifiedScopeGroups={unifiedScopeGroups}
          unifiedAllSpacesOption={unifiedAllSpacesOption}
          unifiedScopeLabel={unifiedScopeLabel}
          activeUnifiedScopeId={activeUnifiedScopeId}
          onSelectUnifiedScope={onSelectUnifiedScope}
          doubleSelectorLabels={doubleSelectorLabels}
          sidebarSecondarySlot={sidebarSecondarySlot}
          renderSidebarFooter={renderSidebarFooter}
          shellMode={shellMode}
          activePlatformSection={activePlatformSection}
          activeSpaceSection={activeSpaceSection}
          activeSpace={activeSpace}
          spaces={spaces}
          showAdminNav={showAdminNav}
          onNavigatePlatform={onNavigatePlatform}
          onEnterSpace={onEnterSpace}
          onSelectSpaceSection={onSelectSpaceSection}
          onOpenNewSpaceModal={onOpenNewSpaceModal}
        />
      )}

      <main
        data-testid="four-zone-central-workspace"
        data-integrated-layout={integratedLayout ? "true" : "false"}
        className={isMobile ? mobilePaddingClass : desktopMainClass}
        style={{
          overflowY: isMobile ? undefined : desktopOverflowY,
          backgroundColor: "var(--color-bg-canvas)",
        }}
      >
        {isMobile && isDesktopOnlyRoute && recommendedMsg && (
          <div
            role="status"
            data-testid="mobile-desktop-recommended-banner"
            className={mobileBannerClass}
            style={{
              backgroundColor: "var(--color-bg-elevated)",
              borderColor: "var(--color-state-warning, var(--color-border-subtle))",
              color: "var(--color-text-primary)",
            }}
          >
            <OrciaIcon name="desktop" size={14} />
            <span>{recommendedMsg}</span>
          </div>
        )}
        {children}
      </main>

      {helpColumnOpen && (
        <FourZoneHelpAsideColumn
          isMobile={isMobile}
          labels={labels}
          helpColumnContent={helpColumnContent}
          onClose={onCloseHelpColumn}
          footer={
            onNavigatePlatform ? (
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="contextual-help-open-center-btn"
                onClick={() => onNavigatePlatform("help")}
                className="w-full justify-between"
              >
                <span>{labels.contextual?.platformSections.help ?? labels.menuEntries.help}</span>
                <OrciaIcon name="externalLink" size={13} />
              </OrciaButton>
            ) : undefined
          }
        />
      )}
    </div>
  );
}
