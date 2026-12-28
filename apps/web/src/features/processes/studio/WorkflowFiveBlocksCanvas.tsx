import { AutonomyContractModal, WorkflowTriggersModal } from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { useShellNavigation } from "../../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../../components/shellScopeOptions";
import { usePlatformSetup } from "../../../components/platformSetupStore";
import { formatI18nTemplate, useI18n } from "../../../i18n";
import { useAuthSessionStore } from "../../../stores/authSessionStore";
import { useSyncManagedAgentsCache } from "../../../components/useSyncManagedAgentsCache";
import { buildProcessRouteWithWorkspace } from "../../spaces/spacePackScopeHelpers";
import { InteractiveRunDrawer } from "../execution/InteractiveRunDrawer";
import { StudioCopilotSidebar } from "./StudioCopilotSidebar";
import {
  attachDeterministicGateToWorkflow,
  attachMcpToolToWorkflow,
  attachSkillToWorkflow,
} from "./studioLabelsAndMappers";
import { useStudioWorkflowController } from "./useStudioWorkflowController";
import { useWorkflowAutonomyContract } from "./useWorkflowAutonomyContract";
import { useWorkflowTriggers } from "./useWorkflowTriggers";
import { WorkflowBlock2ExecutionSection } from "./WorkflowBlock2ExecutionSection";
import {
  WorkflowBlock1ContractSection,
  WorkflowBlocks345Sections,
  WorkflowDeclarativePreviewPanel,
  WorkflowWhatIfSandboxPanel,
} from "./WorkflowBlocks1345Sections";
import {
  WorkflowOrchestrationModeSelector,
  type UiProcessOrchestrationType,
} from "./WorkflowOrchestrationModeSelector";
import {
  WorkflowStudioHeaderBar,
  type StudioViewMode,
} from "./WorkflowStudioHeaderBar";
import { buildNextPublishedWorkflow, ensureDraftOnEdit } from "./studioLabelsAndMappers";
import { WorkflowCanvas } from "./canvas/WorkflowCanvas";
import { WorkflowHistoryView, type WorkflowHistoryRunItem } from "./canvas/WorkflowHistoryView";
import { WorkflowInspector } from "./canvas/WorkflowInspector";
import {
  applyCanvasProjectionToWorkflowV2,
  projectWorkflowV2ToCanvas,
  validateCanvasForPublish,
  type WorkflowCanvasEdge,
  type WorkflowCanvasNode,
} from "./canvas/workflowGraphAdapter";

export type { StudioViewMode };

