import { useResponsiveBreakpoint, type UiAssistantPromptTelemetryRecord } from "@orcia/ui";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { readAssistantPrefillPrompt } from "../../components/agentsAndSkillsBridgeStore";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { clearTransientSpaceState } from "../../components/sessionLastVisitedSpace";
import { useShellNavigation } from "../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import { isPlatformAdministratorSession, useAuthSessionStore } from "../../stores/authSessionStore";
import { useSyncManagedAgentsCache } from "../../components/useSyncManagedAgentsCache";
import { useSourceLineInspector } from "../shared/useSourceLineInspector";
import {
  clearSavedActiveConversationId,
  clearSavedActiveFolderId,
  SAVED_ASSISTANT_ACTIVE_CONVERSATION_ID_STORAGE_KEY,
} from "./assistantFoldersAndPrefsStore";
import { persistCompletedInboxTurn, persistInboxTurnFeedback } from "./inboxTurnSyncHelpers";
import {
  buildAssistantAutocompleteAndRagOptions,
  buildAssistantAutocompleteSuggestions,
  buildAssistantModelOptions,
  consumeAssistantPrefillFromStorage,
  type SavedConversationTurnItem,
} from "./savedConversationsStore";
import { useActiveEmbeddingModelStatus } from "./useActiveEmbeddingModelStatus";
import { useAssistantStreamingTurn } from "./useAssistantStreamingTurn";
import { useRagReindexStatus } from "./useRagReindexStatus";
import { useServerAssistantGovernance } from "./useServerAssistantGovernance";
import { useServerAssistantThreads } from "./useServerAssistantThreads";

export const ASSISTANT_REFLEXIVE_STORAGE_KEY =
  "orcia.reflexive_exec.assistant.v1";

