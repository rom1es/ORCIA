import {
  OrciaPageHeader,
  OrciaTabStrip,
  PermissionGuard,
  type InferenceTierAndEffortLabels,
} from "@orcia/ui";
import { createRoute, useNavigate } from "@tanstack/react-router";
import React, { useEffect, useState } from "react";
import { usePlatformSetup } from "../components/platformSetupStore";
import { useShellNavigation } from "../components/ShellContainer";
import { SettingsAuthenticationSection } from "../features/admin/auth/SettingsAuthenticationSection";
import { SettingsForbiddenAccessView } from "../features/admin/SettingsForbiddenAccessView";
import { useI18n } from "../i18n";
import {
  SETTINGS_TAB_ICON_NAMES,
  resolveRequestedSettingsTabAccess,
  resolveSettingsAccess,
  useAuthSessionStore,
  type SettingsTabKey,
} from "../stores/authSessionStore";
import { ignoreBenignStorageError } from "../utils/benignBrowserError";
import { Route as rootRoute } from "./__root";
import { validateOrciaRouteSearch } from "./searchSchema";
import { SettingsAiModelsSection } from "./SettingsAiModelsSection";
import { SettingsIamOrganizationSection } from "./SettingsIamOrganizationSection";
import { SettingsPacksSection } from "./SettingsPacksSection";
import { SettingsSecondaryTabsSection } from "./SettingsSecondaryTabsSection";

export type SettingsSectionTab = SettingsTabKey;

export const VALID_SETTINGS_TABS: readonly string[] = [
  "iam",
  "authentication",
  "models",
  "packs",
  "connectors",
];

function resolveExplicitRequestedTab(
  requestedTab?: string,
  initialTab?: SettingsSectionTab,
): string | undefined {
  const fromProp = requestedTab?.trim() || initialTab;
  if (fromProp) return fromProp;
  try {
    const sp = new URLSearchParams(typeof window !== "undefined" ? window.location.search : "");
    const tabParam = sp.get("tab")?.trim();
    if (tabParam && tabParam !== "organization") return tabParam;
  } catch (err: unknown) {
    ignoreBenignStorageError("settings.url_redirect", err);
  }
  return undefined;
}

export interface SettingsHubViewProps {
  readonly initialTab?: SettingsSectionTab;
  readonly requestedTab?: string;
}

