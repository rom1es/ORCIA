import { OrciaAlertBanner, OrciaPageHeader, OrciaTabStrip } from "@orcia/ui";
import { createRoute, redirect, useNavigate } from "@tanstack/react-router";
import React, { useEffect, useState } from "react";
import { usePlatformSetup } from "../components/platformSetupStore";
import { useShellNavigation } from "../components/ShellContainer";
import { OntologyFeaturePanel } from "../features/ontology";
import { useI18n } from "../i18n";
import {
  canMutateMyOrganization,
  useAuthSessionStore,
} from "../stores/authSessionStore";
import { Route as rootRoute } from "./__root";
import { validateOrciaRouteSearch } from "./searchSchema";
import { SettingsOrganizationUnitsBlock } from "./SettingsOrganizationUnitsBlock";

export type OrganizationTabKey = "structure" | "glossary";

function resolveOrganizationTab(tab?: string): OrganizationTabKey {
  if (tab === "glossary") return "glossary";
  return "structure";
}

export interface OrganizationPageViewProps {
  readonly initialTab?: OrganizationTabKey;
  readonly onTabChange?: (nextTab: OrganizationTabKey) => void;
}

export function OrganizationPageView({
  initialTab = "structure",
  onTabChange,
}: OrganizationPageViewProps = {}): React.ReactElement {
  const { dictionary, isFr } = useI18n();
  const { openHelpSection } = useShellNavigation();
  const orgLabels = dictionary.settingsHub.organizationTab;
  const copy = dictionary.settingsHub;
  const lot2Copy = dictionary.spaceScopedCapabilities.lot2;

  const [activeTab, setActiveTab] = useState<OrganizationTabKey>(initialTab);
  useEffect(() => {
    setActiveTab(initialTab);
  }, [initialTab]);

  const roles = useAuthSessionStore((s) => s.roles);
  const activeHat = useAuthSessionStore((s) => s.activeHat);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const canMutateOrg = canMutateMyOrganization({ roles, activeHat, readOnlyObserver });

  const { orgUnits, workspaces, syncOrgUnitsFromServer } = usePlatformSetup();

  const handleSelectTab = (nextTab: OrganizationTabKey) => {
    setActiveTab(nextTab);
    onTabChange?.(nextTab);
  };

  const orgTabStrip = (
    <OrciaTabStrip
      testId="organization-domain-tabs"
      testIdPrefix="organization-tab"
      ariaLabel={lot2Copy.orgTabsAriaLabel}
      variant="underline"
      activeTabId={activeTab}
      onSelectTab={handleSelectTab}
      tabs={[
        {
          key: "structure",
          label: lot2Copy.orgTabStructure,
          icon: "organizationBu",
          testId: "organization-tab-structure",
        },
        {
          key: "glossary",
          label: lot2Copy.orgTabGlossary,
          icon: "bookOpen",
          testId: "organization-tab-glossary",
        },
      ]}
    />
  );

  const readOnlyBanner = !canMutateOrg ? (
    <OrciaAlertBanner
      tone="cobalt"
      role="status"
      testId="organization-readonly-access-banner"
      title={copy.readOnlyRestrictedTitle}
    >
      {orgLabels.readOnlyChartNotice}
    </OrciaAlertBanner>
  ) : undefined;

  return (
    <div data-testid="organization-page" className="orcia-ds-page">
      {activeTab === "structure" ? (
        <SettingsOrganizationUnitsBlock
          isFr={isFr}
          canMutate={canMutateOrg}
          showPageHeader={true}
          headerTabs={orgTabStrip}
          readOnlyAccessNotice={readOnlyBanner}
          orgUnits={orgUnits}
          workspaces={workspaces}
          openHelpSection={openHelpSection}
          syncOrgUnitsFromServer={syncOrgUnitsFromServer}
        />
      ) : (
        <>
          <OrciaPageHeader
            testId="organization-page-header"
            icon="organizationBu"
            title={orgLabels.pageTitle}
            subtitle={orgLabels.pageSubtitle}
            tabs={orgTabStrip}
          />
          <div data-testid="organization-glossary-tab-panel">
            <OntologyFeaturePanel embeddedInOrganization />
          </div>
        </>
      )}
    </div>
  );
}

function OrganizationRouteComponent(): React.ReactElement {
  const search = Route.useSearch();
  const navigate = useNavigate();
  const initialTab = resolveOrganizationTab(search.tab);

  return (
    <OrganizationPageView
      initialTab={initialTab}
      onTabChange={(nextTab) => {
        void navigate({
          to: "/organization",
          search: nextTab === "glossary" ? { tab: "glossary" } : {},
          replace: true,
        });
      }}
    />
  );
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/organization",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: ({ search }) => {
    if (search.tab === "glossary") {
      throw redirect({ to: "/glossary", replace: true });
    }
  },
  component: OrganizationRouteComponent,
});
