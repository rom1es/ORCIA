import {
  ORCIA_MODULE_ICON_NAMES,
  OrciaAlertBanner,
  OrciaDataCard,
  OrciaPageHeader,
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
import { CockpitHumanLedGovernanceSection } from "./CockpitHumanLedGovernanceSection";
import { CockpitRunsSection } from "./CockpitRunsSection";
import { CockpitUpstreamChallengePanel } from "./CockpitUpstreamChallengePanel";
import { useCockpitDecisionHubData } from "./useCockpitDecisionHubData";
import { useCockpitGovernancePoll } from "./useCockpitGovernancePoll";

export { buildCockpitWorkflowPreviewGraph };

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

  const [runRefreshSignal, setRunRefreshSignal] = useState<number>(0);
  const [challengeError, setChallengeError] = useState<string | null>(null);

  const activeScopeNode = scopes.find((s) => s.id === activeScopeId);
  const canConfigurePlatform = isPlatformAdministratorSession({ roles, readOnlyObserver });
  const activeRoleKey = canConfigurePlatform
    ? "PLATFORM_ADMIN"
    : roles[0]?.trim().toUpperCase() || "CONTRIBUTOR";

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

  return (
    <div
      data-testid="cockpit-empty-first-panel"
      style={{ display: "flex", flexDirection: "column", gap: "16px", minWidth: 0 }}
    >
      <OrciaPageHeader
        testId="cockpit-page-header"
        icon={ORCIA_MODULE_ICON_NAMES.cockpit}
        title={dictionary.fourZoneShell.menuEntries.cockpit}
        subtitle={dictionary.modulePages.cockpit.subtitle}
      />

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

      <section
        data-testid="cockpit-block-decisions"
        className="flex flex-col gap-4"
        style={{ minWidth: 0 }}
      >
        <StreamlinedCockpitView
          decisions={hub.pendingDecisions}
          currentUserId={currentUserId}
          labels={dictionary.streamlinedCockpit}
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

        <CockpitRunsSection
          isFr={isFr}
          workspaces={workspaces}
          activityRuns={hub.activityRuns}
          activityWindow={hub.activityWindow}
          onChangeActivityWindow={hub.setActivityWindow}
          onOpenSpaceProcesses={(workspaceId) => {
            const targetWsId = workspaceId || workspaces[0]?.workspaceId;
            if (targetWsId) {
              navigateToRoute(`/spaces/${encodeURIComponent(targetWsId)}/processes`);
              return;
            }
            navigateToRoute("/cockpit");
          }}
          onNavigateToWorkspaces={() => {
            const firstWsId = workspaces[0]?.workspaceId;
            navigateToRoute(firstWsId ? `/spaces/${encodeURIComponent(firstWsId)}/settings` : "/organization");
          }}
        />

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

      {pendingGovernance && (
        <div data-testid="cockpit-block-governance" style={{ minWidth: 0 }}>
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
  );
}
