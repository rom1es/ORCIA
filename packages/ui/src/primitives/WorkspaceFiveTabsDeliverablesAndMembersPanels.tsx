import React, { useEffect, useMemo, useState } from "react";
import { OrciaIcon } from "../components/icons";
import {
  buildDeliverableStatusTabs,
  computeDeliverableStatusCounts,
  DeliverablePreviewDialog,
  DeliverablesTable,
  type DeliverableStatusFilter,
  filterWorkspaceDeliverables,
} from "./DeliverablePreviewDialog";
import { OrciaTabStrip } from "./OrciaTabStrip";
import type {
  RebasedChunkItem,
  WorkspaceDeliverableItem,
  WorkspaceFiveTabsLabels,
} from "./WorkspaceFiveTabsAndExternalRebaseView";
import {
  sanitizeUiDestinationUri,
  sanitizeUiWorkspaceSlug,
} from "./WorkspaceFiveTabsPanels";

export interface DeliverablesTabPanelProps {
  readonly workspaceSlug: string;
  readonly defaultArtifactDestinationUri: string;
  readonly deliverables?: readonly WorkspaceDeliverableItem[];
  readonly rebasedChunks: readonly RebasedChunkItem[];
  readonly deliverablesTabSlot?: React.ReactNode;
  readonly labels: WorkspaceFiveTabsLabels;
  readonly layoutMode?: "embedded" | "integrated";
  readonly hideInlineTabs?: boolean;
  readonly statusFilter?: DeliverableStatusFilter;
  readonly onStatusFilterChange?: (next: DeliverableStatusFilter) => void;
  readonly searchQuery?: string;
  readonly onSearchChange?: (next: string) => void;
}

function formatDeliverablesCount(count: number, labels: WorkspaceFiveTabsLabels): string {
  if (count === 0) return labels.deliverablesFilteredCountZero ?? "0";
  const template =
    count === 1
      ? (labels.deliverablesFilteredCountSingular ?? "{count}")
      : (labels.deliverablesFilteredCountPlural ?? "{count}");
  return template.replace("{count}", String(count));
}

