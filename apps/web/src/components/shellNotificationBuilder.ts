import type {
  AutonomousRunSupervisionItemSchema,
  TaskNotificationItemResponse,
} from "@orcia/api-client";
import type {
  ControlCenterRunItem,
  ControlCenterWorkspaceGovItem,
  UiNotificationCenterItem,
} from "@orcia/ui";
import { formatI18nTemplate, resolveDictionaryForFlag } from "../i18n";
import type {
  ConfiguredLlmTierMapping,
  ConfiguredOrgUnit,
  ConfiguredPlatformAdmin,
} from "./platformSetupStorageHelpers";
import type { WorkspaceSseClaimEvent } from "./useWorkspaceEventsSse";

export function buildShellNotificationItems(params: {
  readonly isFr: boolean;
  readonly locale?: "fr" | "en";
  readonly platformAdmin: ConfiguredPlatformAdmin | null;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly llmTiers: readonly ConfiguredLlmTierMapping[];
  readonly hasModels?: boolean;
  readonly hasOrgUnits?: boolean;
  readonly hasWorkspaces?: boolean;
  readonly runs: readonly ControlCenterRunItem[];
  readonly autonomousRuns?: readonly AutonomousRunSupervisionItemSchema[];
  readonly inboxNotifications?: readonly TaskNotificationItemResponse[];
  readonly lastClaimEvent: WorkspaceSseClaimEvent | null;
  readonly mustChangePassword?: boolean;
  readonly activeScopeId?: string;
  readonly readOnlyObserver?: boolean;
  readonly sseLatencyMs?: number;
}): readonly UiNotificationCenterItem[] {
  const {
    isFr,
    locale,
    platformAdmin,
    orgUnits,
    workspaces,
    llmTiers,
    hasModels,
    hasOrgUnits,
    hasWorkspaces,
    runs,
    autonomousRuns = [],
    inboxNotifications = [],
    lastClaimEvent,
    mustChangePassword,
    activeScopeId,
    readOnlyObserver = false,
    sseLatencyMs,
  } = params;

  if (platformAdmin === null) {
    return [];
  }

  const copy = resolveDictionaryForFlag(isFr, locale).shellNotifications;
  const effectiveHasModels = hasModels ?? llmTiers.length > 0;
  const effectiveHasOrgUnits = hasOrgUnits ?? orgUnits.length > 0;
  const effectiveHasWorkspaces = hasWorkspaces ?? workspaces.length > 0;
  const teamUnits = orgUnits.filter((u) => u.level === "TEAM");
  const memberTeamIds = platformAdmin.memberTeamIds ?? [];
  const hasBillingTeam =
    memberTeamIds.length > 0 || teamUnits.length > 0 || effectiveHasWorkspaces;
  const defaultWsId =
    (activeScopeId && activeScopeId !== "scope-global" ? activeScopeId : "") ||
    workspaces[0]?.workspaceId ||
    "";

  return [
    ...(mustChangePassword
      ? [
          {
            id: "notif-temporary-password",
            kind: "SETUP_PREREQUISITE" as const,
            badgeLabel: copy.tempPassword.badge,
            title: copy.tempPassword.title,
            description: copy.tempPassword.description,
            targetRoute: "#change-password",
            ctaLabel: copy.tempPassword.cta,
          },
        ]
      : []),
    ...(!effectiveHasModels
      ? [
          {
            id: "setup-llm-missing",
            kind: "SETUP_PREREQUISITE" as const,
            badgeLabel: copy.llmMissing.badge,
            title: copy.llmMissing.title,
            description: copy.llmMissing.description,
            targetRoute: "/admin?tab=models",
            ctaLabel: copy.llmMissing.cta,
          },
        ]
      : []),
    ...(!hasBillingTeam
      ? [
          {
            id: "setup-billing-team-missing",
            kind: "SETUP_PREREQUISITE" as const,
            badgeLabel: copy.billingTeamMissing.badge,
            title: copy.billingTeamMissing.title,
            description: copy.billingTeamMissing.description,
            targetRoute: "/organization",
            ctaLabel: copy.billingTeamMissing.cta,
          },
        ]
      : []),
    ...(!effectiveHasOrgUnits
      ? [
          {
            id: "setup-org-missing",
            kind: "SETUP_PREREQUISITE" as const,
            badgeLabel: copy.orgMissing.badge,
            title: copy.orgMissing.title,
            description: copy.orgMissing.description,
            targetRoute: "/organization",
            ctaLabel: copy.orgMissing.cta,
          },
        ]
      : []),
    ...(!effectiveHasWorkspaces
      ? [
          {
            id: "setup-workspace-missing",
            kind: "SETUP_PREREQUISITE" as const,
            badgeLabel: copy.workspaceMissing.badge,
            title: copy.workspaceMissing.title,
            description: copy.workspaceMissing.description,
            targetRoute: defaultWsId
              ? `/spaces/${encodeURIComponent(defaultWsId)}/settings`
              : "/cockpit",
            ctaLabel: copy.workspaceMissing.cta,
          },
        ]
      : []),
    ...runs.map((run) => ({
      id: `run-decision-${run.runId}`,
      kind: "DECISION_WAITING" as const,
      badgeLabel: copy.decisionWaiting.badge,
      title: run.title,
      description: `${run.workspaceName} • ${run.currentStepKey} — ${run.blackboardSummary}`,
      targetRoute: run.workspaceId
        ? `/spaces/${encodeURIComponent(run.workspaceId)}/reviews`
        : "/cockpit",
      ctaLabel: copy.decisionWaiting.cta,
    })),
    ...inboxNotifications
      .filter((n) => n.status !== "RESOLVED")
      .map((n): UiNotificationCenterItem => {
        const wsId = n.workspace_id || defaultWsId;
        return {
          id: `task-notif-${n.id}`,
          kind: n.status === "OPEN" ? "ACTION_REQUIRED" : "DECISION_WAITING",
          badgeLabel: n.status === "OPEN" ? copy.inboxTask.openBadge : copy.inboxTask.claimedBadge,
          title: n.title,
          description: n.summary,
          targetRoute: wsId ? `/spaces/${encodeURIComponent(wsId)}/reviews` : "/cockpit",
          ctaLabel: copy.inboxTask.cta,
          claimable: true,
          notificationId: n.id,
          stepExecutionId: n.step_execution_id,
          claimedBy: n.claimed_by_display_name ?? null,
          claimState:
            n.presence_state === "CLAIMED_BY_PEER" ? "CLAIMED_BY_OTHER" : n.presence_state,
          canForceUnclaim: Boolean(n.can_force_unclaim),
          readOnlyObserver,
          sseLatencyMs,
        };
      }),
    ...autonomousRuns.map((autoRun): UiNotificationCenterItem => {
      const isEsc = autoRun.run_status === "PAUSED_AUTONOMOUS_ESCALATION";
      const isOpen = autoRun.trigger_status === "CIRCUIT_OPEN";
      const isSample = autoRun.post_hoc_status === "PENDING_SAMPLE";
      const autoWsId = autoRun.workspace_id || defaultWsId;
      const autoRoute = autoWsId
        ? `/spaces/${encodeURIComponent(autoWsId)}/processes`
        : "/cockpit";
      if (isEsc || isOpen || isSample) {
        const badgeLabel = isEsc
          ? copy.autonomous.escalationBadge
          : isOpen
            ? copy.autonomous.triggerPausedBadge
            : copy.autonomous.qualitySampleBadge;
        return {
          id: `auto-priority-${autoRun.run_id}`,
          kind: "ACTION_REQUIRED",
          isAutonomousPriority: true,
          triggerLabel: autoRun.trigger_label,
          badgeLabel,
          title: autoRun.workflow_title,
          description: formatI18nTemplate(
            isSample
              ? copy.autonomous.sampleDescriptionTemplate
              : copy.autonomous.attentionDescriptionTemplate,
            { triggerLabel: autoRun.trigger_label },
          ),
          targetRoute: isSample ? "/finops" : autoRoute,
          ctaLabel: copy.autonomous.reviewCta,
        };
      }
      return {
        id: `auto-nominal-${autoRun.run_id}`,
        kind: "INFO",
        isAutonomousNominal: true,
        triggerLabel: autoRun.trigger_label,
        badgeLabel: copy.autonomous.nominalBadge,
        title: autoRun.workflow_title,
        description: `${autoRun.trigger_label}`,
        targetRoute: autoRoute,
        ctaLabel: copy.autonomous.inspectCta,
      };
    }),
    ...(lastClaimEvent
      ? [
          {
            id: `sse-claim-${lastClaimEvent.eventId}`,
            kind: "DECISION_WAITING" as const,
            badgeLabel: copy.livePresence.badge,
            title: formatI18nTemplate(
              lastClaimEvent.eventName === "task.claim.locked"
                ? copy.livePresence.claimedTitleTemplate
                : copy.livePresence.releasedTitleTemplate,
              { stepExecutionId: lastClaimEvent.stepExecutionId },
            ),
            description: `${lastClaimEvent.workspaceId} • ${lastClaimEvent.dispatchLatencyMs} ms`,
            targetRoute: lastClaimEvent.workspaceId
              ? `/spaces/${encodeURIComponent(lastClaimEvent.workspaceId)}/reviews`
              : "/cockpit",
            ctaLabel: copy.livePresence.cta,
          },
        ]
      : []),
  ];
}
