import { OrciaDataCard, OrciaIcon, StatusBadge } from "@orcia/ui";
import React from "react";
import {
  formatI18nTemplate,
  resolveDictionaryForFlag,
  resolveLocaleForFlag,
} from "../../i18n";
import type { ProcessOrchestrationModesCopy } from "../../i18n/locales/process_orchestration_modes_labels";
import { formatAgentHumanLabel } from "./execution/interactiveRunFormatters";
import type { WorkflowDefinitionV2Item } from "./processStudioV2Data";

export type WorkflowHubFilter = "all" | "published" | "draft" | "external_delegated";

export interface ProcessCatalogTableViewProps {
  readonly workflows: readonly WorkflowDefinitionV2Item[];
  readonly filter: WorkflowHubFilter;
  readonly modesCopy: ProcessOrchestrationModesCopy;
  readonly isFr: boolean;
  readonly runCountsByWorkflow?: Readonly<Record<string, { readonly active: number; readonly completed: number }>>;
  readonly launchingWorkflowId?: string | null;
  readonly readOnlyObserver?: boolean;
  readonly onChangeFilter: (nextFilter: WorkflowHubFilter) => void;
  readonly onExecuteWorkflow: (workflowId: string) => void;
  readonly onOpenLaunchModal: (workflow: WorkflowDefinitionV2Item) => void;
  readonly onOpenStudio: (workflowId: string) => void;
  readonly onDeleteWorkflow?: (workflowId: string) => void;
}

