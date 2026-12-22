import React from "react";
import { OrciaIcon } from "../components/icons";
import type { UiWorkspacePackItem, WorkspacePacksPanelLabels } from "./PackUiTypes";
import { StatusBadge } from "./StatusBadge";

export interface WorkspacePackCardProps {
  readonly pack: UiWorkspacePackItem;
  readonly activeIndex: number;
  readonly activeCount: number;
  readonly canManage: boolean;
  readonly readOnlyObserver: boolean;
  readonly isBusy: boolean;
  readonly labels: WorkspacePacksPanelLabels;
  readonly onToggleActivate: (pack: UiWorkspacePackItem) => void;
  readonly onMovePriority: (packSlug: string, direction: "up" | "down") => void;
  readonly onOpenSlotDrawer: (pack: UiWorkspacePackItem) => void;
  readonly onNavigateToSources?: () => void;
}

export function WorkspacePackCard({
  pack,
  activeIndex,
  activeCount,
  canManage,
  readOnlyObserver,
  isBusy,
  labels,
  onToggleActivate,
  onMovePriority,
  onOpenSlotDrawer,
  onNavigateToSources,
}: WorkspacePackCardProps): React.ReactElement {
  const missingSet = new Set(pack.missingSlots);
  const missingDatasourceSlots = pack.missingDatasourceSlots ?? [];
  const hasRequiredMissing =
    !pack.readinessOk || pack.missingSlots.length > 0 || missingDatasourceSlots.some((s) => s.required);
  const hasOptionalUnbound =
    !hasRequiredMissing &&
    pack.declaredSlots.some(
      (slot) =>
        !slot.required &&
        !pack.slotBindings.some((b) => b.slotKey === slot.slotKey && b.isEffectiveBound),
    );
  const missingLabels =
    missingDatasourceSlots.length > 0
      ? missingDatasourceSlots.map((s) => s.label || s.slotId)
      : pack.missingSlots;
  const connectSourcesTarget = onNavigateToSources ?? (() => onOpenSlotDrawer(pack));
  const controlsDisabled = !canManage || readOnlyObserver || isBusy;

  return (
    <article
      data-testid={`workspace-pack-row-${pack.slug}`}
      className="flex flex-col justify-between gap-4 rounded-xl border p-5 shadow-[var(--shadow-card)] transition-colors"
      style={{
        borderColor: pack.isActive ? "var(--color-badge-cobalt-border)" : "var(--color-border)",
        backgroundColor: "var(--color-surface-card)",
      }}
    >
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex flex-wrap items-center gap-1.5">
            <StatusBadge
              label={pack.bundleKind === "CUSTOM" ? labels.customOriginBadge : labels.systemOriginBadge}
              tone="neutral"
            />
            <StatusBadge label={`v${pack.version}`} tone="cobalt" monospace />
            {pack.isActive && pack.priorityOrder !== null ? (
              <StatusBadge label={`${labels.priorityPrefix}${pack.priorityOrder}`} tone="cobalt" monospace />
            ) : null}
          </div>

          {pack.isActive && hasRequiredMissing ? (
            <button
              type="button"
              data-testid={`workspace-pack-connect-sources-${pack.slug}`}
              onClick={connectSourcesTarget}
              className="inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-medium whitespace-nowrap"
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
        </div>

        <div>
          <h3 className="m-0 text-sm font-semibold text-[var(--orcia-text-primary)]">{pack.name}</h3>
          {pack.description ? (
            <p className="mt-1 mb-0 text-xs text-[var(--orcia-text-secondary)] leading-relaxed">
              {pack.description}
            </p>
          ) : null}
        </div>

        <div className="flex flex-col gap-2 border-t border-[var(--orcia-border-subtle)] pt-2.5 text-xs">
          {(pack.agentsCount !== undefined || pack.workflowsCount !== undefined) && (
            <div className="flex flex-wrap items-center gap-3 text-[var(--orcia-text-secondary)]">
              <span className="inline-flex items-center gap-1 font-medium text-[var(--orcia-text-primary)]">
                <OrciaIcon name="agents" size={12} />
                <span>
                  {labels.agentsCountTemplate.replace(
                    "{count}",
                    String(pack.agentsCount ?? 0),
                  )}
                </span>
              </span>
              <span className="inline-flex items-center gap-1 font-medium text-[var(--orcia-text-primary)]">
                <OrciaIcon name="processes" size={12} />
                <span>
                  {labels.processesCountTemplate.replace(
                    "{count}",
                    String(pack.workflowsCount ?? 0),
                  )}
                </span>
              </span>
            </div>
          )}

          <div>
            <div className="mb-1 flex items-center gap-1.5 font-medium text-[var(--orcia-text-primary)]">
              <OrciaIcon name="document" size={12} />
              <span>{labels.requiredSourcesLabel}</span>
              {pack.declaredSlots.length > 0 && hasOptionalUnbound ? (
                <StatusBadge label={labels.slotOptionalUnboundBadge} tone="amber" />
              ) : null}
            </div>
            {pack.declaredSlots.length === 0 ? (
              <span className="text-[var(--orcia-text-secondary)]">
                {labels.noRequiredSourcesLabel}
              </span>
            ) : (
              <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                {pack.declaredSlots.map((slot) => {
                  const isMissing = missingSet.has(slot.slotKey);
                  return (
                    <span
                      key={slot.slotKey}
                      data-testid={`workspace-pack-slot-req-${pack.slug}-${slot.slotKey}`}
                      className="inline-flex items-center gap-1"
                      style={{
                        color: pack.isActive && isMissing ? "var(--color-arbitration-amber)" : "var(--orcia-text-secondary)",
                        fontWeight: pack.isActive && isMissing ? 600 : 400,
                      }}
                    >
                      <span>{slot.description || slot.slotKey}</span>
                      {pack.isActive && isMissing ? (
                        <span>{labels.toConnectTag}</span>
                      ) : null}
                    </span>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--orcia-border-subtle)] pt-3">
        {pack.isActive && hasRequiredMissing ? (
          <button
            type="button"
            data-testid={`workspace-pack-connect-sources-footer-${pack.slug}`}
            onClick={connectSourcesTarget}
            className="inline-flex items-center gap-1 text-xs font-medium hover:underline"
            style={{ color: "var(--color-arbitration-amber)" }}
          >
            <span>
              {`${labels.connectSpecificSourcesPrefix} ${missingLabels.join(", ")}`}
            </span>
            <span>→</span>
          </button>
        ) : (
          <span className="text-[11px] tabular-nums text-[var(--orcia-text-secondary)]">
            v{pack.version}
          </span>
        )}

        <div className="flex flex-wrap items-center gap-1.5">
          {pack.isActive && activeCount > 1 ? (
            <>
              <button
                type="button"
                aria-label={labels.moveUpAriaLabel}
                data-testid={`workspace-pack-move-up-${pack.slug}`}
                disabled={controlsDisabled || activeIndex <= 0}
                onClick={() => onMovePriority(pack.slug, "up")}
                className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
              >
                <OrciaIcon name="arrowUp" size={13} />
              </button>
              <button
                type="button"
                aria-label={labels.moveDownAriaLabel}
                data-testid={`workspace-pack-move-down-${pack.slug}`}
                disabled={controlsDisabled || activeIndex < 0 || activeIndex >= activeCount - 1}
                onClick={() => onMovePriority(pack.slug, "down")}
                className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
              >
                <OrciaIcon name="arrowDown" size={13} />
              </button>
            </>
          ) : null}

          {pack.declaredSlots.length > 0 ? (
            <button
              type="button"
              data-testid={`workspace-pack-slots-btn-${pack.slug}`}
              disabled={isBusy}
              onClick={() => onOpenSlotDrawer(pack)}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {labels.configureSlotsBtn}
            </button>
          ) : null}

          <button
            type="button"
            data-testid={`workspace-pack-toggle-${pack.slug}`}
            disabled={controlsDisabled}
            onClick={() => onToggleActivate(pack)}
            className={
              pack.isActive
                ? "orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
                : "orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
            }
          >
            {pack.isActive ? labels.deactivateBtn : labels.activateBtn}
          </button>
        </div>
      </div>
    </article>
  );
}
