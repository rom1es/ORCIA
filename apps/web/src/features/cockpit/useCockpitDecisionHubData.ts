import {
  createOrciaApiClient,
  type ProcessPendingRunItemResponse,
} from "@orcia/api-client";
import type {
  CockpitPendingDecisionItem,
  ControlCenterRunItem,
  ControlCenterWorkspaceGovItem,
  UiAccostageBlockedPrerequisiteItem,
} from "@orcia/ui";
import { useEffect, useMemo, useState } from "react";
import type { AccostagePg18CountsView } from "../../components/platformSetupHydrationMappers";
import type { AccostageProgressSummary } from "../../components/platformSetupAccostage";
import { useI18n } from "../../i18n";
import { formatStepStatusLabel } from "./cockpitGovernanceHelpers";
import type {
  CockpitActivityRunItem,
  CockpitActivityWindow,
} from "./CockpitRunsSection";

const TERMINAL_STATUSES = new Set([
  "COMPLETED",
  "COMPLETED_APPROVED",
  "FAILED",
  "ROLLED_BACK",
  "KILL_SWITCH_STOPPED",
]);

const MEMORY_DISMISSED_BY_ROLE = new Map<string, boolean>();

function onboardingDismissStorageKey(roleKey: string): string {
  return `orcia.cockpit.onboarding_dismissed.v1:${roleKey}`;
}

export function readRoleOnboardingDismissed(roleKey: string): boolean {
  try {
    if (typeof window !== "undefined" && typeof window.localStorage?.getItem === "function") {
      return window.localStorage.getItem(onboardingDismissStorageKey(roleKey)) === "true";
    }
    return MEMORY_DISMISSED_BY_ROLE.get(roleKey) === true;
  } catch (err: unknown) {
    console.warn("[cockpit.onboarding_dismiss_read]", err);
    return MEMORY_DISMISSED_BY_ROLE.get(roleKey) === true;
  }
}

export function writeRoleOnboardingDismissed(roleKey: string, dismissed: boolean): void {
  if (dismissed) {
    MEMORY_DISMISSED_BY_ROLE.set(roleKey, true);
  } else {
    MEMORY_DISMISSED_BY_ROLE.delete(roleKey);
  }
  try {
    if (
      typeof window !== "undefined" &&
      typeof window.localStorage?.setItem === "function" &&
      typeof window.localStorage?.removeItem === "function"
    ) {
      if (dismissed) {
        window.localStorage.setItem(onboardingDismissStorageKey(roleKey), "true");
      } else {
        window.localStorage.removeItem(onboardingDismissStorageKey(roleKey));
      }
    }
  } catch (err: unknown) {
    console.warn("[cockpit.onboarding_dismiss_write]", err);
  }
}