export const DeliverablesTabPanel: React.FC<DeliverablesTabPanelProps> = ({
  workspaceSlug,
  defaultArtifactDestinationUri,
  deliverables = [],
  rebasedChunks,
  deliverablesTabSlot,
  labels,
  layoutMode = "embedded",
  hideInlineTabs = false,
  statusFilter: controlledStatusFilter,
  onStatusFilterChange,
  searchQuery: controlledSearchQuery,
  onSearchChange,
}) => {
  const [internalStatusFilter, setInternalStatusFilter] =
    useState<DeliverableStatusFilter>("ALL");
  const [internalSearchQuery, setInternalSearchQuery] = useState("");
  const [selectedDeliverable, setSelectedDeliverable] =
    useState<WorkspaceDeliverableItem | null>(null);

  useEffect(() => {
    setSelectedDeliverable(null);
  }, [workspaceSlug]);

  const isIntegrated = layoutMode === "integrated";
  const activeStatusFilter = controlledStatusFilter ?? internalStatusFilter;
  const searchQuery = controlledSearchQuery ?? internalSearchQuery;
  const setStatusFilter = onStatusFilterChange ?? setInternalStatusFilter;
  const setSearchQuery = onSearchChange ?? setInternalSearchQuery;

  const safeUri = sanitizeUiDestinationUri(defaultArtifactDestinationUri, workspaceSlug);
  const statusCounts = useMemo(
    () => computeDeliverableStatusCounts(deliverables),
    [deliverables],
  );
  const statusTabs = useMemo(
    () => buildDeliverableStatusTabs(statusCounts, labels),
    [labels, statusCounts],
  );
  const filteredDeliverables = useMemo(
    () => filterWorkspaceDeliverables(deliverables, workspaceSlug, activeStatusFilter, searchQuery),
    [activeStatusFilter, deliverables, searchQuery, workspaceSlug],
  );

  const hasAnyDeliverables = deliverables.length > 0 || rebasedChunks.length > 0;
  const showToolbar = isIntegrated || deliverables.length > 0;
  const showInlineTabs = !hideInlineTabs && deliverables.length > 0;

  const destinationBanner = (
    <div
      data-testid="workspace-deliverables-destination"
      className="flex flex-wrap items-center gap-1.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] px-3 py-2 text-xs text-[var(--color-muted-foreground)]"
    >
      <OrciaIcon name="pack" size={14} />
      <span className="font-medium text-[var(--color-foreground)]">
        {labels.defaultDestinationTitle}
      </span>
      <code className="font-mono text-[11px]">{safeUri}</code>
    </div>
  );

  const searchToolbar = showToolbar ? (
    <div
      data-testid="deliverables-search-toolbar"
      className={
        isIntegrated
          ? "flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
          : "flex flex-wrap items-center justify-between gap-3"
      }
    >
      <div className="relative min-w-[220px] max-w-md flex-1">
        <span
          aria-hidden="true"
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
        >
          <OrciaIcon name="search" size={14} />
        </span>
        <input
          type="text"
          data-testid="deliverables-search-input"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder={labels.deliverablesSearchPlaceholder ?? ""}
          aria-label={labels.deliverablesSearchAriaLabel ?? labels.deliverablesSearchPlaceholder ?? ""}
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
        />
        {searchQuery.length > 0 ? (
          <button
            type="button"
            data-testid="deliverables-search-clear-btn"
            onClick={() => setSearchQuery("")}
            title={labels.deliverablesClearSearchAriaLabel}
            aria-label={labels.deliverablesClearSearchAriaLabel}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={14} />
          </button>
        ) : null}
      </div>

      <span
        data-testid="deliverables-filtered-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {formatDeliverablesCount(filteredDeliverables.length, labels)}
      </span>
    </div>
  ) : null;

  const deliverablesTable =
    deliverables.length > 0 ? (
      <div className="space-y-2">
        {!isIntegrated && labels.deliverablesCatalogTitle ? (
          <h4 className="text-xs font-semibold text-[var(--color-muted-foreground)]">
            {labels.deliverablesCatalogTitle}
          </h4>
        ) : null}
        <DeliverablesTable
          items={filteredDeliverables}
          workspaceSlug={workspaceSlug}
          labels={labels}
          onPreview={setSelectedDeliverable}
        />
      </div>
    ) : null;

  const rebaseSection =
    rebasedChunks.length > 0 ? (
      <div
        data-testid="workspace-external-rebase-section"
        className="space-y-1.5 border-t border-[var(--color-border)] pt-3"
      >
        <h4 className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted-foreground)]">
          {labels.externalRebaseTitle}
        </h4>
        <p className="text-xs text-[var(--color-muted-foreground)]">
          {labels.supersededMemlogNotice}
        </p>
        <ul className="space-y-1.5">
          {rebasedChunks.map((chunk) => (
            <li
              key={chunk.chunkKey}
              data-testid={`rebased-chunk-${chunk.chunkKey}`}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] px-3 py-2 text-xs"
            >
              <span className="font-medium text-[var(--color-foreground)]">
                {chunk.sectionTitle}
              </span>
              {chunk.status === "HUMAN_AMENDED_EXTERNAL" ? (
                <span
                  data-testid={`human-amended-badge-${chunk.chunkKey}`}
                  className="inline-flex items-center gap-1 rounded border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2 py-0.5 font-mono text-[11px] text-[var(--color-foreground)]"
                >
                  <OrciaIcon name="lock" size={12} />
                  <span>{labels.humanAmendedBadge}</span>
                </span>
              ) : null}
            </li>
          ))}
        </ul>
      </div>
    ) : null;

  const emptyState =
    !hasAnyDeliverables && !deliverablesTabSlot ? (
      <div
        data-testid="workspace-deliverables-empty-state"
        className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] px-6 py-10 text-center text-xs text-[var(--color-muted-foreground)]"
      >
        {labels.emptyDeliverablesText ?? labels.externalRebaseTitle}
      </div>
    ) : null;

  return (
    <div
      role={isIntegrated ? undefined : "tabpanel"}
      aria-labelledby={isIntegrated ? undefined : "workspace-tab-DELIVERABLES_ARTIFACTS"} // pragma: allowlist secret
      data-testid="workspace-deliverables-panel"
      className={
        isIntegrated
          ? "flex min-h-0 flex-1 flex-col"
          : "space-y-3 rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] p-3"
      }
    >
      {!isIntegrated ? (
        <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--orcia-text-secondary)]">
          {labels.tabDeliverablesArtifacts}
        </h3>
      ) : null}

      {showInlineTabs ? (
        <OrciaTabStrip<DeliverableStatusFilter>
          ariaLabel={labels.deliverablesStatusTabsAriaLabel ?? labels.tabDeliverablesArtifacts}
          variant="underline"
          activeTabId={activeStatusFilter}
          onSelectTab={setStatusFilter}
          testId="deliverables-status-tabs"
          testIdPrefix="deliverables-status-tab"
          tabs={statusTabs}
        />
      ) : null}

      {isIntegrated ? (
        <>
          {searchToolbar}
          <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
            <div className="mx-auto max-w-7xl space-y-4">
              {destinationBanner}
              {deliverablesTabSlot ?? null}
              {deliverablesTable}
              {rebaseSection}
              {emptyState}
            </div>
          </div>
        </>
      ) : (
        <>
          {destinationBanner}
          {searchToolbar}
          {deliverablesTabSlot ?? null}
          {deliverablesTable}
          {rebaseSection}
          {emptyState}
        </>
      )}

      <DeliverablePreviewDialog
        deliverable={selectedDeliverable}
        workspaceSlug={workspaceSlug}
        labels={labels}
        onClose={() => setSelectedDeliverable(null)}
      />
    </div>
  );
};

