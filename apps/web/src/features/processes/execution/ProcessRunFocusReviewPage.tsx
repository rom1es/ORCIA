import {
  OrciaAlertBanner,
  OrciaTabStrip,
  SourceLineInspectorDrawer,
  useResponsiveBreakpoint,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { useOptionalPlatformSetup } from "../../../components/platformSetupStore";
import { useShellNavigation } from "../../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../../components/shellScopeOptions";
import { formatI18nTemplate, useI18n } from "../../../i18n";
import { useAuthSessionStore } from "../../../stores/authSessionStore";
import {
  loadPersistedWorkflowsV2,
  type WorkflowDefinitionV2Item,
} from "../processStudioV2Data";
import {
  buildFallbackFocusWorkflow,
  buildStatusHumanLabelMap,
} from "./interactiveRunFormatters";
import { ProcessRunActionBanner } from "./ProcessRunActionBanner";
import { ProcessRunArtifactPane } from "./ProcessRunArtifactPane";
import {
  ProcessRunExecutionHeader,
  type ExecutionFocusViewMode,
} from "./ProcessRunExecutionHeader";
import { ProcessRunGraphMonitorPane } from "./ProcessRunGraphMonitorPane";
import { ProcessRunLaunchMetadataCard } from "./ProcessRunLaunchMetadataCard";
import { ProcessRunReasoningRail } from "./ProcessRunReasoningRail";
import { useInteractiveProcessRunController } from "./useInteractiveProcessRunController";

export interface ProcessRunFocusReviewPageProps {
  readonly runId: string;
  readonly resolvedWorkspaceId?: string;
}

export function ProcessRunFocusReviewPage({
  runId,
  resolvedWorkspaceId,
}: ProcessRunFocusReviewPageProps): React.JSX.Element {
  const { locale, isFr, dictionary } = useI18n();
  const { activeScopeId, navigateToRoute } = useShellNavigation();
  const setupCtx = useOptionalPlatformSetup();
  const authEmail = useAuthSessionStore((s) => s.email);
  const authDisplayName = useAuthSessionStore((s) => s.displayName);
  const { isDesktop } = useResponsiveBreakpoint();
  const [compactTab, setCompactTab] = useState<"artifact" | "reasoning">("artifact");
  const [viewMode, setViewMode] = useState<ExecutionFocusViewMode>("hitl");
  const [humanAnchorValue, setHumanAnchorValue] = useState<string>("");

  const activeWorkspaceId =
    (resolvedWorkspaceId ?? "").trim() ||
    resolveEffectiveWorkspaceId(activeScopeId, setupCtx?.workspaces ?? [], authEmail);
  const execCopy = dictionary.processVsmExecutionUi.execution;

  const knownWorkflows = useMemo(() => loadPersistedWorkflowsV2(locale), [locale]);
  const fallbackWorkflow = useMemo<WorkflowDefinitionV2Item>(
    () => knownWorkflows[0] ?? buildFallbackFocusWorkflow(runId, execCopy.focusReviewTitle),
    [knownWorkflows, runId, execCopy.focusReviewTitle],
  );
  const [resolvedWorkflow, setResolvedWorkflow] = useState<WorkflowDefinitionV2Item>(
    fallbackWorkflow,
  );

  const ctrl = useInteractiveProcessRunController(
    resolvedWorkflow,
    isFr,
    activeWorkspaceId || undefined,
    null,
    undefined,
    runId,
    knownWorkflows,
    setResolvedWorkflow,
  );

  const statusHumanLabel = buildStatusHumanLabelMap(execCopy, ctrl.iteration);
  const isCancelled = ctrl.status === "CANCELLED";
  const latestBySubStepId = new Map<string, string>();
  for (const rec of ctrl.subStepRecords) {
    latestBySubStepId.set(rec.sub_step_id, rec.status);
  }
  const completedSteps = Array.from(latestBySubStepId.values()).filter(
    (st) => st === "COMPLETED" || st === "COMPLETED_APPROVED" || st === "SKIPPED",
  ).length;
  const totalSteps =
    ctrl.enabledSubSteps.length > 0 ? ctrl.enabledSubSteps.length : latestBySubStepId.size;

  const isReflexiveRunning =
    ctrl.reflexive.status === "RUNNING" || ctrl.reflexive.status === "SYNTHESIZING";

  const idempotencyKey = `${ctrl.runId}:${ctrl.currentSubStep?.id ?? "step"}:iter-${ctrl.iteration}`;
  const s3Uri = `s3://orcia-artifacts/${ctrl.runId}/${ctrl.currentSubStep?.id ?? "step"}/iter-${ctrl.iteration}/${ctrl.artifactSha256.slice(0, 16)}.md`;

  const alertNode = ctrl.runNotFound ? (
    <OrciaAlertBanner tone="crimson" role="alert" testId="focus-run-not-found-banner">
      {execCopy.runNotFoundBanner}
    </OrciaAlertBanner>
  ) : ctrl.statusBanner ? (
    <OrciaAlertBanner
      tone={ctrl.hasError ? "crimson" : "emerald"}
      role={ctrl.hasError ? "alert" : "status"}
      testId="run-drawer-feedback-banner"
    >
      {ctrl.statusBanner}
    </OrciaAlertBanner>
  ) : null;

  const artifactPane = (
    <ProcessRunArtifactPane
      workflow={resolvedWorkflow}
      isFr={isFr}
      currentSubStep={ctrl.currentSubStep}
      artifactMarkdown={ctrl.artifactMarkdown}
      isEditingDiff={ctrl.isEditingDiff}
      traceEvents={ctrl.effectiveEvents}
      onChangeArtifactMarkdown={ctrl.setArtifactMarkdown}
      onSetIsEditingDiff={ctrl.setIsEditingDiff}
      onSaveAmendedDiff={ctrl.handleAction2SaveAmendedDiff}
      onInspectSourceLines={ctrl.inspector.openInspectTarget}
    />
  );

  const reasoningRail = (
    <ProcessRunReasoningRail
      isFr={isFr}
      isGoalDriven={ctrl.isGoalDriven}
      traceStatus={ctrl.effectiveTraceStatus}
      events={ctrl.effectiveEvents}
      pendingWritePreview={ctrl.reflexive.pendingWritePreview}
      traceLabels={ctrl.dictionary.executionTrace}
      onInspectLines={ctrl.inspector.openInspectTarget}
            onSynthesizeNow={() => void ctrl.reflexive.synthesizeNow()}
      onApproveWrite={(previewId) => void ctrl.reflexive.approveWrite(previewId)}
      onRejectWrite={(previewId) => void ctrl.reflexive.rejectWrite(previewId)}
      onLaunchLiveInvestigation={ctrl.handleLaunchLiveInvestigation}
      onStageExternalWritePreview={ctrl.handleStageExternalWritePreview}
    />
  );

  const processesHubRoute = activeWorkspaceId
    ? `/spaces/${encodeURIComponent(activeWorkspaceId)}/processes`
    : "/processes";

  return (
    <section
      data-testid="process-run-focus-review-page"
      data-run-id={ctrl.runId}
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <div className="sr-only" aria-hidden="true">
        <span data-testid="run-drawer-status-badge">{ctrl.status}</span>
        <span data-testid="run-drawer-idempotency-key">{idempotencyKey}</span>
        <span data-testid="run-drawer-reentry-mode">
          {`mode: ${ctrl.reentryMode} (iter-${ctrl.iteration})`}
        </span>
        <span data-testid="claim-check-s3-uri">{s3Uri}</span>
        <span data-testid="claim-check-sha256">
          {`SHA-256: ${ctrl.artifactSha256.slice(0, 16)}`}
        </span>
      </div>

      <ProcessRunExecutionHeader
        isFr={isFr}
        title={resolvedWorkflow.title}
        agentLabel={ctrl.agentLabel}
        runId={ctrl.runId}
        status={ctrl.status}
        statusLabel={statusHumanLabel[ctrl.status]}
        workflowVersion={ctrl.workflowVersion}
        targetEndDate={ctrl.launchMetadata?.target_end_date ?? null}
        completedSteps={completedSteps}
        totalSteps={totalSteps}
        isReflexiveRunning={isReflexiveRunning}
        runNotFound={ctrl.runNotFound}
        viewMode={viewMode}
        alertSlot={alertNode}
        onChangeViewMode={setViewMode}
        onStopReflexive={() => {
          void ctrl.reflexive.cancelExecution();
        }}
        onBackToProcesses={() => navigateToRoute(processesHubRoute)}
      />

      {!ctrl.runNotFound ? (
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
          <div className="flex flex-col gap-4">
          <ProcessRunLaunchMetadataCard
            isFr={isFr}
            metadata={ctrl.launchMetadata}
            isCancelled={isCancelled}
            isLoading={ctrl.isStartingRun}
            isSaving={ctrl.isSavingMetadata}
            onSaveMetadata={ctrl.handleSaveLaunchMetadata}
          />

          {isCancelled ? (
            <OrciaAlertBanner
              tone="crimson"
              role="status"
              testId="process-run-cancelled-banner"
            >
              {execCopy.cancelledImmutableBanner}
              {ctrl.cancellationReason
                ? ` ${formatI18nTemplate(execCopy.cancelledReasonTemplate, {
                    reason: ctrl.cancellationReason,
                  })}`
                : ""}
            </OrciaAlertBanner>
          ) : (
            <ProcessRunActionBanner
              workflow={resolvedWorkflow}
              isFr={isFr}
              status={ctrl.status}
              statusLabel={statusHumanLabel[ctrl.status]}
              currentSubStep={ctrl.currentSubStep}
              iteration={ctrl.iteration}
              reentryMode={ctrl.reentryMode}
              signedTokenPreview={ctrl.signedTokenPreview}
              returnLoopTargetStep={ctrl.returnLoopTargetStep}
              returnLoopRemarks={ctrl.returnLoopRemarks}
              isStartingRun={ctrl.isStartingRun}
              isSubmittingDecision={ctrl.isSubmittingDecision}
              isSticky={true}
              authorName={authDisplayName ?? authEmail ?? ""}
              humanAnchorValue={humanAnchorValue}
              humanAnchorLabels={ctrl.dictionary.humanAnchor}
              onChangeHumanAnchorValue={setHumanAnchorValue}
              onSimulateExternalWebhook={() => {
                ctrl.setStatus("WAITING_FINAL_ANCHOR");
                ctrl.setStatusBanner(execCopy.externalWorkReceivedBanner);
              }}
              onApproveCurrentSubStep={() => {
                void ctrl.handleApproveCurrentSubStep();
              }}
              onAction1AcceptAndSign={() => {
                void ctrl.handleAction1AcceptAndSign();
              }}
              onAction3RejectAndLoop={() => {
                void ctrl.handleAction3RejectAndLoop();
              }}
              onAction4SuspendSla={() => {
                ctrl.handleAction4SuspendSla(execCopy.processPausedBanner);
              }}
              onChangeReturnLoopTarget={ctrl.setReturnLoopTargetStep}
              onChangeReturnLoopRemarks={ctrl.setReturnLoopRemarks}
            />
          )}

          {viewMode === "graph" || viewMode === "split" ? (
            <ProcessRunGraphMonitorPane
              isFr={isFr}
              workflow={resolvedWorkflow}
              workflowSnapshot={ctrl.workflowSnapshot}
              status={ctrl.status}
              currentSubIndex={ctrl.currentSubIndex}
              subStepRecords={ctrl.subStepRecords}
              traceEvents={ctrl.effectiveEvents}
              auditTrail={ctrl.auditTrail}
            />
          ) : null}

          {viewMode === "hitl" || viewMode === "split" ? (
            isDesktop ? (
              <div
                data-testid="focus-review-split-layout"
                style={{
                  display: "grid",
                  gridTemplateColumns: "minmax(0, 1.85fr) minmax(320px, 1fr)",
                  gap: "16px",
                  alignItems: "start",
                }}
              >
                <div data-testid="focus-review-zone2-artifact">{artifactPane}</div>
                <div data-testid="focus-review-zone3-reasoning">{reasoningRail}</div>
              </div>
            ) : (
              <div data-testid="focus-review-compact-layout" className="flex flex-col gap-3">
                <OrciaTabStrip<"artifact" | "reasoning">
                  testId="focus-review-compact-tabs"
                  ariaLabel={execCopy.focusMobileTabsAriaLabel}
                  variant="underline"
                  activeTabId={compactTab}
                  onSelectTab={setCompactTab}
                  tabs={[
                    {
                      key: "artifact",
                      label: execCopy.mobileTabArtifactLabel,
                      icon: "document",
                      testId: "focus-compact-tab-artifact",
                    },
                    {
                      key: "reasoning",
                      label: execCopy.mobileTabReasoningLabel,
                      icon: "assistant",
                      testId: "focus-compact-tab-reasoning",
                    },
                  ]}
                />
                {compactTab === "artifact" ? (
                  <div data-testid="focus-review-zone2-artifact">{artifactPane}</div>
                ) : (
                  <div data-testid="focus-review-zone3-reasoning">{reasoningRail}</div>
                )}
              </div>
            )
          ) : null}
          </div>
        </div>
      ) : null}

      <SourceLineInspectorDrawer
        open={ctrl.inspector.inspectorState.open}
        onOpenChange={ctrl.inspector.setInspectorOpen}
        resourceUri={ctrl.inspector.inspectorState.resourceUri}
        displayFilename={ctrl.inspector.inspectorState.displayFilename}
        fileBadgeCode={ctrl.inspector.inspectorState.fileBadgeCode}
        startLine={ctrl.inspector.inspectorState.startLine}
        endLine={ctrl.inspector.inspectorState.endLine}
        totalLines={ctrl.inspector.inspectorState.totalLines}
        lines={ctrl.inspector.inspectorState.lines}
        isLoading={ctrl.inspector.inspectorState.isLoading}
        redacted={ctrl.inspector.inspectorState.redacted}
        redactedReason={ctrl.inspector.inspectorState.redactedReason}
        permissionRequestHint={ctrl.inspector.inspectorState.permissionRequestHint}
        errorMessage={ctrl.inspector.inspectorState.errorMessage}
        copiedFeedback={ctrl.inspector.inspectorState.copiedFeedback}
        labels={ctrl.dictionary.sourceLineInspector}
        onCopySlice={ctrl.inspector.copyCurrentSlice}
      />
    </section>
  );
}
