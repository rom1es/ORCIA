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

  const activeOrchestrationType: UiProcessOrchestrationType =
    workflow.orchestration_type ?? "deterministic_dbos";
  const modeBadgeLabel =
    activeOrchestrationType === "non_deterministic"
      ? modesCopy.goalDrivenBadge
      : modesCopy.milestoneDrivenBadge;

  const processesHubRoute = effectiveWorkspaceId
    ? `/spaces/${encodeURIComponent(effectiveWorkspaceId)}/processes`
    : "/processes";
  const parentVsmRoute = buildProcessRouteWithWorkspace(
    "/processes/vsm/vsm-sdlc-idea-to-prod",
    effectiveWorkspaceId,
  );

  return (
    <section
      data-testid="workflow-five-blocks-studio-page"
      data-workflow-id={workflow.id}
      style={{ display: "flex", flexDirection: "column", gap: "16px" }}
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
        onBackToHub={() => navigateToRoute(processesHubRoute)}
        onOpenParentVsm={() => navigateToRoute(parentVsmRoute)}
        onSelectViewMode={(mode) => {
          if (mode === "what_if" && !whatIfResult) {
            handleRunWhatIfSimulation();
          } else {
            setViewMode(mode);
          }
        }}
        onSaveAsDraft={handleSaveAsDraft}
        onPublishWorkflow={handlePublishWorkflow}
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
      <div style={{ display: "grid", gridTemplateColumns: "minmax(270px, 320px) 1fr", gap: "16px", alignItems: "start" }}>
        <StudioCopilotSidebar
          isFr={isFr}
          onAttachSkill={(skillUri) => {
            const nextWf = attachSkillToWorkflow(workflow, skillUri);
            if (nextWf) persistUpdate(nextWf, studioCopy.skillAttachedBanner);
          }}
          onAttachMcpTool={(toolPerm) => {
            persistUpdate(attachMcpToolToWorkflow(workflow, toolPerm), studioCopy.toolAttachedBanner);
          }}
          onAttachDeterministicGate={(gate) => {
            const nextWf = attachDeterministicGateToWorkflow(workflow, gate);
            if (nextWf) persistUpdate(nextWf, formatI18nTemplate(studioCopy.gateAttachedTemplate, { name: gate.name }));
          }}
        />

        {viewMode === "yaml" ? (
          <WorkflowDeclarativePreviewPanel
            workflow={workflow}
            modeBadgeLabel={modeBadgeLabel}
            isFr={isFr}
          />
        ) : viewMode === "what_if" ? (
          <WorkflowWhatIfSandboxPanel
            workflow={workflow}
            whatIfResult={whatIfResult}
            isFr={isFr}
            onRerun={handleRunWhatIfSimulation}
          />
        ) : (
          <div
            data-testid="studio-five-blocks-canvas"
            style={{ display: "flex", flexDirection: "column", gap: "14px" }}
          >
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
    </section>
  );
}
