import React, { useMemo, useState } from "react";
import { OrciaDataCard } from "../OrciaDataCard";
import { OrciaIntegratedPageHeader } from "../OrciaIntegratedPageHeader";
import { OrciaTabStrip, type OrciaTabStripItem } from "../OrciaTabStrip";
import { FinopsBudgetOverrideModal } from "./FinopsBudgetOverrideModal";
import { FinopsBudgetPolicyModal } from "./FinopsBudgetPolicyModal";
import type {
  FinopsDashboardLabels,
  FinopsSpaceRowData,
  FinopsTabKey,
  FinopsTeamRowData,
  RemoteServiceRowData,
  UpdateConnectorQuotaInput,
} from "./FinopsDashboardTypes";
import { FinopsHumanMasteryTab, type FinopsHumanMasteryTabProps } from "./FinopsHumanMasteryTab";
import { FinopsKpiStrip } from "./FinopsKpiStrip";
import { FinopsProcessAndTiersTab, type FinopsProcessRowData, type FinopsTierRowData } from "./FinopsProcessAndTiersTab";
import { FinopsRemoteMcpServicesTab } from "./FinopsRemoteMcpServicesTab";
import { FinopsSearchToolbar, FinopsTeamsAndSpacesTab } from "./FinopsTeamsAndSpacesTab";

export type { FinopsDashboardLabels, FinopsTabKey };

