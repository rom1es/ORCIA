import React from "react";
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
import { MobileShellNavigationDrawer } from "./MobileCompanionBottomBar";
import { OrciaDrawer } from "./OrciaDrawer";

export interface FourZoneMobileNavigationSlotProps {
  readonly isMobile: boolean;
  readonly mobileMenuOpen: boolean;
  readonly onMobileMenuOpenChange: (open: boolean) => void;
  readonly shellMode?: ShellContextMode;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly activePackKey: string;
  readonly availablePacks: readonly string[];
  readonly labels: FourZoneDirectionCShellLabels;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly hiddenMenuKeys?: readonly EightFixedMenuKey[];
  readonly onSelectMenu: (key: EightFixedMenuKey, route: string) => void;
  readonly workspaceSelectorOptions?: readonly ScopeOptionItem[];
  readonly activeWorkspaceSelectorId?: string;
  readonly onSelectWorkspaceFromSidebar?: (scopeId: string) => void;
  readonly unifiedScopeGroups?: readonly UnifiedScopeOptionGroup[];
  readonly unifiedAllSpacesOption?: ScopeOptionItem;
  readonly unifiedScopeLabel?: string;
  readonly activeUnifiedScopeId?: string;
  readonly onSelectUnifiedScope?: (scopeId: string) => void;
  readonly doubleSelectorLabels?: DoubleScopeSelectorLabels;
  readonly renderSidebarFooter?: (railCollapsed: boolean) => React.ReactNode;
  readonly activePlatformSection?: PlatformSectionKey | null;
  readonly activeSpaceSection?: SpaceSectionKey | null;
  readonly activeSpace?: ShellSpaceSummaryItem | null;
  readonly spaces?: readonly ShellSpaceSummaryItem[];
  readonly showAdminNav?: boolean;
  readonly onNavigatePlatform?: (section: PlatformSectionKey) => void;
  readonly onEnterSpace?: (workspaceId: string, section?: SpaceSectionKey) => void;
  readonly onSelectSpaceSection?: (section: SpaceSectionKey) => void;
  readonly onOpenNewSpaceModal?: () => void;
}

export function FourZoneMobileNavigationSlot({
  isMobile,
  mobileMenuOpen,
  onMobileMenuOpenChange,
  shellMode,
  activeMenuKey,
  activePackKey,
  availablePacks,
  labels,
  disabledMenuKeys,
  hiddenMenuKeys,
  onSelectMenu,
  workspaceSelectorOptions,
  activeWorkspaceSelectorId,
  onSelectWorkspaceFromSidebar,
  unifiedScopeGroups,
  unifiedAllSpacesOption,
  unifiedScopeLabel,
  activeUnifiedScopeId,
  onSelectUnifiedScope,
  doubleSelectorLabels,
  renderSidebarFooter,
  activePlatformSection,
  activeSpaceSection,
  activeSpace,
  spaces,
  showAdminNav,
  onNavigatePlatform,
  onEnterSpace,
  onSelectSpaceSection,
  onOpenNewSpaceModal,
}: FourZoneMobileNavigationSlotProps): React.ReactElement | null {
  if (!isMobile) return null;

  if (shellMode) {
    return (
      <OrciaDrawer
        open={mobileMenuOpen}
        onOpenChange={onMobileMenuOpenChange}
        side="left"
        mode="overlay"
        title={labels.sidebarAriaLabel}
        closeLabel={labels.sidebarAriaLabel}
        testId="mobile-navigation-drawer"
        widthClassName="w-[260px] max-w-[85vw]"
      >
        <FourZoneSidebarRail
          isDrawerVariant
          railCollapsed={false}
          activeMenuKey={activeMenuKey}
          activePackKey={activePackKey}
          availablePacks={availablePacks}
          labels={labels}
          disabledMenuKeys={disabledMenuKeys}
          hiddenMenuKeys={hiddenMenuKeys}
          onSelectMenu={(key, route) => {
            onMobileMenuOpenChange(false);
            onSelectMenu(key, route);
          }}
          renderSidebarFooter={renderSidebarFooter}
          shellMode={shellMode}
          activePlatformSection={activePlatformSection}
          activeSpaceSection={activeSpaceSection}
          activeSpace={activeSpace}
          spaces={spaces}
          showAdminNav={showAdminNav}
          onNavigatePlatform={(sec) => {
            onMobileMenuOpenChange(false);
            onNavigatePlatform?.(sec);
          }}
          onEnterSpace={(wsId, sec) => {
            onMobileMenuOpenChange(false);
            onEnterSpace?.(wsId, sec);
          }}
          onSelectSpaceSection={(sec) => {
            onMobileMenuOpenChange(false);
            onSelectSpaceSection?.(sec);
          }}
          onOpenNewSpaceModal={() => {
            onMobileMenuOpenChange(false);
            onOpenNewSpaceModal?.();
          }}
        />
      </OrciaDrawer>
    );
  }

  return (
    <MobileShellNavigationDrawer
      open={mobileMenuOpen}
      activeMenuKey={activeMenuKey}
      labels={labels}
      disabledMenuKeys={disabledMenuKeys}
      hiddenMenuKeys={hiddenMenuKeys}
      workspaceSelectorOptions={workspaceSelectorOptions}
      activeWorkspaceSelectorId={activeWorkspaceSelectorId}
      onSelectWorkspaceFromSidebar={onSelectWorkspaceFromSidebar}
      unifiedScopeGroups={unifiedScopeGroups}
      unifiedAllSpacesOption={unifiedAllSpacesOption}
      unifiedScopeLabel={unifiedScopeLabel}
      activeUnifiedScopeId={activeUnifiedScopeId}
      onSelectUnifiedScope={onSelectUnifiedScope}
      doubleSelectorLabels={doubleSelectorLabels}
      renderSidebarFooter={renderSidebarFooter}
      onSelectMenu={onSelectMenu}
      onClose={() => onMobileMenuOpenChange(false)}
    />
  );
}
