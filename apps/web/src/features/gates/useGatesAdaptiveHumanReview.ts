import { createOrciaApiClient, type components } from "@orcia/api-client";
import type { UiChunkDecisionAction } from "@orcia/ui";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  formatI18nTemplate,
  resolveDictionaryForFlag,
  resolveLocaleForFlag,
} from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import type { AlertFeedbackInput } from "../shared/alertFeedback";
import {
  commitStagedJiraIfNeeded,
  resolveGatesCanOperate,
  resolveGatesReadOnlyObserver,
} from "./gatesObserverHelper";

export type HumanGateEvaluationItem = components["schemas"]["HumanGateEvaluationSchemaItem"];
export type StagedJiraActionItem = components["schemas"]["StagedJiraActionItemSchema"];

interface UseGatesAdaptiveHumanReviewArgs {
  readonly activeWorkspaceId?: string;
  readonly accessMode?: string;
  readonly isWorkspaceHydrating?: boolean;
  readonly isFr: boolean;
  readonly onFeedback: (message: AlertFeedbackInput) => void;
}

export function useGatesAdaptiveHumanReview({
  activeWorkspaceId,
  accessMode,
  isWorkspaceHydrating = false,
  isFr,
  onFeedback,
}: UseGatesAdaptiveHumanReviewArgs) {
  const workspaceId = activeWorkspaceId?.trim() ?? "";
  const isHydrating = useAuthSessionStore((s) => s.isHydrating);
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const roles = useAuthSessionStore((s) => s.roles);
  const activeHat = useAuthSessionStore((s) => s.activeHat);
  const isReadOnlyObserver = resolveGatesReadOnlyObserver({ readOnlyObserver, roles, activeHat, accessMode });
  const canOperate = resolveGatesCanOperate({ isHydrating, isAuthenticated, isWorkspaceHydrating, workspaceId });

  const locale = resolveLocaleForFlag(isFr);
  const reviewCopy = resolveDictionaryForFlag(isFr, locale).featureCockpitGates.gates.humanReview;
  const [evaluations, setEvaluations] = useState<HumanGateEvaluationItem[]>([]);
  const [stagedActions, setStagedActions] = useState<StagedJiraActionItem[]>([]);
  const [selection, setSelection] = useState<string | null>(null);
  const [pinnedEvaluationId, setPinnedEvaluationId] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [challengeModalOpen, setChallengeModalOpenState] = useState<boolean>(false);
  const [challengedSectionKey, setChallengedSectionKey] = useState<string>("sec-architecture");
  const [challengedRunId, setChallengedRunId] = useState<string | null>(null);

  const onFeedbackRef = useRef(onFeedback);
  onFeedbackRef.current = onFeedback;
  const isMountedRef = useRef(true);
  const contextEpochRef = useRef(0);
  const busyRef = useRef(false);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const isActiveEpoch = (epoch: number) =>
    isMountedRef.current && contextEpochRef.current === epoch;

  const loadPersistedState = useCallback(
    async (isCancelled: () => boolean) => {
      if (!workspaceId) {
        return;
      }
      const client = createOrciaApiClient({ baseUrl: "", locale });
      try {
        const [evalRes, jiraRes] = await Promise.all([
          client.listHumanGateEvaluations(workspaceId),
          client.listStagedJiraActions(workspaceId),
        ]);
        if (isCancelled()) {
          return;
        }
        setEvaluations(evalRes.evaluations);
        setStagedActions(jiraRes.actions);
      } catch (err: unknown) {
        if (isCancelled()) {
          return;
        }
        const msg = err instanceof Error ? err.message : reviewCopy.loadErrorFallback;
        onFeedbackRef.current({
          tone: "crimson",
          message: formatI18nTemplate(reviewCopy.loadErrorBannerTemplate, { msg }),
        });
      }
    },
    [
      workspaceId,
      locale,
      reviewCopy.loadErrorBannerTemplate,
      reviewCopy.loadErrorFallback,
    ],
  );

  useEffect(() => {
    const epoch = ++contextEpochRef.current;
    busyRef.current = false;
    setLoading(false);
    setEvaluations([]);
    setStagedActions([]);
    setSelection(null);
    setPinnedEvaluationId(null);
    setChallengeModalOpenState(false);
    setChallengedRunId(null);
    onFeedbackRef.current(null);
    if (!canOperate) {
      return () => {
        contextEpochRef.current += 1;
      };
    }
    void loadPersistedState(() => !isMountedRef.current || contextEpochRef.current !== epoch);
    return () => {
      contextEpochRef.current += 1;
    };
  }, [loadPersistedState, canOperate]);

  const pendingQueue = useMemo(
    () => evaluations.filter((item) => item.status === "PENDING_HUMAN_REVIEW"),
    [evaluations],
  );

  const hasPendingReviews = pendingQueue.length > 0;

  const selectEvaluation = useCallback((nextIdOrRunId: string | null) => {
    setPinnedEvaluationId(null);
    setSelection(nextIdOrRunId);
  }, []);

  const setChallengeModalOpen = useCallback((open: boolean) => {
    setChallengeModalOpenState(open);
    if (!open) {
      setChallengedRunId(null);
    }
  }, []);

  const evaluation = useMemo<HumanGateEvaluationItem | null>(() => {
    if (pinnedEvaluationId) {
      const pinned = evaluations.find((e) => e.id === pinnedEvaluationId);
      if (pinned) {
        return pinned;
      }
    }
    if (pendingQueue.length > 0) {
      if (selection) {
        const matched = pendingQueue.find(
          (e) => e.id === selection || e.run_id === selection,
        );
        if (matched) {
          return matched;
        }
      }
      return pendingQueue[0] ?? null;
    }
    if (selection) {
      for (let i = evaluations.length - 1; i >= 0; i -= 1) {
        const candidate = evaluations[i];
        if (candidate && (candidate.id === selection || candidate.run_id === selection)) {
          return candidate;
        }
      }
    }
    return evaluations[evaluations.length - 1] ?? null;
  }, [pinnedEvaluationId, pendingQueue, evaluations, selection]);

  const activeRunId = evaluation?.run_id ?? null;
  const activeEvaluationId = evaluation?.id ?? null;

  const stagedJira = useMemo<StagedJiraActionItem | null>(() => {
    if (!evaluation) {
      return null;
    }
    const runMatching = stagedActions.filter((a) => a.run_id === evaluation.run_id);
    if (runMatching.length === 0) {
      return null;
    }
    const stepMatching = runMatching.filter(
      (a) => a.step_execution_id === evaluation.step_execution_id,
    );
    const candidates = stepMatching.length > 0 ? stepMatching : runMatching;
    return candidates.find((a) => a.status === "STAGED") ?? candidates[candidates.length - 1] ?? null;
  }, [stagedActions, evaluation]);

  const upsertEvaluation = (updated: HumanGateEvaluationItem) => {
    setEvaluations((prev) =>
      prev.some((e) => e.id === updated.id)
        ? prev.map((e) => (e.id === updated.id ? updated : e))
        : [...prev, updated],
    );
  };

  const handleInspectHypotheses = async () => {
    if (!canOperate || isReadOnlyObserver || !evaluation || busyRef.current) {
      return;
    }
    const epoch = contextEpochRef.current;
    busyRef.current = true;
    setLoading(true);
    const client = createOrciaApiClient({ baseUrl: "", locale });
    try {
      const res = await client.inspectHumanGateHypotheses(evaluation.id);
      if (!isActiveEpoch(epoch)) {
        return;
      }
      upsertEvaluation(res.evaluation);
      onFeedbackRef.current(reviewCopy.inspectHypothesesSuccess);
    } catch (err: unknown) {
      if (!isActiveEpoch(epoch)) {
        return;
      }
      const msg = err instanceof Error ? err.message : reviewCopy.inspectHypothesesErrorFallback;
      onFeedbackRef.current({ tone: "crimson", message: msg });
    } finally {
      if (isActiveEpoch(epoch)) {
        busyRef.current = false;
        setLoading(false);
      }
    }
  };

  const handleDecideChunk = async (
    chunkKey: string,
    action: UiChunkDecisionAction,
    coEditedContent?: string,
  ) => {
    if (!canOperate || isReadOnlyObserver || !evaluation || busyRef.current) {
      return;
    }
    const epoch = contextEpochRef.current;
    busyRef.current = true;
    setLoading(true);
    const client = createOrciaApiClient({ baseUrl: "", locale });
    try {
      const res = await client.decideHumanGateChunk(evaluation.id, chunkKey, {
        action,
        co_edited_content: coEditedContent ?? null,
        challenge_reason: action === "CHALLENGE" ? reviewCopy.defaultChallengeReason : null,
      });
      if (!isActiveEpoch(epoch)) {
        return;
      }
      upsertEvaluation(res.evaluation);
      if (action === "CHALLENGE") {
        setChallengedRunId(res.evaluation.run_id);
        setChallengedSectionKey(chunkKey);
        setChallengeModalOpenState(true);
      }
      const rawChunkStatus = res.chunk.status ?? "PENDING";
      const localizedChunkStatus = reviewCopy.chunkStatusLabels[rawChunkStatus] ?? rawChunkStatus;
      onFeedbackRef.current(
        formatI18nTemplate(reviewCopy.chunkUpdatedTemplate, { status: localizedChunkStatus }),
      );
    } catch (err: unknown) {
      if (!isActiveEpoch(epoch)) {
        return;
      }
      const msg = err instanceof Error ? err.message : reviewCopy.chunkErrorFallback;
      onFeedbackRef.current({ tone: "crimson", message: msg });
    } finally {
      if (isActiveEpoch(epoch)) {
        busyRef.current = false;
        setLoading(false);
      }
    }
  };

  const handleFinalizeGate = async (options: {
    explicitHypothesesConfirmation: boolean;
    fastApprovalWarning: boolean;
  }) => {
    if (!canOperate || isReadOnlyObserver || !evaluation || busyRef.current) {
      return;
    }
    const epoch = contextEpochRef.current;
    const targetEvaluationId = evaluation.id;
    const targetStagedJira = stagedJira;
    busyRef.current = true;
    setLoading(true);
    const client = createOrciaApiClient({ baseUrl: "", locale });
    try {
      const finalized = await client.finalizeHumanGate(targetEvaluationId, {
        review_duration_ms: options.fastApprovalWarning ? 3200 : 18000,
        explicit_hypotheses_confirmation: options.explicitHypothesesConfirmation,
      });
      if (!isActiveEpoch(epoch)) {
        return;
      }
      upsertEvaluation(finalized.evaluation);
      setPinnedEvaluationId(finalized.evaluation.id);
      setSelection(finalized.evaluation.id);
      const jiraOk = await commitStagedJiraIfNeeded({
        client,
        stagedJira: targetStagedJira,
        epoch,
        isActiveEpoch,
        onSetStagedJira: (nextAction) => {
          setStagedActions((prev) =>
            prev.some((a) => a.staged_action_id === nextAction.staged_action_id)
              ? prev.map((a) =>
                  a.staged_action_id === nextAction.staged_action_id ? nextAction : a,
                )
              : [...prev, nextAction],
          );
        },
        onFeedback: onFeedbackRef.current,
        finalizeErrorFallback: reviewCopy.finalizeErrorFallback,
        finalizeJiraCommitErrorTemplate: reviewCopy.finalizeJiraCommitErrorTemplate,
      });
      if (!jiraOk) return;
      onFeedbackRef.current(reviewCopy.finalizeSuccess);
    } catch (err: unknown) {
      if (!isActiveEpoch(epoch)) {
        return;
      }
      const msg = err instanceof Error ? err.message : reviewCopy.finalizeErrorFallback;
      onFeedbackRef.current({ tone: "crimson", message: msg });
    } finally {
      if (isActiveEpoch(epoch)) {
        busyRef.current = false;
        setLoading(false);
      }
    }
  };

  return {
    evaluation,
    stagedJira,
    pendingQueue,
    selectedRunId: activeRunId,
    setSelectedRunId: selectEvaluation,
    selectedEvaluationId: activeEvaluationId,
    setSelectedEvaluationId: selectEvaluation,
    hasPendingReviews,
    loading,
    isReadOnlyObserver,
    challengeModalOpen,
    challengedSectionKey,
    challengedRunId,
    setChallengeModalOpen,
    handleInspectHypotheses,
    handleDecideChunk,
    handleFinalizeGate,
  };
}
