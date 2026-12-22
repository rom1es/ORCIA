import {
  ActivityLogExplorerView,
  FinopsGovernanceDashboardView,
  type FinopsSpaceRowData,
  type FinopsTeamRowData,
  type UiActivityLogEventItem,
  type UiActivityScopeFilterOption,
} from "@orcia/ui";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ACTIVITY_FR_LABELS } from "../i18n/locales/activity_labels";
import { FINOPS_FR_LABELS } from "../i18n/locales/finops_labels_fr";

const SAMPLE_TEAMS: readonly FinopsTeamRowData[] = [
  {
    id: "team-safe",
    name: "Équipe Plateforme",
    level: "TEAM",
    leadName: "Alice Martin",
    monthlySpendEur: 790,
    monthlyBudgetEur: 1000,
    warningThresholdPct: 80,
    spacesCount: 2,
  },
  {
    id: "team-amber",
    name: "Équipe IAM & Sécurité",
    level: "TEAM",
    leadName: "Karim Benali",
    monthlySpendEur: 850,
    monthlyBudgetEur: 1000,
    warningThresholdPct: 80,
    spacesCount: 1,
  },
  {
    id: "team-unbudgeted",
    name: "Équipe Exploration",
    level: "TEAM",
    leadName: null,
    monthlySpendEur: 120,
    monthlyBudgetEur: null,
    spacesCount: 1,
  },
];

const SAMPLE_SPACES: readonly FinopsSpaceRowData[] = [
  {
    workspaceId: "ws-portal",
    name: "Portail Client",
    billingTeamName: "Équipe Plateforme",
    datasourcesCount: 4,
    monthlySpendEur: 320,
    monthlyBudgetEur: 500,
    warningThresholdPct: 80,
  },
  {
    workspaceId: "ws-iam",
    name: "Socle IAM",
    billingTeamName: "Équipe IAM & Sécurité",
    datasourcesCount: 2,
    monthlySpendEur: 900,
    monthlyBudgetEur: 1000,
    warningThresholdPct: 80,
  },
];

const SAMPLE_EVENTS: readonly UiActivityLogEventItem[] = [
  {
    id: "evt-run-1",
    timestampIso: "2026-12-22T10:00:00.000Z",
    formattedTimestamp: "22/12/2026 11:00:00",
    eventType: "WorkflowCompleted",
    eventTypeLabel: "Exécution terminée",
    summary: "Audit trimestriel finalisé",
    actorName: "Romain Admin",
    actorEmail: "romain@orcia.fr",
    scopeId: "ws-portal",
    scopePath: "GLOBAL/team-safe/ws-portal",
    scopeLabel: "Portail Client",
    badgeTone: "emerald",
    runId: "run-01933e7e-aaaa-bbbb",
  },
];

const SAMPLE_SCOPES: readonly UiActivityScopeFilterOption[] = [
  {
    id: "scope-global",
    label: "Plateforme entière",
    scopePath: "GLOBAL",
    level: "GLOBAL",
  },
];

