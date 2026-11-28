import type { createOrciaApiClient } from "@orcia/api-client";
import type { resolveDictionaryForFlag } from "../../i18n";

type OrciaApiClient = ReturnType<typeof createOrciaApiClient>;
type HumanReviewCopy = ReturnType<typeof resolveDictionaryForFlag>["featureCockpitGates"]["gates"]["humanReview"];
type EvaluateHumanGateBody = Parameters<OrciaApiClient["evaluateHumanGate"]>[0];
type StageJiraBody = Parameters<OrciaApiClient["stageJiraWorkflowAction"]>[0];

function buildLargeSectionText(prefix: string, phrase: string, count = 95): string {
  return `${prefix} — ${Array.from({ length: count }, () => phrase).join(" ")}`;
}

export function buildOpenHumanReviewPayloads(
  workspaceId: string,
  reviewCopy: HumanReviewCopy,
): {
  readonly evaluationBody: EvaluateHumanGateBody;
  readonly jiraBody: StageJiraBody;
} {
  const runId = "0195f000-0000-7000-8000-000000000701";
  const stepExecutionId = "0195f000-0000-7000-8000-000000000801";
  return {
    evaluationBody: {
      workspace_id: workspaceId,
      run_id: runId,
      step_execution_id: stepExecutionId,
      step_key: "step-architecture-gate",
      policy: "mandatory_full",
      deterministic_status: "PASS",
      agentic_score: 0.94,
      ontology_conflicts: 0,
      stale_warnings: 0,
      artifact_payload: {
        decisions: [...reviewCopy.seedDecisions],
        hypotheses: [...reviewCopy.seedHypotheses],
        sections: [
          {
            chunk_key: "sec-architecture",
            title: reviewCopy.seedSec1Title,
            content: buildLargeSectionText(reviewCopy.seedSec1Prefix, reviewCopy.seedPhrase),
            human_authored_required: false,
          },
          {
            chunk_key: "sec-security-jira",
            title: reviewCopy.seedSec2Title,
            content: buildLargeSectionText(reviewCopy.seedSec2Prefix, reviewCopy.seedPhrase),
            human_authored_required: false,
          },
        ],
      },
    },
    jiraBody: {
      workspace_id: workspaceId,
      run_id: runId,
      step_execution_id: stepExecutionId,
      project_alias: "jira:product",
      action_type: "transition_issue",
      issue_key: "PAYBUILD-101",
      target_transition: "Submit for Review",
      summary: reviewCopy.seedJiraSummary,
      fields_payload: { pr_url: "https://git.orcia.local/pr/101" },
    },
  };
}