export function useCockpitDecisionHubData(params: {
  readonly activeScopeId: string;
  readonly activeScopeLevel: string | undefined;
  readonly isAuthenticated: boolean;
  readonly isHydrating: boolean;
  readonly canConfigurePlatform: boolean;
  readonly readOnlyObserver: boolean;
  readonly activeRoleKey: string;
  readonly runRefreshSignal: number;
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly scopedRuns: readonly ControlCenterRunItem[];
  readonly accostageCounts: AccostagePg18CountsView | null;
  readonly accostageSummary: AccostageProgressSummary;
}) {
  const { dictionary, isFr, locale } = useI18n();
  const {
    activeScopeId,
    activeScopeLevel,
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
  } = params;

  const [activityWindow, setActivityWindow] = useState<CockpitActivityWindow>("24h");
  const [pendingApiRuns, setPendingApiRuns] = useState<ProcessPendingRunItemResponse[]>([]);
  const [activityApiRuns, setActivityApiRuns] = useState<ProcessPendingRunItemResponse[]>([]);
  const [dismissedForRole, setDismissedForRole] = useState<boolean>(() =>
    readRoleOnboardingDismissed(activeRoleKey),
  );

  useEffect(() => {
    setDismissedForRole(readRoleOnboardingDismissed(activeRoleKey));
  }, [activeRoleKey]);

  useEffect(() => {
    if (isHydrating || !isAuthenticated) {
      setPendingApiRuns([]);
      setActivityApiRuns([]);
      return;
    }
    let cancelled = false;
    const apiClient = createOrciaApiClient({ baseUrl: "" });
    const scopedWorkspaceParam = activeScopeLevel === "WORKSPACE" ? activeScopeId : undefined;
    void Promise.all([
      apiClient.listProcessPendingRuns({
        workspaceId: scopedWorkspaceParam,
        includeCompleted: false,
        limit: 50,
      }),
      apiClient.listProcessPendingRuns({
        workspaceId: scopedWorkspaceParam,
        includeCompleted: true,
        window: activityWindow,
        limit: 25,
      }),
    ])
      .then(([pendingResp, activityResp]) => {
        if (cancelled) return;
        setPendingApiRuns(Array.isArray(pendingResp?.items) ? pendingResp.items : []);
        setActivityApiRuns(Array.isArray(activityResp?.items) ? activityResp.items : []);
      })
      .catch((err: unknown) => {
        console.warn("[orcia/cockpit] failed to load cockpit runs feed:", err);
      });
    return () => {
      cancelled = true;
    };
  }, [
    activeScopeId,
    activeScopeLevel,
    activityWindow,
    isAuthenticated,
    isHydrating,
    runRefreshSignal,
  ]);

  const blockedPrerequisites: readonly UiAccostageBlockedPrerequisiteItem[] = useMemo(() => {
    if (canConfigurePlatform || readOnlyObserver) return [];
    const serverBlocked = accostageCounts?.blockedByProfile ?? [];
    return serverBlocked
      .filter((item) => {
        if (item.key === "first-llm-model" && accostageSummary.hasModels) return false;
        if (item.key === "first-datasource" && accostageSummary.hasSources) return false;
        return true;
      })
      .map((item) => {
        const labelsByLocale: Record<"fr" | "en", string> = {
          fr: item.labelFr,
          en: item.labelEn,
        };
        return {
          key: item.key,
          requiredRole: item.requiredRole,
          label: labelsByLocale[locale],
        };
      });
  }, [
    accostageCounts?.blockedByProfile,
    accostageSummary.hasModels,
    accostageSummary.hasSources,
    canConfigurePlatform,
    locale,
    readOnlyObserver,
  ]);

  const pendingDecisions: readonly CockpitPendingDecisionItem[] = useMemo(() => {
    const byRunId = new Map<string, CockpitPendingDecisionItem>();
    const platformFallback =
      dictionary.fourZoneShell.doubleSelector?.globalPlatformLabel ??
      dictionary.fourZoneShell.menuEntries.cockpit;
    for (const item of pendingApiRuns) {
      if (!item.is_pending) continue;
      const wsName =
        workspaces.find((w) => w.workspaceId === item.workspace_id)?.name ??
        item.workspace_id ??
        platformFallback;
      byRunId.set(item.run_id, {
        decisionId: `dec-${item.run_id}`,
        kind: "REVIEW_BRIEFING",
        runId: item.run_id,
        workspaceId: item.workspace_id ?? null,
        workspaceName: wsName,
        stepExecutionId: item.workflow_slug || item.workflow_id || item.run_id,
        title: item.workflow_title || item.workflow_slug || item.run_id,
        summary: `${wsName} · ${formatStepStatusLabel(item.status, isFr)}`,
      });
    }
    for (const r of scopedRuns) {
      if (byRunId.has(r.runId) || TERMINAL_STATUSES.has(r.status.toUpperCase())) continue;
      byRunId.set(r.runId, {
        decisionId: `dec-${r.runId}`,
        kind: "REVIEW_BRIEFING",
        runId: r.runId,
        workspaceId: r.workspaceId || null,
        workspaceName: r.workspaceName,
        stepExecutionId: r.currentStepKey,
        title: r.title,
        summary: `${r.workspaceName} · ${formatStepStatusLabel(r.status, isFr)}`,
      });
    }
    return Array.from(byRunId.values());
  }, [
    dictionary.fourZoneShell.doubleSelector?.globalPlatformLabel,
    dictionary.fourZoneShell.menuEntries.cockpit,
    isFr,
    pendingApiRuns,
    scopedRuns,
    workspaces,
  ]);

  const activityRuns: readonly CockpitActivityRunItem[] = useMemo(() => {
    const byRunId = new Map<string, CockpitActivityRunItem>();
    const platformFallback =
      dictionary.fourZoneShell.doubleSelector?.globalPlatformLabel ??
      dictionary.fourZoneShell.menuEntries.cockpit;
    for (const item of activityApiRuns) {
      const wsName =
        workspaces.find((w) => w.workspaceId === item.workspace_id)?.name ??
        item.workspace_id ??
        platformFallback;
      byRunId.set(item.run_id, {
        runId: item.run_id,
        workspaceId: item.workspace_id ?? null,
        workspaceName: wsName,
        title: item.workflow_title || item.workflow_slug || item.run_id,
        currentStepKey: item.workflow_slug || item.workflow_id || item.run_id,
        status: item.status,
        updatedAtIso: item.updated_at_iso,
      });
    }
    for (const r of scopedRuns) {
      if (byRunId.has(r.runId)) continue;
      byRunId.set(r.runId, {
        runId: r.runId,
        workspaceId: r.workspaceId || null,
        workspaceName: r.workspaceName,
        title: r.title,
        currentStepKey: r.currentStepKey,
        status: r.status,
      });
    }
    return Array.from(byRunId.values());
  }, [
    activityApiRuns,
    dictionary.fourZoneShell.doubleSelector?.globalPlatformLabel,
    dictionary.fourZoneShell.menuEntries.cockpit,
    scopedRuns,
    workspaces,
  ]);

  const dismissOnboarding = () => {
    writeRoleOnboardingDismissed(activeRoleKey, true);
    setDismissedForRole(true);
  };

  return {
    activityWindow,
    setActivityWindow,
    blockedPrerequisites,
    pendingDecisions,
    activityRuns,
    dismissedForRole,
    dismissOnboarding,
  };
}
