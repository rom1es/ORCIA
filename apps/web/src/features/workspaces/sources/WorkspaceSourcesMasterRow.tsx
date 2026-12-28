import type { WorkspaceDatasourceItemResponse } from "@orcia/api-client";
import { OrciaIcon, OrciaSwitch, OrciaTooltip, StatusBadge } from "@orcia/ui";
import React from "react";
import { formatI18nTemplate } from "../../../i18n";
import type { Epic18SourcesLabels } from "../../../i18n/locales/workspace_sources_labels";
import type { FeatureWorkspacesDictionary } from "../../../i18n/locales/feature_workspaces_labels";
import { getLocalizedNatureLabel, resolveUnifiedSourceHealth } from "./sourceHealthHelpers";

export interface WorkspaceSourcesMasterRowProps {
  readonly ds: WorkspaceDatasourceItemResponse;
  readonly connName: string;
  readonly isWorkspaceLead: boolean;
  readonly isReadOnlyObserver: boolean;
  readonly isSyncing: boolean;
  readonly copy: Epic18SourcesLabels;
  readonly sourcesCopy: FeatureWorkspacesDictionary["sources"];
  readonly getNatureIcon: (nature: string) => React.ReactNode;
  readonly getFreshnessBadge: (ds: WorkspaceDatasourceItemResponse) => React.ReactNode;
  readonly onSync: (datasourceId: string) => Promise<void>;
  readonly onEditDatasource: (datasource: WorkspaceDatasourceItemResponse) => void;
  readonly onDeleteDatasource: (datasourceId: string) => Promise<void>;
  readonly onToggleGitNexus: (
    datasource: WorkspaceDatasourceItemResponse,
    enabled: boolean,
  ) => Promise<void>;
  readonly onRenewReferent?: (datasourceId: string, currentReferent?: string) => void;
}

