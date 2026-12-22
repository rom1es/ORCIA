import {
  OrciaAlertBanner,
  OrciaDataCard,
  ProgressiveDay0AccostageBanner,
  StreamlinedCockpitView,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { buildUnifiedAccostageMilestones } from "../../components/platformSetupAccostage";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { buildShellDisabledMenuKeys } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import {
  isPlatformAdministratorSession,
  useAuthSessionStore,
} from "../../stores/authSessionStore";
import { buildCockpitWorkflowPreviewGraph } from "./cockpitWorkflowPreview";
import { CockpitHeaderAndToolbar, type CockpitTab } from "./CockpitHeaderAndToolbar";
import { CockpitHumanLedGovernanceSection } from "./CockpitHumanLedGovernanceSection";
import { CockpitRunsSection } from "./CockpitRunsSection";
import { CockpitUpstreamChallengePanel } from "./CockpitUpstreamChallengePanel";
import { useCockpitDecisionHubData } from "./useCockpitDecisionHubData";
import { useCockpitGovernancePoll } from "./useCockpitGovernancePoll";

export { buildCockpitWorkflowPreviewGraph };

function resolveRoleDisplayLabel(
  roles: Readonly<Record<string, string>>,
  roleKey: string,
): string {
  return roles[roleKey] ?? roleKey;
}

export function CockpitFeaturePanel() {
  const { dictionary, isFr } = useI18n();
  const {
    activeScopeId,
    navigateToRoute,
    disabledMenuKeys: shellDisabledMenuKeys,
  } = useShellNavigation();
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const isHydrating = useAuthSessionStore((s) => s.isHydrating);
  const authEmail = useAuthSessionStore((s) => s.email);
  const authDisplayName = useAuthSessionStore((s) => s.displayName);
  const roles = useAuthSessionStore((s) => s.roles);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const {
    platformAdmin,
    llmTiers,
    workspaces,
    runs,
    scopes,
    accostageCounts,
    accostageSummary,
    completedSetupStepsCount,
  } = usePlatformSetup();

  const [activeTab, setActiveTab] = useState<CockpitTab>("overview");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [runRefreshSignal, setRunRefreshSignal] = useState<number>(0);
  const [challengeError, setChallengeError] = useState<string | null>(null);

  const dashCopy = dictionary.featureCockpitGates.cockpit.dashboard;
  const runsCopy = dictionary.featureCockpitGates.cockpit.runsSection;
  const activeScopeNode = scopes.find((s) => s.id === activeScopeId);
  const canConfigurePlatform = isPlatformAdministratorSession({ roles, readOnlyObserver });
  const activeRoleKey = canConfigurePlatform
    ? "PLATFORM_ADMIN"
    : roles[0]?.trim().toUpperCase() || "CONTRIBUTOR";
  const roleLabel = resolveRoleDisplayLabel(dictionary.settingsHub.iamTab.roles, activeRoleKey);

  const availableWorkspaces = useMemo(() => {
    const scoped =
      activeScopeNode?.level === "WORKSPACE"
        ? workspaces.filter((ws) => ws.workspaceId === activeScopeId)
        : activeScopeNode?.level === "TEAM"
          ? workspaces.filter(
              (ws) => !ws.ownerOrgUnitId || ws.ownerOrgUnitId === activeScopeId,
            )
          : workspaces;
    return scoped.length > 0 ? scoped : workspaces;
  }, [activeScopeId, activeScopeNode?.level, workspaces]);

  const scopedRuns =
    activeScopeNode?.level === "WORKSPACE"
      ? runs.filter((r) => r.workspaceId === activeScopeId)
      : activeScopeNode?.level === "TEAM"
        ? runs.filter((r) =>
            availableWorkspaces.some((ws) => ws.workspaceId === r.workspaceId),
          )
        : runs;

  const { pendingGovernance, challengeTarget } = useCockpitGovernancePoll({
    activeScopeId,
    activeScopeLevel: activeScopeNode?.level,
    availableWorkspaces,
    isAuthenticated,
    isHydrating,
    runRefreshSignal,
  });

  const hub = useCockpitDecisionHubData({
    activeScopeId,
    activeScopeLevel: activeScopeNode?.level,
    isAuthenticated,
    isHydrating,
    canConfigurePlatform,
    readOnlyObserver,
    activeRoleKey,
    runRefreshSignal,
    workspaces,
    scopedRuns,
    accostageCounts,
    accostageSummary,
  });

  const normalizedQuery = searchQuery.trim().toLowerCase();

  const filteredPendingDecisions = useMemo(() => {
    if (!normalizedQuery) return hub.pendingDecisions;
    return hub.pendingDecisions.filter(
      (item) =>
        item.title.toLowerCase().includes(normalizedQuery) ||
        item.summary.toLowerCase().includes(normalizedQuery) ||
        (item.workspaceName ?? "").toLowerCase().includes(normalizedQuery) ||
        item.stepExecutionId.toLowerCase().includes(normalizedQuery),
    );
  }, [hub.pendingDecisions, normalizedQuery]);

  const filteredActivityRuns = useMemo(() => {
    if (!normalizedQuery) return hub.activityRuns;
    return hub.activityRuns.filter(
      (run) =>
        run.title.toLowerCase().includes(normalizedQuery) ||
        run.workspaceName.toLowerCase().includes(normalizedQuery) ||
        run.currentStepKey.toLowerCase().includes(normalizedQuery) ||
        run.status.toLowerCase().includes(normalizedQuery),
    );
  }, [hub.activityRuns, normalizedQuery]);

  const milestones = buildUnifiedAccostageMilestones({
    isFr,
    summary: accostageSummary,
    roles,
    readOnlyObserver,
    visibleMilestoneKeys: accostageCounts?.visibleMilestoneKeys,
  });
  const realPlatformAdminDisplayName = canConfigurePlatform
    ? (accostageCounts?.platformAdminDisplayName ?? platformAdmin?.displayName ?? null)
    : null;
  const realPlatformAdminEmail = canConfigurePlatform
    ? (platformAdmin?.email ?? null)
    : null;
  const visibleCompletedCount =
    milestones.length > 0
      ? milestones.filter((m) => m.completed).length
      : completedSetupStepsCount;
  const visibleTotalCount = milestones.length > 0 ? milestones.length : 6;
  const allRoleMilestonesComplete =
    milestones.length > 0 && visibleCompletedCount >= visibleTotalCount;
  const showAccostageCard =
    activeTab === "overview" &&
    !readOnlyObserver &&
    !hub.dismissedForRole &&
    !(accostageSummary.adminCreated && milestones.length === 0 && hub.blockedPrerequisites.length === 0) &&
    !(allRoleMilestonesComplete && hub.blockedPrerequisites.length === 0);

  const showGovernanceSection = pendingGovernance !== null;
  const currentUserId = authEmail?.trim() || platformAdmin?.email || "";
  const resolvedAuthorName =
    authDisplayName?.trim() ||
    authEmail?.trim() ||
    platformAdmin?.displayName ||
    dictionary.humanAnchor.defaultAuthorName;
  const greetingName = authDisplayName?.trim().split(/\s+/)[0] || "";

  const effectiveDisabledMenuKeys =
    shellDisabledMenuKeys ??
    buildShellDisabledMenuKeys({
      isFr,
      adminCreated: accostageSummary.adminCreated,
      day0AdminMissingReason: dictionary.firstBootAdminModal.day0DisabledAdminMissingReason,
      llmTiers,
      workspaces,
      hasModels: accostageSummary.hasModels,
      hasWorkspaces: workspaces.length > 0 || accostageSummary.hasWorkspaces,
    });

  const activeWindowLabel =
    hub.activityWindow === "7d" ? runsCopy.window7dLabel : runsCopy.window24hLabel;
  const toolbarCountLabel =
    activeTab === "reviews"
      ? (filteredPendingDecisions.length === 1
          ? dashCopy.reviewsCountSingularTemplate
          : dashCopy.reviewsCountPluralTemplate
        ).replace("{count}", String(filteredPendingDecisions.length))
      : (filteredActivityRuns.length === 1
          ? dashCopy.runsCountSingularTemplate
          : dashCopy.runsCountPluralTemplate
        )
          .replace("{count}", String(filteredActivityRuns.length))
          .replace("{window}", activeWindowLabel);

  const streamlinedLabels = useMemo(
    () => ({
      ...dictionary.streamlinedCockpit,
      tableColReviewAndImpact: dashCopy.tableColReviewAndImpact,
      tableColSpace: dashCopy.tableColSpace,
      tableColType: dashCopy.tableColType,
      tableColStep: dashCopy.tableColStep,
      tableColAction: dashCopy.tableColAction,
      emptyFilteredDecisionsMessage: dashCopy.emptyFilteredDecisions,
      inspectActionTooltip: dashCopy.inspectReviewTooltip,
    }),
    [dashCopy, dictionary.streamlinedCockpit],
  );

  const openSpaceProcesses = (workspaceId: string | null) => {
    const targetWsId = workspaceId || workspaces[0]?.workspaceId;
    if (targetWsId) {
      navigateToRoute(`/spaces/${encodeURIComponent(targetWsId)}/processes`);
      return;
    }
    navigateToRoute("/cockpit");
  };

  const navigateToWorkspaces = () => {
    const firstWsId = workspaces[0]?.workspaceId;
    navigateToRoute(firstWsId ? `/spaces/${encodeURIComponent(firstWsId)}/settings` : "/organization");
  };

  return (
    <div
      data-testid="cockpit-empty-first-panel"
      className="flex h-full min-h-0 flex-col bg-[var(--color-surface-bg)]"
    >
      <CockpitHeaderAndToolbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        roleLabel={roleLabel}
        greetingName={greetingName}
        pendingCount={hub.pendingDecisions.length}
        activityCount={hub.activityRuns.length}
        searchQuery={searchQuery}
        onChangeSearchQuery={setSearchQuery}
        activityWindow={hub.activityWindow}
        onChangeActivityWindow={hub.setActivityWindow}
        toolbarCountLabel={toolbarCountLabel}
        onOpenActivityLog={() => navigateToRoute("/activity")}
      />

      <div className="flex-1 min-h-0 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex w-full max-w-7xl flex-col gap-5">
          {showAccostageCard && (
            <OrciaDataCard testId="cockpit-block-accostage">
              <ProgressiveDay0AccostageBanner
                completedCount={visibleCompletedCount}
                totalCount={visibleTotalCount}
                defaultCompact={showGovernanceSection}
                canConfigurePlatform={canConfigurePlatform}
                adminCreated={accostageSummary.adminCreated}
                adminDisplayName={realPlatformAdminDisplayName}
                adminEmail={realPlatformAdminEmail}
                milestones={milestones}
                blockedPrerequisites={hub.blockedPrerequisites}
                labels={dictionary.progressiveAccostage}
                onNavigateMilestone={(href) => navigateToRoute(href)}
                onDismiss={hub.dismissOnboarding}
              />
            </OrciaDataCard>
          )}

          {(activeTab === "overview" || activeTab === "reviews") && (
            <section data-testid="cockpit-block-decisions" className="flex flex-col gap-4">
              {activeTab === "overview" && hub.pendingDecisions.length > 0 && (
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <div>
                    <h2 className="m-0 text-sm font-semibold text-[var(--color-foreground)]">
                      {dashCopy.decisionsSectionTitle}
                    </h2>
                    <p className="mt-0.5 text-xs text-[var(--color-muted-foreground)]">
                      {dashCopy.decisionsSectionSubtitle}
                    </p>
                  </div>
                  <span className="text-xs font-medium tabular-nums text-[var(--color-muted-foreground)]">
                    {(filteredPendingDecisions.length === 1
                      ? dashCopy.reviewsCountSingularTemplate
                      : dashCopy.reviewsCountPluralTemplate
                    ).replace("{count}", String(filteredPendingDecisions.length))}
                  </span>
                </div>
              )}

              {hub.pendingDecisions.length > 0 && filteredPendingDecisions.length === 0 ? (
                <div
                  data-testid="cockpit-decisions-filtered-empty"
                  className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] px-6 py-8 text-center text-xs text-[var(--color-muted-foreground)] shadow-[var(--shadow-card)]"
                >
                  {dashCopy.emptyFilteredDecisions}
                </div>
              ) : (
                <StreamlinedCockpitView
                  decisions={filteredPendingDecisions}
                  currentUserId={currentUserId}
                  labels={streamlinedLabels}
                  disabledMenuKeys={effectiveDisabledMenuKeys}
                  onOpenFocusReview={(lease) => {
                    if (lease.workspaceId) {
                      navigateToRoute(`/spaces/${encodeURIComponent(lease.workspaceId)}/reviews`);
                      return;
                    }
                    navigateToRoute(`/processes/runs/${encodeURIComponent(lease.runId)}`);
                  }}
                  onNavigateModule={(href) => navigateToRoute(href)}
                />
              )}

              {activeTab === "overview" && (
                <CockpitRunsSection
                  isFr={isFr}
                  workspaces={workspaces}
                  activityRuns={filteredActivityRuns}
                  activityWindow={hub.activityWindow}
                  onChangeActivityWindow={hub.setActivityWindow}
                  onOpenSpaceProcesses={openSpaceProcesses}
                  onNavigateToWorkspaces={navigateToWorkspaces}
                  showWindowToggle={false}
                  isFiltered={normalizedQuery.length > 0}
                />
              )}

              {challengeError && (
                <OrciaAlertBanner tone="crimson" role="alert" testId="cockpit-challenge-error-banner">
                  {challengeError}
                </OrciaAlertBanner>
              )}

              {challengeTarget && (
                <CockpitUpstreamChallengePanel
                  runId={challengeTarget.runId}
                  isOpen={true}
                  initialStaleWarning={challengeTarget.hasStaleWarning}
                  onError={setChallengeError}
                  onReplayCompleted={() => setRunRefreshSignal((n) => n + 1)}
                />
              )}
            </section>
          )}

          {activeTab === "activity" && (
            <CockpitRunsSection
              isFr={isFr}
              workspaces={workspaces}
              activityRuns={filteredActivityRuns}
              activityWindow={hub.activityWindow}
              onChangeActivityWindow={hub.setActivityWindow}
              onOpenSpaceProcesses={openSpaceProcesses}
              onNavigateToWorkspaces={navigateToWorkspaces}
              showWindowToggle={false}
              showSectionHeader={false}
              isFiltered={normalizedQuery.length > 0}
            />
          )}

          {(activeTab === "overview" || activeTab === "reviews") && pendingGovernance && (
            <div data-testid="cockpit-block-governance" className="min-w-0">
              <CockpitHumanLedGovernanceSection
                runId={pendingGovernance.runId}
                workflow={pendingGovernance.workflow}
                initialBlackboard={pendingGovernance.initialBlackboard}
                authorName={resolvedAuthorName}
                refreshSignal={runRefreshSignal}
                onGovernanceStateChanged={() => setRunRefreshSignal((n) => n + 1)}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