export function WorkflowFiveBlocksCanvas({
  workflowId,
  resolvedWorkspaceId: resolvedWorkspaceIdProp,
}: {
  readonly workflowId?: string;
  readonly resolvedWorkspaceId?: string;
}) {
  const { locale, isFr, dictionary } = useI18n();
  const { activeScopeId, navigateToRoute, openHelpSection } = useShellNavigation();
  const { workspaces, isInitialLoading } = usePlatformSetup();
  const authEmail = useAuthSessionStore((s) => s.email);
  const isAuthHydrating = useAuthSessionStore((s) => s.isHydrating);
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const modesCopy = dictionary.processOrchestrationModes;
  const studioCopy = dictionary.processStudioUi.studio;
  const contractLabels = dictionary.autonomyContract;
  const triggersLabels = dictionary.workflowTriggers;
  const [, managedAgents] = useSyncManagedAgentsCache(
    locale,
    dictionary.featureAdminCatalogSettings.catalog.defaultSkillOutputFormat,
  );
  const targetId = workflowId ?? "wf-01-qualification-prd";
  const [showRunDrawer, setShowRunDrawer] = useState<boolean>(false);
  const [showCopilot, setShowCopilot] = useState<boolean>(false);
  const [selectedCanvasNodeId, setSelectedCanvasNodeId] = useState<string | null>(null);
  const [canvasOverride, setCanvasOverride] = useState<{
    workflowId: string;
    nodes: WorkflowCanvasNode[];
    edges: WorkflowCanvasEdge[];
  } | null>(null);

  const resolvedWorkspaceId = useMemo(
    () =>
      (resolvedWorkspaceIdProp ?? "").trim() ||
      resolveEffectiveWorkspaceId(activeScopeId, workspaces, authEmail),
    [resolvedWorkspaceIdProp, activeScopeId, workspaces, authEmail],
  );
  const canFetchAuthenticated = !isAuthHydrating && isAuthenticated;
  const canOperateWorkspace =
    canFetchAuthenticated && !isInitialLoading && resolvedWorkspaceId.length > 0;
  const effectiveWorkspaceId = canOperateWorkspace ? resolvedWorkspaceId : "";

  const {
    workflow,
    viewMode,
    setViewMode,
    statusBanner,
    setStatusBanner,
    whatIfResult,
    persistUpdate,
    handleSelectOrchestrationType,
    handleChangeGoalObjective,
    handleToggleDelegateAgent,
    handleToggleSubStepEnabled,
    handleSwitchExecutionMode,
    handleSaveAsDraft,
    handlePublishWorkflow,
    handleRunWhatIfSimulation,
  } = useStudioWorkflowController({
    targetId,
    locale,
    modesCopy,
    workspaceId: effectiveWorkspaceId,
    canFetchAuthenticated,
  });

  const {
    showContractModal,
    setShowContractModal,
    contractError,
    contractSubmitting,
    eligibleServiceAccounts,
    activeContractView,
    availableReadSources,
    availableWriteActions,
    handleSignAutonomyContract,
    handleRevokeAutonomyContract,
  } = useWorkflowAutonomyContract({
    workspaceId: effectiveWorkspaceId,
    workflowId: workflow.id,
    workflowVersion: workflow.version,
    knowledgeBaseRefs: workflow.knowledge_base_refs,
    contractLabels,
    onBanner: (msg) =>
      setStatusBanner(msg ? { tone: "success", message: msg } : null),
  });

  const {
    showTriggersModal,
    setShowTriggersModal,
    triggers,
    activeTriggersCount,
    triggersError,
    triggersSubmitting,
    handleCreateTrigger,
    handleUpdateTrigger,
    handleDeleteTrigger,
    handleFireTrigger,
    handleResetCircuit,
  } = useWorkflowTriggers({
    workspaceId: effectiveWorkspaceId,
    workflowId: workflow.id,
    locale,
    triggersLabels,
    onBanner: (msg) =>
      setStatusBanner(msg ? { tone: "success", message: msg } : null),
  });

  const projectedCanvas = useMemo(
    () => projectWorkflowV2ToCanvas(workflow, dictionary.processStudio2d.bricks.trialZone),
    [workflow, dictionary.processStudio2d.bricks.trialZone],
  );
  const isCanvasDirty = canvasOverride?.workflowId === workflow.id;
  const canvasNodes = isCanvasDirty ? canvasOverride.nodes : projectedCanvas.nodes;
  const canvasEdges = isCanvasDirty ? canvasOverride.edges : projectedCanvas.edges;
  const selectedCanvasNode = useMemo(() => canvasNodes.find((n) => n.id === selectedCanvasNodeId) ?? null, [canvasNodes, selectedCanvasNodeId]);
  const canvasValidation = useMemo(() => validateCanvasForPublish(canvasNodes, canvasEdges), [canvasNodes, canvasEdges]);
  const s2d = dictionary.processStudio2d.canvas;
  const publishDisabledReason = canvasValidation.valid
    ? null
    : formatI18nTemplate(s2d.publishBlockedSummaryTemplate, {
        reasons: canvasValidation.issues.map((i) => (i.code === "cycle_detected" ? s2d.cycleRejectedWarning : i.code === "loop_max_attempts_invalid" ? s2d.loopMaxAttemptsInvalidWarning : s2d.loopLimitUnwiredWarning)).join(" · "),
      });
  const historyRuns = useMemo<WorkflowHistoryRunItem[]>(() => {
    if (!whatIfResult) return [];
    const entry = {
      id: `what-if-summary-${workflow.id}`,
      nodeTitle: workflow.title,
      outcome: whatIfResult.deterministicGatesPassed ? ("success" as const) : ("warning" as const),
      detail: formatI18nTemplate(dictionary.processStudio2d.history.whatIfDetailTemplate, {
        steps: whatIfResult.subStepsEvaluated,
        writes: whatIfResult.externalWritesExecuted,
      }),
      timestamp: workflow.version,
      replayData: { ...whatIfResult },
    };
    return [{
      id: `what-if-${workflow.id}`, workflowTitle: workflow.title, scenarioLabel: studioCopy.tabSimulateImpact,
      startedAt: workflow.version, finalStatus: entry.outcome, stepsExecuted: whatIfResult.subStepsEvaluated, entries: [entry],
    }];
  }, [whatIfResult, workflow.id, workflow.title, workflow.version, studioCopy.tabSimulateImpact]);
  const handleCanvasGraphChange = (nextNodes: WorkflowCanvasNode[], nextEdges: WorkflowCanvasEdge[]) =>
    setCanvasOverride({ workflowId: workflow.id, nodes: nextNodes, edges: nextEdges });
  const mergeDirtyCanvas = (base = workflow) => {
    if (!isCanvasDirty) return base;
    setCanvasOverride(null);
    return applyCanvasProjectionToWorkflowV2(base, canvasOverride.nodes, canvasOverride.edges);
  };

  const activeOrchestrationType: UiProcessOrchestrationType =
    workflow.orchestration_type ?? "deterministic_dbos";
  const modeBadgeLabel =
    activeOrchestrationType === "non_deterministic"
      ? modesCopy.goalDrivenBadge
      : modesCopy.milestoneDrivenBadge;

  const processesHubRoute = effectiveWorkspaceId
    ? `/spaces/${encodeURIComponent(effectiveWorkspaceId)}/process-studio`
    : "/processes";
  const parentVsmRoute = buildProcessRouteWithWorkspace(
    "/processes/vsm/vsm-sdlc-idea-to-prod",
    effectiveWorkspaceId,
  );
  const copilotSidebar = (
    <StudioCopilotSidebar
      isFr={isFr}
      onAttachSkill={(skillUri) => {
        const base = isCanvasDirty ? mergeDirtyCanvas(workflow) : workflow;
        const nextWf = attachSkillToWorkflow(base, skillUri);
        if (nextWf) persistUpdate(nextWf, studioCopy.skillAttachedBanner);
      }}
      onAttachMcpTool={(toolPerm) => {
        const base = isCanvasDirty ? mergeDirtyCanvas(workflow) : workflow;
        persistUpdate(attachMcpToolToWorkflow(base, toolPerm), studioCopy.toolAttachedBanner);
      }}
      onAttachDeterministicGate={(gate) => {
        const base = isCanvasDirty ? mergeDirtyCanvas(workflow) : workflow;
        const nextWf = attachDeterministicGateToWorkflow(base, gate);
        if (nextWf) persistUpdate(nextWf, formatI18nTemplate(studioCopy.gateAttachedTemplate, { name: gate.name }));
      }}
    />
  );

  return (
    <section
      data-testid="workflow-five-blocks-studio-page"
      data-workflow-id={workflow.id}
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <WorkflowStudioHeaderBar
        workflow={workflow}
        viewMode={viewMode}
        isFr={isFr}
        statusBanner={statusBanner}
        hasActiveAutonomyContract={activeContractView !== null}
        autonomyButtonLabel={contractLabels.openModalButton}
        autonomyActiveBadgeLabel={contractLabels.activeBadgeLabel}
        triggersButtonLabel={triggersLabels.openModalButton}
        activeTriggersCount={activeTriggersCount}
        publishDisabledReason={publishDisabledReason}
        showCopilot={showCopilot}
        onToggleCopilot={() => setShowCopilot((v) => !v)}
        onBackToHub={() => navigateToRoute(processesHubRoute)}
        onOpenParentVsm={() => navigateToRoute(parentVsmRoute)}
        onSelectViewMode={(mode) => {
          const hadDirtyCanvas = viewMode === "canvas" && mode !== "canvas" && isCanvasDirty;
          if (hadDirtyCanvas) persistUpdate(mergeDirtyCanvas(ensureDraftOnEdit(workflow)));
          if (mode === "what_if" && !whatIfResult && !hadDirtyCanvas) handleRunWhatIfSimulation();
          else setViewMode(mode);
        }}
        onSaveAsDraft={() => {
          if (isCanvasDirty) persistUpdate(mergeDirtyCanvas(ensureDraftOnEdit(workflow)));
          else handleSaveAsDraft();
        }}
        onPublishWorkflow={() => {
          if (publishDisabledReason) {
            setStatusBanner({ tone: "error", message: publishDisabledReason });
            return;
          }
          if (isCanvasDirty) persistUpdate(buildNextPublishedWorkflow(mergeDirtyCanvas(workflow)), undefined, true);
          else handlePublishWorkflow();
        }}
        onOpenRunDrawer={() => setShowRunDrawer(true)}
        onOpenHelpSection={openHelpSection}
        onOpenAutonomyContract={() => setShowContractModal(true)}
        onOpenTriggers={() => setShowTriggersModal(true)}
      />

      {showRunDrawer ? (
        <InteractiveRunDrawer
          workflow={workflow}
          workspaceId={effectiveWorkspaceId || undefined}
          onClose={() => setShowRunDrawer(false)}
          isFr={isFr}
        />
      ) : null}

      <AutonomyContractModal
        open={showContractModal}
        onOpenChange={setShowContractModal}
        workflowTitle={workflow.title}
        eligibleServiceAccounts={eligibleServiceAccounts}
        availableReadSources={availableReadSources}
        availableWriteActions={availableWriteActions}
        activeContract={activeContractView}
        submitting={contractSubmitting}
        errorMessage={contractError}
        labels={contractLabels.modal}
        onSignContract={handleSignAutonomyContract}
        onRevokeContract={handleRevokeAutonomyContract}
        onOpenHelpSection={openHelpSection}
      />

      <WorkflowTriggersModal
        open={showTriggersModal}
        onOpenChange={setShowTriggersModal}
        workflowTitle={workflow.title}
        hasActiveContract={activeContractView !== null}
        triggers={triggers}
        submitting={triggersSubmitting}
        errorMessage={triggersError}
        labels={triggersLabels.modal}
        onCreateTrigger={handleCreateTrigger}
        onUpdateTrigger={handleUpdateTrigger}
        onDeleteTrigger={handleDeleteTrigger}
        onFireTrigger={handleFireTrigger}
        onResetCircuit={handleResetCircuit}
        onOpenHelpSection={openHelpSection}
      />
      {viewMode === "canvas" ? (
        <div className="flex min-h-0 flex-1 overflow-hidden">
          {showCopilot ? (
            <div className="h-full min-h-0 w-[300px] shrink-0 overflow-y-auto border-r border-[var(--color-border-subtle)] bg-[var(--color-surface-bg)] p-2">
              {copilotSidebar}
            </div>
          ) : null}
          <div
            data-testid="studio-2d-canvas-bridge"
            className="flex min-h-0 min-w-0 flex-1 flex-col overflow-y-auto lg:flex-row lg:overflow-hidden"
          >
            <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden lg:w-[70%]">
              <WorkflowCanvas
                nodes={canvasNodes}
                edges={canvasEdges}
                selectedNodeId={selectedCanvasNodeId}
                isFr={isFr}
                onSelectNode={setSelectedCanvasNodeId}
                onChangeGraph={handleCanvasGraphChange}
              />
            </div>
            <div className="h-[420px] shrink-0 overflow-hidden border-t border-[var(--color-border-subtle)] lg:h-full lg:w-[30%] lg:min-w-[320px] lg:max-w-[420px] lg:border-l lg:border-t-0">
              <WorkflowInspector
                node={selectedCanvasNode}
                nodes={canvasNodes}
                edges={canvasEdges}
                isFr={isFr}
                onClose={() => setSelectedCanvasNodeId(null)}
                onChangeGraph={handleCanvasGraphChange}
              />
            </div>
          </div>
        </div>
      ) : (
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
          <div className={showCopilot ? "grid grid-cols-1 items-start gap-4 lg:grid-cols-[minmax(270px,320px)_1fr]" : "flex flex-col gap-4"}>
            {showCopilot ? copilotSidebar : null}
            {viewMode === "history" ? (
              <WorkflowHistoryView runs={historyRuns} isFr={isFr} />
            ) : viewMode === "yaml" ? (
              <WorkflowDeclarativePreviewPanel workflow={workflow} modeBadgeLabel={modeBadgeLabel} isFr={isFr} />
            ) : viewMode === "what_if" ? (
              <WorkflowWhatIfSandboxPanel workflow={workflow} whatIfResult={whatIfResult} isFr={isFr} onRerun={handleRunWhatIfSimulation} />
            ) : (
              <div data-testid="studio-five-blocks-canvas" className="flex flex-col gap-3.5">
                <WorkflowOrchestrationModeSelector
                  orchestrationType={activeOrchestrationType}
                  copy={modesCopy}
                  isFr={isFr}
                  onSelectOrchestrationType={handleSelectOrchestrationType}
                  onOpenHelpSection={openHelpSection}
                />
                <WorkflowBlock1ContractSection workflow={workflow} isFr={isFr} />
                <WorkflowBlock2ExecutionSection
                  workflow={workflow}
                  goalObjectiveDraft={workflow.reflexive_objective ?? ""}
                  goalDelegateAgentsDraft={workflow.allowed_delegate_agents ?? []}
                  managedAgents={managedAgents}
                  copy={modesCopy}
                  isFr={isFr}
                  onChangeGoalObjective={handleChangeGoalObjective}
                  onToggleDelegateAgent={handleToggleDelegateAgent}
                  onToggleSubStepEnabled={handleToggleSubStepEnabled}
                  onSwitchExecutionMode={handleSwitchExecutionMode}
                />
                <WorkflowBlocks345Sections workflow={workflow} isFr={isFr} />
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
