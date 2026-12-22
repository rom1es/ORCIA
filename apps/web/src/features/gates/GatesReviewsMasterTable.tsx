import { OrciaIcon, OrciaTooltip, StatusBadge, type StatusBadgeTone } from "@orcia/ui";
import React, { useMemo } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";
import type {
  HumanGateEvaluationItem,
  StagedJiraActionItem,
} from "./useGatesAdaptiveHumanReview";

export type ReviewsStatusTab = "pending" | "decided" | "all";

export interface ReviewsTabCounts {
  readonly pending: number;
  readonly decided: number;
  readonly all: number;
}

export function resolvePairedStagedJira(
  evaluation: HumanGateEvaluationItem | null,
  stagedActions: readonly StagedJiraActionItem[],
): StagedJiraActionItem | null {
  if (!evaluation) return null;
  const runMatching = stagedActions.filter((a) => a.run_id === evaluation.run_id);
  if (runMatching.length === 0) return null;
  const stepMatching = runMatching.filter(
    (a) => a.step_execution_id === evaluation.step_execution_id,
  );
  const candidates = stepMatching.length > 0 ? stepMatching : runMatching;
  return candidates.find((a) => a.status === "STAGED") ?? candidates[candidates.length - 1] ?? null;
}

export function extractEvaluationSummary(
  evaluation: HumanGateEvaluationItem,
  fallback: string,
): string {
  const briefing = (evaluation.briefing_4blocks_jsonb ?? {}) as Record<
    string,
    Record<string, unknown>
  >;
  const raw = briefing.block_1_executive_summary?.summary;
  return typeof raw === "string" && raw.trim().length > 0 ? raw.trim() : fallback;
}

export function countReviewsByStatus(
  evaluations: readonly HumanGateEvaluationItem[],
): ReviewsTabCounts {
  let pending = 0;
  let decided = 0;
  for (const item of evaluations) {
    if (item.status === "PENDING_HUMAN_REVIEW") pending += 1;
    else decided += 1;
  }
  return { pending, decided, all: evaluations.length };
}

export function filterReviewsByTabAndQuery(
  evaluations: readonly HumanGateEvaluationItem[],
  stagedActions: readonly StagedJiraActionItem[],
  activeTab: ReviewsStatusTab,
  searchQuery: string,
  defaultSummary: string,
): HumanGateEvaluationItem[] {
  const base = evaluations.filter((item) => {
    if (activeTab === "pending") return item.status === "PENDING_HUMAN_REVIEW";
    if (activeTab === "decided") return item.status !== "PENDING_HUMAN_REVIEW";
    return true;
  });
  const q = searchQuery.trim().toLowerCase();
  if (!q) return base;
  return base.filter((item) => {
    const summary = extractEvaluationSummary(item, defaultSummary).toLowerCase();
    const jiraKey = resolvePairedStagedJira(item, stagedActions)?.issue_key?.toLowerCase() ?? "";
    return (
      item.step_key.toLowerCase().includes(q) ||
      item.run_id.toLowerCase().includes(q) ||
      item.id.toLowerCase().includes(q) ||
      item.status.toLowerCase().includes(q) ||
      (item.policy ?? "").toLowerCase().includes(q) ||
      summary.includes(q) ||
      jiraKey.includes(q)
    );
  });
}

function resolveReviewStatusTone(status: string): StatusBadgeTone {
  if (status === "PENDING_HUMAN_REVIEW") return "amber";
  if (status === "PASS") return "emerald";
  if (status === "FAIL") return "crimson";
  return "neutral";
}

function computeChunkProgress(item: HumanGateEvaluationItem): { approved: number; total: number } {
  const chunks = item.chunks ?? [];
  let approved = 0;
  for (const chunk of chunks) {
    if (chunk.status === "APPROVED" || chunk.status === "CO_EDITED") approved += 1;
  }
  return { approved, total: chunks.length };
}

export interface GatesReviewsSearchToolbarProps {
  readonly searchQuery: string;
  readonly onSearchQueryChange: (query: string) => void;
  readonly displayedCount: number;
  readonly integrated?: boolean;
}

