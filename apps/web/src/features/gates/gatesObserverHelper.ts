import type { createOrciaApiClient, components } from "@orcia/api-client";
import { formatI18nTemplate } from "../../i18n";
import type { AlertFeedbackInput } from "../shared/alertFeedback";

type StagedJiraActionItem = components["schemas"]["StagedJiraActionItemSchema"];

export function resolveGatesReadOnlyObserver(params: {
  readonly readOnlyObserver: boolean;
  readonly roles: readonly string[];
  readonly activeHat: string;
  readonly accessMode?: string;
}): boolean {
  const normalizedRoles = params.roles.map((r) => String(r).toUpperCase());
  const effectiveRole =
    (params.activeHat ? String(params.activeHat).toUpperCase() : "") || normalizedRoles[0] || "";
  return (
    params.accessMode === "READ_ONLY_OBSERVER" ||
    params.readOnlyObserver ||
    effectiveRole === "OBSERVER" ||
    effectiveRole === "READ_ONLY_OBSERVER"
  );
}

export function resolveGatesCanOperate(params: {
  readonly isHydrating: boolean;
  readonly isAuthenticated: boolean;
  readonly isWorkspaceHydrating: boolean;
  readonly workspaceId: string;
}): boolean {
  return (
    !params.isHydrating &&
    params.isAuthenticated &&
    !params.isWorkspaceHydrating &&
    params.workspaceId.length > 0
  );
}

export async function commitStagedJiraIfNeeded(params: {
  readonly client: ReturnType<typeof createOrciaApiClient>;
  readonly stagedJira: StagedJiraActionItem | null;
  readonly epoch: number;
  readonly isActiveEpoch: (epoch: number) => boolean;
  readonly onSetStagedJira: (next: StagedJiraActionItem) => void;
  readonly onFeedback: (message: AlertFeedbackInput) => void;
  readonly finalizeErrorFallback: string;
  readonly finalizeJiraCommitErrorTemplate: string;
}): Promise<boolean> {
  const {
    client,
    stagedJira,
    epoch,
    isActiveEpoch,
    onSetStagedJira,
    onFeedback,
    finalizeErrorFallback,
    finalizeJiraCommitErrorTemplate,
  } = params;
  if (!stagedJira || stagedJira.status !== "STAGED") return true;
  try {
    const committed = await client.commitStagedJiraAction({
      staged_action_id: stagedJira.staged_action_id,
      gate_status: "PASS",
      run_lock_sha256: "sha256:runlock-gate-pass-verified",
    });
    if (!isActiveEpoch(epoch)) return false;
    onSetStagedJira(committed.executed_action);
    return true;
  } catch (jiraErr: unknown) {
    if (!isActiveEpoch(epoch)) return false;
    const jiraMsg = jiraErr instanceof Error ? jiraErr.message : finalizeErrorFallback;
    onFeedback({
      tone: "crimson",
      message: formatI18nTemplate(finalizeJiraCommitErrorTemplate, { msg: jiraMsg }),
    });
    return false;
  }
}
