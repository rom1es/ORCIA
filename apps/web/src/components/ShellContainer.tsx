import {
  FourZoneDirectionCShell,
  type EightFixedMenuKey,
  type PlatformSectionKey,
  type SpaceSectionKey,
  type UiModuleKey,
  type UiUserSettingsTabKey,
} from "@orcia/ui";
import React, { useCallback, useState } from "react";
import { useI18n } from "../i18n";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { writeAssistantPrefillPrompt } from "./agentsAndSkillsBridgeStore";
import { useOrciaNavigation } from "./navigationAdapter";
import { OrciaToastProvider } from "./OrciaToastProvider";
import { PlatformSetupProvider, usePlatformSetup } from "./platformSetupStore";
import {
  clearLastVisitedWorkspaceId,
  clearTransientSpaceState,
} from "./sessionLastVisitedSpace";
import {
  ShellCentralWorkspaceBody,
  ShellHydratingLoaderView,
  ShellUnauthenticatedView,
} from "./ShellAuthFallbackView";
import { deriveShellScopeAndBreadcrumbs } from "./shellBreadcrumbAndScope";
import { ShellContainerModals } from "./ShellContainerModals";
import {
  ShellNavigationContext,
  useShellNavigation,
  type ShellNavigationContextValue,
} from "./shellNavigationContext";
import {
  DEFAULT_SHELL_MODULES,
  EMPTY_DEFAULT_SCOPES,
  evaluateScopeModuleVisibility,
  isDesktopOnlyMobileRoute,
  mapEightMenuKeyToModule,
  resolveActiveMobileBottomTab,
  resolveEightMenuKeyFromModule,
  resolveModuleFromPathname,
} from "./shellPresets";
import { renderShellSidebarFooter } from "./ShellSidebarFooter";
import { ShellUserSettingsModal } from "./ShellUserSettingsModal";
import { renderShellZone4HelpColumn } from "./shellZone4HelpWiring";
import { useShellAutonomousSupervision } from "./useShellAutonomousSupervision";
import { useShellNotificationClaimActions } from "./useShellNotificationClaimActions";
import {
  clearSavedActiveScopeId,
  useShellAuthRedirects,
  useShellContainerState,
} from "./useShellContainerState";
import { useSidebarAccountSettings } from "./useSidebarAccountSettings";

export {
  DEFAULT_SHELL_MODULES, EMPTY_DEFAULT_SCOPES, evaluateScopeModuleVisibility,
  mapEightMenuKeyToModule, resolveEightMenuKeyFromModule, resolveModuleFromPathname,
  useShellNavigation, type ShellNavigationContextValue,
};

const PLATFORM_SECTION_ROUTES: Record<PlatformSectionKey, string> = {
  cockpit: "/cockpit",
  organization: "/organization",
  glossary: "/organization?tab=glossary",
  finops: "/finops",
  admin: "/admin",
  help: "/help",
};