export interface FinopsGovernanceDashboardViewProps {
  readonly scopeType: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
  readonly scopeId?: string | null;
  readonly scopeIdsByLevel?: Partial<Record<"BU" | "TEAM" | "WORKSPACE", string | null>>;
  readonly allowedScopes?: readonly ("WORKSPACE" | "TEAM" | "BU" | "GLOBAL")[];
  readonly allowedModalScopes?: readonly ("GLOBAL" | "BU" | "TEAM" | "WORKSPACE")[];
  readonly error?: string | null;
  readonly alertSlot?: React.ReactNode;
  readonly onScopeChange?: (scope: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE") => void;
  readonly totalRuns: number;
  readonly totalCostEur: number;
  readonly verifiedInternalCostEur: number;
  readonly reportedExternalCostEur: number;
  readonly totalLlmTokens: number;
  readonly internalTokens: number;
  readonly remoteTokens: number;
  readonly totalExternalCalls: number;
  readonly externalUnitsBreakdown?: Record<string, number>;
  readonly cacheSavingsEur?: number;
  readonly activeCircuitBreakersCount?: number;
  readonly pausedRunsCount?: number;
  readonly processes: readonly FinopsProcessRowData[];
  readonly tiers: readonly FinopsTierRowData[];
  readonly teams?: readonly FinopsTeamRowData[];
  readonly spaces?: readonly FinopsSpaceRowData[];
  readonly remoteServices?: readonly RemoteServiceRowData[];
  readonly labels: FinopsDashboardLabels;
  readonly headerActions?: React.ReactNode;
  readonly onOpenHelpSection?: (sectionId: string) => void;
  readonly onSaveBudget?: (
    scopeType: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE",
    scopeId: string | null,
    monthlyBudgetUsd: number,
    warningThresholdPct: number,
    hardStopPct: number,
  ) => void;
  readonly onSubmitOverride?: (runId: string, amountUsd: number, reason: string) => void;
  readonly cognitiveData?: FinopsHumanMasteryTabProps | null;
  readonly onApplyRecommendation?: (recommendationId: string) => void;
  readonly onReviewPostHocSample?: (
    runId: string,
    decision: "VALIDATED" | "INVALIDATED_ROLLED_BACK",
  ) => void;
  readonly onUpdateConnectorQuota?: (input: UpdateConnectorQuotaInput) => void;
  readonly onResetConnectorCircuit?: (connectorKey: string) => void;
}

export function FinopsGovernanceDashboardView({
  scopeType,
  scopeId = null,
  scopeIdsByLevel,
  allowedScopes,
  allowedModalScopes,
  error = null,
  alertSlot,
  onScopeChange,
  totalRuns,
  totalCostEur,
  verifiedInternalCostEur,
  reportedExternalCostEur,
  totalLlmTokens,
  internalTokens,
  remoteTokens,
  totalExternalCalls,
  externalUnitsBreakdown,
  cacheSavingsEur = 0,
  activeCircuitBreakersCount = 0,
  pausedRunsCount = 0,
  processes,
  tiers,
  teams = [],
  spaces = [],
  remoteServices = [],
  labels,
  headerActions,
  onOpenHelpSection,
  onSaveBudget,
  onSubmitOverride,
  cognitiveData,
  onApplyRecommendation,
  onReviewPostHocSample,
  onUpdateConnectorQuota,
  onResetConnectorCircuit,
}: FinopsGovernanceDashboardViewProps): React.ReactElement {
  const [activeTab, setActiveTab] = useState<FinopsTabKey>("processes");
  const [searchQuery, setSearchQuery] = useState("");
  const [isBudgetModalOpen, setIsBudgetModalOpen] = useState(false);
  const [overrideModalRun, setOverrideModalRun] = useState<{ runId: string; title: string } | null>(null);
  const hasError = error !== null && error !== undefined;
  const effectivePillScope = scopeType === "BU" ? "TEAM" : scopeType;
  const q = searchQuery.trim().toLowerCase();
  const filteredProcesses = useMemo(
    () => (q ? processes.filter((p) => p.workflowTitle.toLowerCase().includes(q)) : processes),
    [processes, q],
  );
  const filteredTiers = useMemo(
    () =>
      q
        ? tiers.filter(
            (t) =>
              t.inferenceTier.toLowerCase().includes(q) ||
              t.effort.toLowerCase().includes(q) ||
              (labels.tiersTable.tierLabels?.[t.inferenceTier] ?? "").toLowerCase().includes(q),
          )
        : tiers,
    [tiers, q, labels.tiersTable.tierLabels],
  );
  const filteredTeams = useMemo(
    () =>
      q
        ? teams.filter(
            (t) => t.name.toLowerCase().includes(q) || (t.leadName ?? "").toLowerCase().includes(q),
          )
        : teams,
    [teams, q],
  );
  const filteredSpaces = useMemo(
    () =>
      q
        ? spaces.filter(
            (sp) =>
              sp.name.toLowerCase().includes(q) || (sp.billingTeamName ?? "").toLowerCase().includes(q),
          )
        : spaces,
    [spaces, q],
  );
  const filteredRemoteServices = useMemo(
    () =>
      q
        ? remoteServices.filter(
            (rs) =>
              rs.displayName.toLowerCase().includes(q) || rs.connectorKey.toLowerCase().includes(q),
          )
        : remoteServices,
    [remoteServices, q],
  );
  const allScopePills = [
    ["WORKSPACE", "finops-scope-workspace", labels.scopeSelector.currentWorkspace],
    ["TEAM", "finops-scope-team", labels.scopeSelector.currentTeam],
    ["GLOBAL", "finops-scope-global", labels.scopeSelector.entirePlatform],
  ] as const;
  const visibleScopePills = allowedScopes
    ? allScopePills.filter(([sKey]) =>
        sKey === "TEAM"
          ? allowedScopes.includes("TEAM") || allowedScopes.includes("BU")
          : allowedScopes.includes(sKey),
      )
    : allScopePills;

  const tabs: readonly OrciaTabStripItem<FinopsTabKey>[] = [
    { key: "processes", label: labels.tabs.processes, testId: "finops-tab-processes" },
    { key: "tiers", label: labels.tabs.tiers, testId: "finops-tab-tiers" },
    ...(labels.teamsSpaces
      ? [
          { key: "teams" as const, label: labels.teamsSpaces.teamsTabLabel, icon: "team" as const, count: teams.length, testId: "finops-tab-teams" },
          { key: "spaces" as const, label: labels.teamsSpaces.spacesTabLabel, icon: "spaces" as const, count: spaces.length, testId: "finops-tab-spaces" },
        ]
      : []),
    { key: "externalServices", label: labels.tabs.externalServices, testId: "finops-tab-external-services" },
    { key: "cognitiveGovernance", label: labels.tabs.cognitiveGovernance, testId: "finops-tab-cognitive-governance" },
  ];

  const handleSelectTab = (nextTab: FinopsTabKey) => {
    setActiveTab(nextTab);
    setSearchQuery("");
  };

  const tabCounts: Record<FinopsTabKey, number> = {
    processes: filteredProcesses.length,
    tiers: filteredTiers.length,
    teams: filteredTeams.length,
    spaces: filteredSpaces.length,
    externalServices: filteredRemoteServices.length,
    cognitiveGovernance: 0,
  };
  const activeRowsCount = tabCounts[activeTab];

  const searchPlaceholderMap: Record<FinopsTabKey, string> = labels.teamsSpaces
    ? {
        teams: labels.teamsSpaces.searchTeamsPlaceholder,
        spaces: labels.teamsSpaces.searchSpacesPlaceholder,
        tiers: labels.teamsSpaces.searchTiersPlaceholder,
        externalServices: labels.teamsSpaces.searchExternalPlaceholder,
        processes: labels.teamsSpaces.searchProcessesPlaceholder,
        cognitiveGovernance: "",
      }
    : { teams: "", spaces: "", tiers: "", externalServices: "", processes: "", cognitiveGovernance: "" };
  const searchPlaceholder = searchPlaceholderMap[activeTab];

  const scopeSelectorBar = (
    <div
      className="finops-scope-pills flex flex-wrap items-center gap-1.5"
      role="tablist"
      aria-orientation="horizontal"
      aria-label={labels.scopeSelector.currentWorkspace}
      data-testid="finops-scope-pills"
    >
      {visibleScopePills.map(([sKey, testId, label]) => {
        const selected = effectivePillScope === sKey;
        return (
          <button
            key={sKey}
            type="button"
            role="tab"
            aria-selected={selected}
            data-testid={testId}
            className="orcia-ds-filter-pill"
            onClick={() => onScopeChange?.(sKey)}
          >
            {label}
          </button>
        );
      })}
    </div>
  );

  return (
    <div
      className="finops-governance-dashboard flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
      data-testid="finops-governance-dashboard"
    >
      <OrciaIntegratedPageHeader
        testId="finops-page"
        icon="finops"
        title={labels.pageTitle}
        subtitle={labels.pageSubtitle}
        secondaryActions={headerActions}
        primaryAction={
          <button
            type="button"
            data-testid="finops-configure-budget-btn"
            className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap"
            onClick={() => setIsBudgetModalOpen(true)}
          >
            {labels.configureBudgetButton}
          </button>
        }
        tabs={
          <OrciaTabStrip<FinopsTabKey>
            testId="finops-tab-strip"
            ariaLabel={labels.tabsAriaLabel ?? labels.pageTitle}
            variant="underline"
            tabs={tabs}
            activeTabId={activeTab}
            onSelectTab={handleSelectTab}
          />
        }
        scopeBar={scopeSelectorBar}
        alertSlot={alertSlot}
      />

      {labels.teamsSpaces && activeTab !== "cognitiveGovernance" ? (
        <FinopsSearchToolbar
          searchQuery={searchQuery}
          onChangeSearchQuery={setSearchQuery}
          placeholder={searchPlaceholder}
          clearSearchAriaLabel={labels.teamsSpaces.clearSearchAriaLabel}
          rowsCount={activeRowsCount}
          rowsDisplayedSingular={labels.teamsSpaces.rowsDisplayedSingular}
          rowsDisplayedPlural={labels.teamsSpaces.rowsDisplayedPlural}
        />
      ) : null}

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex max-w-7xl flex-col gap-5">
          <FinopsKpiStrip
            totalRuns={totalRuns}
            totalCostEur={totalCostEur}
            verifiedInternalCostEur={verifiedInternalCostEur}
            reportedExternalCostEur={reportedExternalCostEur}
            totalLlmTokens={totalLlmTokens}
            internalTokens={internalTokens}
            remoteTokens={remoteTokens}
            totalExternalCalls={totalExternalCalls}
            externalUnitsBreakdown={externalUnitsBreakdown}
            cacheSavingsEur={cacheSavingsEur}
            activeCircuitBreakersCount={activeCircuitBreakersCount}
            pausedRunsCount={pausedRunsCount}
            suppressEmptyState={hasError}
            emptyStateText={labels.emptyStateText}
            labels={labels.kpis}
          />

          <div className="finops-tabs-container">
            {activeTab === "processes" ? (
              <FinopsProcessAndTiersTab
                activeSubTab="processes"
                processes={filteredProcesses}
                tiers={filteredTiers}
                labels={labels}
                onOpenOverrideModal={(runId, title) => setOverrideModalRun({ runId, title })}
              />
            ) : activeTab === "tiers" ? (
              <FinopsProcessAndTiersTab
                activeSubTab="tiers"
                processes={filteredProcesses}
                tiers={filteredTiers}
                labels={labels}
              />
            ) : (activeTab === "teams" || activeTab === "spaces") && labels.teamsSpaces ? (
              <FinopsTeamsAndSpacesTab
                mode={activeTab}
                teams={filteredTeams}
                spaces={filteredSpaces}
                labels={labels.teamsSpaces}
              />
            ) : activeTab === "externalServices" ? (
              labels.remoteServices ? (
                <FinopsRemoteMcpServicesTab
                  services={filteredRemoteServices}
                  labels={labels.remoteServices}
                  onUpdateConnectorQuota={onUpdateConnectorQuota}
                  onResetConnectorCircuit={onResetConnectorCircuit}
                  onOpenHelpSection={onOpenHelpSection}
                />
              ) : hasError ? null : (
                <OrciaDataCard testId="finops-services-placeholder">
                  <p className="m-0 text-[13px] text-[var(--color-text-muted)]">
                    {labels.emptyStateText}
                  </p>
                </OrciaDataCard>
              )
            ) : cognitiveData ? (
              <FinopsHumanMasteryTab
                {...cognitiveData}
                onApplyRecommendation={onApplyRecommendation}
                onReviewPostHocSample={onReviewPostHocSample}
                onOpenHelpSection={onOpenHelpSection}
              />
            ) : hasError ? null : (
              <OrciaDataCard testId="finops-governance-placeholder">
                <p className="m-0 text-[13px] text-[var(--color-text-muted)]">
                  {labels.emptyStateText}
                </p>
              </OrciaDataCard>
            )}
          </div>
        </div>
      </div>

      <FinopsBudgetPolicyModal
        open={isBudgetModalOpen}
        onOpenChange={setIsBudgetModalOpen}
        currentScopeType={scopeType}
        currentScopeId={scopeId}
        scopeIdsByLevel={scopeIdsByLevel}
        allowedScopes={allowedModalScopes}
        labels={labels.modals}
        onSaveBudget={onSaveBudget}
      />

      <FinopsBudgetOverrideModal
        open={overrideModalRun !== null}
        onOpenChange={(open) => {
          if (!open) setOverrideModalRun(null);
        }}
        runId={overrideModalRun?.runId}
        workflowTitle={overrideModalRun?.title}
        labels={labels.modals}
        onSubmitOverride={onSubmitOverride}
      />
    </div>
  );
}
