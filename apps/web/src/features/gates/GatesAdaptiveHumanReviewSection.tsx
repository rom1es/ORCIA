import {
  ChunkValidationCard,
  CognitiveReviewBriefingGrid,
  type UiChunkValidationItem,
} from "@orcia/ui";
import React, { useEffect, useRef } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";
import type { AlertFeedbackInput } from "../shared/alertFeedback";
import { GatesAdaptiveReviewHeaderCard } from "./GatesAdaptiveReviewHeaderCard";
import { GatesChallengeModalSection } from "./GatesChallengeModalSection";
import { useGatesAdaptiveHumanReview } from "./useGatesAdaptiveHumanReview";

export type GatesAdaptiveHumanReviewState = ReturnType<typeof useGatesAdaptiveHumanReview>;

export interface GatesAdaptiveHumanReviewContentProps {
  readonly state: GatesAdaptiveHumanReviewState;
  readonly isFr: boolean;
  readonly onFeedback: (message: AlertFeedbackInput) => void;
}

export function GatesAdaptiveHumanReviewContent({
  state,
  isFr,
  onFeedback,
}: GatesAdaptiveHumanReviewContentProps): React.ReactElement {
  const { dictionary } = useI18n();
  const reviewCopy = dictionary.featureCockpitGates.gates.humanReview;
  const {
    evaluation,
    stagedJira,
    isReadOnlyObserver,
    challengeModalOpen,
    challengedSectionKey,
    challengedRunId,
    setChallengeModalOpen,
    handleInspectHypotheses,
    handleDecideChunk,
    handleFinalizeGate,
  } = state;

  const briefingJson = (evaluation?.briefing_4blocks_jsonb ?? {}) as Record<
    string,
    Record<string, unknown>
  >;
  const executiveSummary = String(
    briefingJson.block_1_executive_summary?.summary ?? reviewCopy.defaultExecutiveSummary,
  );
  const decisionsTaken = Array.isArray(briefingJson.block_3_decisions_taken?.decisions)
    ? (briefingJson.block_3_decisions_taken?.decisions as string[])
    : [];
  const retainedHypotheses = Array.isArray(briefingJson.block_4_retained_hypotheses?.hypotheses)
    ? (briefingJson.block_4_retained_hypotheses?.hypotheses as string[])
    : [];
  const uiChunks: UiChunkValidationItem[] = (evaluation?.chunks ?? []).map((c) => ({
    chunkKey: c.chunk_key,
    sectionTitle: c.section_title,
    sectionIndex: c.section_index ?? 0,
    contentMarkdown: c.content_markdown ?? "",
    wordCount: c.word_count ?? 0,
    humanAuthoredRequired: c.human_authored_required ?? false,
    status: c.status ?? "PENDING",
    humanAnchorSha256: c.human_anchor_sha256 ?? null,
  }));

  const isEvaluationReadOnly =
    isReadOnlyObserver || (evaluation ? evaluation.status !== "PENDING_HUMAN_REVIEW" : false);

  return (
    <section
      data-testid="gates-adaptive-human-review-section"
      className="flex flex-col gap-3"
    >
      <GatesAdaptiveReviewHeaderCard
        isFr={isFr}
        evaluation={evaluation}
        stagedJira={stagedJira}
        readOnly={isEvaluationReadOnly}
      />

      {evaluation ? (
        <>
          <CognitiveReviewBriefingGrid
            executiveSummary={executiveSummary}
            keyElementsAndTransverse={[
              formatI18nTemplate(reviewCopy.step1AlignmentTemplate, {
                status:
                  evaluation.ontology_conflicts === 0
                    ? reviewCopy.alignmentAligned
                    : reviewCopy.alignmentConflict,
              }),
              formatI18nTemplate(reviewCopy.totalVolumeTemplate, {
                count: evaluation.total_word_count,
              }),
            ]}
            decisionsTaken={decisionsTaken}
            retainedHypotheses={retainedHypotheses}
            hypothesesInspected={evaluation.hypotheses_block_inspected}
            readOnly={isEvaluationReadOnly}
            onInspectHypotheses={() => void handleInspectHypotheses()}
            labels={dictionary.humanGates.briefing}
          />
          <ChunkValidationCard
            key={`chunks-${evaluation.id}`}
            chunks={uiChunks}
            totalWordCount={evaluation.total_word_count}
            reviewDurationMs={evaluation.review_duration_ms || 2500}
            hypothesesInspected={evaluation.hypotheses_block_inspected}
            retainedHypotheses={retainedHypotheses}
            readOnly={isEvaluationReadOnly}
            onDecideChunk={(chunkKey, action, coEditedContent) =>
              void handleDecideChunk(chunkKey, action, coEditedContent)
            }
            onFinalizeGate={(opts) => void handleFinalizeGate(opts)}
            labels={dictionary.humanGates.chunkValidation}
          />
          <GatesChallengeModalSection
            key={`challenge-${evaluation.id}`}
            isOpen={challengeModalOpen}
            runId={challengedRunId ?? evaluation.run_id}
            sectionKey={challengedSectionKey}
            isFr={isFr}
            onClose={() => setChallengeModalOpen(false)}
            onFeedback={onFeedback}
          />
        </>
      ) : null}
    </section>
  );
}

export interface GatesAdaptiveHumanReviewSectionProps {
  activeWorkspaceId?: string;
  accessMode?: string;
  isWorkspaceHydrating?: boolean;
  isFr: boolean;
  onFeedback: (message: AlertFeedbackInput) => void;
  onPendingCountChange?: (count: number) => void;
}

export function GatesAdaptiveHumanReviewSection({
  activeWorkspaceId,
  accessMode,
  isWorkspaceHydrating = false,
  isFr,
  onFeedback,
  onPendingCountChange,
}: GatesAdaptiveHumanReviewSectionProps) {
  const state = useGatesAdaptiveHumanReview({
    activeWorkspaceId,
    accessMode,
    isWorkspaceHydrating,
    isFr,
    onFeedback,
  });

  const onPendingCountChangeRef = useRef(onPendingCountChange);
  onPendingCountChangeRef.current = onPendingCountChange;

  useEffect(() => {
    onPendingCountChangeRef.current?.(state.pendingQueue.length);
  }, [state.pendingQueue.length]);

  return (
    <GatesAdaptiveHumanReviewContent
      state={state}
      isFr={isFr}
      onFeedback={onFeedback}
    />
  );
}
