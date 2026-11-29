import { createOrciaApiClient, type components } from "@orcia/api-client";
import type { UiChunkDecisionAction } from "@orcia/ui";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  formatI18nTemplate,
  resolveDictionaryForFlag,
  resolveLocaleForFlag,
} from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import type { AlertFeedbackInput } from "../shared/alertFeedback";
import { buildOpenHumanReviewPayloads } from "./gatesHumanReviewSeedPayloads";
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
  const [evaluation, setEvaluation] = useState<HumanGateEvaluationItem | null>(null);
  const [stagedJira, setStagedJira] = useState<StagedJiraActionItem | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [challengeModalOpen, setChallengeModalOpen] = useState<boolean>(false);
  const [challengedSectionKey, setChallengedSectionKey] = useState<string>("sec-architecture");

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
        setEvaluation(evalRes.evaluations[evalRes.evaluations.length - 1] ?? null);
        setStagedJira(jiraRes.actions[jiraRes.actions.length - 1] ?? null);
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
    setEvaluation(null);
    setStagedJira(null);
    setChallengeModalOpen(false);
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

  const handleOpenHumanReview = async () => {
    if (!canOperate || isReadOnlyObserver || busyRef.current) {
      return;
    }
    const epoch = contextEpochRef.current;
    busyRef.current = true;
    setLoading(true);
    const client = createOrciaApiClient({ baseUrl: "", locale });
    const { evaluationBody, jiraBody } = buildOpenHumanReviewPayloads(workspaceId, reviewCopy);
    try {
      const [evalRes, jiraRes] = await Promise.all([
        client.evaluateHumanGate(evaluationBody),
        client.stageJiraWorkflowAction(jiraBody),
      ]);
      if (!isActiveEpoch(epoch)) {
        return;
      }
      setEvaluation(evalRes.evaluation);
      setStagedJira(jiraRes.staged_action);
      onFeedbackRef.current(reviewCopy.openReviewSuccess);
    } catch (err: unknown) {
      if (!isActiveEpoch(epoch)) {
        return;
      }
      const msg = err instanceof Error ? err.message : reviewCopy.openReviewErrorFallback;
      onFeedbackRef.current({ tone: "crimson", message: msg });
    } finally {
      if (isActiveEpoch(epoch)) {
        busyRef.current = false;
        setLoading(false);
      }
    }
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
      setEvaluation(res.evaluation);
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
      setEvaluation(res.evaluation);
      if (action === "CHALLENGE") {
        setChallengedSectionKey(chunkKey);
        setChallengeModalOpen(true);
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
    busyRef.current = true;
    setLoading(true);
    const client = createOrciaApiClient({ baseUrl: "", locale });
    try {
      const finalized = await client.finalizeHumanGate(evaluation.id, {
        review_duration_ms: options.fastApprovalWarning ? 3200 : 18000,
        explicit_hypotheses_confirmation: options.explicitHypothesesConfirmation,
      });
      if (!isActiveEpoch(epoch)) {
        return;
      }
      setEvaluation(finalized.evaluation);
      const jiraOk = await commitStagedJiraIfNeeded({
        client,
        stagedJira,
        epoch,
        isActiveEpoch,
        onSetStagedJira: setStagedJira,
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
    loading,
    isReadOnlyObserver,
    canOpenReview: canOperate && !isReadOnlyObserver,
    challengeModalOpen,
    challengedSectionKey,
    setChallengeModalOpen,
    handleOpenHumanReview,
    handleInspectHypotheses,
    handleDecideChunk,
    handleFinalizeGate,
  };
}