export function WorkspaceSourcesMasterRow({
  ds,
  connName,
  isWorkspaceLead,
  isReadOnlyObserver,
  isSyncing,
  copy,
  sourcesCopy,
  getNatureIcon,
  getFreshnessBadge,
  onSync,
  onEditDatasource,
  onDeleteDatasource,
  onToggleGitNexus,
  onRenewReferent,
}: WorkspaceSourcesMasterRowProps): React.ReactElement {
  const isCode = ds.source_nature === "SOURCE_CODE";
  const dsExtra = ds as unknown as { sync_status?: string; referent_user_id?: string };
  const unifiedHealth = resolveUnifiedSourceHealth(ds, copy);
  const isSyncPaused = unifiedHealth.isPaused;
  const cgBadge = !ds.codegraph_enabled
    ? { label: copy.codegraph.disabledBadge, tone: "neutral" as const }
    : unifiedHealth.isPaused
      ? { label: copy.codegraph.pausedBadge, tone: "amber" as const }
      : unifiedHealth.isError
        ? { label: copy.codegraph.errorBadge, tone: "crimson" as const }
        : ds.codegraph_status === "READY"
          ? { label: copy.codegraph.readyBadge, tone: "emerald" as const }
          : ds.codegraph_status === "INDEXING"
            ? { label: copy.codegraph.indexingBadge, tone: "cobalt" as const }
            : { label: copy.codegraph.disabledBadge, tone: "neutral" as const };

  const syncAriaLabel = formatI18nTemplate(copy.actions.syncAriaTemplate, { alias: ds.alias });
  const editAriaLabel = formatI18nTemplate(copy.actions.editAriaTemplate, { alias: ds.alias });
  const deleteAriaLabel = formatI18nTemplate(copy.actions.deleteAriaTemplate, { alias: ds.alias });

  return (
    <tr
      data-testid={`workspace-detail-source-row-${ds.id}`}
      className="transition-colors hover:bg-[var(--color-surface-hover)]"
    >
      <td className="whitespace-nowrap px-4 py-3">
        <span className="inline-flex items-center gap-1.5 font-medium text-[var(--color-foreground)]">
          {getNatureIcon(ds.source_nature ?? "DOCUMENT_KB")}
          <span data-testid={`source-nature-label-${ds.id}`}>
            {getLocalizedNatureLabel(ds.source_nature, copy)}
          </span>
        </span>
      </td>
      <td className="px-4 py-3">
        <div className="flex flex-col">
          <strong className="text-[var(--color-foreground)]">{ds.alias}</strong>
          <span className="max-w-[260px] truncate font-mono text-[11px] text-[var(--color-muted-foreground)]">
            {ds.uri}
          </span>
          {isSyncPaused ? (
            <div className="mt-1.5 flex flex-wrap items-center gap-2">
              <span data-testid={`rag-sync-paused-badge-${ds.id}`}>
                <StatusBadge label={sourcesCopy.syncPausedBanner} tone="amber" />
              </span>
              {onRenewReferent ? (
                <button
                  type="button"
                  data-testid={`renew-referent-btn-${ds.id}`}
                  onClick={() => onRenewReferent(ds.id, dsExtra.referent_user_id || "")}
                  className="orcia-ds-btn orcia-ds-btn-secondary whitespace-nowrap px-2 py-0.5 text-[11px]"
                >
                  {sourcesCopy.renewReferentBtn}
                </button>
              ) : null}
            </div>
          ) : null}
        </div>
      </td>
      <td className="whitespace-nowrap px-3 py-3 text-[var(--color-muted-foreground)]">{connName}</td>
      <td className="whitespace-nowrap px-3 py-3 font-mono text-[11px] text-[var(--color-foreground)]">
        {ds.target_scope || ds.target_ref
          ? `${ds.target_scope ?? ""}${ds.target_ref ? ` (${ds.target_ref})` : ""}`
          : "—"}
      </td>
      <td className="whitespace-nowrap px-3 py-3">
        <StatusBadge
          label={ds.sync_mode === "WEBHOOK_PUSH" ? copy.syncModes.webhook : copy.syncModes.polling24h}
          tone={ds.sync_mode === "WEBHOOK_PUSH" ? "cobalt" : "neutral"}
        />
      </td>
      <td className="whitespace-nowrap px-3 py-3">{getFreshnessBadge(ds)}</td>
      <td className="whitespace-nowrap px-3 py-3">
        {isCode ? (
          <div
            data-testid={`gitnexus-governance-cell-${ds.id}`}
            className="flex items-center gap-2"
          >
            {!isWorkspaceLead ? (
              <OrciaTooltip content={copy.codegraph.leadRequiredTooltip}>
                <span>
                  <OrciaSwitch
                    checked={Boolean(ds.codegraph_enabled)}
                    disabled={true}
                    ariaLabel={copy.codegraph.switchLabel}
                    testId={`gitnexus-toggle-${ds.id}`}
                    onCheckedChange={() => {}}
                  />
                </span>
              </OrciaTooltip>
            ) : (
              <OrciaSwitch
                checked={Boolean(ds.codegraph_enabled)}
                disabled={isReadOnlyObserver}
                ariaLabel={copy.codegraph.switchLabel}
                testId={`gitnexus-toggle-${ds.id}`}
                onCheckedChange={(checked) => onToggleGitNexus(ds, checked)}
              />
            )}
            <div className="flex flex-col">
              <StatusBadge label={cgBadge.label} tone={cgBadge.tone} />
              {ds.codegraph_enabled ? (
                <span className="mt-0.5 text-[10px] text-[var(--color-muted-foreground)]">
                  {ds.codegraph_auth_mode === "WORKSPACE_LEAD_TOKEN"
                    ? copy.codegraph.leadTokenLabel
                    : copy.codegraph.serviceAccountLabel}
                </span>
              ) : null}
            </div>
          </div>
        ) : (
          <span className="text-[var(--color-muted-foreground)]">—</span>
        )}
      </td>
      <td className="whitespace-nowrap px-4 py-3 text-right">
        <div className="inline-flex items-center justify-end gap-1.5">
          <OrciaTooltip content={copy.actions.syncBtn}>
            <button
              type="button"
              data-testid={`sync-datasource-btn-${ds.id}`}
              disabled={isReadOnlyObserver || isSyncing}
              aria-label={syncAriaLabel}
              onClick={() => void onSync(ds.id)}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:cursor-not-allowed disabled:opacity-40"
            >
              <OrciaIcon
                name="regenerate"
                size={14}
                className={isSyncing ? "animate-spin" : undefined}
              />
            </button>
          </OrciaTooltip>
          <OrciaTooltip content={copy.actions.editSourceBtn}>
            <button
              type="button"
              data-testid={`edit-datasource-btn-${ds.id}`}
              disabled={isReadOnlyObserver}
              aria-label={editAriaLabel}
              onClick={() => onEditDatasource(ds)}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-muted)] hover:text-[var(--color-foreground)] disabled:cursor-not-allowed disabled:opacity-40"
            >
              <OrciaIcon name="pen" size={14} />
            </button>
          </OrciaTooltip>
          <OrciaTooltip content={copy.actions.deleteSourceBtn}>
            <button
              type="button"
              data-testid={`delete-datasource-btn-${ds.id}`}
              disabled={isReadOnlyObserver}
              aria-label={deleteAriaLabel}
              onClick={() => void onDeleteDatasource(ds.id)}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-transparent text-[var(--color-stale-crimson)] transition-colors hover:border-[var(--color-stale-crimson)]/30 hover:bg-[var(--color-stale-bg)] disabled:cursor-not-allowed disabled:opacity-35"
            >
              <OrciaIcon name="trash" size={14} />
            </button>
          </OrciaTooltip>
        </div>
      </td>
    </tr>
  );
}
