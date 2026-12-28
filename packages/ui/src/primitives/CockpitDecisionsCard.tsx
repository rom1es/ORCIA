import React from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaTooltip } from "./RadixDesignSystemPrimitives";
import { StatusBadge } from "./StatusBadge";
import type {
  CockpitPendingDecisionItem,
  FocusReviewWorkshopLeaseInfo,
  StreamlinedCockpitLabels,
} from "./StreamlinedCockpitView";

export interface CockpitFocusWorkshopPanelProps {
  readonly activeFocusWorkshop: FocusReviewWorkshopLeaseInfo;
  readonly labels: StreamlinedCockpitLabels;
  readonly onClose: () => void;
}

export function CockpitFocusWorkshopPanel({
  activeFocusWorkshop,
  labels,
  onClose,
}: CockpitFocusWorkshopPanelProps): React.ReactElement {
  return (
    <section
      data-testid="focus-review-workshop-view"
      className="flex flex-col gap-4 rounded border p-5"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        borderColor: "var(--color-border-subtle)",
      }}
    >
      <div className="flex items-center justify-between">
        <div className="text-xs font-semibold">
          {labels.focusWorkshopBreadcrumbPrefix}{" "}
          <span className="font-mono">
            {`${labels.runNumberPrefix ?? "#"}${activeFocusWorkshop.runId}`}
          </span>
        </div>
        <button
          type="button"
          data-testid="focus-review-workshop-close-btn"
          onClick={onClose}
          className="rounded border px-3 py-1 text-xs font-medium"
          style={{
            backgroundColor: "var(--color-bg-elevated)",
            borderColor: "var(--color-border-subtle)",
          }}
        >
          {labels.focusWorkshopCloseCta}
        </button>
      </div>

      <div
        data-testid="focus-review-redis-lock-badge"
        className="rounded border px-3 py-2 font-mono text-xs"
        style={{
          backgroundColor: "var(--color-action-primary-subtle)",
          borderColor: "var(--color-border-subtle)",
          color: "var(--color-action-primary)",
        }}
      >
        {`${labels.redisLockAcquiredPrefix} SET ${activeFocusWorkshop.redisLockKey} ${activeFocusWorkshop.claimedByUserId} NX EX ${activeFocusWorkshop.redisLockTtlSeconds}`}
      </div>
    </section>
  );
}

export interface CockpitDecisionsCardProps {
  readonly decisions: readonly CockpitPendingDecisionItem[];
  readonly filterMode: "ALL" | "SHORT" | "HEAVY";
  readonly onChangeFilterMode: (mode: "ALL" | "SHORT" | "HEAVY") => void;
  readonly resolvedTieBreaks: Readonly<Record<string, string>>;
  readonly onResolveTieBreakOption: (decisionId: string, option: string) => void;
  readonly onOpenFocusWorkshop: (item: CockpitPendingDecisionItem) => void;
  readonly labels: StreamlinedCockpitLabels;
}

