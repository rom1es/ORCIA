import {
  DisabledButtonAlertIndicator,
  type ControlCenterDatasourceItem,
  type ControlCenterWorkspaceGovItem,
} from "@orcia/ui";
import React from "react";
import type { PlatformSetupContextValue } from "../components/platformSetupStore";
import { useShellNavigation } from "../components/ShellContainer";
import { AdminConnectorsMcpBenchSection } from "../features/admin/connectors/AdminConnectorsMcpBenchSection";
import { EnterpriseConnectorsSettingsSection } from "../features/admin/connectors/EnterpriseConnectorsSettingsSection";
import { useI18n } from "../i18n";
import type { TranslationDictionary } from "../i18n/types";
import { resolveSettingsAccess, useAuthSessionStore } from "../stores/authSessionStore";

export interface SettingsSecondaryTabsSectionProps {
  readonly isFr: boolean;
  readonly copy: TranslationDictionary["settingsHub"];
  readonly searchQuery?: string;
  readonly onVisibleConnectorsCountChange?: (count: number) => void;
  readonly workspaces?: readonly ControlCenterWorkspaceGovItem[];
  readonly datasources?: readonly ControlCenterDatasourceItem[];
  readonly openHelpSection: (sectionId: string) => void;
  readonly registerDatasource?: PlatformSetupContextValue["registerDatasource"];
  readonly canMutate?: boolean;
}

export function SettingsSecondaryTabsSection({
  isFr,
  copy,
  searchQuery = "",
  onVisibleConnectorsCountChange,
  workspaces = [],
  datasources = [],
  openHelpSection,
  canMutate,
}: SettingsSecondaryTabsSectionProps): React.ReactElement {
  const { dictionary } = useI18n();
  const { navigateToRoute } = useShellNavigation();
  const roles = useAuthSessionStore((s) => s.roles);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const access = resolveSettingsAccess({ roles, readOnlyObserver });
  const effectiveCanMutate =
    canMutate ?? (access.visibleTabs.includes("connectors") && access.canMutate && !readOnlyObserver);

  const bannerCopy = dictionary.epic18Sources.settingsDeportBanner;
  const lot2Copy = dictionary.spaceScopedCapabilities.lot2;
  const targetWsId = workspaces[0]?.workspaceId;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      <EnterpriseConnectorsSettingsSection
        isFr={isFr}
        copy={copy}
        searchQuery={searchQuery}
        onVisibleCountChange={onVisibleConnectorsCountChange}
        openHelpSection={openHelpSection}
        canMutate={effectiveCanMutate}
      />

      <AdminConnectorsMcpBenchSection
        isFr={isFr}
        datasources={datasources}
        canMutate={effectiveCanMutate}
      />

      <section
        data-testid="settings-deported-sources-banner"
        className="orcia-bento-card"
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "16px",
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <strong style={{ fontSize: "14px" }}>{bannerCopy.title}</strong>
          <span
            style={{
              fontSize: "12px",
              color: "var(--color-muted-foreground)",
              maxWidth: "600px",
            }}
          >
            {bannerCopy.description}
          </span>
        </div>
        <button
          type="button"
          disabled={!targetWsId}
          data-testid="settings-goto-workspace-sources-btn"
          className="orcia-ds-btn orcia-ds-btn-primary"
          onClick={() => {
            if (!targetWsId) return;
            navigateToRoute(`/spaces/${encodeURIComponent(targetWsId)}/sources`);
          }}
        >
          <span>{bannerCopy.buttonLabel} →</span>
          <DisabledButtonAlertIndicator
            disabled={!targetWsId}
            reason={lot2Copy.adminConnectorsNoSpaceHint}
            testIdSuffix="settings-goto-workspace-sources-btn"
          />
        </button>
      </section>
    </div>
  );
}