describe("S4.4 — FinOps Teams/Spaces Burn Bars & Activity Dense Audit Table", () => {
  afterEach(() => {
    cleanup();
  });

  it("renders cobalt burn bar at 79%, amber burn bar at 85%, and neutral when unbudgeted, with search filtering and modals intact", () => {
    const onSaveBudget = vi.fn();
    render(
      <FinopsGovernanceDashboardView
        scopeType="GLOBAL"
        totalRuns={12}
        totalCostEur={1760}
        verifiedInternalCostEur={1400}
        reportedExternalCostEur={360}
        totalLlmTokens={420_000}
        internalTokens={320_000}
        remoteTokens={100_000}
        totalExternalCalls={18}
        processes={[]}
        tiers={[]}
        teams={SAMPLE_TEAMS}
        spaces={SAMPLE_SPACES}
        labels={FINOPS_FR_LABELS.finops}
        onSaveBudget={onSaveBudget}
      />,
    );

    const header = screen.getByTestId("finops-page");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(header.className).toContain("orcia-ds-page-header");
    expect(screen.getByTestId("finops-kpi-strip")).toBeDefined();
    expect(screen.getByTestId("finops-search-toolbar")).toBeDefined();

    // Switch to the Teams tab
    fireEvent.click(screen.getByTestId("finops-tab-teams"));
    expect(screen.getByTestId("finops-teams-tab")).toBeDefined();

    const safeBar = screen.getByTestId("finops-team-burn-bar-team-safe");
    expect(safeBar.getAttribute("data-tone")).toBe("cobalt");
    expect(safeBar.getAttribute("data-burn-pct")).toBe("79");
    expect(safeBar.className).toContain("bg-[var(--color-primary-cobalt)]");
    expect(screen.getByTestId("finops-team-burn-badge-team-safe").getAttribute("data-tone")).toBe("cobalt");

    const amberBar = screen.getByTestId("finops-team-burn-bar-team-amber");
    expect(amberBar.getAttribute("data-tone")).toBe("amber");
    expect(amberBar.getAttribute("data-burn-pct")).toBe("85");
    expect(amberBar.className).toContain("bg-[var(--color-arbitration-amber)]");
    expect(screen.getByTestId("finops-team-burn-badge-team-amber").getAttribute("data-tone")).toBe("amber");

    const unbudgetedBar = screen.getByTestId("finops-team-burn-bar-team-unbudgeted");
    expect(unbudgetedBar.getAttribute("data-tone")).toBe("neutral");
    expect(screen.getByTestId("finops-team-burn-badge-team-unbudgeted").textContent).toBe("Non défini");

    // Search filters teams and clears cleanly
    const searchInput = screen.getByTestId("finops-search-input") as HTMLInputElement;
    fireEvent.change(searchInput, { target: { value: "Karim" } });
    expect(screen.queryByTestId("finops-team-row-team-safe")).toBeNull();
    expect(screen.getByTestId("finops-team-row-team-amber")).toBeDefined();
    expect(screen.getByTestId("finops-results-count").textContent).toContain("1 ligne affichée");

    fireEvent.click(screen.getByTestId("finops-search-clear-btn"));
    expect(screen.getByTestId("finops-team-row-team-safe")).toBeDefined();

    // Switch to the Spaces tab and verify search resets with space burn bars
    fireEvent.change(searchInput, { target: { value: "IAM" } });
    fireEvent.click(screen.getByTestId("finops-tab-spaces"));
    expect((screen.getByTestId("finops-search-input") as HTMLInputElement).value).toBe("");
    expect(screen.getByTestId("finops-space-burn-bar-ws-portal").getAttribute("data-tone")).toBe("cobalt");
    expect(screen.getByTestId("finops-space-burn-bar-ws-iam").getAttribute("data-tone")).toBe("amber");

    // Budget policy modal remains wired
    fireEvent.click(screen.getByTestId("finops-configure-budget-btn"));
    expect(screen.getByTestId("finops-budget-modal")).toBeDefined();
  });

  it("renders /activity with integrated header, attached filter strip, dense table, and wired provenance export icon buttons", () => {
    const onSelectRunId = vi.fn();
    const onInspectProvenance = vi.fn();
    const onExportProvenance = vi.fn();

    render(
      <ActivityLogExplorerView
        events={SAMPLE_EVENTS}
        scopeOptions={SAMPLE_SCOPES}
        activeObservationScopeId="scope-global"
        activeObservationScopeLabel="Plateforme entière"
        labels={ACTIVITY_FR_LABELS.activity.explorer}
        provenanceLabels={ACTIVITY_FR_LABELS.activity.provenanceExport}
        selectedRunId="run-01933e7e-aaaa-bbbb"
        onSelectRunId={onSelectRunId}
        onInspectProvenance={onInspectProvenance}
        onExportProvenance={onExportProvenance}
      />,
    );

    const header = screen.getByTestId("activity-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("activity-filters-card")).toBeDefined();

    const table = screen.getByTestId("activity-log-table");
    expect(table.tagName.toLowerCase()).toBe("table");
    expect(screen.getByTestId("audit-event-row-evt-run-1").tagName.toLowerCase()).toBe("tr");

    // Row-level icon buttons invoke provenance inspection and JSON/MD export
    fireEvent.click(screen.getByTestId("activity-row-inspect-btn-evt-run-1"));
    expect(onInspectProvenance).toHaveBeenCalledWith("run-01933e7e-aaaa-bbbb");

    fireEvent.click(screen.getByTestId("activity-row-export-json-btn-evt-run-1"));
    expect(onExportProvenance).toHaveBeenCalledWith("run-01933e7e-aaaa-bbbb", "json");

    fireEvent.click(screen.getByTestId("activity-row-export-md-btn-evt-run-1"));
    expect(onExportProvenance).toHaveBeenCalledWith("run-01933e7e-aaaa-bbbb", "md");

    // Export bar remains wired
    expect(screen.getByTestId("activity-provenance-export-bar")).toBeDefined();
    fireEvent.click(screen.getByTestId("activity-export-json-btn"));
    expect(onExportProvenance).toHaveBeenCalledTimes(3);
  });
});
