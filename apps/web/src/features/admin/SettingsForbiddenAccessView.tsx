import { OrciaAlertBanner, OrciaDataCard, OrciaIcon } from "@orcia/ui";
import React from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";
import type { ResolvedSettingsAccess, SettingsTabAccessResult, SettingsTabKey } from "../../stores/authSessionStore";

export interface SettingsForbiddenAccessViewProps {
  readonly access: ResolvedSettingsAccess;
  readonly tabAccess: SettingsTabAccessResult;
  readonly currentTabRequest: string | null;
  readonly onOpenMyAccount: () => void;
  readonly onBackToCockpit: () => void;
  readonly onOpenAllowedTab: (tab: SettingsTabKey) => void;
}

export function SettingsForbiddenAccessView({
  access,
  tabAccess,
  currentTabRequest,
  onOpenMyAccount,
  onBackToCockpit,
  onOpenAllowedTab,
}: SettingsForbiddenAccessViewProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.settingsHub;
  const lot2Copy = dictionary.spaceScopedCapabilities.lot2;

  if (access.isReadOnlyRestricted) {
    return (
      <div
        data-testid="settings-tab-forbidden-banner"
        data-http-status="403"
        style={{ display: "flex", flexDirection: "column", gap: "12px" }}
      >
        <OrciaAlertBanner
          tone="crimson"
          role="alert"
          testId="settings-tab-forbidden-alert"
          title={lot2Copy.adminForbiddenTitle}
        >
          {formatI18nTemplate(lot2Copy.adminForbiddenBodyTemplate, {
            role: access.effectiveRoleKey,
            tab: currentTabRequest ?? lot2Copy.adminForbiddenUnknownTab,
          })}
        </OrciaAlertBanner>
        <OrciaDataCard
          testId="settings-readonly-access-banner"
          icon="lock"
          title={copy.readOnlyRestrictedTitle}
        >
          <p style={{ margin: 0, fontSize: "13px", color: "var(--color-muted-foreground)" }}>
            {copy.readOnlyRestrictedBody}
          </p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
            <button
              type="button"
              data-testid="open-my-account-from-settings-btn"
              onClick={onOpenMyAccount}
              className="orcia-ds-btn orcia-ds-btn-primary"
            >
              <OrciaIcon name="nav.account" size={15} />
              <span>{copy.openMyAccountCta}</span>
            </button>
            <button
              type="button"
              data-testid="settings-readonly-back-cockpit-btn"
              onClick={onBackToCockpit}
              className="orcia-ds-btn orcia-ds-btn-secondary"
            >
              {lot2Copy.adminBackToCockpitCta}
            </button>
          </div>
        </OrciaDataCard>
      </div>
    );
  }

  const forbiddenTabLabel =
    (!tabAccess.allowed ? tabAccess.requestedTab : null) ?? lot2Copy.adminForbiddenUnknownTab;
  const firstAllowedTab = access.visibleTabs[0];

  return (
    <div data-testid="settings-tab-forbidden-banner" data-http-status="403">
      <OrciaDataCard icon="lock" title={lot2Copy.adminForbiddenTitle}>
        <p style={{ margin: 0, fontSize: "13px", color: "var(--color-muted-foreground)" }}>
          {formatI18nTemplate(lot2Copy.adminForbiddenBodyTemplate, {
            role: access.effectiveRoleKey,
            tab: forbiddenTabLabel,
          })}
        </p>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
          <button
            type="button"
            data-testid="settings-forbidden-back-cockpit-btn"
            onClick={onBackToCockpit}
            className="orcia-ds-btn orcia-ds-btn-secondary"
          >
            {lot2Copy.adminBackToCockpitCta}
          </button>
          {firstAllowedTab ? (
            <button
              type="button"
              data-testid="settings-forbidden-goto-allowed-tab-btn"
              onClick={() => onOpenAllowedTab(firstAllowedTab)}
              className="orcia-ds-btn orcia-ds-btn-primary"
            >
              {`${lot2Copy.adminOpenAllowedTabCta} (${copy.tabs[firstAllowedTab]})`}
            </button>
          ) : null}
        </div>
      </OrciaDataCard>
    </div>
  );
}