export function GatesReviewsSearchToolbar({
  searchQuery,
  onSearchQueryChange,
  displayedCount,
  integrated = false,
}: GatesReviewsSearchToolbarProps): React.ReactElement {
  const { dictionary } = useI18n();
  const tableCopy = dictionary.featureCockpitGates.gates.masterTable;
  const countLabel = formatI18nTemplate(
    displayedCount <= 1 ? tableCopy.countSingularTemplate : tableCopy.countPluralTemplate,
    { count: displayedCount },
  );

  return (
    <div
      data-testid="gates-reviews-toolbar"
      className={
        integrated
          ? "flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
          : "flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-4 py-2.5"
      }
    >
      <div className="relative min-w-[220px] max-w-md flex-1">
        <span
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
          aria-hidden="true"
        >
          <OrciaIcon name="search" size={14} />
        </span>
        <input
          type="text"
          data-testid="gates-reviews-search-input"
          aria-label={tableCopy.searchAriaLabel}
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          value={searchQuery}
          onChange={(e) => onSearchQueryChange(e.target.value)}
          placeholder={tableCopy.searchPlaceholder}
          className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
        />
        {searchQuery.length > 0 ? (
          <button
            type="button"
            data-testid="gates-reviews-search-clear-btn"
            aria-label={tableCopy.searchClearLabel}
            title={tableCopy.searchClearLabel}
            onClick={() => onSearchQueryChange("")}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={14} />
          </button>
        ) : null}
      </div>
      <span
        data-testid="gates-reviews-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {countLabel}
      </span>
    </div>
  );
}

export interface GatesReviewsMasterTableProps {
  readonly evaluations: readonly HumanGateEvaluationItem[];
  readonly stagedActions: readonly StagedJiraActionItem[];
  readonly activeTab: ReviewsStatusTab;
  readonly searchQuery: string;
  readonly selectedEvaluationId: string | null;
  readonly loading?: boolean;
  readonly onSelectEvaluation: (evaluationId: string) => void;
}

/**
 * 5-column dense master table fronting the Adaptive Human Review workflow.
 * Never exposes a 1-click row approve button (`E02-REQ-11`).
 */
