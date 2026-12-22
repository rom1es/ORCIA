import React from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaDialog } from "./OrciaDialog";
import type { OrciaTabStripItem } from "./OrciaTabStrip";
import { OrciaTooltip } from "./RadixDesignSystemPrimitives";
import { StatusBadge, type StatusBadgeTone } from "./StatusBadge";
import type {
  WorkspaceDeliverableItem,
  WorkspaceFiveTabsLabels,
} from "./WorkspaceFiveTabsAndExternalRebaseView";
import { sanitizeUiDestinationUri } from "./WorkspaceFiveTabsPanels";

export type DeliverableStatusFilter = "ALL" | "VALIDATED" | "IN_REVIEW" | "DRAFT";

const VALIDATED_STATUSES = new Set([
  "COMPLETED",
  "VALIDATED",
  "APPROVED",
  "PUBLISHED",
  "VALIDE",
  "VALIDÉ",
  "VALIDÉE",
  "DONE",
]);

const IN_REVIEW_STATUSES = new Set([
  "RUNNING",
  "IN_REVIEW",
  "EN_REVUE",
  "EN REVUE",
  "PENDING",
  "WAITING_HUMAN",
  "AWAITING_APPROVAL",
  "PAUSED",
]);

const ERROR_STATUSES = new Set(["FAILED", "ERROR", "REJECTED", "CANCELLED", "CANCELED"]);

export function resolveDeliverableStatusCategory(
  status: string,
): Exclude<DeliverableStatusFilter, "ALL"> {
  const normalized = status.trim().toUpperCase();
  if (VALIDATED_STATUSES.has(normalized)) return "VALIDATED";
  if (IN_REVIEW_STATUSES.has(normalized)) return "IN_REVIEW";
  return "DRAFT";
}

export function resolveDeliverableStatusTone(status: string): StatusBadgeTone {
  const normalized = status.trim().toUpperCase();
  if (ERROR_STATUSES.has(normalized)) return "crimson";
  const category = resolveDeliverableStatusCategory(status);
  if (category === "VALIDATED") return "emerald";
  if (category === "IN_REVIEW") return "amber";
  return "neutral";
}

export function computeDeliverableStatusCounts(
  deliverables: readonly WorkspaceDeliverableItem[],
): Record<DeliverableStatusFilter, number> {
  const counts: Record<DeliverableStatusFilter, number> = {
    ALL: deliverables.length,
    VALIDATED: 0,
    IN_REVIEW: 0,
    DRAFT: 0,
  };
  for (const item of deliverables) {
    counts[resolveDeliverableStatusCategory(item.status)] += 1;
  }
  return counts;
}

