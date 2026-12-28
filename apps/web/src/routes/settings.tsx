import {
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  PermissionGuard,
  StatusBadge,
  type InferenceTierAndEffortLabels,
} from "@orcia/ui";
import React, { useCallback, useEffect, useState } from "react";
import { usePlatformSetup } from "../components/platformSetupStore";
import { useShellNavigation } from "../components/ShellContainer";
import { SettingsAuthenticationSection } from "../features/admin/auth/SettingsAuthenticationSection";
import { SettingsForbiddenAccessView } from "../features/admin/SettingsForbiddenAccessView";
import { useI18n } from "../i18n";
import {
  formatCountNoun,
  SETTINGS_TAB_ICON_NAMES,
  resolveRequestedSettingsTabAccess,
  resolveSettingsAccess,
  useAuthSessionStore,
  type SettingsTabKey,
} from "../stores/authSessionStore";
import { ignoreBenignStorageError } from "../utils/benignBrowserError";
import { SettingsAiModelsSection } from "./SettingsAiModelsSection";
import { SettingsIamOrganizationSection } from "./SettingsIamOrganizationSection";
import { SettingsPacksSection } from "./SettingsPacksSection";
import { SettingsSecondaryTabsSection } from "./SettingsSecondaryTabsSection";

export type SettingsSectionTab = SettingsTabKey;

