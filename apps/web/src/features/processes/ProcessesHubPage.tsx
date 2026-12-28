import {
  EntityUnlinkConfirmDialog,
  OrciaAlertBanner,
  OrciaDataCard,
  OrciaIcon,
  OrciaInput,
  OrciaIntegratedPageHeader,
  OrciaSearchableSelect,
  OrciaTabStrip,
  type OrciaSearchableSelectOption,
  type OrciaTabStripItem,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { CreateProcessFormDialog } from "../../components/CreateProcessFormDialog";
import {
  isPackSlotUnboundError,
  PackSlotUnboundInlineAlert,
} from "../../components/PackSlotUnboundInlineAlert";
import { useOptionalPlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import { useGuardedEntityDelete } from "../shared/useGuardedEntityDelete";
import { SpaceNoActivePacksEmptyState } from "../spaces/SpaceNoActivePacksEmptyState";
import { buildProcessRouteWithWorkspace } from "../spaces/spacePackScopeHelpers";
import { AutonomousRunsSupervisionPanel } from "./AutonomousRunsSupervisionPanel";
import { CancelProcessModal } from "./CancelProcessModal";
import { LaunchProcessModal } from "./LaunchProcessModal";
import { ProcessCatalogTableView, type WorkflowHubFilter } from "./ProcessCatalogTableView";
import { ProcessesRunsTableView } from "./ProcessesRunsTableView";
import { ProcessesValueStreamOverviewCard } from "./ProcessesValueStreamOverviewCard";
import { savePersistedWorkflowV2, type WorkflowDefinitionV2Item } from "./processStudioV2Data";
import { type HubRunSummaryItem, useProcessesHubData } from "./useProcessesHubData";

export type { WorkflowHubFilter };
export type ProcessesHubTabKey = "validations" | "completed" | "catalog" | "value-stream";

function readInitialTabFromQuery(): ProcessesHubTabKey | null {
  if (typeof window === "undefined") return null;
  const raw = new URLSearchParams(window.location.search).get("tab")?.trim();
  if (raw === "validations" || raw === "completed" || raw === "catalog" || raw === "value-stream") {
    return raw;
  }
  return null;
}

export function ProcessesHubPage() {
  const { isFr, dictionary } = useI18n();
  const { activeScopeId, navigateToRoute, openHelpSection } = useShellNavigation();
  const setupCtx = useOptionalPlatformSetup();
  const authEmail = useAuthSessionStore((s) => s.email);
  const activeWorkspaceId = resolveEffectiveWorkspaceId(
    activeScopeId,
    setupCtx?.workspaces ?? [],
    authEmail,
  );

  const modesCopy = dictionary.processOrchestrationModes;
  const hubCopy = dictionary.processStudioUi.hub;
  const c = hubCopy.s54;
  const spaceCopy = dictionary.spaceScopedCapabilities.emptyPacks;
  const [isCreateProcessOpen, setIsCreateProcessOpen] = useState(false);
  const [filter, setFilter] = useState<WorkflowHubFilter>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [processFilter, setProcessFilter] = useState("all");
  const [launchTarget, setLaunchTarget] = useState<WorkflowDefinitionV2Item | null>(null);
  const [cancelTarget, setCancelTarget] = useState<HubRunSummaryItem | null>(null);
  const [userSelectedTab, setUserSelectedTab] = useState<ProcessesHubTabKey | null>(() =>
    readInitialTabFromQuery(),
  );

  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const guardedDelete = useGuardedEntityDelete();
  const {
    workflows, setWorkflows, pendingRuns, completedRuns, runCountsByWorkflow, autonomousCount,
    isLoadingPendingRuns, launchingWorkflowId, cancellingRunId, hubErrorBanner,
    hubProblem, vsmSummary, spacePacks, handleLaunchWorkflow, handleCancelRun,
    handleDeleteWorkflow,
  } = useProcessesHubData({ activeScopeId, activeWorkspaceId, navigateToRoute });

  const processOptions = useMemo<OrciaSearchableSelectOption[]>(() => {
    const byId = new Map<string, { label: string; version?: string }>();
    for (const wf of workflows) byId.set(wf.id, { label: wf.title, version: wf.version });
    for (const run of [...pendingRuns, ...completedRuns]) {
      const key = run.workflow_id || run.workflow_slug;
      if (key && !byId.has(key)) byId.set(key, { label: run.workflow_title || key, version: run.workflow_version });
    }
    const sorted = Array.from(byId.entries()).sort((a, b) => a[1].label.localeCompare(b[1].label));
    return [
      { value: "all", label: c.allProcessesOption },
      ...sorted.map(([value, meta]) => ({
        value, label: meta.version ? `${meta.label} · v${meta.version.replace(/^v/i, "")}` : meta.label,
      })),
    ];
  }, [workflows, pendingRuns, completedRuns, c.allProcessesOption]);

  const normalizedSearch = searchQuery.trim().toLowerCase();
  const matchesRunFilter = (run: HubRunSummaryItem) => {
    if (processFilter !== "all" && run.workflow_id !== processFilter && run.workflow_slug !== processFilter) {
      return false;
    }
    if (!normalizedSearch) return true;
    return [run.instance_title, run.workflow_title, run.workflow_slug, run.run_id, run.workflow_version]
      .filter(Boolean)
      .some((v) => String(v).toLowerCase().includes(normalizedSearch));
  };
  const filteredPendingRuns = useMemo(() => pendingRuns.filter(matchesRunFilter), [pendingRuns, processFilter, normalizedSearch]);
  const filteredCompletedRuns = useMemo(() => completedRuns.filter(matchesRunFilter), [completedRuns, processFilter, normalizedSearch]);
  const filteredWorkflows = useMemo(
    () =>
      workflows.filter((wf) => {
        if (processFilter !== "all" && wf.id !== processFilter && wf.slug !== processFilter) return false;
        if (!normalizedSearch) return true;
        return [wf.title, wf.slug, wf.version, wf.pack_id].some((v) => v.toLowerCase().includes(normalizedSearch));
      }),
    [workflows, processFilter, normalizedSearch],
  );

  const isSpaceHydrating = Boolean(activeWorkspaceId) && (spacePacks.isLoading || isLoadingPendingRuns);
  const showNoActivePacksEmptyState =
    Boolean(activeWorkspaceId) && !isSpaceHydrating && spacePacks.activeCount === 0 && workflows.length === 0;
  const spaceHydratingCard = (
    <OrciaDataCard
      testId="processes-space-hydrating"
      icon="processes"
      title={spaceCopy.spaceHydratingTitle}
      subtitle={spaceCopy.spaceHydratingSubtitle}
    >
      <div className="h-16 animate-pulse rounded bg-[var(--color-bg-elevated)]" />
    </OrciaDataCard>
  );

  const attentionCount = pendingRuns.length + autonomousCount;
  const activeTabId: ProcessesHubTabKey =
    userSelectedTab ?? (attentionCount > 0 ? "validations" : "catalog");

  const tabs: readonly OrciaTabStripItem<ProcessesHubTabKey>[] = [
    { key: "validations", label: c.tabActive, icon: "clock", ...(attentionCount > 0 ? { count: attentionCount } : {}), testId: "processes-tab-validations", countTestId: "processes-tab-badge-validations" },
    { key: "completed", label: c.tabCompleted, icon: "check", ...(completedRuns.length > 0 ? { count: completedRuns.length } : {}), testId: "processes-tab-completed", countTestId: "processes-tab-badge-completed" },
    { key: "catalog", label: c.tabPublished, icon: "processes", ...(workflows.length > 0 ? { count: workflows.length } : {}), testId: "processes-tab-catalog" },
    { key: "value-stream", label: c.tabVsm, icon: "compass", testId: "processes-tab-value-stream" },
  ];

  const handleOpenConfigureStudio = () => {
    const target = activeWorkspaceId
      ? `/spaces/${encodeURIComponent(activeWorkspaceId)}/process-studio`
      : `/processes/studio/${encodeURIComponent(workflows[0]?.id ?? "wf-01-qualification-prd")}`;
    navigateToRoute(target);
  };

  return (
    <section
      data-testid="processes-hub-v2-page"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="processes-page-header"
        icon="processes"
        title={dictionary.fourZoneShell.menuEntries.processes}
        subtitle={dictionary.modulePages.gates.subtitle}
        secondaryActions={
          <button
            type="button"
            data-testid="processes-configure-studio-btn"
            onClick={handleOpenConfigureStudio}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap"
          >
            <OrciaIcon name="slidersHorizontal" size={14} />
            <span>{c.configureCta}</span>
          </button>
        }
        primaryAction={
          <button
            type="button"
            data-testid="open-create-process-modal-btn"
            onClick={() => setIsCreateProcessOpen(true)}
            className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap"
          >
            {hubCopy.newProcessBtn}
          </button>
        }
        tabs={
          <OrciaTabStrip<ProcessesHubTabKey>
            testId="processes-hub-tabs"
            ariaLabel={hubCopy.tabsAriaLabel}
            variant="underline"
            tabs={tabs}
            activeTabId={activeTabId}
            onSelectTab={setUserSelectedTab}
          />
        }
        alertSlot={
          isPackSlotUnboundError(hubProblem) ? (
            <PackSlotUnboundInlineAlert
              error={hubProblem}
              workspaceId={activeWorkspaceId}
              onNavigateToSources={navigateToRoute}
              testId="processes-hub-pack-slot-unbound-alert"
            />
          ) : hubErrorBanner ? (
            <OrciaAlertBanner tone="crimson" role="alert" testId="processes-hub-error-banner">
              {hubErrorBanner}
            </OrciaAlertBanner>
          ) : null
        }
      />

      {activeTabId !== "value-stream" ? (
        <div
          data-testid="processes-hub-toolbar"
          className="flex shrink-0 flex-wrap items-center gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-bg)] px-6 py-3"
        >
          <div className="relative min-w-[220px] max-w-md flex-1">
            <span className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-[var(--color-muted-foreground)]">
              <OrciaIcon name="search" size={14} />
            </span>
            <OrciaInput
              testId="processes-hub-search-input"
              aria-label={c.searchAriaLabel}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={c.searchPlaceholder}
              className="w-full pr-8 pl-9 text-xs"
            />
            {searchQuery.length > 0 ? (
              <button
                type="button"
                aria-label={c.clearSearchAriaLabel}
                onClick={() => setSearchQuery("")}
                className="absolute top-1/2 right-2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
              >
                <OrciaIcon name="close" size={13} />
              </button>
            ) : null}
          </div>
          <div className="min-w-[220px]">
            <OrciaSearchableSelect
              testId="processes-hub-process-filter"
              value={processFilter}
              onChange={setProcessFilter}
              options={processOptions}
              searchPlaceholder={c.filterSearchPlaceholder}
              noMatchLabel={c.filterNoMatch}
            />
          </div>
        </div>
      ) : null}

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4"><div className="mx-auto flex w-full max-w-7xl flex-col gap-4">
        {activeTabId === "validations" ? (
          <div data-testid="processes-tab-panel-validations" className="flex flex-col gap-4">
            <ProcessesRunsTableView
              mode="active"
              runs={filteredPendingRuns}
              workflows={workflows}
              isLoading={isLoadingPendingRuns}
              readOnlyObserver={readOnlyObserver}
              onOpenRun={(run) =>
                navigateToRoute(buildProcessRouteWithWorkspace(`/processes/runs/${run.run_id}`, activeWorkspaceId))
              }
              onRequestCancel={setCancelTarget}
            />
            <AutonomousRunsSupervisionPanel hideWhenEmptyOrUnauthorized={true} />
          </div>
        ) : null}

        {activeTabId === "completed" ? (
          <div data-testid="processes-tab-panel-completed">
            <ProcessesRunsTableView
              mode="completed"
              runs={filteredCompletedRuns}
              workflows={workflows}
              isLoading={isLoadingPendingRuns}
              readOnlyObserver={readOnlyObserver}
              onOpenRun={(run) =>
                navigateToRoute(buildProcessRouteWithWorkspace(`/processes/runs/${run.run_id}`, activeWorkspaceId))
              }
            />
          </div>
        ) : null}

        {activeTabId === "catalog" ? (
          <div data-testid="processes-tab-panel-catalog">
            {isSpaceHydrating ? (
              spaceHydratingCard
            ) : showNoActivePacksEmptyState ? (
              <SpaceNoActivePacksEmptyState
                domain="processes"
                workspaceId={activeWorkspaceId}
                workspaceName={spacePacks.activeWorkspaceName}
                canManagePacks={spacePacks.canManagePacks}
                onNavigateToPacks={navigateToRoute}
                testId="processes-no-active-packs-empty-state"
              />
            ) : (
              <ProcessCatalogTableView
                workflows={filteredWorkflows}
                filter={filter}
                modesCopy={modesCopy}
                isFr={isFr}
                runCountsByWorkflow={runCountsByWorkflow}
                launchingWorkflowId={launchingWorkflowId}
                readOnlyObserver={readOnlyObserver}
                onChangeFilter={setFilter}
                onExecuteWorkflow={(wfId) => void handleLaunchWorkflow(wfId)}
                onOpenLaunchModal={setLaunchTarget}
                onOpenStudio={(wfId) =>
                  navigateToRoute(buildProcessRouteWithWorkspace(`/processes/studio/${wfId}`, activeWorkspaceId))
                }
                onDeleteWorkflow={(wfId) =>
                  void handleDeleteWorkflow(wfId, false, guardedDelete.interceptDeleteError)
                }
              />
            )}
          </div>
        ) : null}

        {activeTabId === "value-stream" ? (
          <div data-testid="processes-tab-panel-value-stream">
            {isSpaceHydrating ? (
              spaceHydratingCard
            ) : activeWorkspaceId && spacePacks.activeCount === 0 ? (
              <SpaceNoActivePacksEmptyState
                domain="processes"
                workspaceId={activeWorkspaceId}
                workspaceName={spacePacks.activeWorkspaceName}
                canManagePacks={spacePacks.canManagePacks}
                onNavigateToPacks={navigateToRoute}
                testId="processes-vsm-no-active-packs-empty-state"
              />
            ) : activeWorkspaceId && !vsmSummary ? (
              <OrciaDataCard testId="processes-space-empty-vsm" icon="compass" title={spaceCopy.spaceEmptyVsmTitle}>
                <p className="text-sm text-[var(--color-text-secondary)]">{spaceCopy.spaceEmptyVsmDescription}</p>
              </OrciaDataCard>
            ) : (
              <ProcessesValueStreamOverviewCard
                isFr={isFr}
                workspaceId={activeWorkspaceId || undefined}
                vsmSummary={vsmSummary}
                onOpenInteractiveVsm={(vsmId) =>
                  navigateToRoute(buildProcessRouteWithWorkspace(`/processes/vsm/${vsmId}`, activeWorkspaceId))
                }
              />
            )}
          </div>
        ) : null}
      </div></div>

      <CreateProcessFormDialog
        open={isCreateProcessOpen}
        onOpenChange={setIsCreateProcessOpen}
        isFr={isFr}
        openHelpSection={openHelpSection}
        upsertWorkflow={(item) => {
          setupCtx?.upsertWorkflow(item);
          const createdV2: WorkflowDefinitionV2Item = {
            id: item.workflowKey, slug: item.workflowKey, title: item.title,
            pack_id: "orcia-pack-custom", vsm_step_num: null, version: item.version,
            status: item.status === "PUBLISHED" ? "published" : "draft",
            orchestration_type: "deterministic_dbos", reflexive_objective: item.prePrompt || item.title,
            execution_mode: "native_orcia", agent_ref: "@assistant", skills_refs: [],
            knowledge_base_refs: [], triggers: [], contract: { inputs: [], outputs: [], exit_criteria: [] },
            sub_steps: [], controls: { deterministic_gates: [], probabilistic_evaluations: [] }, guardrails: [],
          };
          savePersistedWorkflowV2(createdV2);
          setWorkflows((prev) => [createdV2, ...prev.filter((p) => p.id !== createdV2.id)]);
        }}
      />
      <LaunchProcessModal
        workflow={launchTarget}
        isSubmitting={Boolean(launchTarget && launchingWorkflowId === launchTarget.id)}
        onClose={() => setLaunchTarget(null)}
        onConfirmLaunch={(wfId, meta) => handleLaunchWorkflow(wfId, meta)}
      />
      <CancelProcessModal
        run={cancelTarget}
        isSubmitting={Boolean(cancelTarget && cancellingRunId === cancelTarget.run_id)}
        onClose={() => setCancelTarget(null)}
        onConfirmCancel={(runId, token, reason) => handleCancelRun(runId, token, reason)}
      />
      <EntityUnlinkConfirmDialog
        open={guardedDelete.pendingTarget !== null}
        entityLabel={guardedDelete.pendingTarget?.entityLabel ?? ""}
        draftPacks={guardedDelete.pendingTarget?.draftPacks ?? []}
        isDeleting={guardedDelete.isConfirming}
        errorMessage={guardedDelete.dialogError}
        labels={dictionary.packsUi.unlinkDialog}
        onCancel={guardedDelete.cancelUnlink}
        onConfirmUnlinkAndDelete={guardedDelete.confirmUnlink}
      />
    </section>
  );
}
