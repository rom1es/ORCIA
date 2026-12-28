import { OrciaIcon, StatusBadge } from "@orcia/ui";
import React, { useMemo, useState } from "react";
import type {
  EnterpriseConnectorItemResponse,
  WorkspaceDatasourceItemResponse,
} from "@orcia/api-client";
import { useI18n } from "../../../i18n";
import { resolveUnifiedSourceHealth } from "./sourceHealthHelpers";
import {
  filterWorkspaceDatasources,
  type SourcesNatureFilter,
  WorkspaceSourcesSearchToolbar,
} from "./WorkspaceSourcesHeaderAndToolbar";
import { WorkspaceSourcesMasterRow } from "./WorkspaceSourcesMasterRow";

export type { SourcesNatureFilter };

export interface WorkspaceSourcesMasterTableProps {
  readonly datasources: readonly WorkspaceDatasourceItemResponse[];
  readonly connectors: readonly EnterpriseConnectorItemResponse[];
  readonly isWorkspaceLead: boolean;
  readonly isReadOnlyObserver: boolean;
  readonly natureFilter?: SourcesNatureFilter;
  readonly onNatureFilterChange?: (nature: SourcesNatureFilter) => void;
  readonly searchQuery?: string;
  readonly onSearchQueryChange?: (value: string) => void;
  readonly hideInlineControls?: boolean;
  readonly onTriggerSync: (datasourceId: string) => Promise<void>;
  readonly onOpenAttachModal: () => void;
  readonly onEditDatasource: (datasource: WorkspaceDatasourceItemResponse) => void;
  readonly onDeleteDatasource: (datasourceId: string) => Promise<void>;
  readonly onToggleGitNexus: (
    datasource: WorkspaceDatasourceItemResponse,
    enabled: boolean,
  ) => Promise<void>;
  readonly onRenewReferent?: (datasourceId: string, currentReferent?: string) => void;
  readonly onReconcileStaleness?: () => Promise<void>;
}

