import type { WorkspaceDatasourceItemResponse } from "@orcia/api-client";
import {
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  type OrciaTabStripItem,
} from "@orcia/ui";
import React from "react";
import { formatI18nTemplate } from "../../../i18n";
import type { Epic18SourcesLabels } from "../../../i18n/locales/workspace_sources_labels";
import { getLocalizedNatureLabel } from "./sourceHealthHelpers";

export type SourcesNatureFilter =
  | "ALL"
  | "DOCUMENT_KB"
  | "WORK_TRACKER"
  | "SOURCE_CODE"
  | "RELATIONAL_SCHEMA";

export function computeSourceNatureCounts(
  datasources: readonly WorkspaceDatasourceItemResponse[],
): Record<SourcesNatureFilter, number> {
  const counts: Record<SourcesNatureFilter, number> = {
    ALL: datasources.length,
    DOCUMENT_KB: 0,
    WORK_TRACKER: 0,
    SOURCE_CODE: 0,
    RELATIONAL_SCHEMA: 0,
  };
  for (const ds of datasources) {
    const nature = ds.source_nature as SourcesNatureFilter | undefined;
    if (nature && nature !== "ALL" && nature in counts) {
      counts[nature] += 1;
    }
  }
  return counts;
}

export function filterWorkspaceDatasources(
  datasources: readonly WorkspaceDatasourceItemResponse[],
  connectorMap: ReadonlyMap<string, string>,
  copy: Epic18SourcesLabels,
  natureFilter: SourcesNatureFilter,
  searchQuery: string,
): WorkspaceDatasourceItemResponse[] {
  const normalizedQuery = searchQuery.trim().toLowerCase();
  return datasources.filter((ds) => {
    if (natureFilter !== "ALL" && ds.source_nature !== natureFilter) return false;
    if (!normalizedQuery) return true;
    const connName = ds.connector_id ? connectorMap.get(ds.connector_id) ?? ds.connector_id : "";
    const natureLabel = getLocalizedNatureLabel(ds.source_nature, copy);
    const haystack = [
      ds.alias,
      ds.uri,
      ds.source_nature ?? "",
      natureLabel,
      connName,
      ds.target_scope ?? "",
      ds.target_ref ?? "",
      ds.sync_mode ?? "",
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(normalizedQuery);
  });
}

export function buildSourceNatureTabs(
  copy: Epic18SourcesLabels,
  counts: Record<SourcesNatureFilter, number>,
): readonly OrciaTabStripItem<SourcesNatureFilter>[] {
  return [
    {
      key: "ALL",
      label: copy.filters.all,
      icon: "books",
      count: counts.ALL,
      testId: "sources-filter-pill-all",
      countTestId: "sources-filter-count-all",
    },
    {
      key: "DOCUMENT_KB",
      label: copy.filters.docKb,
      icon: "book",
      count: counts.DOCUMENT_KB,
      testId: "sources-filter-pill-document_kb",
      countTestId: "sources-filter-count-document_kb",
    },
    {
      key: "WORK_TRACKER",
      label: copy.filters.tracker,
      icon: "target",
      count: counts.WORK_TRACKER,
      testId: "sources-filter-pill-work_tracker",
      countTestId: "sources-filter-count-work_tracker",
    },
    {
      key: "SOURCE_CODE",
      label: copy.filters.code,
      icon: "tools",
      count: counts.SOURCE_CODE,
      testId: "sources-filter-pill-source_code",
      countTestId: "sources-filter-count-source_code",
    },
    {
      key: "RELATIONAL_SCHEMA",
      label: copy.filters.schema,
      icon: "dna",
      count: counts.RELATIONAL_SCHEMA,
      testId: "sources-filter-pill-relational_schema",
      countTestId: "sources-filter-count-relational_schema",
    },
  ];
}

export interface WorkspaceSourcesIntegratedHeaderProps {
  readonly title: string;
  readonly subtitle?: string;
  readonly testId: string;
  readonly alertSlot?: React.ReactNode;
  readonly copy: Epic18SourcesLabels;
  readonly natureFilter: SourcesNatureFilter;
  readonly counts: Record<SourcesNatureFilter, number>;
  readonly showNatureTabs: boolean;
  readonly isReadOnlyObserver: boolean;
  readonly isReconciling: boolean;
  readonly onSelectNature: (nature: SourcesNatureFilter) => void;
  readonly onReconcileStaleness?: () => void;
  readonly onOpenAttachModal: () => void;
}

export function WorkspaceSourcesIntegratedHeader({
  title,
  subtitle,
  testId,
  alertSlot,
  copy,
  natureFilter,
  counts,
  showNatureTabs,
  isReadOnlyObserver,
  isReconciling,
  onSelectNature,
  onReconcileStaleness,
  onOpenAttachModal,
}: WorkspaceSourcesIntegratedHeaderProps): React.ReactElement {
  const tabs = showNatureTabs ? (
    <OrciaTabStrip<SourcesNatureFilter>
      ariaLabel={copy.filters.natureAriaLabel}
      variant="underline"
      testId="sources-nature-tabs"
      activeTabId={natureFilter}
      onSelectTab={onSelectNature}
      tabs={buildSourceNatureTabs(copy, counts)}
    />
  ) : undefined;

  return (
    <OrciaIntegratedPageHeader
      testId={testId}
      icon="books"
      title={title}
      subtitle={subtitle}
      alertSlot={alertSlot}
      secondaryActions={
        onReconcileStaleness ? (
          <button
            type="button"
            data-testid="workspace-sources-reconcile-btn"
            disabled={isReadOnlyObserver || isReconciling}
            onClick={onReconcileStaleness}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm inline-flex items-center gap-1.5 whitespace-nowrap"
          >
            <OrciaIcon
              name="regenerate"
              size={14}
              className={isReconciling ? "animate-spin" : undefined}
            />
            <span>{isReconciling ? copy.actions.reconciling : copy.actions.reconcileBtn}</span>
          </button>
        ) : undefined
      }
      primaryAction={
        <button
          type="button"
          data-testid="open-attach-source-modal-btn"
          disabled={isReadOnlyObserver}
          onClick={onOpenAttachModal}
          className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm inline-flex items-center gap-1.5 whitespace-nowrap"
        >
          <OrciaIcon name="plus" size={14} />
          <span>{copy.actions.attachSourceBtn}</span>
        </button>
      }
      tabs={tabs}
    />
  );
}

export interface WorkspaceSourcesSearchToolbarProps {
  readonly searchQuery: string;
  readonly filteredCount: number;
  readonly copy: Epic18SourcesLabels;
  readonly integrated?: boolean;
  readonly onSearchChange: (value: string) => void;
}

export function WorkspaceSourcesSearchToolbar({
  searchQuery,
  filteredCount,
  copy,
  integrated = false,
  onSearchChange,
}: WorkspaceSourcesSearchToolbarProps): React.ReactElement {
  const countLabel =
    filteredCount === 0
      ? copy.filters.filteredCountZero
      : formatI18nTemplate(
          filteredCount === 1
            ? copy.filters.filteredCountSingular
            : copy.filters.filteredCountPlural,
          { count: filteredCount },
        );

  return (
    <div
      data-testid="sources-search-toolbar"
      className={
        integrated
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
          data-testid="sources-search-input"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder={copy.filters.searchPlaceholder}
          aria-label={copy.filters.searchAriaLabel}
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
            data-testid="sources-search-clear-btn"
            onClick={() => onSearchChange("")}
            title={copy.filters.clearSearchAriaLabel}
            aria-label={copy.filters.clearSearchAriaLabel}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={14} />
          </button>
        ) : null}
      </div>

      <span
        data-testid="sources-filtered-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {countLabel}
      </span>
    </div>
  );
}