export function filterWorkspaceDeliverables(
  deliverables: readonly WorkspaceDeliverableItem[],
  workspaceSlug: string,
  statusFilter: DeliverableStatusFilter,
  searchQuery: string,
): WorkspaceDeliverableItem[] {
  const normalizedQuery = searchQuery.trim().toLowerCase();
  return deliverables.filter((item) => {
    if (statusFilter !== "ALL" && resolveDeliverableStatusCategory(item.status) !== statusFilter) {
      return false;
    }
    if (!normalizedQuery) return true;
    const safeUri = sanitizeUiDestinationUri(item.casUri, workspaceSlug);
    const haystack = [
      item.title,
      safeUri,
      item.versionLabel,
      item.status,
      item.summary ?? "",
      item.type ?? "",
      item.sourceProcess ?? "",
      item.author ?? "",
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(normalizedQuery);
  });
}

export function buildDeliverableStatusTabs(
  counts: Record<DeliverableStatusFilter, number>,
  labels: WorkspaceFiveTabsLabels,
): readonly OrciaTabStripItem<DeliverableStatusFilter>[] {
  return [
    {
      key: "ALL",
      label: labels.deliverablesFilterAll ?? "—",
      icon: "document",
      count: counts.ALL,
      testId: "deliverables-status-tab-ALL",
      countTestId: "deliverables-status-tab-ALL-count",
    },
    {
      key: "VALIDATED",
      label: labels.deliverablesFilterValidated ?? "—",
      icon: "check",
      count: counts.VALIDATED,
      testId: "deliverables-status-tab-VALIDATED",
      countTestId: "deliverables-status-tab-VALIDATED-count",
    },
    {
      key: "IN_REVIEW",
      label: labels.deliverablesFilterInReview ?? "—",
      icon: "clock",
      count: counts.IN_REVIEW,
      testId: "deliverables-status-tab-IN_REVIEW",
      countTestId: "deliverables-status-tab-IN_REVIEW-count",
    },
    {
      key: "DRAFT",
      label: labels.deliverablesFilterDraft ?? "—",
      icon: "pen",
      count: counts.DRAFT,
      testId: "deliverables-status-tab-DRAFT",
      countTestId: "deliverables-status-tab-DRAFT-count",
    },
  ];
}

export interface DeliverablePreviewDialogProps {
  readonly deliverable: WorkspaceDeliverableItem | null;
  readonly workspaceSlug: string;
  readonly labels: WorkspaceFiveTabsLabels;
  readonly onClose: () => void;
}

export const DeliverablePreviewDialog: React.FC<DeliverablePreviewDialogProps> = ({
  deliverable,
  workspaceSlug,
  labels,
  onClose,
}) => {
  const safeCasUri = deliverable
    ? sanitizeUiDestinationUri(deliverable.casUri, workspaceSlug)
    : "";
  const descriptionParts = deliverable
    ? [deliverable.type, deliverable.sourceProcess].filter(
        (part): part is string => Boolean(part && part.trim().length > 0),
      )
    : [];
  const previewBody =
    deliverable?.previewContent?.trim() || deliverable?.summary?.trim() || "";
  const closeLabel = labels.deliverablesPreviewClose ?? "";
  const authorMeta = deliverable
    ? [deliverable.author, deliverable.updatedAt].filter(
        (part): part is string => Boolean(part && part.trim().length > 0),
      )
    : [];

  return (
    <OrciaDialog
      open={Boolean(deliverable)}
      onOpenChange={(nextOpen) => {
        if (!nextOpen) onClose();
      }}
      title={deliverable?.title ?? labels.deliverablesPreviewTitle ?? ""}
      description={descriptionParts.length > 0 ? descriptionParts.join(" · ") : undefined}
      testId="deliverable-preview-dialog"
      closeLabel={closeLabel}
      closeButtonTestId="deliverable-preview-header-close-btn"
      headerExtra={
        deliverable ? (
          <StatusBadge
            testId="deliverable-preview-status-badge"
            label={deliverable.status}
            tone={resolveDeliverableStatusTone(deliverable.status)}
          />
        ) : undefined
      }
      contentClassName="max-w-2xl"
    >
      {deliverable ? (
        <div className="space-y-4 pt-2">
          <div className="grid grid-cols-1 gap-2 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] p-3 text-xs sm:grid-cols-[1fr_auto]">
            <div className="min-w-0">
              <div className="text-[10px] font-semibold uppercase tracking-wide text-[var(--color-muted-foreground)]">
                {labels.deliverablesPreviewCasLabel ?? "—"}
              </div>
              <code
                data-testid="deliverable-preview-cas-uri"
                className="mt-0.5 block break-all font-mono text-[11px] text-[var(--color-foreground)]"
              >
                {safeCasUri}
              </code>
            </div>
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-wide text-[var(--color-muted-foreground)]">
                {labels.deliverablesPreviewVersionLabel ?? "—"}
              </div>
              <span
                data-testid="deliverable-preview-version"
                className="mt-0.5 inline-flex items-center rounded border border-[var(--color-border)] bg-[var(--color-surface-card)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--color-foreground)]"
              >
                {deliverable.versionLabel}
              </span>
            </div>
          </div>

          <div
            data-testid="deliverable-preview-content"
            className="whitespace-pre-line rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] p-4 text-xs leading-relaxed text-[var(--color-foreground)]"
          >
            {previewBody || (labels.deliverablesPreviewNoContent ?? "—")}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--color-border)] pt-3">
            <span className="inline-flex items-center gap-1.5 text-xs tabular-nums text-[var(--color-muted-foreground)]">
              <OrciaIcon name="document" size={14} />
              {authorMeta.length > 0
                ? `${labels.deliverablesPreviewAuthorLabel ? `${labels.deliverablesPreviewAuthorLabel}: ` : ""}${authorMeta.join(" · ")}`
                : deliverable.versionLabel}
            </span>
            <button
              type="button"
              data-testid="deliverable-preview-close-btn"
              onClick={onClose}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {closeLabel}
            </button>
          </div>
        </div>
      ) : null}
    </OrciaDialog>
  );
};

