import type {
  ProcessLaunchMetadataSpec,
  ProcessPendingRunItemResponse,
} from "@orcia/api-client";

export type HubRunSummaryItem = ProcessPendingRunItemResponse & {
  readonly instance_title?: string | null;
  readonly target_end_date?: string | null;
  readonly workflow_version?: string;
  readonly completed_steps_count?: number;
  readonly total_steps_count?: number;
};
import { useCallback, useEffect, useMemo, useState } from "react";
import { useOptionalPlatformSetup } from "../../components/platformSetupStore";
import { useI18n } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import {
  buildProcessRouteWithWorkspace,
  filterVsmsByActiveSpacePacks,
  filterWorkflowsByActiveSpacePacks,
} from "../spaces/spacePackScopeHelpers";
import { useSpaceActivePacks } from "../spaces/useSpaceActivePacks";
import {
  isHttp403Error,
  resolveAutonomousScopeTarget,
} from "./autonomousRunsScopeHelper";
import {
  savePersistedWorkflowV2,
  type WorkflowDefinitionV2Item,
} from "./processStudioV2Data";
import {
  createProcessesApiClient,
  mapApiWorkflowV2ToUiItem,
} from "./studio/studioLabelsAndMappers";

export interface VsmSummaryItem {
  readonly id: string;
  readonly title: string;
  readonly subtitle: string;
  readonly pack_id?: string;
}