export interface WorkspaceSourcesIntegratedShellProps
  extends WorkspaceSourcesIntegratedHeaderProps {
  readonly searchQuery: string;
  readonly filteredCount: number;
  readonly onSearchChange: (value: string) => void;
  readonly children: React.ReactNode;
}

export function WorkspaceSourcesIntegratedShell({
  searchQuery,
  filteredCount,
  onSearchChange,
  children,
  ...headerProps
}: WorkspaceSourcesIntegratedShellProps): React.ReactElement {
  return (
    <div
      data-testid="workspace-detail-sources-content"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <WorkspaceSourcesIntegratedHeader {...headerProps} />
      <WorkspaceSourcesSearchToolbar
        searchQuery={searchQuery}
        filteredCount={filteredCount}
        copy={headerProps.copy}
        integrated
        onSearchChange={onSearchChange}
      />
      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto flex max-w-7xl flex-col gap-4">{children}</div>
      </div>
    </div>
  );
}

export function WorkspaceSourcesFeedbackBanners({
  errorBanner,
  feedbackBanner,
}: {
  readonly errorBanner: string | null;
  readonly feedbackBanner: string | null;
}): React.ReactElement | null {
  if (!errorBanner && !feedbackBanner) return null;
  return (
    <>
      {errorBanner ? (
        <div
          role="alert"
          data-testid="sources-error-alert"
          className="rounded-lg border border-status-danger/40 bg-status-danger/10 px-3 py-2 text-xs text-status-danger"
        >
          {errorBanner}
        </div>
      ) : null}
      {feedbackBanner ? (
        <div
          data-testid="sources-feedback-banner"
          className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] px-3 py-2 text-xs"
        >
          {feedbackBanner}
        </div>
      ) : null}
    </>
  );
}