export interface DeliverablesTableProps {
  readonly items: readonly WorkspaceDeliverableItem[];
  readonly workspaceSlug: string;
  readonly labels: WorkspaceFiveTabsLabels;
  readonly onPreview: (item: WorkspaceDeliverableItem) => void;
}

export const DeliverablesTable: React.FC<DeliverablesTableProps> = ({
  items,
  workspaceSlug,
  labels,
  onPreview,
}) => (
  <div className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)]">
    {items.length === 0 ? (
      <div
        data-testid="workspace-deliverables-no-match"
        className="px-6 py-10 text-center text-xs text-[var(--color-muted-foreground)]"
      >
        {labels.deliverablesNoMatchText ?? labels.emptyDeliverablesText ?? "—"}
      </div>
    ) : (
      <div className="overflow-x-auto">
        <table data-testid="workspace-deliverables-list" className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
              <th scope="col" className="px-4 py-3">
                {labels.deliverablesColDocument ?? "—"}
              </th>
              <th scope="col" className="whitespace-nowrap px-3 py-3">
                {labels.deliverablesColVersion ?? "—"}
              </th>
              <th scope="col" className="whitespace-nowrap px-3 py-3">
                {labels.deliverablesColStatus ?? "—"}
              </th>
              <th scope="col" className="whitespace-nowrap px-3 py-3">
                {labels.deliverablesColAuthor ?? "—"}
              </th>
              <th scope="col" className="whitespace-nowrap px-3 py-3">
                {labels.deliverablesColUpdated ?? "—"}
              </th>
              <th scope="col" className="whitespace-nowrap px-4 py-3 text-right">
                {labels.deliverablesColActions ?? "—"}
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border)] text-xs">
            {items.map((item) => {
              const itemCasUri = sanitizeUiDestinationUri(item.casUri, workspaceSlug);
              const ariaLabel = labels.deliverablesPreviewAriaTemplate
                ? labels.deliverablesPreviewAriaTemplate.replace("{title}", item.title)
                : item.title;
              return (
                <tr
                  key={item.deliverableId}
                  data-testid={`workspace-deliverable-item-${item.deliverableId}`}
                  onClick={() => onPreview(item)}
                  className="cursor-pointer transition-colors hover:bg-[var(--color-surface-hover)]"
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2 font-semibold text-[var(--color-foreground)]">
                      <OrciaIcon name="document" size={14} />
                      <span className="truncate">{item.title}</span>
                    </div>
                    <code className="mt-0.5 block truncate font-mono text-[11px] text-[var(--color-muted-foreground)]">
                      {itemCasUri}
                    </code>
                  </td>
                  <td className="whitespace-nowrap px-3 py-3">
                    <span className="inline-flex items-center rounded border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2 py-0.5 font-mono text-[11px] text-[var(--color-foreground)]">
                      {item.versionLabel}
                    </span>
                    {item.type || item.sourceProcess ? (
                      <div className="mt-0.5 text-[10px] text-[var(--color-muted-foreground)]">
                        {[item.type, item.sourceProcess].filter(Boolean).join(" · ")}
                      </div>
                    ) : null}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3">
                    <StatusBadge
                      label={item.status}
                      tone={resolveDeliverableStatusTone(item.status)}
                    />
                  </td>
                  <td className="whitespace-nowrap px-3 py-3 text-[var(--color-muted-foreground)]">
                    {item.author ?? "—"}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3 tabular-nums text-[var(--color-muted-foreground)]">
                    {item.updatedAt ?? "—"}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right">
                    <OrciaTooltip content={labels.deliverablesPreviewTooltip ?? ariaLabel}>
                      <button
                        type="button"
                        data-testid={`deliverable-preview-btn-${item.deliverableId}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          onPreview(item);
                        }}
                        aria-label={ariaLabel}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)]"
                      >
                        <OrciaIcon name="eye" size={14} />
                      </button>
                    </OrciaTooltip>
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
