import React from "react";
import { OrciaIcon } from "../../components/icons";
import { OrciaDataCard } from "../OrciaDataCard";
import { StatusBadge } from "../StatusBadge";
import type {
  FinopsSpaceRowData,
  FinopsTeamRowData,
  FinopsTeamsSpacesLabels,
} from "./FinopsDashboardTypes";

export interface FinopsTeamsAndSpacesTabProps {
  readonly mode: "teams" | "spaces";
  readonly teams: readonly FinopsTeamRowData[];
  readonly spaces: readonly FinopsSpaceRowData[];
  readonly labels: FinopsTeamsSpacesLabels;
}

const DEFAULT_BURN_WARNING_THRESHOLD_PCT = 80;

function formatEur(val: number): string {
  const safeVal = Number.isFinite(val) ? val : 0;
  const isMicro = Math.abs(safeVal) > 0 && Math.abs(safeVal) < 0.01;
  return `${safeVal.toFixed(isMicro ? 3 : 2).replace(".", ",")} €`;
}

function resolveBurnMetrics(
  spendEur: number,
  budgetEur: number | null,
  warningThresholdPct?: number,
): {
  readonly hasBudget: boolean;
  readonly rawPct: number;
  readonly barWidthPct: number;
  readonly isWarning: boolean;
} {
  const threshold = warningThresholdPct ?? DEFAULT_BURN_WARNING_THRESHOLD_PCT;
  const hasBudget = budgetEur !== null && Number.isFinite(budgetEur) && budgetEur > 0;
  if (!hasBudget) {
    return { hasBudget: false, rawPct: 0, barWidthPct: 0, isWarning: false };
  }
  const safeSpend = Number.isFinite(spendEur) ? Math.max(0, spendEur) : 0;
  const rawPct = Math.round((safeSpend / budgetEur) * 100);
  const barWidthPct = Math.min(100, Math.max(0, rawPct));
  return {
    hasBudget: true,
    rawPct,
    barWidthPct,
    isWarning: rawPct >= threshold,
  };
}

function BurnProgressBar({
  testId,
  spendEur,
  budgetEur,
  warningThresholdPct,
}: {
  readonly testId: string;
  readonly spendEur: number;
  readonly budgetEur: number | null;
  readonly warningThresholdPct?: number;
}): React.ReactElement {
  const metrics = resolveBurnMetrics(spendEur, budgetEur, warningThresholdPct);
  const tone = !metrics.hasBudget ? "neutral" : metrics.isWarning ? "amber" : "cobalt";
  const barColorClass = !metrics.hasBudget
    ? "bg-[var(--color-surface-muted)]"
    : metrics.isWarning
      ? "bg-[var(--color-arbitration-amber)]"
      : "bg-[var(--color-primary-cobalt)]";

  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--color-surface-muted)]">
      <div
        data-testid={testId}
        data-tone={tone}
        data-burn-pct={metrics.hasBudget ? String(metrics.rawPct) : "none"}
        className={`h-full rounded-full transition-all ${barColorClass}`}
        style={{ width: `${metrics.barWidthPct}%` }}
      />
    </div>
  );
}

export interface FinopsSearchToolbarProps {
  readonly searchQuery: string;
  readonly onChangeSearchQuery: (value: string) => void;
  readonly placeholder: string;
  readonly clearSearchAriaLabel: string;
  readonly rowsCount: number;
  readonly rowsDisplayedSingular: string;
  readonly rowsDisplayedPlural: string;
}

export function FinopsSearchToolbar({
  searchQuery,
  onChangeSearchQuery,
  placeholder,
  clearSearchAriaLabel,
  rowsCount,
  rowsDisplayedSingular,
  rowsDisplayedPlural,
}: FinopsSearchToolbarProps): React.ReactElement {
  return (
    <div
      data-testid="finops-search-toolbar"
      className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
    >
      <div className="relative min-w-[220px] max-w-md flex-1">
        <OrciaIcon
          name="search"
          size={14}
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
        />
        <input
          type="text"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          data-testid="finops-search-input"
          aria-label={placeholder}
          value={searchQuery}
          onChange={(e) => onChangeSearchQuery(e.target.value)}
          placeholder={placeholder}
          className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
        />
        {searchQuery.length > 0 ? (
          <button
            type="button"
            data-testid="finops-search-clear-btn"
            onClick={() => onChangeSearchQuery("")}
            title={clearSearchAriaLabel}
            aria-label={clearSearchAriaLabel}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={14} />
          </button>
        ) : null}
      </div>
      <span
        data-testid="finops-results-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {rowsCount} {rowsCount > 1 ? rowsDisplayedPlural : rowsDisplayedSingular}
      </span>
    </div>
  );
}

