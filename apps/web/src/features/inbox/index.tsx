import { AssistantSpeedSelectorAndStreamView } from "@orcia/ui";
import React, { useCallback, useState } from "react";
import { isPackSlotUnboundError, PackSlotUnboundInlineAlert } from "../../components/PackSlotUnboundInlineAlert";
import { useOptionalPlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import { resolveCanManageWorkspacePacks } from "../settings/packs/packMappers";
import { ignoreBenignStorageError } from "../../utils/benignBrowserError";
import { buildProcessRouteWithWorkspace } from "../spaces/spacePackScopeHelpers";
import { useSpaceActivePacks } from "../spaces/useSpaceActivePacks";
import { ASSISTANT_PROCESS_HANDOFF_CONTEXT_KEY } from "./AssistantProcessHandoffModal";
import { AssistantEmptyStateCards } from "./AssistantEmptyStateCards";
import {
  buildInboxStreamSlots,
  InboxBottomPanelsAndInspector,
  InboxTopSection,
} from "./InboxActiveTraceAndTurns";
import { InboxDisabledBanner } from "./InboxDisabledBanner";
import { InboxNotificationsCenterView } from "./InboxNotificationsCenterView";
import { AssistantHistoryDrawer } from "./SavedConversationsAndThreadView";
import { citationMapToRagItems } from "./inboxCitationHelpers";
import {
  ASSISTANT_REFLEXIVE_STORAGE_KEY,
  useInboxPanelController,
} from "./useInboxPanelController";
import { usePermissionBrokerTickets } from "./usePermissionBrokerTickets";

export { ASSISTANT_REFLEXIVE_STORAGE_KEY };

export interface InboxFeaturePanelProps {
  readonly mode?: "assistant" | "notifications";
}

export function InboxFeaturePanel({ mode = "assistant" }: InboxFeaturePanelProps = {}) {
  if (mode === "notifications") {
    return <InboxNotificationsCenterView />;
  }
  return <AssistantInboxFeatureContent />;
}

function AssistantInboxFeatureContent() {
  const { navigateToRoute, openHelpSection, activeSpacePacksCount } = useShellNavigation();
  const setupCtx = useOptionalPlatformSetup();
  const authRoles = useAuthSessionStore((s) => s.roles);
  const authReadOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const ctrl = useInboxPanelController();
  const {
    dictionary, isFr, isMobile, authorEmail, canConfigureAiModels, sessionActiveHat,
    activeWorkspaceId, activeWorkspaceName, hasActiveEmbeddingModel, hasActiveChatModel,
    activeModelName, supportsTools, ragReindex, assistantInputBlocked,
    prefillPrompt, setPrefillPrompt, governancePrefs, governance,
    historyDrawerOpen, setHistoryDrawerOpen, newConversationSeq,
    savedConversations, activeConversationId, activeConversation, promptTelemetryLog,
    governanceOpen, setGovernanceOpen, governanceFeedback, setGovernanceFeedback,
    threads, inspector, streaming, modelOptions, agentOptions, skillOptions,
    orciaDocuments, autocompleteSuggestions, selectActiveConversationAndPersist,
    handleNewConversation, handleFeedbackTurn, handleSendTurnWithReflexive,
    handleDeepenTurn, handleStopAll, handleDeleteConversation, handleSaveDraft,
  } = ctrl;

  const [processPickerContext, setProcessPickerContext] = useState<string | null>(null);
  const broker = usePermissionBrokerTickets({
    workspaceId: activeWorkspaceId,
    isFr,
    onFeedback: setGovernanceFeedback,
  });

  const processesRoute = activeWorkspaceId
    ? `/spaces/${encodeURIComponent(activeWorkspaceId)}/processes`
    : "/processes";
  const packsRoute = activeWorkspaceId
    ? `/spaces/${encodeURIComponent(activeWorkspaceId)}/packs`
    : "/settings/packs";
  const spacePacks = useSpaceActivePacks(activeWorkspaceId);
  const effectiveActivePacksCount = spacePacks.isLoading
    ? activeSpacePacksCount
    : spacePacks.activeCount;
  const activeWorkspaceRecord =
    setupCtx?.workspaces.find((ws) => ws.workspaceId === activeWorkspaceId) ?? null;
  const canManagePacks = resolveCanManageWorkspacePacks({
    readOnlyObserver: authReadOnlyObserver,
    roles: authRoles,
    activeHat: sessionActiveHat,
    activeWorkspace: activeWorkspaceRecord,
  });

  const handleCopyPackRequest = useCallback(
    (requestText: string) => {
      if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
        void navigator.clipboard.writeText(requestText).catch((err: unknown) => {
          console.warn("[orcia:assistant.copyPackRequest]", err instanceof Error ? err.message : String(err));
        });
      }
      setGovernanceFeedback(dictionary.featureInboxAssistant.emptyState.copyRequestCopiedBanner);
    },
    [dictionary.featureInboxAssistant.emptyState.copyRequestCopiedBanner, setGovernanceFeedback],
  );

  const capabilityPillNode = (
    <InboxDisabledBanner
      hasActiveChatModel={hasActiveChatModel}
      hasActiveEmbeddingModel={hasActiveEmbeddingModel}
      supportsTools={supportsTools}
      activeModelName={activeModelName}
      ragSourceCount={orciaDocuments.length}
      isReindexing={ragReindex.isReindexing}
      isReindexFailed={ragReindex.isReindexFailed}
      progressPercentage={ragReindex.progressPercentage}
      errorMessage={ragReindex.errorMessage}
      canConfigureAiModels={canConfigureAiModels}
      workspaceId={activeWorkspaceId}
      workspaceName={activeWorkspaceName}
      noChatLabels={dictionary.assistantNoChatModel}
      ragNoticeLabels={dictionary.assistantRagNotice}
      onRelaunchReindex={() => {
        void ragReindex.relaunchReindex();
      }}
      onNavigateAiModels={() => navigateToRoute("/admin?tab=models")}
    />
  );

  const handlePrefillConsumed = useCallback(() => {
    setPrefillPrompt(null);
  }, [setPrefillPrompt]);

  const latestTurnInActiveConv =
    activeConversation?.turns[activeConversation.turns.length - 1] ?? null;

  const activeCitationMap = streaming.citationMap ?? latestTurnInActiveConv?.citationMap ?? null;
  const activeRagCitations =
    latestTurnInActiveConv?.usedSources ?? citationMapToRagItems(activeCitationMap);

  const showActiveReflexiveSlot = Boolean(
    streaming.activeTraceStatus &&
      (streaming.traceEvents.length > 0 || streaming.pendingWritePreview) &&
      (streaming.isGenerating ||
        streaming.activeTraceStatus !== "COMPLETED" ||
        latestTurnInActiveConv?.reflexiveExecutionId !== streaming.activeTurnId),
  );

  const { activeReflexiveNode, previousTurnsNode } = buildInboxStreamSlots({
    showActiveReflexiveSlot,
    reflexiveStatus: streaming.activeTraceStatus,
    reflexiveEvents: streaming.traceEvents,
    toolCallSteps: streaming.toolCallSteps,
    approvalProposal: streaming.approvalProposal,
    approvalBusy: streaming.approvalBusy,
    pendingWritePreview: streaming.pendingWritePreview,
    activeConversation,
    isFr,
    isGenerating: streaming.isGenerating,
    supportsTools,
    dictionary,
    onInspectLines: inspector.openInspectTarget,
    onInspectCitationUri: inspector.openInspectCitationUri,
    onSynthesizeNow: () => void streaming.synthesizeNow(),
    onApproveProposal: (id, anchor) => void streaming.approveProposal(id, anchor),
    onRejectProposal: (id, rationale) => void streaming.rejectProposal(id, rationale),
    onOpenProcess: () => navigateToRoute(processesRoute),
    onSendTurn: handleSendTurnWithReflexive,
    onDeepenTurn: handleDeepenTurn,
    onSaveDraft: handleSaveDraft,
    onContinueInProcess: (content) => setProcessPickerContext(content),
    onFeedbackTurn: handleFeedbackTurn,
  });

  const handleDeepenActive =
    supportsTools && !streaming.isGenerating && (latestTurnInActiveConv || streaming.activeTurnId)
      ? () => {
          if (latestTurnInActiveConv) {
            handleDeepenTurn(latestTurnInActiveConv);
          } else if (streaming.activeTurnId) {
            handleSendTurnWithReflexive({
              userPrompt: streaming.activeUserPrompt,
              requestedSpeed: "SPEED_2_AGENT_TOOLS",
              deepAuditPillActive: false,
              parentTurnId: streaming.activeTurnId,
            });
          }
        }
      : undefined;

  return (
    <div
      className="flex h-full min-h-0 flex-1 flex-col"
      data-testid="inbox-feature-panel"
    >
      <div
        data-testid="assistant-full-canvas-layout"
        className="flex min-h-0 flex-1 overflow-hidden bg-surface-primary"
      >
        <AssistantHistoryDrawer
          open={historyDrawerOpen}
          isMobile={isMobile}
          conversations={savedConversations}
          activeConversationId={activeConversationId}
          onClose={() => setHistoryDrawerOpen(false)}
          onResumeConversation={(convId) => {
            const target = savedConversations.find((c) => c.id === convId);
            if (!target) return;
            selectActiveConversationAndPersist(target.id);
            void threads.loadThreadMessages(target.id);
            const latestTurn = target.turns[target.turns.length - 1];
            streaming.resetStreamState(latestTurn?.assistantReply ?? "");
            if (isMobile) setHistoryDrawerOpen(false);
          }}
          onDeleteConversation={handleDeleteConversation}
        />

        <div className="flex h-full min-h-0 min-w-0 flex-1 flex-col">
          <InboxTopSection
            isFr={isFr}
            governanceFeedback={governanceFeedback}
            savedConversationsCount={savedConversations.length}
            historyDrawerOpen={historyDrawerOpen}
            dictionary={dictionary}
            broker={broker}
            onNewConversation={handleNewConversation}
            onToggleHistoryDrawer={() => setHistoryDrawerOpen((prev) => !prev)}
            onToggleGovernanceModal={() => {
              setGovernanceOpen((prev) => {
                const next = !prev;
                if (next) void governance.refreshGovernance();
                return next;
              });
            }}
            onOpenHelpSection={openHelpSection}
          />

          <div className="flex min-h-0 min-w-0 flex-1 flex-col px-4 pb-3 pt-2 sm:px-6">
          <AssistantSpeedSelectorAndStreamView
            workspaceId={activeWorkspaceId}
            userId={authorEmail}
            hat={governancePrefs.defaultHat || sessionActiveHat || "ARCHITECT"}
            supportsTools={supportsTools}
            lowEvidence={Boolean(streaming.lowEvidence || latestTurnInActiveConv?.lowEvidence)}
            modelOptions={modelOptions}
            agentOptions={agentOptions}
            skillOptions={skillOptions}
            orciaDocuments={orciaDocuments}
            ragCitations={activeRagCitations}
            autocompleteSuggestions={autocompleteSuggestions}
            prefillPrompt={prefillPrompt}
            onPrefillConsumed={handlePrefillConsumed}
            activeFolderTitle={null}
            activeFolderNotes={null}
            reflexiveTraceSlot={activeReflexiveNode}
            previousTurnsSlot={previousTurnsNode}
            welcomeTitle={dictionary.featureInboxAssistant.assistantFlow.welcomeTitle}
            welcomeHeroSlot={
              <AssistantEmptyStateCards
                welcomeTitle={dictionary.featureInboxAssistant.assistantFlow.welcomeTitle}
                activePacksCount={effectiveActivePacksCount}
                canManagePacks={canManagePacks}
                workspaceName={activeWorkspaceName}
                agentOptions={agentOptions}
                autocompleteSuggestions={autocompleteSuggestions}
                onSelectStarter={(prompt) => setPrefillPrompt(prompt)}
                onNavigatePacks={() => navigateToRoute(packsRoute)}
                onCopyPackRequest={handleCopyPackRequest}
              />
            }
            showWelcomeHero={
              !showActiveReflexiveSlot &&
              (!activeConversation || activeConversation.turns.length === 0)
            }
            hideTechnicalCacheHeader={true}
            hideLegacySpeedPills={true}
            hideDuplicateCompletedStream={Boolean(
              !streaming.isGenerating &&
                activeConversation &&
                activeConversation.turns.length > 0,
            )}
            fullHeightCanvas={!isMobile}
            resetSignal={newConversationSeq}
            activeConversationId={activeConversationId}
            cacheHit={streaming.cacheHit}
            cacheLookupMs={streaming.cacheLookupMs}
            nodes1To4DeterministicMs={streaming.nodes1To4Ms}
            ttftMs={streaming.ttftMs}
            stepProgress={streaming.stepProgress}
            streamedText={streaming.streamedText}
            activeUserPrompt={streaming.activeUserPrompt}
            isGenerating={streaming.isGenerating}
            initialElapsedSeconds={streaming.initialElapsedSeconds}
            generationStopped={streaming.generationStopped}
            errorMessage={streaming.errorMessage}
            errorKind={streaming.errorKind}
            errorSlot={
              isPackSlotUnboundError(streaming.problemError) ? (
                <PackSlotUnboundInlineAlert
                  error={streaming.problemError}
                  workspaceId={activeWorkspaceId}
                  onNavigateToSources={navigateToRoute}
                  testId="assistant-pack-slot-unbound-alert"
                />
              ) : null
            }
            reconnectCtaLabel={dictionary.assistantStreamErrors.reconnectCta}
            onReconnect={() => {
              useAuthSessionStore.getState().setAuthSession({
                isAuthenticated: false,
                isHydrating: false,
                accessToken: null,
              });
              navigateToRoute("/login");
            }}
            currentTurnFeedback={latestTurnInActiveConv?.userFeedback ?? null}
            onFeedbackLastTurn={(fb) => {
              if (latestTurnInActiveConv) handleFeedbackTurn(latestTurnInActiveConv.turnId, fb);
            }}
            onDeepenLastTurn={handleDeepenActive}
            labels={dictionary.assistantSpeedStream}
            disabled={assistantInputBlocked}
            capabilityPillSlot={capabilityPillNode}
            onStopGeneration={handleStopAll}
            onSaveDraftFromResponse={handleSaveDraft}
            onContinueInProcessFromResponse={(content) => setProcessPickerContext(content)}
            onInspectCitation={(src) => inspector.openInspectCitationUri(src.uri, src.title)}
            onSendTurn={(payload) => {
              if (assistantInputBlocked) return;
              handleSendTurnWithReflexive(payload);
            }}
          />
          </div>
        </div>
      </div>

      <InboxBottomPanelsAndInspector
        inspector={inspector}
        labels={dictionary.sourceLineInspector}
        processPickerProps={{
          open: processPickerContext !== null,
          onOpenChange: (nextOpen) => {
            if (!nextOpen) setProcessPickerContext(null);
          },
          workspaceId: activeWorkspaceId,
          contextText: processPickerContext ?? "",
          ...(effectiveActivePacksCount !== undefined ? { activePacksCount: effectiveActivePacksCount } : {}),
          canManagePacks,
          onSelectProcess: (proc, ctxSnippet) => {
            if (typeof window !== "undefined" && ctxSnippet) {
              try {
                window.sessionStorage.setItem(
                  ASSISTANT_PROCESS_HANDOFF_CONTEXT_KEY,
                  JSON.stringify({ workspaceId: activeWorkspaceId, processId: proc.id, snippet: ctxSnippet }),
                );
              } catch (err: unknown) {
                ignoreBenignStorageError("assistant.processHandoffContext", err);
              }
            }
            navigateToRoute(
              buildProcessRouteWithWorkspace(
                `/processes/studio/${encodeURIComponent(proc.id)}`,
                activeWorkspaceId,
              ),
            );
          },
          onNavigatePacks: () => navigateToRoute(packsRoute),
        }}
        auxiliaryProps={{
          activeWorkspaceId,
          governanceOpen,
          governancePrefs,
          canEditWorkspaceLayer: governance.canEditWorkspaceLayer,
          mcpFrozenByUpperLayer: governance.mcpFrozenByUpperLayer,
          mcpIdeConfigJson: governance.mcpIdeConfigJson,
          assembledLayers: governance.assembledLayers,
          promptTelemetryLog,
          dictionary,
          setGovernanceOpen,
          setGovernanceFeedback,
          governanceModalError: governance.governanceModalError,
          onClearGovernanceModalError: governance.clearGovernanceModalError,
          onSaveUserPreferences: governance.saveUserPreferences,
          onSaveWorkspaceSettings: governance.saveWorkspaceSettings,
        }}
      />
    </div>
  );
}
