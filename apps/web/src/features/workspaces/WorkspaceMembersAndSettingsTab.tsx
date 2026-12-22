import {
  OrciaAlertBanner,
  OrciaDataCard,
  OrciaIcon,
  type ControlCenterWorkspaceGovItem,
  type WorkspaceVisibilityMode,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import type { ConfiguredOrgUnit } from "../../components/platformSetupStore";
import { isPersonalSpace } from "../../components/sessionLastVisitedSpace";
import { formatI18nTemplate, resolveDictionaryForFlag, resolveLocaleForFlag } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import { WorkspaceMembersInstructionsCard } from "./WorkspaceMembersInstructionsCard";
import {
  buildWorkspaceRosterEntries,
  filterWorkspaceRosterEntries,
  resolveSpaceOwnerTeam,
  type SpaceSettingsTab,
  WorkspaceMembersRosterTable,
  WorkspaceMembersSearchToolbar,
} from "./WorkspaceMembersRosterTable";
import { WorkspacePacksTabSection } from "./WorkspacePacksTabSection";
import { resolveWorkspaceVisibilityMeta } from "./workspaceDisplayHelpers";
import type { WorkspaceFeedbackInput } from "./workspaceFeedbackTypes";

export interface WorkspaceMembersAndSettingsTabProps {
  readonly isFr: boolean;
  readonly activeWorkspace: ControlCenterWorkspaceGovItem;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly hidePacksSection?: boolean;
  readonly layoutMode?: "embedded" | "integrated";
  readonly activeTab?: SpaceSettingsTab;
  readonly memberSearch?: string;
  readonly onMemberSearchChange?: (next: string) => void;
  readonly onUpdateWorkspaceVisibility?: (
    workspaceId: string,
    visibilityMode: WorkspaceVisibilityMode,
  ) => void | Promise<void>;
  readonly onMarkAutosaved?: (workspaceId: string) => void;
  readonly onFeedback?: (feedback: WorkspaceFeedbackInput) => void;
}

export function WorkspaceMembersAndSettingsTab({
  isFr,
  activeWorkspace,
  orgUnits,
  hidePacksSection = false,
  layoutMode = "embedded",
  activeTab = "general",
  memberSearch: controlledMemberSearch,
  onMemberSearchChange,
  onUpdateWorkspaceVisibility,
  onMarkAutosaved,
  onFeedback,
}: WorkspaceMembersAndSettingsTabProps): React.ReactElement {
  const locale = resolveLocaleForFlag(isFr);
  const dict = resolveDictionaryForFlag(isFr, locale);
  const tabsCopy = dict.featureWorkspaces.detailTabs;
  const cardCopy = dict.featureWorkspaces.summaryCard;
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const [isUpdatingVisibility, setIsUpdatingVisibility] = useState(false);
  const [internalMemberSearch, setInternalMemberSearch] = useState("");

  const memberSearch = controlledMemberSearch ?? internalMemberSearch;
  const setMemberSearch = onMemberSearchChange ?? setInternalMemberSearch;
  const isIntegrated = layoutMode === "integrated";

  const wsId = activeWorkspace.workspaceId;
  const isPersonal = isPersonalSpace(activeWorkspace);
  const visibilityMeta = resolveWorkspaceVisibilityMeta(activeWorkspace.visibilityMode, isFr);
  const isPrivateLocked = isPersonal || activeWorkspace.visibilityMode === "PRIVATE_USER";
  const isConfidential = activeWorkspace.visibilityMode === "CONFIDENTIAL_RESTRICTED";
  const isVisibilityDisabled =
    isPrivateLocked || readOnlyObserver || isUpdatingVisibility || !onUpdateWorkspaceVisibility;

  const ownerTeam = resolveSpaceOwnerTeam(activeWorkspace, orgUnits);
  const rosterEntries = useMemo(
    () =>
      buildWorkspaceRosterEntries(
        ownerTeam,
        tabsCopy.membersLeadRoleLabel,
        tabsCopy.membersMemberRoleLabel,
      ),
    [ownerTeam, tabsCopy.membersLeadRoleLabel, tabsCopy.membersMemberRoleLabel],
  );
  const filteredRosterEntries = useMemo(
    () => filterWorkspaceRosterEntries(rosterEntries, memberSearch),
    [rosterEntries, memberSearch],
  );

  const activeVisibilityDescription = isPersonal
    ? tabsCopy.visibilityModePrivateDesc
    : isConfidential
      ? tabsCopy.visibilityModeConfidentialDesc
      : tabsCopy.visibilityModeStandardDesc;

  const handleVisibilityChange = (nextVis: WorkspaceVisibilityMode) => {
    if (!onUpdateWorkspaceVisibility || isPrivateLocked || readOnlyObserver) return;
    setIsUpdatingVisibility(true);
    void Promise.resolve(onUpdateWorkspaceVisibility(wsId, nextVis))
      .then(() => {
        onMarkAutosaved?.(wsId);
      })
      .catch((err: unknown) => {
        onFeedback?.({
          tone: "crimson",
          message: formatRfc9457ErrorToBanner(err, locale, cardCopy.visibilityErrorContext)
            .fullText,
        });
      })
      .finally(() => {
        setIsUpdatingVisibility(false);
      });
  };

  const personalNotice = (
    <OrciaAlertBanner tone="cobalt" role="status" testId="workspace-personal-finops-notice">
      {tabsCopy.personalFinopsNotice}
    </OrciaAlertBanner>
  );

  const rosterCard = (
    <OrciaDataCard
      testId="workspace-members-roster-card"
      title={tabsCopy.membersRosterTitle}
      icon="team"
      metaBadge={
        activeWorkspace.ownerOrgUnitName ? (
          <span
            className="text-xs font-medium"
            style={{ color: "var(--color-muted-foreground)" }}
          >
            {formatI18nTemplate(tabsCopy.ownerTeamTemplate, {
              owner: activeWorkspace.ownerOrgUnitName,
            })}
          </span>
        ) : undefined
      }
    >
      <WorkspaceMembersRosterTable
        totalCount={rosterEntries.length}
        entries={isIntegrated ? filteredRosterEntries : rosterEntries}
        labels={tabsCopy}
      />
    </OrciaDataCard>
  );

  const visibilityCard = (
    <OrciaDataCard
      testId="workspace-settings-summary-card"
      title={tabsCopy.workspaceSettingsTitle}
      icon="shield"
      metaBadge={
        <span
          data-testid={`workspace-settings-visibility-badge-${wsId}`}
          className="inline-flex items-center gap-1 rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] px-2.5 py-0.5 text-[11px] font-semibold"
        >
          <OrciaIcon name={visibilityMeta.iconName} size={12} />
          <span>{`${tabsCopy.workspaceSettingsVisibilityLabel}: ${visibilityMeta.fullLabel}`}</span>
        </span>
      }
    >
      <div className="flex flex-col gap-2.5">
        <div className="flex flex-wrap items-center gap-2.5">
          <label className="orcia-ds-label min-w-[260px] max-w-[360px]">
            <span>{tabsCopy.workspaceSettingsVisibilityLabel}</span>
            <select
              data-testid={`workspace-card-visibility-select-${wsId}`}
              aria-label={cardCopy.visibilitySelectAriaLabel}
              value={activeWorkspace.visibilityMode}
              disabled={isVisibilityDisabled}
              onChange={(e) => handleVisibilityChange(e.target.value as WorkspaceVisibilityMode)}
              className="orcia-ds-select"
            >
              <option value="STANDARD">{cardCopy.visibilityStandard}</option>
              {isConfidential ? (
                <option value="CONFIDENTIAL_RESTRICTED">
                  {cardCopy.visibilityConfidential}
                </option>
              ) : null}
              <option value="PRIVATE_USER" disabled={!isPrivateLocked}>
                {cardCopy.visibilityPrivate}
              </option>
            </select>
          </label>
        </div>
        <p
          data-testid={`workspace-visibility-mode-description-${wsId}`}
          className="m-0 text-xs text-[var(--color-muted-foreground)]"
        >
          {activeVisibilityDescription}
        </p>
        {isConfidential ? (
          <p
            data-testid={`workspace-visibility-confidential-preserved-${wsId}`}
            className="m-0 inline-flex items-center gap-1.5 text-xs text-[var(--color-muted-foreground)]"
          >
            <OrciaIcon name="shield" size={12} />
            <span>{tabsCopy.confidentialPreservedHint}</span>
          </p>
        ) : null}
        {readOnlyObserver ? (
          <p
            data-testid={`workspace-visibility-observer-locked-hint-${wsId}`}
            className="m-0 inline-flex items-center gap-1.5 text-xs text-[var(--color-muted-foreground)]"
          >
            <OrciaIcon name="eye" size={12} />
            <span>{tabsCopy.visibilityObserverLockedHint}</span>
          </p>
        ) : null}
      </div>
    </OrciaDataCard>
  );

  const instructionsCard = (
    <OrciaDataCard>
      <WorkspaceMembersInstructionsCard
        isFr={isFr}
        activeWorkspace={activeWorkspace}
        onFeedback={onFeedback}
      />
    </OrciaDataCard>
  );

  if (isIntegrated) {
    if (activeTab === "members") {
      return (
        <div className="flex min-h-0 flex-1 flex-col">
          {!isPersonal ? (
            <WorkspaceMembersSearchToolbar
              searchQuery={memberSearch}
              filteredCount={filteredRosterEntries.length}
              labels={tabsCopy}
              onSearchChange={setMemberSearch}
            />
          ) : null}
          <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
            <div className="mx-auto max-w-7xl">{isPersonal ? personalNotice : rosterCard}</div>
          </div>
        </div>
      );
    }
    return (
      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          {isPersonal ? personalNotice : visibilityCard}
          {instructionsCard}
          {!hidePacksSection ? <WorkspacePacksTabSection workspaceId={wsId} /> : null}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {isPersonal ? (
        personalNotice
      ) : (
        <>
          {rosterCard}
          {visibilityCard}
        </>
      )}
      {instructionsCard}
      {!hidePacksSection ? <WorkspacePacksTabSection workspaceId={wsId} /> : null}
    </div>
  );
}