export function computeSourcesHeaderStats(
  datasources: readonly WorkspaceDatasourceItemResponse[],
  connectors: readonly { readonly id: string; readonly name: string }[],
  copy: Epic18SourcesLabels,
  natureFilter: SourcesNatureFilter,
  searchQuery: string,
): {
  readonly counts: Record<SourcesNatureFilter, number>;
  readonly filteredCount: number;
} {
  const counts = computeSourceNatureCounts(datasources);
  const connectorMap = new Map(connectors.map((c) => [c.id, c.name]));
  const filteredCount = filterWorkspaceDatasources(
    datasources,
    connectorMap,
    copy,
    natureFilter,
    searchQuery,
  ).length;
  return { counts, filteredCount };
}

const SOURCE_LEAD_ROLES = new Set(["TEAM_LEAD", "BU_LEAD", "PLATFORM_ADMIN", "SECOPS"]);

export function resolveWorkspaceSourcesAccess(params: {
  readonly accessMode?: string | null;
  readonly effectiveRole?: string | null;
  readonly sessionRoles: readonly string[];
  readonly sessionActiveHat?: string | null;
  readonly sessionReadOnlyObserver: boolean;
}): { readonly isWorkspaceLead: boolean; readonly isReadOnlyObserver: boolean } {
  const normalizedRoles = params.sessionRoles.map((r) => String(r).toUpperCase());
  const effectiveRole =
    params.effectiveRole ||
    (params.sessionActiveHat ? String(params.sessionActiveHat).toUpperCase() : "") ||
    normalizedRoles[0] ||
    "CONTRIBUTOR";
  return {
    isWorkspaceLead:
      SOURCE_LEAD_ROLES.has(effectiveRole) ||
      (!params.effectiveRole && normalizedRoles.some((r) => SOURCE_LEAD_ROLES.has(r))),
    isReadOnlyObserver:
      params.accessMode === "READ_ONLY_OBSERVER" ||
      params.sessionReadOnlyObserver ||
      effectiveRole === "OBSERVER" ||
      effectiveRole === "READ_ONLY_OBSERVER",
  };
}