export function GatesReviewsMasterTable({
  evaluations,
  stagedActions,
  activeTab,
  searchQuery,
  selectedEvaluationId,
  loading = false,
  onSelectEvaluation,
}: GatesReviewsMasterTableProps): React.ReactElement {
  const { dictionary } = useI18n();
  const gatesCopy = dictionary.featureCockpitGates.gates;
  const hdrCopy = gatesCopy.headerCard;
  const tableCopy = gatesCopy.masterTable;
  const defaultSummary = gatesCopy.humanReview.defaultExecutiveSummary;

  const rows = useMemo(
    () =>
      evaluations.map((item) => ({
        item,
        summary: extractEvaluationSummary(item, defaultSummary),
        jira: resolvePairedStagedJira(item, stagedActions),
        progress: computeChunkProgress(item),
      })),
    [evaluations, stagedActions, defaultSummary],
  );

  const resolveStatusLabel = (status: string): string => {
    if (status === "PENDING_HUMAN_REVIEW") return hdrCopy.statusPendingReview;
    if (status === "PASS") return hdrCopy.statusPassed;
    if (status === "FAIL") return hdrCopy.statusFailed;
    return status;
  };

  return (
    <div
      data-testid="gates-pending-review-queue"
      aria-label={hdrCopy.pendingQueueLabel}
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      {rows.length === 0 ? (
        <div
          data-testid="gates-reviews-table-empty"
          className="px-6 py-8 text-center"
        >
          <span
            className="mx-auto mb-2 inline-flex text-[var(--color-gate-emerald)]"
            aria-hidden="true"
          >
            <OrciaIcon name="checkFilled" size={20} />
          </span>
          <div className="text-sm font-medium text-[var(--color-foreground)]">
            {activeTab === "pending" && !searchQuery.trim()
              ? tableCopy.emptyPendingTitle
              : tableCopy.emptyFilteredTitle}
          </div>
          <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
            {activeTab === "pending" && !searchQuery.trim()
              ? tableCopy.emptyPendingDescription
              : tableCopy.emptyFilteredDescription}
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                <th scope="col" className="px-4 py-3">{tableCopy.colReviewAndSummary}</th>
                <th scope="col" className="whitespace-nowrap px-3 py-3">{tableCopy.colStepAndPolicy}</th>
                <th scope="col" className="whitespace-nowrap px-3 py-3">{tableCopy.colStatus}</th>
                <th scope="col" className="whitespace-nowrap px-3 py-3">{tableCopy.colProgressAndVolume}</th>
                <th scope="col" className="whitespace-nowrap px-4 py-3 text-right">{tableCopy.colActions}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)] text-xs">
              {rows.map(({ item, summary, jira, progress }) => {
                const isSelected = selectedEvaluationId === item.id;
                const isPending = item.status === "PENDING_HUMAN_REVIEW";
                return (
                  <tr
                    key={item.id}
                    data-testid={`review-row-${item.id}`}
                    data-selected={isSelected ? "true" : "false"}
                    data-status={item.status}
                    data-run-id={item.run_id}
                    aria-current={isSelected ? "true" : undefined}
                    tabIndex={0}
                    onClick={() => {
                      if (!loading) onSelectEvaluation(item.id);
                    }}
                    onKeyDown={(e) => {
                      if (e.target !== e.currentTarget || loading) return;
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectEvaluation(item.id);
                      }
                    }}
                    className={
                      isSelected
                        ? "group cursor-pointer bg-[var(--color-surface-hover)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-border-focus)]"
                        : "group cursor-pointer transition-colors hover:bg-[var(--color-surface-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-border-focus)]"
                    }
                  >
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-2 font-semibold text-[var(--color-foreground)] group-hover:text-[var(--color-primary-cobalt)]">
                        <span>{item.step_key}</span>
                        {jira?.issue_key ? (
                          <StatusBadge
                            label={formatI18nTemplate(tableCopy.jiraBadgeTemplate, {
                              issueKey: jira.issue_key,
                            })}
                            tone={jira.status === "STAGED" ? "amber" : "emerald"}
                          />
                        ) : null}
                      </div>
                      <div className="mt-0.5 line-clamp-1 text-[11px] text-[var(--color-muted-foreground)]">
                        {summary}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 text-[var(--color-muted-foreground)]">
                      <div className="font-mono text-[11px]">
                        {`${item.run_id.slice(0, 8)}…${item.run_id.slice(-4)}`}
                      </div>
                      <div className="mt-0.5 text-[10px]">{item.policy}</div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">
                      <StatusBadge
                        label={resolveStatusLabel(item.status)}
                        tone={resolveReviewStatusTone(item.status)}
                      />
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 tabular-nums text-[var(--color-muted-foreground)]">
                      <div className="flex items-center gap-2">
                        <span>
                          {formatI18nTemplate(tableCopy.chunksProgressTemplate, {
                            approved: progress.approved,
                            total: progress.total,
                          })}
                        </span>
                        <span>·</span>
                        <span>
                          {formatI18nTemplate(tableCopy.wordsUnitTemplate, {
                            count: item.total_word_count,
                          })}
                        </span>
                      </div>
                      <div className="mt-0.5 flex items-center gap-1 text-[10px]">
                        <OrciaIcon
                          name={item.hypotheses_block_inspected ? "check" : "warning"}
                          size={12}
                        />
                        <span>
                          {item.hypotheses_block_inspected
                            ? tableCopy.hypothesesInspectedBadge
                            : tableCopy.hypothesesPendingBadge}
                        </span>
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <div className="inline-flex items-center justify-end gap-1.5">
                        {isPending ? (
                          <OrciaTooltip content={tableCopy.chunkGuardTooltip}>
                            <span
                              role="img"
                              tabIndex={0}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-border-focus)]"
                              aria-label={tableCopy.chunkGuardTooltip}
                            >
                              <OrciaIcon name="shield" size={14} />
                            </span>
                          </OrciaTooltip>
                        ) : null}
                        <OrciaTooltip content={tableCopy.inspectActionTooltip}>
                          <button
                            type="button"
                            data-testid={`review-row-inspect-btn-${item.id}`}
                            disabled={loading}
                            aria-label={formatI18nTemplate(tableCopy.inspectActionAriaTemplate, {
                              stepKey: item.step_key,
                            })}
                            onClick={(e) => {
                              e.stopPropagation();
                              onSelectEvaluation(item.id);
                            }}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            <OrciaIcon name="eye" size={14} />
                          </button>
                        </OrciaTooltip>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