export interface MembersTeamTabPanelProps {
  readonly workspaceSlug: string;
  readonly workspaceName?: string;
  readonly ownerOrgUnitName?: string | null;
  readonly visibilityLabel?: string;
  readonly effectiveRoleLabel?: string;
  readonly labels: WorkspaceFiveTabsLabels;
  readonly membersTabSlot?: React.ReactNode;
}

export const MembersTeamTabPanel: React.FC<MembersTeamTabPanelProps> = ({
  workspaceSlug,
  workspaceName,
  ownerOrgUnitName,
  visibilityLabel,
  effectiveRoleLabel,
  labels,
  membersTabSlot,
}) => (
  <div
    role="tabpanel"
    aria-labelledby="workspace-tab-MEMBERS_TEAM"
    data-testid="workspace-members-panel"
    className="space-y-3 rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] p-3"
  >
    <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--orcia-text-secondary)]">
      {labels.tabMembersTeam}
    </h3>
    <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 text-xs">
      <div className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-primary)] p-2.5">
        <div className="text-[11px] text-[var(--orcia-text-secondary)]">
          {labels.teamBillingLabel ?? labels.tabMembersTeam}
        </div>
        <strong>
          {ownerOrgUnitName || workspaceName || sanitizeUiWorkspaceSlug(workspaceSlug, workspaceName)}
        </strong>
      </div>
      <div className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-primary)] p-2.5">
        <div className="text-[11px] text-[var(--orcia-text-secondary)]">
          {labels.visibilityLabel ?? "—"}
        </div>
        <strong>{visibilityLabel ?? "—"}</strong>
      </div>
      <div className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-primary)] p-2.5">
        <div className="text-[11px] text-[var(--orcia-text-secondary)]">
          {labels.roleLabel ?? "—"}
        </div>
        <strong>{effectiveRoleLabel ?? "—"}</strong>
      </div>
    </div>
    {labels.membersAccessHint && (
      <p className="text-xs text-[var(--orcia-text-secondary)]">{labels.membersAccessHint}</p>
    )}
    {membersTabSlot ?? null}
  </div>
);