export function FinopsTeamsAndSpacesTab({
  mode,
  teams,
  spaces,
  labels,
}: FinopsTeamsAndSpacesTabProps): React.ReactElement {
  if (mode === "spaces") {
    return (
      <OrciaDataCard testId="finops-spaces-card" className="overflow-hidden">
        <div data-testid="finops-spaces-tab" className="overflow-x-auto">
          {spaces.length === 0 ? (
            <div
              data-testid="finops-spaces-empty"
              className="px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
            >
              {labels.spacesEmptyState}
            </div>
          ) : (
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                  <th className="px-4 py-3">{labels.spaceCol}</th>
                  <th className="px-4 py-3">{labels.billingTeamCol}</th>
                  <th className="min-w-[180px] px-4 py-3">{labels.consumptionCol}</th>
                  <th className="whitespace-nowrap px-3 py-3 text-right">{labels.sourcesCol}</th>
                  <th className="whitespace-nowrap px-3 py-3 text-right">{labels.ceilingCol}</th>
                  <th className="whitespace-nowrap px-3 py-3 text-right">{labels.estimatedCostCol}</th>
                  <th className="whitespace-nowrap px-4 py-3 text-right">{labels.rateCol}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-xs">
                {spaces.map((sp) => {
                  const metrics = resolveBurnMetrics(
                    sp.monthlySpendEur,
                    sp.monthlyBudgetEur,
                    sp.warningThresholdPct,
                  );
                  return (
                    <tr
                      key={sp.workspaceId}
                      data-testid={`finops-space-row-${sp.workspaceId}`}
                      className="transition-colors hover:bg-[var(--color-surface-hover)]"
                    >
                      <td className="px-4 py-3 font-semibold text-[var(--color-foreground)]">
                        <div className="flex items-center gap-2">
                          <OrciaIcon
                            name="spaces"
                            size={14}
                            className="shrink-0 text-[var(--color-muted-foreground)]"
                          />
                          <span>{sp.name}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-[var(--color-muted-foreground)]">
                        {sp.billingTeamName || "—"}
                      </td>
                      <td className="px-4 py-3">
                        <BurnProgressBar
                          testId={`finops-space-burn-bar-${sp.workspaceId}`}
                          spendEur={sp.monthlySpendEur}
                          budgetEur={sp.monthlyBudgetEur}
                          warningThresholdPct={sp.warningThresholdPct}
                        />
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums text-[var(--color-muted-foreground)]">
                        {typeof sp.datasourcesCount === "number" ? sp.datasourcesCount : "—"}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums text-[var(--color-muted-foreground)]">
                        {metrics.hasBudget && sp.monthlyBudgetEur !== null
                          ? formatEur(sp.monthlyBudgetEur)
                          : "—"}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right font-semibold tabular-nums text-[var(--color-foreground)]">
                        {formatEur(sp.monthlySpendEur)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right">
                        <StatusBadge
                          testId={`finops-space-burn-badge-${sp.workspaceId}`}
                          label={metrics.hasBudget ? `${metrics.rawPct} %` : labels.noBudgetLabel}
                          tone={
                            !metrics.hasBudget
                              ? "neutral"
                              : metrics.isWarning
                                ? "amber"
                                : "cobalt"
                          }
                          monospace={metrics.hasBudget}
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </OrciaDataCard>
    );
  }

  return (
    <OrciaDataCard testId="finops-teams-card" className="overflow-hidden">
      <div data-testid="finops-teams-tab" className="overflow-x-auto">
        {teams.length === 0 ? (
          <div
            data-testid="finops-teams-empty"
            className="px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
          >
            {labels.teamsEmptyState}
          </div>
        ) : (
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                <th className="px-4 py-3">{labels.teamCol}</th>
                <th className="min-w-[220px] px-4 py-3">{labels.consumptionCol}</th>
                <th className="whitespace-nowrap px-3 py-3 text-right">{labels.spendCol}</th>
                <th className="whitespace-nowrap px-3 py-3 text-right">{labels.ceilingCol}</th>
                <th className="whitespace-nowrap px-4 py-3 text-right">{labels.rateCol}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)] text-xs">
              {teams.map((team) => {
                const metrics = resolveBurnMetrics(
                  team.monthlySpendEur,
                  team.monthlyBudgetEur,
                  team.warningThresholdPct,
                );
                return (
                  <tr
                    key={team.id}
                    data-testid={`finops-team-row-${team.id}`}
                    className="transition-colors hover:bg-[var(--color-surface-hover)]"
                  >
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2 font-semibold text-[var(--color-foreground)]">
                        <OrciaIcon
                          name="team"
                          size={14}
                          className="shrink-0 text-[var(--color-muted-foreground)]"
                        />
                        <span>{team.name}</span>
                      </div>
                      {team.leadName ? (
                        <div className="mt-0.5 pl-5 text-[11px] text-[var(--color-muted-foreground)]">
                          {labels.leadPrefix} {team.leadName}
                        </div>
                      ) : null}
                    </td>
                    <td className="px-4 py-3">
                      <BurnProgressBar
                        testId={`finops-team-burn-bar-${team.id}`}
                        spendEur={team.monthlySpendEur}
                        budgetEur={team.monthlyBudgetEur}
                        warningThresholdPct={team.warningThresholdPct}
                      />
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 text-right font-semibold tabular-nums text-[var(--color-foreground)]">
                      {formatEur(team.monthlySpendEur)}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums text-[var(--color-muted-foreground)]">
                      {metrics.hasBudget && team.monthlyBudgetEur !== null
                        ? formatEur(team.monthlyBudgetEur)
                        : "—"}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <StatusBadge
                        testId={`finops-team-burn-badge-${team.id}`}
                        label={metrics.hasBudget ? `${metrics.rawPct} %` : labels.noBudgetLabel}
                        tone={
                          !metrics.hasBudget
                            ? "neutral"
                            : metrics.isWarning
                              ? "amber"
                              : "cobalt"
                        }
                        monospace={metrics.hasBudget}
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </OrciaDataCard>
  );
}