export function CockpitDecisionsCard({
  decisions,
  filterMode,
  onChangeFilterMode,
  resolvedTieBreaks,
  onResolveTieBreakOption,
  onOpenFocusWorkshop,
  labels,
}: CockpitDecisionsCardProps): React.ReactElement {
  const countAnchors = decisions.filter((d) => d.kind === "ANCHOR").length;
  const countTieBreaks = decisions.filter((d) => d.kind === "TIE_BREAK").length;
  const countReviews = decisions.filter((d) => d.kind === "REVIEW_BRIEFING").length;
  const countAlerts = decisions.filter((d) => d.kind === "ALERT").length;

  const filteredDecisions = decisions.filter((d) => {
    if (filterMode === "SHORT") return d.kind === "TIE_BREAK";
    if (filterMode === "HEAVY") return d.kind !== "TIE_BREAK";
    return true;
  });

  const kpiCells = [
    { label: labels.kpiAnchorsLabel, value: countAnchors },
    { label: labels.kpiArbitrationsLabel, value: countTieBreaks },
    { label: labels.kpiReviewsLabel, value: countReviews },
    { label: labels.kpiAlertsLabel, value: countAlerts },
  ] as const;

  return (
    <div className="flex flex-col gap-4">
      <div
        data-testid="cockpit-kpi-counters-grid"
        className="grid grid-cols-2 gap-3 md:grid-cols-4"
      >
        {kpiCells.map((cell) => (
          <div
            key={cell.label}
            className="rounded border p-3"
            style={{
              backgroundColor: "var(--color-bg-surface)",
              borderColor: "var(--color-border-subtle)",
            }}
          >
            <div className="text-[11px]" style={{ color: "var(--color-text-secondary)" }}>
              {cell.label}
            </div>
            <div className="mt-1 font-mono text-lg font-bold">{cell.value}</div>
          </div>
        ))}
      </div>

      <div data-testid="cockpit-decisions-filter-bar" className="flex items-center gap-2">
        {(
          [
            { key: "ALL", label: labels.filterAllLabel },
            { key: "SHORT", label: labels.filterShortLabel },
            { key: "HEAVY", label: labels.filterHeavyLabel },
          ] as const
        ).map((f) => (
          <button
            key={f.key}
            type="button"
            data-testid={`cockpit-filter-${f.key.toLowerCase()}`}
            onClick={() => onChangeFilterMode(f.key)}
            className="rounded border px-2.5 py-1 text-xs font-medium"
            style={{
              backgroundColor:
                filterMode === f.key
                  ? "var(--color-action-primary-subtle)"
                  : "var(--color-bg-surface)",
              borderColor: "var(--color-border-subtle)",
            }}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]">
        {filteredDecisions.length === 0 ? (
          <div
            data-testid="cockpit-decisions-filtered-empty"
            className="px-6 py-8 text-center text-xs text-[var(--color-muted-foreground)]"
          >
            {labels.emptyFilteredDecisionsMessage ?? labels.noPendingDecisionsEmptyState ?? ""}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table
              data-testid="cockpit-decisions-table"
              className="w-full border-collapse text-left"
            >
              <thead>
                <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                  <th className="px-4 py-3">{labels.tableColReviewAndImpact ?? labels.kpiReviewsLabel}</th>
                  <th className="whitespace-nowrap px-3 py-3">{labels.tableColSpace ?? labels.orientationSpacesTitle}</th>
                  <th className="whitespace-nowrap px-3 py-3">{labels.tableColType ?? labels.kpiArbitrationsLabel}</th>
                  <th className="whitespace-nowrap px-3 py-3">{labels.tableColStep ?? labels.kpiAnchorsLabel}</th>
                  <th className="whitespace-nowrap px-4 py-3 text-right">{labels.tableColAction ?? labels.openFocusReviewCta}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-xs">
                {filteredDecisions.map((item) => {
                  const isShortTieBreak = item.kind === "TIE_BREAK";
                  const resolvedChoice = resolvedTieBreaks[item.decisionId];
                  return (
                    <tr
                      key={item.decisionId}
                      data-testid={`cockpit-decision-card-${item.decisionId}`}
                      onClick={isShortTieBreak ? undefined : () => onOpenFocusWorkshop(item)}
                      className={
                        isShortTieBreak
                          ? "transition-colors hover:bg-[var(--color-surface-hover)]"
                          : "group cursor-pointer transition-colors hover:bg-[var(--color-surface-hover)]"
                      }
                    >
                      <td className="px-4 py-3">
                        <div className="font-semibold text-[var(--color-foreground)] transition-colors group-hover:text-[var(--color-primary-cobalt)]">
                          {item.title}
                        </div>
                        <div className="mt-0.5 line-clamp-1 text-[11px] text-[var(--color-muted-foreground)]">
                          {item.summary}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        <span className="inline-flex items-center gap-1.5 font-medium text-[var(--color-foreground)]">
                          <OrciaIcon name="workspaceFolder" size={13} className="shrink-0 text-[var(--color-primary-cobalt)]" />
                          <span>{item.workspaceName || "—"}</span>
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        <StatusBadge
                          label={isShortTieBreak ? labels.tieBreakInlineBadge : labels.heavyActionBadge}
                          tone={isShortTieBreak ? "amber" : "cobalt"}
                        />
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 font-mono text-[11px] text-[var(--color-muted-foreground)]">
                        {item.stepExecutionId}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right">
                        {isShortTieBreak ? (
                          <div
                            className="inline-flex flex-wrap items-center justify-end gap-1.5"
                            onClick={(e) => e.stopPropagation()}
                          >
                            {(item.options ?? []).map((opt, idx) => (
                              <button
                                key={opt}
                                type="button"
                                data-testid={`cockpit-tiebreak-option-${item.decisionId}-${idx}`}
                                onClick={() => onResolveTieBreakOption(item.decisionId, opt)}
                                className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                              >
                                {opt}
                              </button>
                            ))}
                            {resolvedChoice !== undefined && (
                              <span
                                data-testid={`cockpit-tiebreak-resolved-${item.decisionId}`}
                                className="text-xs font-semibold text-[var(--color-gate-pass)]"
                              >
                                {labels.tieBreakResolvedPrefix} {resolvedChoice}
                              </span>
                            )}
                          </div>
                        ) : (
                          <OrciaTooltip content={labels.inspectActionTooltip ?? labels.openFocusReviewCta}>
                            <button
                              type="button"
                              data-testid={`cockpit-open-focus-review-btn-${item.decisionId}`}
                              aria-label={`${labels.openFocusReviewCta} — ${item.title}`}
                              onClick={(e) => {
                                e.stopPropagation();
                                onOpenFocusWorkshop(item);
                              }}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)]"
                            >
                              <OrciaIcon name="eye" size={14} />
                            </button>
                          </OrciaTooltip>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
