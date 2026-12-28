import React from "react";
import { OrciaIcon } from "../components/icons";
import type { UiWorkspacePackItem, WorkspacePacksPanelLabels } from "./PackUiTypes";
import { StatusBadge } from "./StatusBadge";

export interface WorkspacePacksTableProps {
  readonly packs: readonly UiWorkspacePackItem[];
  readonly activePacks: readonly UiWorkspacePackItem[];
  readonly canManage: boolean;
  readonly readOnlyObserver: boolean;
  readonly busySlug: string | null;
  readonly labels: WorkspacePacksPanelLabels;
  readonly onToggleActivate: (pack: UiWorkspacePackItem) => void;
  readonly onMovePriority: (packSlug: string, direction: "up" | "down") => void;
  readonly onOpenSlotDrawer: (pack: UiWorkspacePackItem) => void;
  readonly onNavigateToSources?: () => void;
}

export function WorkspacePacksTable({
  packs,
  activePacks,
  canManage,
  readOnlyObserver,
  busySlug,
  labels,
  onToggleActivate,
  onMovePriority,
  onOpenSlotDrawer,
  onNavigateToSources,
}: WorkspacePacksTableProps): React.ReactElement {
  const activeCount = activePacks.length;

  return (
    <div
      data-testid="workspace-packs-table"
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
              <th className="py-3 px-4">{labels.tableColPack}</th>
              <th className="py-3 px-3 whitespace-nowrap">{labels.tableColContent}</th>
              <th className="py-3 px-4">{labels.tableColSources}</th>
              <th className="py-3 px-3 whitespace-nowrap">{labels.tableColStatus}</th>
              <th className="py-3 px-4 text-right whitespace-nowrap">{labels.tableColActions}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border)] text-xs">
            {packs.map((pack) => {
              const missingSet = new Set(pack.missingSlots);
              const missingDatasourceSlots = pack.missingDatasourceSlots ?? [];
              const hasRequiredMissing =
                !pack.readinessOk ||
                pack.missingSlots.length > 0 ||
                missingDatasourceSlots.some((s) => s.required);
              const hasOptionalUnbound =
                !hasRequiredMissing &&
                pack.declaredSlots.some(
                  (slot) =>
                    !slot.required &&
                    !pack.slotBindings.some((b) => b.slotKey === slot.slotKey && b.isEffectiveBound),
                );
              const activeIndex = activePacks.findIndex((a) => a.slug === pack.slug);
              const isBusy = busySlug === pack.slug;
              const controlsDisabled = !canManage || readOnlyObserver || isBusy;
              const connectSourcesTarget = onNavigateToSources ?? (() => onOpenSlotDrawer(pack));

              return (
                <tr
                  key={pack.bundleId || pack.slug}
                  data-testid={`workspace-pack-row-${pack.slug}`}
                  className="transition-colors hover:bg-[var(--color-surface-hover)]"
                >
                  <td className="py-3 px-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-[var(--color-foreground)]">
                        {pack.name}
                      </span>
                      <StatusBadge label={`v${pack.version}`} tone="cyan" monospace />
                      <StatusBadge
                        label={
                          pack.bundleKind === "CUSTOM"
                            ? labels.customOriginBadge
                            : labels.systemOriginBadge
                        }
                        tone="neutral"
                      />
                      {pack.isActive && pack.priorityOrder !== null ? (
                        <StatusBadge
                          label={`${labels.priorityPrefix}${pack.priorityOrder}`}
                          tone="cobalt"
                          monospace
                        />
                      ) : null}
                    </div>
                    {pack.description ? (
                      <p className="mt-0.5 mb-0 max-w-lg line-clamp-2 text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
                        {pack.description}
                      </p>
                    ) : null}
                  </td>

                  <td className="py-3 px-3 whitespace-nowrap tabular-nums text-[var(--color-muted-foreground)]">
                    <div className="inline-flex items-center gap-3">
                      <span
                        className="inline-flex items-center gap-1"
                        title={labels.agentsCountTemplate.replace("{count}", String(pack.agentsCount ?? 0))}
                        aria-label={labels.agentsCountTemplate.replace("{count}", String(pack.agentsCount ?? 0))}
                      >
                        <OrciaIcon name="agents" size={13} />
                        <span>{pack.agentsCount ?? 0}</span>
                      </span>
                      <span
                        className="inline-flex items-center gap-1"
                        title={labels.processesCountTemplate.replace("{count}", String(pack.workflowsCount ?? 0))}
                        aria-label={labels.processesCountTemplate.replace("{count}", String(pack.workflowsCount ?? 0))}
                      >
                        <OrciaIcon name="processes" size={13} />
                        <span>{pack.workflowsCount ?? 0}</span>
                      </span>
                    </div>
                  </td>

                  <td className="py-3 px-4">
                    {pack.declaredSlots.length === 0 ? (
                      <span className="text-[11px] text-[var(--color-muted-foreground)]">
                        {labels.noRequiredSourcesLabel}
                      </span>
                    ) : (
                      <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1 text-[11px]">
                        {pack.declaredSlots.map((slot, idx) => {
                          const isMissing = missingSet.has(slot.slotKey);
                          return (
                            <span key={slot.slotKey} className="inline-flex items-center gap-1">
                              {idx > 0 ? (
                                <span className="text-[var(--color-border-strong)]">·</span>
                              ) : null}
                              <span
                                data-testid={`workspace-pack-slot-req-${pack.slug}-${slot.slotKey}`}
                                style={{
                                  color:
                                    pack.isActive && isMissing
                                      ? "var(--color-arbitration-amber)"
                                      : "var(--color-muted-foreground)",
                                  fontWeight: pack.isActive && isMissing ? 600 : 400,
                                }}
                              >
                                {slot.description || slot.slotKey}
                                {pack.isActive && isMissing ? ` ${labels.toConnectTag}` : ""}
                              </span>
                            </span>
                          );
                        })}
                        {hasOptionalUnbound ? (
                          <StatusBadge label={labels.slotOptionalUnboundBadge} tone="amber" />
                        ) : null}
                      </div>
                    )}
                  </td>

                  <td className="py-3 px-3 whitespace-nowrap">
                    {pack.isActive && hasRequiredMissing ? (
                      <button
                        type="button"
                        data-testid={`workspace-pack-connect-sources-${pack.slug}`}
                        onClick={connectSourcesTarget}
                        className="inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap transition-opacity hover:opacity-90"
                        style={{
                          backgroundColor: "var(--color-arbitration-bg)",
                          borderColor: "var(--color-arbitration-amber)",
                          color: "var(--color-arbitration-amber)",
                        }}
                      >
                        <OrciaIcon name="warning" size={12} />
                        <span>{labels.connectSourcesCta}</span>
                      </button>
                    ) : pack.isActive ? (
                      <StatusBadge label={labels.activeBadge} tone="emerald" />
                    ) : (
                      <StatusBadge label={labels.inactiveBadge} tone="neutral" />
                    )}
                  </td>

                  <td className="py-3 px-4 text-right whitespace-nowrap">
                    <div className="inline-flex items-center justify-end gap-1.5">
                      {pack.isActive && activeCount > 1 ? (
                        <>
                          <button
                            type="button"
                            title={labels.moveUpAriaLabel}
                            aria-label={`${labels.moveUpAriaLabel} ${pack.name}`}
                            data-testid={`workspace-pack-move-up-${pack.slug}`}
                            disabled={controlsDisabled || activeIndex <= 0}
                            onClick={() => onMovePriority(pack.slug, "up")}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:cursor-not-allowed disabled:opacity-45"
                          >
                            <OrciaIcon name="arrowUp" size={14} />
                          </button>
                          <button
                            type="button"
                            title={labels.moveDownAriaLabel}
                            aria-label={`${labels.moveDownAriaLabel} ${pack.name}`}
                            data-testid={`workspace-pack-move-down-${pack.slug}`}
                            disabled={controlsDisabled || activeIndex < 0 || activeIndex >= activeCount - 1}
                            onClick={() => onMovePriority(pack.slug, "down")}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:cursor-not-allowed disabled:opacity-45"
                          >
                            <OrciaIcon name="arrowDown" size={14} />
                          </button>
                        </>
                      ) : null}

                      {pack.declaredSlots.length > 0 ? (
                        <button
                          type="button"
                          title={labels.configureSlotsBtn}
                          aria-label={`${labels.configureSlotsBtn} ${pack.name}`}
                          data-testid={`workspace-pack-slots-btn-${pack.slug}`}
                          disabled={isBusy}
                          onClick={() => onOpenSlotDrawer(pack)}
                          className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          <OrciaIcon name="plug" size={14} />
                        </button>
                      ) : null}

                      <button
                        type="button"
                        title={pack.isActive ? labels.deactivateBtn : labels.activateBtn}
                        aria-label={
                          pack.isActive
                            ? `${labels.deactivateBtn} ${pack.name}`
                            : `${labels.activateBtn} ${pack.name}`
                        }
                        data-testid={`workspace-pack-toggle-${pack.slug}`}
                        disabled={controlsDisabled}
                        onClick={() => onToggleActivate(pack)}
                        className={
                          pack.isActive
                            ? "inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-stale-crimson)] hover:text-[var(--color-stale-crimson)] disabled:cursor-not-allowed disabled:opacity-45"
                            : "orcia-ds-btn-primary inline-flex h-8 w-8 items-center justify-center rounded-lg transition-colors disabled:cursor-not-allowed disabled:opacity-45"
                        }
                      >
                        <OrciaIcon name={pack.isActive ? "powerOff" : "power"} size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