export function SettingsHubView({ initialTab, requestedTab }: SettingsHubViewProps = {}) {
  const { dictionary, isFr } = useI18n();
  const { openHelpSection, navigateToRoute } = useShellNavigation();
  const copy = dictionary.settingsHub;
  const roles = useAuthSessionStore((s) => s.roles);
  const activeHat = useAuthSessionStore((s) => s.activeHat);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const setUserSettingsModalOpen = useAuthSessionStore((s) => s.setUserSettingsModalOpen);
  const access = resolveSettingsAccess({ roles, activeHat, readOnlyObserver });
  const {
    orgUnits, rbacGrants, workspaces, datasources, packs,
    syncOrgUnitsFromServer, syncRbacGrantsFromServer,
    registerDatasource, registerPack, removePack,
  } = usePlatformSetup();

  useEffect(() => {
    try {
      const sp = new URLSearchParams(typeof window !== "undefined" ? window.location.search : "");
      if (sp.get("tab") === "organization") navigateToRoute("/organization");
    } catch (err: unknown) {
      ignoreBenignStorageError("settings.url_redirect", err);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const [userSelectedTab, setUserSelectedTab] = useState<SettingsSectionTab | null>(null);
  useEffect(() => {
    setUserSelectedTab(null);
  }, [initialTab, requestedTab]);

  const explicitTab = resolveExplicitRequestedTab(requestedTab, initialTab);
  const currentTabRequest = userSelectedTab ?? explicitTab;
  const tabAccess = resolveRequestedSettingsTabAccess(access, currentTabRequest);
  const effectiveTab: SettingsSectionTab | null = tabAccess.allowed ? tabAccess.resolvedTab : null;

  const tierAndEffortLabels: InferenceTierAndEffortLabels = {
    tierLabel: copy.tabs.models,
    effortLabel: "Effort",
    simpleBadge: copy.tierLabels.simple,
    mediumBadge: copy.tierLabels.medium,
    complexBadge: copy.tierLabels.complex,
    autoBadge: copy.tierLabels.auto,
    effortDefault: copy.effortLabels.default,
    effortFast: copy.effortLabels.fast,
    effortBalanced: copy.effortLabels.balanced,
    effortDeep: copy.effortLabels.deep,
  };

  return (
    <div data-testid="settings-hub-page" className="orcia-ds-page">
      <OrciaPageHeader
        testId="settings-page-header"
        icon="configuration"
        title={copy.hubTitle}
        subtitle={copy.hubSubtitle}
        tabs={
          access.visibleTabs.length > 0 ? (
            <OrciaTabStrip<SettingsSectionTab | "">
              testId="settings-domain-tabs"
              testIdPrefix="settings-tab"
              ariaLabel={dictionary.routesAndWizards.settingsHubExtra.tabsAriaLabel}
              variant="underline"
              activeTabId={effectiveTab ?? ""}
              onSelectTab={(tabKey) => {
                if (tabKey) setUserSelectedTab(tabKey);
              }}
              tabs={access.visibleTabs.map((tabKey) => ({
                key: tabKey,
                label: copy.tabs[tabKey],
                icon: SETTINGS_TAB_ICON_NAMES[tabKey],
                testId: `settings-tab-${tabKey}`,
              }))}
            />
          ) : undefined
        }
      />

      {access.isReadOnlyRestricted || !tabAccess.allowed || effectiveTab === null ? (
        <SettingsForbiddenAccessView
          access={access}
          tabAccess={tabAccess}
          currentTabRequest={currentTabRequest ?? null}
          onOpenMyAccount={() => setUserSettingsModalOpen(true)}
          onBackToCockpit={() => navigateToRoute("/cockpit")}
          onOpenAllowedTab={(allowed) => {
            setUserSelectedTab(allowed);
            navigateToRoute(`/admin?tab=${encodeURIComponent(allowed)}`);
          }}
        />
      ) : (
        <PermissionGuard
          scopePath="GLOBAL"
          verb="read"
          allowedVerbs={access.allowedVerbs}
          labels={{
            passiveLockBadge: dictionary.routesAndWizards.settingsHubExtra.restrictedAccessBadge,
            passiveLockDescription: copy.lockedSectionNotice,
            requestAccessCta: copy.requestAccessLabel,
            disabledHint: copy.lockedSectionNotice,
          }}
        >
          <div
            data-testid={`settings-panel-${effectiveTab}`}
            style={{ display: "flex", flexDirection: "column", gap: "16px" }}
          >
            {effectiveTab === "iam" ? (
              <SettingsIamOrganizationSection
                isFr={isFr}
                canMutate={access.canMutate}
                iamLabels={copy.iamTab}
                orgUnits={orgUnits}
                workspaces={workspaces}
                rbacGrants={rbacGrants}
                openHelpSection={openHelpSection}
                syncOrgUnitsFromServer={syncOrgUnitsFromServer}
                syncRbacGrantsFromServer={syncRbacGrantsFromServer}
              />
            ) : effectiveTab === "authentication" ? (
              <SettingsAuthenticationSection
                canMutate={access.canMutate}
                onNavigateToConnectors={() => setUserSelectedTab("connectors")}
              />
            ) : effectiveTab === "models" ? (
              <SettingsAiModelsSection
                isFr={isFr}
                tierAndEffortLabels={tierAndEffortLabels}
                openHelpSection={openHelpSection}
                allowedVerbs={access.allowedVerbs}
              />
            ) : effectiveTab === "packs" ? (
              <SettingsPacksSection
                isFr={isFr}
                packs={packs}
                orgUnits={orgUnits}
                workspaces={workspaces}
                registerPack={registerPack}
                removePack={removePack}
                openHelpSection={openHelpSection}
              />
            ) : (
              <SettingsSecondaryTabsSection
                isFr={isFr}
                copy={copy}
                workspaces={workspaces}
                datasources={datasources}
                openHelpSection={openHelpSection}
                registerDatasource={registerDatasource}
                canMutate={access.visibleTabs.includes("connectors") && access.canMutate}
              />
            )}
          </div>
        </PermissionGuard>
      )}
    </div>
  );
}

function SettingsRouteComponent(): React.ReactElement {
  const search = Route.useSearch();
  const navigate = useNavigate();

  useEffect(() => {
    if (search.tab === "organization") {
      void navigate({ to: "/organization", replace: true });
    }
  }, [search.tab, navigate]);

  if (search.tab === "organization") {
    return <div data-testid="settings-org-redirect-placeholder" />;
  }
  const initialTab: SettingsSectionTab | undefined =
    search.tab && VALID_SETTINGS_TABS.includes(search.tab)
      ? (search.tab as SettingsSectionTab)
      : undefined;
  return <SettingsHubView initialTab={initialTab} requestedTab={search.tab} />;
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/settings",
  validateSearch: validateOrciaRouteSearch,
  component: SettingsRouteComponent,
});