export const VALID_SETTINGS_TABS: readonly string[] = [
  "iam",
  "authentication",
  "models",
  "connectors",
  "packs",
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
  const { dictionary, isFr, locale } = useI18n();
  const { openHelpSection, navigateToRoute } = useShellNavigation();
  const copy = dictionary.settingsHub;
  const extra = dictionary.routesAndWizards.settingsHubExtra;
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
  const [searchQuery, setSearchQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState<number | null>(null);
  useEffect(() => {
    setUserSelectedTab(null);
    setSearchQuery("");
    setVisibleCount(null);
  }, [initialTab, requestedTab]);

  const explicitTab = resolveExplicitRequestedTab(requestedTab, initialTab);
  const currentTabRequest = userSelectedTab ?? explicitTab;
  const tabAccess = resolveRequestedSettingsTabAccess(access, currentTabRequest);
  const effectiveTab: SettingsSectionTab | null = tabAccess.allowed ? tabAccess.resolvedTab : null;

  const handleSelectTab = useCallback((tabKey: SettingsSectionTab | "") => {
    if (!tabKey) return;
    setUserSelectedTab(tabKey);
    setSearchQuery("");
    setVisibleCount(null);
  }, []);

  const handleVisibleCountChange = useCallback((count: number) => {
    setVisibleCount((prev) => (prev === count ? prev : count));
  }, []);

  const roleBadge = access.isReadOnlyRestricted
    ? { label: extra.restrictedAccessBadge, tone: "amber" as const }
    : access.effectiveRoleKey === "SECOPS"
      ? { label: extra.secopsRoleBadge, tone: "cobalt" as const }
      : { label: extra.adminRoleBadge, tone: "cobalt" as const };
  const showSearchToolbar =
    !access.isReadOnlyRestricted &&
    tabAccess.allowed &&
    (effectiveTab === "iam" || effectiveTab === "connectors" || effectiveTab === "packs");
  const searchPlaceholder =
    effectiveTab === "iam"
      ? extra.searchPlaceholderIam
      : effectiveTab === "connectors"
        ? extra.searchPlaceholderConnectors
        : extra.searchPlaceholderPacks;
  const searchCountLabel =
    visibleCount === null
      ? null
      : effectiveTab === "iam"
        ? formatCountNoun(
            visibleCount,
            extra.searchCountIamSingular,
            extra.searchCountIamPlural,
            locale,
          )
        : effectiveTab === "connectors"
          ? formatCountNoun(
              visibleCount,
              extra.searchCountConnectorsSingular,
              extra.searchCountConnectorsPlural,
              locale,
            )
          : formatCountNoun(
              visibleCount,
              extra.searchCountPacksSingular,
              extra.searchCountPacksPlural,
              locale,
            );

  const tierAndEffortLabels: InferenceTierAndEffortLabels = {
    tierLabel: dictionary.aiModelsHub.tierLabel,
    effortLabel: dictionary.aiModelsHub.effortLabel,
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
    <div
      data-testid="settings-hub-page"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="settings-page-header"
        icon="shield"
        title={copy.hubTitle}
        subtitle={copy.hubSubtitle}
        contextBadge={
          <StatusBadge
            testId="settings-admin-badge"
            label={roleBadge.label}
            tone={roleBadge.tone}
          />
        }
        tabs={
          access.visibleTabs.length > 0 ? (
            <OrciaTabStrip<SettingsSectionTab | "">
              testId="settings-domain-tabs"
              testIdPrefix="settings-tab"
              ariaLabel={extra.tabsAriaLabel}
              variant="underline"
              activeTabId={effectiveTab ?? ""}
              onSelectTab={handleSelectTab}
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

      {showSearchToolbar ? (
        <div
          data-testid="settings-search-toolbar"
          className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
        >
          <div className="relative min-w-[220px] max-w-md flex-1">
            <OrciaIcon
              name="search"
              size={14}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
            />
            <input
              type="text"
              autoComplete="off"
              data-lpignore="true"
              data-1p-ignore="true"
              data-bwignore="true"
              data-form-type="other"
              data-testid="settings-search-input"
              aria-label={searchPlaceholder}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={searchPlaceholder}
              className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
            />
            {searchQuery.length > 0 ? (
              <button
                type="button"
                data-testid="settings-search-clear-btn"
                onClick={() => setSearchQuery("")}
                title={extra.searchClearAriaLabel}
                aria-label={extra.searchClearAriaLabel}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
              >
                <OrciaIcon name="close" size={14} />
              </button>
            ) : null}
          </div>

          {searchCountLabel !== null ? (
            <span
              data-testid="settings-search-count"
              className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
            >
              {searchCountLabel}
            </span>
          ) : null}
        </div>
      ) : null}

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex max-w-7xl flex-col gap-5">
          {access.isReadOnlyRestricted || !tabAccess.allowed || effectiveTab === null ? (
            <SettingsForbiddenAccessView
              access={access}
              tabAccess={tabAccess}
              currentTabRequest={currentTabRequest ?? null}
              onOpenMyAccount={() => setUserSettingsModalOpen(true)}
              onBackToCockpit={() => navigateToRoute("/cockpit")}
              onOpenAllowedTab={(allowed) => {
                handleSelectTab(allowed);
                navigateToRoute(`/admin?tab=${encodeURIComponent(allowed)}`);
              }}
            />
          ) : (
            <PermissionGuard
              scopePath="GLOBAL"
              verb="read"
              allowedVerbs={access.allowedVerbs}
              labels={{
                passiveLockBadge: extra.restrictedAccessBadge,
                passiveLockDescription: copy.lockedSectionNotice,
                requestAccessCta: copy.requestAccessLabel,
                disabledHint: copy.lockedSectionNotice,
              }}
            >
              <div
                data-testid={`settings-panel-${effectiveTab}`}
                className="flex flex-col gap-5"
              >
                {effectiveTab === "iam" ? (
                  <SettingsIamOrganizationSection
                    isFr={isFr}
                    canMutate={access.canMutate}
                    searchQuery={searchQuery}
                    onVisibleAccountsCountChange={handleVisibleCountChange}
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
                    onNavigateToConnectors={() => handleSelectTab("connectors")}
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
                    searchQuery={searchQuery}
                    onVisiblePacksCountChange={handleVisibleCountChange}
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
                    searchQuery={searchQuery}
                    onVisibleConnectorsCountChange={handleVisibleCountChange}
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
      </div>
    </div>
  );
}