export function ProcessCatalogTableView({
  workflows,
  filter,
  modesCopy,
  isFr,
  runCountsByWorkflow = {},
  launchingWorkflowId = null,
  readOnlyObserver = false,
  onChangeFilter,
  onExecuteWorkflow,
  onOpenLaunchModal,
  onOpenStudio,
  onDeleteWorkflow,
}: ProcessCatalogTableViewProps): React.ReactElement {
  const locale = resolveLocaleForFlag(isFr);
  const dict = resolveDictionaryForFlag(isFr);
  const copy = dict.processStudioUi.hub;
  const h = copy.s54;
  const deleteWorkflowLabel = dict.packsUi.actions.deleteWorkflowConfirmLabel;

  const filteredWorkflows = workflows.filter((wf) => {
    if (filter === "published") return wf.status === "published";
    if (filter === "draft") return wf.status === "draft";
    if (filter === "external_delegated") return wf.execution_mode === "external_delegated";
    return true;
  });

  const filterControls = (
    <div role="tablist" aria-label={copy.filterProcessesAriaLabel} className="orcia-ds-tabs">
      {(
        [
          { key: "all", label: copy.filterAll },
          { key: "published", label: copy.filterActive },
          { key: "draft", label: copy.filterDrafts },
          { key: "external_delegated", label: copy.filterExternalIde },
        ] as const
      ).map((tab) => (
        <button
          key={tab.key}
          type="button"
          role="tab"
          aria-selected={filter === tab.key}
          data-testid={`workflows-hub-filter-${tab.key}`}
          onClick={() => onChangeFilter(tab.key)}
          className="orcia-ds-filter-pill"
        >
          {tab.label}
        </button>
      ))}
    </div>
  );

  return (
    <OrciaDataCard
      testId="processes-catalog-card"
      title={copy.availableProcessesTitle}
      subtitle={copy.availableProcessesSubtitle}
      actions={filterControls}
    >
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-[var(--color-border)] text-[var(--color-muted-foreground)]">
              <th className="py-2 pr-3 font-medium">{h.colProcess}</th>
              <th className="py-2 pr-3 font-medium">{h.colVersion}</th>
              <th className="py-2 pr-3 font-medium">{h.colMode}</th>
              <th className="py-2 pr-3 font-medium">{h.colStatus}</th>
              <th className="py-2 pr-3 font-medium">{h.colRuns}</th>
              <th className="py-2 text-right font-medium">{h.colActions}</th>
            </tr>
          </thead>
          <tbody>
            {filteredWorkflows.map((wf) => {
              const isExternal = wf.execution_mode === "external_delegated";
              const isGoalDriven = wf.orchestration_type === "non_deterministic";
              const activeSubStepsCount = wf.sub_steps.filter((s) => s.enabled).length;
              const stats = runCountsByWorkflow[wf.id] ?? runCountsByWorkflow[wf.slug] ?? { active: 0, completed: 0 };

              return (
                <tr
                  key={`${wf.id}-${wf.version}`}
                  data-testid={`bounded-workflow-card-${wf.id}`}
                  className="border-b border-[var(--color-border-subtle)] hover:bg-[var(--color-bg-elevated)]"
                >
                  <td className="py-2.5 pr-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-[var(--color-text-primary)]">{wf.title}</span>
                      <span className="text-[var(--color-primary-cobalt)]">
                        {wf.vsm_step_num
                          ? formatI18nTemplate(copy.stepNumberBadgeTemplate, { num: wf.vsm_step_num })
                          : copy.crossCuttingProcessBadge}
                      </span>
                    </div>
                    <div className="text-[var(--color-text-secondary)]">
                      {formatAgentHumanLabel(wf.agent_ref, locale)} ·{" "}
                      {isGoalDriven
                        ? modesCopy.goalSummaryPrefix
                        : `${activeSubStepsCount} ${modesCopy.milestoneSummarySuffix}`}
                    </div>
                  </td>
                  <td className="py-2.5 pr-3">
                    <StatusBadge label={`v${wf.version.replace(/^v/i, "")}`} tone="cyan" monospace />
                  </td>
                  <td className="py-2.5 pr-3">
                    <div className="flex flex-wrap items-center gap-1">
                      <span
                        data-testid={`workflow-card-mode-badge-${wf.id}`}
                        className="inline-flex items-center gap-1 rounded px-2 py-0.5 font-semibold"
                        style={{
                          backgroundColor: isGoalDriven
                            ? "var(--color-ontology-bg)"
                            : "var(--color-action-primary-subtle)",
                          color: isGoalDriven
                            ? "var(--color-ontology-cyan)"
                            : "var(--color-primary-cobalt)",
                        }}
                      >
                        <OrciaIcon name={isGoalDriven ? "compass" : "processes"} size={12} />
                        <span>
                          {isGoalDriven ? modesCopy.goalDrivenBadge : modesCopy.milestoneDrivenBadge}
                        </span>
                      </span>
                      {isExternal ? (
                        <StatusBadge label={copy.ideAndTeamBadge} tone="amber" />
                      ) : null}
                    </div>
                  </td>
                  <td className="py-2.5 pr-3">
                    <StatusBadge
                      label={wf.status === "published" ? copy.statusActiveBadge : copy.statusDraftBadge}
                      tone={wf.status === "published" ? "emerald" : "amber"}
                    />
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-[var(--color-text-secondary)]">
                    {stats.active} / {stats.completed}
                  </td>
                  <td className="py-2.5 text-right">
                    <div className="inline-flex flex-wrap items-center justify-end gap-1.5">
                      <button
                        type="button"
                        data-testid={`execute-workflow-btn-${wf.id}`}
                        disabled={launchingWorkflowId === wf.id || readOnlyObserver}
                        onClick={() => onExecuteWorkflow(wf.id)}
                        className="orcia-ds-btn orcia-ds-btn-cobalt-outline orcia-ds-btn-sm"
                      >
                        <OrciaIcon name="play" size={13} />
                        <span>{launchingWorkflowId === wf.id ? copy.launchingRunBtn : copy.launchProcessBtn}</span>
                      </button>
                      <button
                        type="button"
                        data-testid={`open-launch-modal-btn-${wf.id}`}
                        disabled={launchingWorkflowId === wf.id || readOnlyObserver}
                        onClick={() => onOpenLaunchModal(wf)}
                        className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                      >
                        <OrciaIcon name="clock" size={13} />
                        <span>{h.scheduleBtn}</span>
                      </button>
                      <button
                        type="button"
                        data-testid={`open-studio-btn-${wf.id}`}
                        onClick={() => onOpenStudio(wf.id)}
                        className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                      >
                        {copy.customizeInStudioBtn}
                      </button>
                      {onDeleteWorkflow && wf.pack_id === "orcia-pack-custom" ? (
                        <button
                          type="button"
                          data-testid={`delete-workflow-btn-${wf.id}`}
                          disabled={readOnlyObserver}
                          onClick={() => onDeleteWorkflow(wf.id)}
                          className="orcia-ds-btn orcia-ds-btn-danger orcia-ds-btn-sm"
                        >
                          {deleteWorkflowLabel}
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </OrciaDataCard>
  );
}