function InnerShellContainer({
  children,
  onNavigate,
  integratedLayout = false,
}: {
  children: React.ReactNode;
  onNavigate?: (href: string) => void;
  integratedLayout?: boolean;
}) {
  const { locale, isFr, dictionary, setLocale } = useI18n();
  const { pathname, navigateTo } = useOrciaNavigation();
  const setup = usePlatformSetup();
  const {
    isInitialLoading, platformAdmin, orgUnits, workspaces,
    catalogItems, ontologyConcepts, runs, createPlatformAdmin, createWorkspace,
    accostageCounts,
  } = setup;
  const auth = useAuthSessionStore();
  const [userSettingsActiveTab, setUserSettingsActiveTab] = useState<UiUserSettingsTabKey>("GENERAL");
  const accountSettings = useSidebarAccountSettings({
    locale,
    modalOpen: auth.userSettingsModalOpen,
    activeTab: userSettingsActiveTab,
    labels: dictionary.userAccountAndSettings,
    onLocaleChange: setLocale,
  });
  const { theme: currentTheme, handleUpdatePreferences } = accountSettings;
  const handleToggleTheme = useCallback(() => {
    const resolvedTheme =
      currentTheme === "dark" ||
      (currentTheme === "system" &&
        typeof window !== "undefined" &&
        window.matchMedia?.("(prefers-color-scheme: dark)").matches)
        ? "dark"
        : "light";
    void handleUpdatePreferences({
      theme: resolvedTheme === "light" ? "dark" : "light",
    });
  }, [currentTheme, handleUpdatePreferences]);

  const state = useShellContainerState(runs.length, pathname, {
    isAuthenticated: auth.isAuthenticated,
    currentUserEmail: auth.email,
  });
  const dispatchNavigation = useCallback(
    (href: string) => (onNavigate ? onNavigate(href) : navigateTo(href)),
    [navigateTo, onNavigate],
  );
  const isShowcaseStandalone = Boolean(pathname?.startsWith("/showcase"));
  const adminCreated = Boolean(accostageCounts?.adminCreated || platformAdmin !== null);
  const isAdminModalOpen = !isShowcaseStandalone && !adminCreated && !state.adminModalDismissed;

  useShellAuthRedirects({
    isHydrating: auth.isHydrating, isInitialLoading, isAuthenticated: auth.isAuthenticated,
    isAdminModalOpen, isShowcaseStandalone, pathname, hydrateSession: auth.hydrateSession, dispatchNavigation,
  });

  const isSupervisionHydrated = !auth.isHydrating && auth.isAuthenticated && !isInitialLoading;
  const { lastClaimEvent, autonomousRuns, inboxNotifications, refreshNotifications } =
    useShellAutonomousSupervision({
      isAuthenticated: auth.isAuthenticated,
      isHydrated: isSupervisionHydrated,
      selectedScope: { id: state.activeScopeId, level: state.activeScopeId ? "WORKSPACE" : "GLOBAL" },
      workspaces, currentUserEmail: auth.email,
    });
  const notificationClaimActions = useShellNotificationClaimActions({
    locale,
    activeScopeId: state.activeScopeId,
    inboxNotifications,
    fallbackWorkspaceId: workspaces[0]?.workspaceId,
    onRefresh: refreshNotifications,
  });
  const derived = deriveShellScopeAndBreadcrumbs({
    pathname, locale, auth, setup,
    activeScopeId: state.activeScopeId,
    spacePacksCountByWs: state.spacePacksCountByWs,
    spaceSourcesCountByWs: state.spaceSourcesCountByWs,
    selectedModuleOverride: state.selectedModuleOverride, selectedMenuKeyOverride: state.selectedMenuKeyOverride,
    dictionary, autonomousRuns, inboxNotifications, lastClaimEvent,
  });

  const isHelpCenterRoute = Boolean(pathname?.startsWith("/help"));
  const hideSidebarShowcaseBtn = isHelpCenterRoute || Boolean(pathname?.startsWith("/ontology"));
  const selectModuleAndNavigate = (menuKey: EightFixedMenuKey | null, moduleKey: UiModuleKey, route: string) => {
    state.setSelectedMenuKeyOverride(menuKey);
    state.setSelectedModuleOverride(moduleKey);
    dispatchNavigation(route);
  };
  const handleEnterSpace = (workspaceId: string, section?: SpaceSectionKey): void => {
    if (workspaceId && workspaceId !== state.activeScopeId) clearTransientSpaceState();
    dispatchNavigation(`/spaces/${encodeURIComponent(workspaceId)}/${section ?? derived.activeSpaceSection ?? "assistant"}`);
  };
  const handleSelectSpaceSection = (section: SpaceSectionKey): void => {
    if (!state.activeScopeId) return;
    const targetSection = section === "process-studio" ? "processes" : section;
    dispatchNavigation(`/spaces/${encodeURIComponent(state.activeScopeId)}/${targetSection}`);
  };

  if (!isShowcaseStandalone && (auth.isHydrating || (isInitialLoading && !auth.isAuthenticated))) {
    return <ShellHydratingLoaderView isFr={isFr} />;
  }
  if (!isShowcaseStandalone && !auth.isAuthenticated && !isAdminModalOpen) {
    return (
      <ShellUnauthenticatedView
        onReopenDay0Setup={!adminCreated ? () => state.setAdminModalDismissed(false) : undefined}
        reopenDay0SetupLabel={dictionary.firstBootAdminModal.reopenSetupCta}
      />
    );
  }

  return (
    <ShellNavigationContext.Provider
      value={{
        activeModuleKey: derived.safeModuleKey, activeMenuKey: derived.activeMenuKey,
        activeScopeId: state.activeScopeId,
        setActiveScopeId: (nextId) => {
          if (nextId && nextId !== "scope-global") handleEnterSpace(nextId);
        },
        activeSpacePacksCount: derived.activeSpace?.activePacksCount,
        setActiveSpacePacksCount: state.setActiveSpacePacksCount,
        activeSpaceSourcesCount: derived.activeSpace?.connectedSourcesCount,
        setActiveSpaceSourcesCount: state.setActiveSpaceSourcesCount,
        openNewSpaceModal: () => state.setNewSpaceModalOpen(true),
        openCommandPalette: () => state.setSearchModalOpen(true),
        helpColumnOpen: state.helpColumnOpen,
        toggleHelpColumn: () => state.setHelpColumnOpen((prev) => !prev),
        activeHelpSectionId: state.activeHelpSectionId,
        disabledMenuKeys: derived.disabledMenuKeys, navigateToRoute: dispatchNavigation,
        openHelpSection: (sectionId) => { state.setHelpColumnOpen(true); state.setActiveHelpSectionId(sectionId); },
      }}
    >
      <FourZoneDirectionCShell
        shellMode={derived.shellMode} activePlatformSection={derived.activePlatformSection}
        activeSpaceSection={derived.activeSpaceSection} activeSpace={derived.activeSpace}
        spaces={derived.shellSpaces} showAdminNav={derived.showConfigurationMenu}
        onNavigatePlatform={(sec) => dispatchNavigation(PLATFORM_SECTION_ROUTES[sec])}
        onEnterSpace={handleEnterSpace} onSelectSpaceSection={handleSelectSpaceSection}
        onOpenNewSpaceModal={() => state.setNewSpaceModalOpen(true)}
        activeMenuKey={derived.activeMenuKey} breadcrumbItems={derived.breadcrumbItems}
        onNavigateBreadcrumb={dispatchNavigation} activeWorkspaceName={derived.activeWorkspaceName}
        activeScopeId={state.activeScopeId}
        onNavigateHome={() => selectModuleAndNavigate("cockpit", "cockpit", "/cockpit")}
        isDesktopOnlyRoute={isDesktopOnlyMobileRoute(pathname)}
        activeMobileBottomTab={resolveActiveMobileBottomTab(pathname)}
        onSelectMobileBottomTab={(tab) => {
          if (tab === "cockpit") selectModuleAndNavigate("cockpit", "cockpit", "/cockpit");
          else if (tab === "assistant" && !derived.disabledMenuKeys.assistant) {
            const targetWsId = state.activeScopeId || workspaces[0]?.workspaceId;
            const assistantTarget = targetWsId
              ? `/spaces/${encodeURIComponent(targetWsId)}/assistant`
              : "/cockpit";
            selectModuleAndNavigate("assistant", "inbox", assistantTarget);
          } else if (tab === "decisions") {
            const targetWsId = state.activeScopeId || workspaces[0]?.workspaceId;
            const reviewsTarget = targetWsId
              ? `/spaces/${encodeURIComponent(targetWsId)}/reviews`
              : "/cockpit";
            selectModuleAndNavigate("cockpit", "inbox", reviewsTarget);
          }
        }}
        activePackKey="" availablePacks={[]}
        userDisplayName={derived.effectiveDisplayName} userHatLabel={derived.userHatLabel}
        pendingDecisionsTotal={derived.hasAuthenticatedIdentity ? runs.length : 0}
        notifications={derived.notificationItems}
        onSelectNotification={(item) => {
          if (item.targetRoute === "#change-password") auth.openUserSettingsModalAtTab("ACCOUNT_SECURITY");
          else if (item.targetRoute) dispatchNavigation(item.targetRoute);
        }}
        onClaimNotification={notificationClaimActions.claimNotification}
        onReleaseNotification={notificationClaimActions.releaseNotification}
        labels={{
          ...dictionary.fourZoneShell,
          presenceClaimLabels: dictionary.inboxAndClaims.presencePill,
        }} viewportWidth={state.viewportWidth}
        disabledMenuKeys={derived.disabledMenuKeys}
        hiddenMenuKeys={derived.showConfigurationMenu ? [] : ["configuration"]}
        helpColumnOpen={isHelpCenterRoute ? false : state.helpColumnOpen}
        helpColumnToggleDisabled={isHelpCenterRoute}
        mobileDrawerCloseSignal={`${pathname ?? ""}:${String(auth.userSettingsModalOpen)}`}
        onHelpColumnOpenChange={(nextOpen) => !isHelpCenterRoute && state.setHelpColumnOpen(nextOpen)}
        onSelectMenu={(menuKey) => {
          const mapped = mapEightMenuKeyToModule(menuKey);
          const targetWsId = state.activeScopeId || workspaces[0]?.workspaceId;
          let targetRoute = mapped.route;
          if (menuKey === "assistant" || menuKey === "processes" || menuKey === "agents" || menuKey === "spaces") {
            const section = menuKey === "spaces" ? "settings" : menuKey;
            targetRoute = targetWsId ? `/spaces/${encodeURIComponent(targetWsId)}/${section}` : "/cockpit";
          }
          selectModuleAndNavigate(menuKey, mapped.moduleKey, targetRoute);
        }}
        onSelectActivityMenu={(route) => selectModuleAndNavigate("finops", "finops", route)}
        onOpenSearchCommand={() => state.setSearchModalOpen(true)}
        theme={accountSettings.theme}
        onToggleTheme={auth.isAuthenticated ? handleToggleTheme : undefined}
        renderSidebarFooter={renderShellSidebarFooter({
          hasAuthenticatedIdentity: derived.hasAuthenticatedIdentity, hideSidebarShowcaseBtn, pathname,
          effectiveDisplayName: derived.effectiveDisplayName, effectiveEmail: derived.effectiveEmail,
          userRole: auth.roles[0] ?? "CONTRIBUTOR", userHatLabel: derived.userHatLabel,
          locale, dictionary, onLocaleChange: setLocale, onDispatchNavigation: dispatchNavigation,
          onLogout: () => {
            clearLastVisitedWorkspaceId();
            clearTransientSpaceState();
            clearSavedActiveScopeId();
            void auth.logoutSession().then(() => dispatchNavigation("/login"));
          },
          onOpenShowcase: () => selectModuleAndNavigate("help", "ontology", "/showcase"),
        })}
        helpColumnContent={renderShellZone4HelpColumn({
          isHelpCenterRoute, pathname, locale, activeMenuKey: derived.activeMenuKey,
          safeModuleKey: derived.safeModuleKey, activeHelpSectionId: state.activeHelpSectionId,
          assistantDisabled: Boolean(derived.disabledMenuKeys.assistant),
          fallbackWorkspaceId: state.activeScopeId || workspaces[0]?.workspaceId,
          dictionary,
          hasOnNavigateProp: Boolean(onNavigate), onSelectModuleAndNavigate: selectModuleAndNavigate,
          onDispatchNavigation: dispatchNavigation,
        })}
        integratedLayout={integratedLayout}
      >
        <ShellCentralWorkspaceBody
          lastSyncError={setup.lastSyncError} mustChangePassword={auth.mustChangePassword} isFr={isFr}
          onOpenAccountSecurity={() => auth.openUserSettingsModalAtTab("ACCOUNT_SECURITY")}
          integratedLayout={integratedLayout}
        >
          {children}
        </ShellCentralWorkspaceBody>
      </FourZoneDirectionCShell>

      <ShellContainerModals
        isFr={isFr} isAdminModalOpen={isAdminModalOpen} searchModalOpen={state.searchModalOpen}
        newSpaceModalOpen={state.newSpaceModalOpen} pathname={pathname} activeScopeId={state.activeScopeId}
        isPlatformAdmin={derived.showConfigurationMenu}
        primaryWorkflowKey={setup.workflows[0]?.workflowKey}
        orgUnits={orgUnits} workspaces={workspaces} catalogItems={catalogItems} ontologyConcepts={ontologyConcepts}
        labels={dictionary.topHeaderSearch} disabledMenuKeys={derived.disabledMenuKeys}
        onDismissAdminModal={() => state.setAdminModalDismissed(true)}
        onCreatePlatformAdmin={createPlatformAdmin} onCreateWorkspace={createWorkspace}
        onCloseNewSpaceModal={() => state.setNewSpaceModalOpen(false)}
        onCloseSearchModal={() => state.setSearchModalOpen(false)}
        onDispatchNavigation={dispatchNavigation}
        onOpenAssistantFromSearch={(query) => {
          if (query.trim()) writeAssistantPrefillPrompt(query.trim());
          const targetWsId = state.activeScopeId || workspaces[0]?.workspaceId;
          const target = targetWsId ? `/spaces/${encodeURIComponent(targetWsId)}/assistant` : "/cockpit";
          if (onNavigate) selectModuleAndNavigate("assistant", "inbox", target);
          else dispatchNavigation(target);
        }}
      />
      {auth.isAuthenticated && (
        <ShellUserSettingsModal
          userEmail={derived.effectiveEmail} userRole={auth.roles[0] ?? "CONTRIBUTOR"} locale={locale}
          labels={dictionary.userAccountAndSettings} onLocaleChange={setLocale}
          settings={accountSettings} activeTab={userSettingsActiveTab} onSelectTab={setUserSettingsActiveTab}
          onNavigate={(href) => {
            if (href === "/assistant") {
              const targetWsId = state.activeScopeId || workspaces[0]?.workspaceId;
              dispatchNavigation(targetWsId ? `/spaces/${encodeURIComponent(targetWsId)}/assistant` : "/cockpit");
              return;
            }
            dispatchNavigation(href);
          }}
        />
      )}
    </ShellNavigationContext.Provider>
  );
}

export function ShellContainer({
  children,
  onNavigate,
  integratedLayout = false,
}: {
  children: React.ReactNode;
  onNavigate?: (href: string) => void;
  integratedLayout?: boolean;
}) {
  return (
    <OrciaToastProvider>
      <PlatformSetupProvider>
        <InnerShellContainer onNavigate={onNavigate} integratedLayout={integratedLayout}>
          {children}
        </InnerShellContainer>
      </PlatformSetupProvider>
    </OrciaToastProvider>
  );
}