export function useProcessesHubData(params: {
  readonly activeScopeId: string;
  readonly activeWorkspaceId: string;
  readonly navigateToRoute: (route: string) => void;
}) {
  const { activeScopeId, activeWorkspaceId, navigateToRoute } = params;
  const { locale, dictionary } = useI18n();
  const setupCtx = useOptionalPlatformSetup();
  const hubCopy = dictionary.processStudioUi.hub;
  const spacePacks = useSpaceActivePacks(activeWorkspaceId);

  const effectivePendingScopeParam =
    activeScopeId === "scope-global" || !activeWorkspaceId
      ? "scope-global"
      : activeWorkspaceId;
  const autoScopeTarget = useMemo(
    () =>
      resolveAutonomousScopeTarget(
        activeScopeId,
        setupCtx?.scopes ?? [],
        setupCtx?.workspaces ?? [],
      ),
    [activeScopeId, setupCtx?.scopes, setupCtx?.workspaces],
  );

  const [allWorkflows, setAllWorkflows] = useState<WorkflowDefinitionV2Item[]>([]);
  const [allVsms, setAllVsms] = useState<readonly VsmSummaryItem[]>([]);
  const [allRuns, setAllRuns] = useState<HubRunSummaryItem[]>([]);
  const [autonomousCount, setAutonomousCount] = useState<number>(0);
  const [isLoadingPendingRuns, setIsLoadingPendingRuns] = useState<boolean>(true);
  const [launchingWorkflowId, setLaunchingWorkflowId] = useState<string | null>(null);
  const [cancellingRunId, setCancellingRunId] = useState<string | null>(null);
  const [hubErrorBanner, setHubErrorBanner] = useState<string | null>(null);
  const [hubProblem, setHubProblem] = useState<unknown | null>(null);

  useEffect(() => {
    let cancelled = false;
    const apiClient = createProcessesApiClient(locale);
    setIsLoadingPendingRuns(true);
    setHubErrorBanner(null);
    setHubProblem(null);

    const fetchAutonomousCount = async (): Promise<number> => {
      try {
        const res = autoScopeTarget.exactWorkspaceId
          ? await apiClient.listWorkspaceAutonomousRuns(autoScopeTarget.exactWorkspaceId)
          : await apiClient.listAutonomousRuns(
              autoScopeTarget.orgScopeId ? { scopeId: autoScopeTarget.orgScopeId } : undefined,
            );
        return Array.isArray(res?.runs) ? res.runs.length : 0;
      } catch (err: unknown) {
        if (!isHttp403Error(err)) {
          console.warn("[orcia/processes] autonomous supervision count unavailable:", err);
        }
        return 0;
      }
    };

    Promise.all([
      apiClient.listWorkflowsV2(),
      apiClient.listValueStreamMaps(),
      apiClient.listProcessPendingRuns({
        workspaceId: effectivePendingScopeParam,
        includeCompleted: true,
      }),
      fetchAutonomousCount(),
    ])
      .then(([wfRes, vsmRes, pendingRes, autoCount]) => {
        if (cancelled) return;
        const vsmItems: VsmSummaryItem[] = Array.isArray(vsmRes?.items)
          ? vsmRes.items
              .filter((item) => Boolean(item?.id))
              .map((item) => ({
                id: item.id,
                title: item.title,
                subtitle: item.subtitle,
                pack_id: item.pack_id,
              }))
          : [];
        setAllVsms(vsmItems);
        setAllRuns(Array.isArray(pendingRes?.items) ? (pendingRes.items as HubRunSummaryItem[]) : []);
        setAutonomousCount(autoCount);
        if (!Array.isArray(wfRes?.items)) {
          setAllWorkflows([]);
          return;
        }
        setAllWorkflows((prev) =>
          wfRes.items.map((apiWf) => {
            const existing = prev.find((p) => p.id === apiWf.id || p.slug === apiWf.slug);
            const uiItem = mapApiWorkflowV2ToUiItem(apiWf, existing, locale);
            savePersistedWorkflowV2(uiItem);
            return uiItem;
          }),
        );
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        const formatted = formatRfc9457ErrorToBanner(
          err,
          locale,
          hubCopy.catalogResourceLabel,
        );
        setHubProblem(err);
        setHubErrorBanner(formatted.fullText);
      })
      .finally(() => {
        if (!cancelled) setIsLoadingPendingRuns(false);
      });

    return () => {
      cancelled = true;
    };
  }, [
    locale,
    effectivePendingScopeParam,
    autoScopeTarget.exactWorkspaceId,
    autoScopeTarget.orgScopeId,
    hubCopy.catalogResourceLabel,
  ]);

  const workflows = useMemo(() => {
    if (!activeWorkspaceId) return allWorkflows;
    if (spacePacks.isLoading) return [];
    return filterWorkflowsByActiveSpacePacks(allWorkflows, spacePacks.activePacks);
  }, [activeWorkspaceId, allWorkflows, spacePacks.activePacks, spacePacks.isLoading]);

  const vsmSummary = useMemo<VsmSummaryItem | null>(() => {
    if (!activeWorkspaceId) return allVsms[0] ?? null;
    if (spacePacks.isLoading) return null;
    return filterVsmsByActiveSpacePacks(allVsms, spacePacks.activePacks)[0] ?? null;
  }, [activeWorkspaceId, allVsms, spacePacks.activePacks, spacePacks.isLoading]);

  const pendingRuns = useMemo(() => allRuns.filter((r) => r.is_pending && r.status !== "CANCELLED"), [allRuns]);
  const completedRuns = useMemo(() => allRuns.filter((r) => !r.is_pending || r.status === "CANCELLED"), [allRuns]);
  const runCountsByWorkflow = useMemo(() => {
    const map: Record<string, { active: number; completed: number }> = {};
    for (const run of pendingRuns) {
      const k = run.workflow_id || run.workflow_slug;
      if (k) map[k] = { active: (map[k]?.active ?? 0) + 1, completed: map[k]?.completed ?? 0 };
    }
    for (const run of completedRuns) {
      const k = run.workflow_id || run.workflow_slug;
      if (k) map[k] = { active: map[k]?.active ?? 0, completed: (map[k]?.completed ?? 0) + 1 };
    }
    return map;
  }, [pendingRuns, completedRuns]);

  const handleLaunchWorkflow = useCallback(
    async (wfId: string, launchMetadata?: ProcessLaunchMetadataSpec): Promise<boolean> => {
      const matched = allWorkflows.find((w) => w.id === wfId);
      setLaunchingWorkflowId(wfId);
      setHubProblem(null);
      setHubErrorBanner(null);
      try {
        const res = await createProcessesApiClient(locale).startWorkflowV2Run(wfId, {
          inputs: { objective: launchMetadata?.instance_title || matched?.title || wfId },
          iteration: 1,
          reentry_mode: "initial",
          ...(activeWorkspaceId ? { workspace_id: activeWorkspaceId } : {}),
          ...(launchMetadata ? { launch_metadata: launchMetadata } : {}),
        });
        if (res?.run?.run_id) {
          navigateToRoute(
            buildProcessRouteWithWorkspace(
              `/processes/runs/${res.run.run_id}`,
              activeWorkspaceId,
            ),
          );
        }
        return true;
      } catch (err: unknown) {
        const formatted = formatRfc9457ErrorToBanner(
          err,
          locale,
          matched?.title ?? hubCopy.catalogResourceLabel,
        );
        setHubProblem(err);
        setHubErrorBanner(formatted.fullText);
        return false;
      } finally {
        setLaunchingWorkflowId(null);
      }
    },
    [allWorkflows, locale, activeWorkspaceId, navigateToRoute, hubCopy.catalogResourceLabel],
  );

  const handleCancelRun = useCallback(
    async (
      runId: string,
      confirmationToken: "ANNULER" | "CANCEL",
      reason?: string,
    ): Promise<boolean> => {
      setCancellingRunId(runId);
      setHubProblem(null);
      setHubErrorBanner(null);
      try {
        await createProcessesApiClient(locale).cancelWorkflowV2Run(runId, {
          confirmation_token: confirmationToken,
          ...(reason ? { reason } : {}),
        });
        setAllRuns((prev) =>
          prev.map((item) =>
            item.run_id === runId
              ? { ...item, status: "CANCELLED", raw_status: "CANCELLED", is_pending: false }
              : item,
          ),
        );
        return true;
      } catch (err: unknown) {
        const formatted = formatRfc9457ErrorToBanner(err, locale, hubCopy.pendingRunsResourceLabel);
        setHubProblem(err);
        setHubErrorBanner(formatted.fullText);
        return false;
      } finally {
        setCancellingRunId(null);
      }
    },
    [locale, hubCopy.pendingRunsResourceLabel],
  );

  const handleDeleteWorkflow = useCallback(
    async (
      wfId: string,
      unlinkFromDraftPacks = false,
      onInterceptDraftDelete?: (params: {
        readonly error: unknown;
        readonly entityType: "WORKFLOW_V2";
        readonly entityId: string;
        readonly entityLabel: string;
        readonly executeUnlinkedDelete: () => Promise<boolean>;
      }) => boolean,
    ): Promise<boolean> => {
      const matched = allWorkflows.find((w) => w.id === wfId);
      setHubErrorBanner(null);
      try {
        await createProcessesApiClient(locale).deleteWorkflowV2(wfId, {
          unlinkFromDraftPacks,
        });
        setAllWorkflows((prev) => prev.filter((w) => w.id !== wfId));
        return true;
      } catch (err: unknown) {
        const intercepted =
          !unlinkFromDraftPacks &&
          Boolean(
            onInterceptDraftDelete?.({
              error: err,
              entityType: "WORKFLOW_V2",
              entityId: wfId,
              entityLabel: matched?.title ?? wfId,
              executeUnlinkedDelete: () => handleDeleteWorkflow(wfId, true),
            }),
          );
        if (!intercepted) {
          setHubErrorBanner(
            formatRfc9457ErrorToBanner(
              err,
              locale,
              matched?.title ?? hubCopy.catalogResourceLabel,
            ).fullText,
          );
        }
        return false;
      }
    },
    [allWorkflows, locale, hubCopy.catalogResourceLabel],
  );

  return {
    workflows,
    setWorkflows: setAllWorkflows,
    pendingRuns,
    completedRuns,
    runCountsByWorkflow,
    autonomousCount,
    isLoadingPendingRuns,
    launchingWorkflowId,
    cancellingRunId,
    hubErrorBanner,
    hubProblem,
    vsmSummary,
    spacePacks,
    handleLaunchWorkflow,
    handleCancelRun,
    handleDeleteWorkflow,
  };
}