export function WorkspaceSourcesMasterTable({
  datasources,
  connectors,
  isWorkspaceLead,
  isReadOnlyObserver,
  natureFilter: controlledNature,
  onNatureFilterChange,
  searchQuery: controlledSearch,
  onSearchQueryChange,
  hideInlineControls = false,
  onTriggerSync,
  onOpenAttachModal,
  onEditDatasource,
  onDeleteDatasource,
  onToggleGitNexus,
  onRenewReferent,
  onReconcileStaleness,
}: WorkspaceSourcesMasterTableProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.epic18Sources;
  const sourcesCopy = dictionary.featureWorkspaces.sources;
  const [internalNature, setInternalNature] = useState<SourcesNatureFilter>("ALL");
  const [internalSearch, setInternalSearch] = useState("");
  const [syncingDsId, setSyncingDsId] = useState<string | null>(null);
  const [isReconciling, setIsReconciling] = useState(false);

  const natureFilter = controlledNature ?? internalNature;
  const searchQuery = controlledSearch ?? internalSearch;
  const setNatureFilter = onNatureFilterChange ?? setInternalNature;
  const setSearchQuery = onSearchQueryChange ?? setInternalSearch;

  const connectorMap = useMemo(
    () => new Map(connectors.map((c) => [c.id, c.name])),
    [connectors],
  );
  const showFilterPills = datasources.length > 0 || natureFilter !== "ALL";
  const normalizedQuery = searchQuery.trim().toLowerCase();

  const filtered = useMemo(
    () => filterWorkspaceDatasources(datasources, connectorMap, copy, natureFilter, searchQuery),
    [datasources, connectorMap, copy, natureFilter, searchQuery],
  );

  const getNatureIcon = (nature: string) => {
    if (nature === "WORK_TRACKER") return <OrciaIcon name="target" size={14} />;
    if (nature === "SOURCE_CODE") return <OrciaIcon name="tools" size={14} />;
    if (nature === "RELATIONAL_SCHEMA") return <OrciaIcon name="dna" size={14} />;
    return <OrciaIcon name="books" size={14} />;
  };

  const getFreshnessBadge = (ds: WorkspaceDatasourceItemResponse) => {
    const unified = resolveUnifiedSourceHealth(ds, copy);
    const shortHash = ds.fingerprint_hash ? ` • ${ds.fingerprint_hash.slice(0, 8)}` : "";

    return (
      <div
        data-testid={`source-unified-health-badge-${ds.id}`}
        className="flex flex-col gap-0.5"
      >
        <StatusBadge label={`${unified.label}${shortHash}`} tone={unified.tone} monospace />
        {ds.last_sync_at_iso ? (
          <span className="text-[10px] tabular-nums text-[var(--color-muted-foreground)]">
            {new Date(ds.last_sync_at_iso).toLocaleString()}
          </span>
        ) : null}
      </div>
    );
  };

  const filterTabs = [
    { key: "ALL" as const, label: copy.filters.all },
    { key: "DOCUMENT_KB" as const, label: copy.filters.docKb },
    { key: "WORK_TRACKER" as const, label: copy.filters.tracker },
    { key: "SOURCE_CODE" as const, label: copy.filters.code },
    { key: "RELATIONAL_SCHEMA" as const, label: copy.filters.schema },
  ];

  const handleSyncRow = async (dsId: string) => {
    setSyncingDsId(dsId);
    try {
      await onTriggerSync(dsId);
    } finally {
      setSyncingDsId(null);
    }
  };

  return (
    <div data-testid="workspace-sources-master-table-root" className="flex flex-col gap-3">
      {!hideInlineControls ? (
        <>
          <div
            className={`flex flex-wrap items-center gap-2 ${showFilterPills ? "justify-between" : "justify-end"}`}
          >
            {showFilterPills ? (
              <div
                role="radiogroup"
                aria-label={copy.columns.nature}
                className="flex flex-wrap gap-1.5"
              >
                {filterTabs.map((item) => {
                  const active = natureFilter === item.key;
                  return (
                    <button
                      key={item.key}
                      type="button"
                      data-testid={`sources-filter-pill-${item.key.toLowerCase()}`}
                      onClick={() => setNatureFilter(item.key)}
                      className={`orcia-ds-btn orcia-ds-btn-secondary px-2.5 py-1 text-xs ${
                        active
                          ? "border-[var(--color-action-primary)] bg-[var(--color-action-primary-subtle)] font-bold text-[var(--color-action-primary)]"
                          : "font-medium"
                      }`}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>
            ) : null}

            <div className="flex items-center gap-2">
              {onReconcileStaleness ? (
                <button
                  type="button"
                  data-testid="workspace-sources-reconcile-btn"
                  disabled={isReadOnlyObserver || isReconciling}
                  onClick={async () => {
                    setIsReconciling(true);
                    try {
                      await onReconcileStaleness();
                    } finally {
                      setIsReconciling(false);
                    }
                  }}
                  className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm inline-flex items-center gap-1.5"
                >
                  <OrciaIcon
                    name="regenerate"
                    size={14}
                    className={isReconciling ? "animate-spin" : undefined}
                  />
                  <span>{isReconciling ? copy.actions.reconciling : copy.actions.reconcileBtn}</span>
                </button>
              ) : null}
              <button
                type="button"
                data-testid="open-attach-source-modal-btn"
                disabled={isReadOnlyObserver}
                onClick={onOpenAttachModal}
                className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm inline-flex items-center gap-1.5"
              >
                <OrciaIcon name="plus" size={14} />
                <span>{copy.actions.attachSourceBtn}</span>
              </button>
            </div>
          </div>

          {datasources.length > 0 ? (
            <WorkspaceSourcesSearchToolbar
              searchQuery={searchQuery}
              filteredCount={filtered.length}
              copy={copy}
              onSearchChange={setSearchQuery}
            />
          ) : null}
        </>
      ) : null}

      <div className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)]">
        {filtered.length === 0 ? (
          <div
            data-testid="workspace-sources-empty-state"
            className="px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
          >
            {datasources.length === 0 && natureFilter === "ALL" && !normalizedQuery
              ? sourcesCopy.emptyWorkspaceMessage
              : sourcesCopy.emptyFilterMessage}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table
              data-testid="workspace-sources-table"
              className="w-full border-collapse text-left"
            >
              <thead>
                <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                  <th scope="col" className="whitespace-nowrap px-4 py-3">
                    {copy.columns.nature}
                  </th>
                  <th scope="col" className="min-w-[220px] px-4 py-3">
                    {copy.columns.alias}
                  </th>
                  <th scope="col" className="whitespace-nowrap px-3 py-3">
                    {copy.columns.connector}
                  </th>
                  <th scope="col" className="whitespace-nowrap px-3 py-3">
                    {copy.columns.target}
                  </th>
                  <th scope="col" className="whitespace-nowrap px-3 py-3">
                    {copy.columns.mode}
                  </th>
                  <th scope="col" className="whitespace-nowrap px-3 py-3">
                    {copy.columns.freshness}
                  </th>
                  <th scope="col" className="whitespace-nowrap px-3 py-3">
                    {copy.columns.gitnexus}
                  </th>
                  <th scope="col" className="whitespace-nowrap px-4 py-3 text-right">
                    {copy.columns.actions}
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-xs">
                {filtered.map((ds) => (
                  <WorkspaceSourcesMasterRow
                    key={ds.id}
                    ds={ds}
                    connName={
                      ds.connector_id
                        ? connectorMap.get(ds.connector_id) || ds.connector_id.slice(0, 8)
                        : "—"
                    }
                    isWorkspaceLead={isWorkspaceLead}
                    isReadOnlyObserver={isReadOnlyObserver}
                    isSyncing={syncingDsId === ds.id}
                    copy={copy}
                    sourcesCopy={sourcesCopy}
                    getNatureIcon={getNatureIcon}
                    getFreshnessBadge={getFreshnessBadge}
                    onSync={handleSyncRow}
                    onEditDatasource={onEditDatasource}
                    onDeleteDatasource={onDeleteDatasource}
                    onToggleGitNexus={onToggleGitNexus}
                    {...(onRenewReferent ? { onRenewReferent } : {})}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
