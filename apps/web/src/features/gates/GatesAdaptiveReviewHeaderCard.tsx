import React from "react";
import { resolveDictionaryForFlag } from "../../i18n";
import type {
  HumanGateEvaluationItem,
  StagedJiraActionItem,
} from "./useGatesAdaptiveHumanReview";

export interface GatesAdaptiveReviewHeaderCardProps {
  readonly isFr: boolean;
  readonly loading: boolean;
  readonly evaluation: HumanGateEvaluationItem | null;
  readonly stagedJira: StagedJiraActionItem | null;
  readonly pendingQueue?: readonly HumanGateEvaluationItem[];
  readonly selectedRunId?: string | null;
  readonly selectedEvaluationId?: string | null;
  readonly onSelectRun?: (runId: string) => void;
}

export function GatesAdaptiveReviewHeaderCard({
  isFr,
  loading,
  evaluation,
  stagedJira,
  pendingQueue = [],
  selectedRunId = null,
  selectedEvaluationId = null,
  onSelectRun,
}: GatesAdaptiveReviewHeaderCardProps): React.ReactElement {
  const hdrCopy = resolveDictionaryForFlag(isFr).featureCockpitGates.gates.headerCard;
  const seenRunIds = new Set<string>();
  let hasDuplicateRunId = false;
  for (const item of pendingQueue) {
    if (seenRunIds.has(item.run_id)) {
      hasDuplicateRunId = true;
      break;
    }
    seenRunIds.add(item.run_id);
  }
  const activeInQueue = evaluation
    ? pendingQueue.some((item) => item.id === evaluation.id)
    : false;
  const selectValue = activeInQueue
    ? hasDuplicateRunId
      ? (selectedEvaluationId ?? evaluation?.id ?? pendingQueue[0]?.id ?? "")
      : (selectedRunId ?? evaluation?.run_id ?? pendingQueue[0]?.run_id ?? "")
    : "";
  return (
    <div
      className="orcia-bento-card"
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        flexWrap: "wrap",
        gap: "12px",
      }}
    >
      <div>
        <strong>{hdrCopy.title}</strong>
        {evaluation || stagedJira ? (
          <div style={{ display: "flex", gap: "8px", marginTop: "6px", flexWrap: "wrap" }}>
            {evaluation ? (
              <span
                data-testid="gates-human-evaluation-status-badge"
                data-status={evaluation.status}
                className="orcia-uri-pill"
              >
                {hdrCopy.gatePrefix} :{" "}
                {evaluation.status === "PENDING_HUMAN_REVIEW"
                  ? hdrCopy.statusPendingReview
                  : evaluation.status === "PASS"
                    ? hdrCopy.statusPassed
                    : evaluation.status}
              </span>
            ) : null}
            {stagedJira ? (
              <span
                data-testid="gates-staged-jira-status-badge"
                data-status={stagedJira.status}
                className="orcia-uri-pill"
              >
                {`Jira ${stagedJira.issue_key} :`}{" "}
                {stagedJira.status === "STAGED"
                  ? hdrCopy.jiraStaged
                  : stagedJira.status === "EXECUTED"
                    ? hdrCopy.jiraExecuted
                    : stagedJira.status}
              </span>
            ) : null}
          </div>
        ) : null}
      </div>
      {pendingQueue.length > 0 ? (
        <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
          <label
            htmlFor="gates-pending-review-queue-select"
            style={{
              fontSize: "12px",
              fontWeight: 600,
              color: "var(--color-text-secondary)",
            }}
          >
            {hdrCopy.pendingQueueLabel} ({pendingQueue.length})
          </label>
          <select
            id="gates-pending-review-queue-select"
            data-testid="gates-pending-review-queue"
            aria-label={hdrCopy.pendingQueueLabel}
            className="orcia-ds-select"
            disabled={loading}
            value={selectValue}
            onChange={(e) => onSelectRun?.(e.target.value)}
          >
            {!activeInQueue ? (
              <option value="" disabled>
                {`${hdrCopy.pendingQueueLabel} (${pendingQueue.length})`}
              </option>
            ) : null}
            {pendingQueue.map((item) => (
              <option key={item.id} value={hasDuplicateRunId ? item.id : item.run_id}>
                {`${item.step_key} · ${item.run_id.slice(0, 8)}…${item.run_id.slice(-4)}`}
              </option>
            ))}
          </select>
        </div>
      ) : null}
    </div>
  );
}