export function useInboxPanelController() {
  const { dictionary, locale, isFr } = useI18n();
  const { activeScopeId } = useShellNavigation();
  const { isMobile } = useResponsiveBreakpoint();
  const authEmail = useAuthSessionStore((s) => s.email);
  const authRoles = useAuthSessionStore((s) => s.roles);
  const authReadOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const sessionActiveHat = useAuthSessionStore((s) => s.activeHat);
  const canConfigureAiModels = isPlatformAdministratorSession({
    roles: authRoles,
    readOnlyObserver: authReadOnlyObserver,
  });
  const {
    platformAdmin,
    workspaces,
    llmTiers,
    datasources,
    catalogItems,
    packs,
  } = usePlatformSetup();

  const [prefillPrompt, setPrefillPrompt] = useState<string | null>(null);
  const [historyDrawerOpen, setHistoryDrawerOpen] = useState<boolean>(() => !isMobile);
  const [governanceOpen, setGovernanceOpen] = useState<boolean>(false);
  const [governanceFeedback, setGovernanceFeedback] = useState<string | null>(null);
  const [newConversationSeq, setNewConversationSeq] = useState<number>(0);

  const activeWorkspaceId = resolveEffectiveWorkspaceId(
    activeScopeId,
    workspaces,
    authEmail ?? platformAdmin?.email,
  );
  const activeWorkspace = workspaces.find((ws) => ws.workspaceId === activeWorkspaceId) ?? null;

  const {
    hasActiveEmbeddingModel,
    hasActiveChatModel: hasHubChatModel,
    hasSupportsTools: hasHubSupportsTools,
    activeModelName: hubActiveModelName,
  } = useActiveEmbeddingModelStatus();
  const hasActiveChatModel =
    hasHubChatModel || llmTiers.some((t) => Boolean(t.primaryModel?.trim()));
  const activeModelName =
    hubActiveModelName ??
    llmTiers.find((t) => t.tier === "medium")?.primaryModel?.trim() ??
    llmTiers.find((t) => Boolean(t.primaryModel?.trim()))?.primaryModel?.trim() ??
    null;

  const ragReindex = useRagReindexStatus();
  const assistantInputBlocked = !hasActiveChatModel;

  const modelOptions = buildAssistantModelOptions(llmTiers, isFr);
  const threads = useServerAssistantThreads({
    workspaceId: activeWorkspaceId,
    locale,
    modelOptions,
    onFeedback: setGovernanceFeedback,
  });
  const governance = useServerAssistantGovernance({
    workspaceId: activeWorkspaceId,
    locale,
    onFeedback: setGovernanceFeedback,
  });
  const inspector = useSourceLineInspector({
    locale,
    workspaceId: activeWorkspaceId,
    onFeedback: setGovernanceFeedback,
  });

  // Explicit ACTION_ITEM-33.1 / D3 bypass: always clear stale folder selection on mount & workspace switch.
  useEffect(() => {
    clearSavedActiveFolderId();
  }, [activeWorkspaceId]);

  useEffect(() => {
    if (governance.governanceSaveMessage) {
      setGovernanceFeedback(governance.governanceSaveMessage);
    }
  }, [governance.governanceSaveMessage]);

  const savedConversations = threads.conversations;
  const activeConversationId = threads.activeConversationId;
  const activeConversation =
    savedConversations.find((c) => c.id === activeConversationId) ?? null;
  const promptTelemetryLog = useMemo<readonly UiAssistantPromptTelemetryRecord[]>(() => {
    const rows: UiAssistantPromptTelemetryRecord[] = [];
    for (const conv of savedConversations) {
      conv.turns.forEach((turn, idx) => {
        rows.push({
          turnId: turn.turnId,
          timestampIso: turn.timestampIso,
          userPrompt: turn.userPrompt,
          assembledSystemPrompt: turn.assembledSystemPrompt ?? "",
          conversationHistoryCount: idx * 2,
          folderTitle: null,
          folderPinnedNotes: null,
          assistantReply: turn.assistantReply,
          modelLabel: turn.modelLabel,
          thinkingEffort: turn.thinkingEffort,
          thinkingElapsedSeconds: turn.thinkingElapsedSeconds ?? 1,
          userFeedback: turn.userFeedback ?? null,
        });
      });
    }
    return rows.slice(-100).reverse();
  }, [savedConversations]);

  const [agentsSyncTick] = useSyncManagedAgentsCache(
    locale,
    dictionary.featureAdminCatalogSettings.catalog.defaultSkillOutputFormat,
    activeWorkspaceId,
  );
  const { agentOptions, skillOptions, orciaDocuments, ragCitations } = useMemo(
    () => buildAssistantAutocompleteAndRagOptions({ catalogItems, datasources, isFr }),
    [catalogItems, datasources, isFr, agentsSyncTick],
  );
  const autocompleteSuggestions = useMemo(
    () => buildAssistantAutocompleteSuggestions(packs, isFr, activeWorkspaceId),
    [packs, isFr, activeWorkspaceId, agentsSyncTick],
  );

  const selectActiveConversationAndPersist = (nextConvId: string | null) =>
    threads.setActiveConversationId(nextConvId);

  const initialLastReply =
    activeConversation?.turns[activeConversation.turns.length - 1]?.assistantReply ?? "";
  const streaming = useAssistantStreamingTurn({
    activeWorkspaceId,
    isFr,
    initialStreamedText: initialLastReply,
    activeThreadId: activeConversationId,
    ensureThreadForTurn: (promptSeed) => threads.ensureThreadForTurn(promptSeed),
    activeFolder: null,
    governancePrefs: governance.governancePrefs,
    sessionActiveHat,
    streamErrorLabels: dictionary.assistantStreamErrors,
    onTurnCompleted: (completed) => {
      const res = persistCompletedInboxTurn({
        completed,
        savedConversations: threads.conversations,
        activeConversationId: threads.activeConversationId,
        activeWorkspaceId,
        activeFolderId: "",
        activeFolder: null,
        modelOptions,
        isFr,
        reflexiveExecutionId: completed.turnId ?? null,
        reflexiveEvents: completed.traceEvents ?? [],
      });
      threads.setConversations(res.nextConversations);
      threads.setActiveConversationId(res.resolvedConversationId);
    },
  });

  // WIP-UX-20: On mount with prefill ("Utiliser dans Mon Assistant" / help), always start a fresh thread.
  const startNewThreadRef = useRef(threads.startNewThread);
  startNewThreadRef.current = threads.startNewThread;
  const resetStreamRef = useRef(streaming.resetStreamState);
  resetStreamRef.current = streaming.resetStreamState;

  useEffect(() => {
    const next = readAssistantPrefillPrompt();
    if (!next) return;
    startNewThreadRef.current();
    resetStreamRef.current("");
    setPrefillPrompt(next);
    const timer = window.setTimeout(() => {
      consumeAssistantPrefillFromStorage();
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => {
    const onPrefill = () => {
      const next = consumeAssistantPrefillFromStorage();
      if (!next) return;
      startNewThreadRef.current();
      resetStreamRef.current("");
      setPrefillPrompt(next);
    };
    window.addEventListener("orcia:assistant-prefill", onPrefill);
    return () => window.removeEventListener("orcia:assistant-prefill", onPrefill);
  }, []);

  // WIP-UX-05: Switching spaces clears stale keys and active stream state.
  const prevHydratedWorkspaceIdRef = useRef<string | null>(
    workspaces.length > 0 ? activeWorkspaceId : null,
  );
  useEffect(() => {
    if (workspaces.length === 0) return;
    if (prevHydratedWorkspaceIdRef.current === null) {
      prevHydratedWorkspaceIdRef.current = activeWorkspaceId;
      return;
    }
    if (prevHydratedWorkspaceIdRef.current !== activeWorkspaceId) {
      prevHydratedWorkspaceIdRef.current = activeWorkspaceId;
      clearSavedActiveFolderId();
      clearSavedActiveConversationId();
      try {
        if (typeof window !== "undefined") {
          window.sessionStorage?.removeItem?.(SAVED_ASSISTANT_ACTIVE_CONVERSATION_ID_STORAGE_KEY);
        }
      } catch (err: unknown) {
        console.warn(
          "[orcia:assistant.spaceSwitch]",
          err instanceof Error ? err.message : String(err),
        );
        clearTransientSpaceState();
      }
      resetStreamRef.current("");
      setGovernanceFeedback(null);
      if (!readAssistantPrefillPrompt()) {
        setNewConversationSeq((n) => n + 1);
      }
    }
  }, [activeWorkspaceId, workspaces.length]);

  const supportsTools = hasHubSupportsTools && streaming.supportsTools;

  // WIP-UX-08: + Nouvelle conversation resets local/submitted/stopped state even when activeConversationId === null.
  const handleNewConversation = useCallback(() => {
    threads.startNewThread();
    streaming.resetStreamState("");
    setGovernanceFeedback(null);
    setNewConversationSeq((n) => n + 1);
  }, [threads, streaming]);

  const handleFeedbackTurn = (
    turnId: string,
    feedback: "LIKE" | "DISLIKE" | null,
  ) => {
    const res = persistInboxTurnFeedback({
      conversations: threads.conversations,
      turnId,
      feedback,
      activeWorkspaceId,
      isFr,
      onFeedbackBanner: setGovernanceFeedback,
    });
    threads.setConversations(res.nextConversations);
  };

  const handleSendTurnWithReflexive = (
    payload: Parameters<typeof streaming.sendTurn>[0],
  ) => {
    if (assistantInputBlocked) return;
    streaming.sendTurn(payload);
  };

  const handleDeepenTurn = (turn: SavedConversationTurnItem) => {
    if (assistantInputBlocked || !supportsTools) return;
    streaming.sendTurn({
      userPrompt: turn.userPrompt,
      requestedSpeed: "SPEED_2_AGENT_TOOLS",
      deepAuditPillActive: false,
      parentTurnId: turn.turnId,
    });
  };

  const handleStopAll = () => {
    streaming.stopGeneration();
  };

  const handleDeleteConversation = (convId: string) => {
    threads.setConversations((prev) => prev.filter((c) => c.id !== convId));
    if (activeConversationId === convId) {
      handleNewConversation();
    }
  };

  const handleSaveDraft = useCallback(
    (content: string) => {
      if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
        void navigator.clipboard.writeText(content).catch((err: unknown) => {
          console.warn("[orcia:assistant.saveDraft]", err instanceof Error ? err.message : String(err));
        });
      }
      setGovernanceFeedback(dictionary.featureInboxAssistant.assistantFlow.draftSavedBanner);
    },
    [dictionary.featureInboxAssistant.assistantFlow.draftSavedBanner],
  );

  return {
    dictionary,
    isFr,
    isMobile,
    authorEmail: platformAdmin?.email ?? "",
    canConfigureAiModels,
    sessionActiveHat,
    activeWorkspaceId,
    activeWorkspaceName: activeWorkspace?.name ?? "",
    hasActiveEmbeddingModel,
    hasActiveChatModel,
    activeModelName,
    supportsTools,
    ragReindex,
    assistantInputBlocked,
    prefillPrompt,
    setPrefillPrompt,
    governancePrefs: governance.governancePrefs,
    governance,
    historyDrawerOpen,
    setHistoryDrawerOpen,
    newConversationSeq,
    savedConversations,
    activeConversationId,
    activeConversation,
    promptTelemetryLog,
    governanceOpen,
    setGovernanceOpen,
    governanceFeedback,
    setGovernanceFeedback,
    threads,
    inspector,
    streaming,
    modelOptions,
    agentOptions,
    skillOptions,
    orciaDocuments,
    ragCitations,
    autocompleteSuggestions,
    selectActiveConversationAndPersist,
    handleNewConversation,
    handleFeedbackTurn,
    handleSendTurnWithReflexive,
    handleDeepenTurn,
    handleStopAll,
    handleDeleteConversation,
    handleSaveDraft,
  };
}
