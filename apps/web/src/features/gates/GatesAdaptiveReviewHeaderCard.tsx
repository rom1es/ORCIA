import { StatusBadge } from "@orcia/ui";
import React from "react";
import { resolveDictionaryForFlag } from "../../i18n";
import type {
  HumanGateEvaluationItem,
  StagedJiraActionItem,
} from "./useGatesAdaptiveHumanReview";

export interface GatesAdaptiveReviewHeaderCardProps {
  readonly isFr: boolean;
  readonly evaluation: HumanGateEvaluationItem | null;
  readonly stagedJira: StagedJiraActionItem | null;
  readonly readOnly?: boolean;
}

export function GatesAdaptiveReviewHeaderCard({
  isFr,
  evaluation,
  stagedJira,
  readOnly = false,
}: GatesAdaptiveReviewHeaderCardProps): React.ReactElement {
  const hdrCopy = resolveDictionaryForFlag(isFr).featureCockpitGates.gates.headerCard;

  return (
    <div
      data-testid="gates-adaptive-review-header-card"
      data-readonly={readOnly ? "true" : "false"}
      className="orcia-bento-card flex flex-wrap items-center justify-between gap-3"
    >
      <div>
        <strong>{hdrCopy.title}</strong>
        {evaluation || stagedJira || readOnly ? (
          <div className="mt-1.5 flex flex-wrap items-center gap-2">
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
                    : evaluation.status === "FAIL"
                      ? hdrCopy.statusFailed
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
            {readOnly ? (
              <StatusBadge
                testId="gates-review-readonly-badge"
                label={hdrCopy.readOnlyBadge}
                tone="neutral"
              />
            ) : null}
          </div>
        ) : null}
      </div>
      {evaluation ? (
        <div className="font-mono text-xs text-[var(--color-muted-foreground)]">
          {`${evaluation.step_key} · ${evaluation.run_id.slice(0, 8)}…${evaluation.run_id.slice(-4)}`}
        </div>
      ) : null}
    </div>
  );
}
