import React from "react";
import type { UiNotificationCenterItem } from "./FourZoneShellTypes";
import {
  PresenceClaimPill,
  type PresenceClaimPillLabels,
  type UiClaimPresenceState,
} from "./PresenceClaimPill";

export interface NotificationDrawerItemCardProps {
  readonly item: UiNotificationCenterItem;
  readonly presenceClaimLabels?: PresenceClaimPillLabels;
  readonly onClose: () => void;
  readonly onSelectNotification?: (item: UiNotificationCenterItem) => void;
  readonly onClaimNotification?: (notificationId: string) => void;
  readonly onReleaseNotification?: (notificationId: string, force: boolean) => void;
}

function toPresenceState(
  claimState: UiNotificationCenterItem["claimState"],
): UiClaimPresenceState {
  if (claimState === "CLAIMED_BY_ME") return "CLAIMED_BY_ME";
  if (claimState === "CLAIMED_BY_OTHER") return "CLAIMED_BY_PEER";
  return "UNCLAIMED";
}

export function NotificationDrawerItemCard({
  item,
  presenceClaimLabels,
  onClose,
  onSelectNotification,
  onClaimNotification,
  onReleaseNotification,
}: NotificationDrawerItemCardProps): React.ReactElement {
  const isAlert = item.kind === "SETUP_PREREQUISITE" || item.kind === "ACTION_REQUIRED";
  const isAutonomousPriority = Boolean(item.isAutonomousPriority);
  const notificationId = item.notificationId ?? item.id;
  const showClaimPill = Boolean(item.claimable && notificationId && presenceClaimLabels);

  return (
    <li
      data-testid={`notification-center-item-${item.id}`}
      className="rounded-lg border p-2.5 text-xs"
      style={{
        backgroundColor: isAlert
          ? "var(--color-stale-bg)"
          : isAutonomousPriority
            ? "var(--color-autonomous-badge-bg)"
            : "var(--color-bg-elevated)",
        borderColor: isAlert
          ? "var(--color-status-error)"
          : isAutonomousPriority
            ? "var(--color-autonomous-badge-border)"
            : "var(--color-border-subtle)",
      }}
    >
      <div className="flex items-center justify-between gap-2">
        <span
          className="rounded px-1.5 py-0.5 text-[10px] font-bold"
          style={{
            backgroundColor: isAlert
              ? "var(--color-status-error)"
              : isAutonomousPriority
                ? "var(--color-surface-card)"
                : "var(--color-action-primary-subtle)",
            color: isAlert
              ? "var(--color-surface-card)"
              : isAutonomousPriority
                ? "var(--color-autonomous-badge-fg)"
                : "var(--color-action-primary)",
          }}
        >
          {item.badgeLabel}
        </span>
        {item.targetRoute && item.ctaLabel && (
          <button
            type="button"
            data-testid={`notification-center-cta-${item.id}`}
            onClick={() => {
              onSelectNotification?.(item);
              onClose();
            }}
            className="rounded px-2 py-0.5 text-[11px] font-semibold"
            style={{
              backgroundColor: "var(--color-action-primary)",
              color: "var(--color-primary-foreground)",
              border: "none",
              cursor: "pointer",
            }}
          >
            {item.ctaLabel}
          </button>
        )}
      </div>
      <strong
        className="mt-1.5 block font-semibold"
        style={{ color: "var(--color-text-primary)" }}
      >
        {item.title}
      </strong>
      <p
        className="mt-0.5 text-[11px]"
        style={{ color: "var(--color-text-secondary)", margin: 0 }}
      >
        {item.description}
      </p>
      {showClaimPill && presenceClaimLabels ? (
        <div
          className="mt-2 pt-1.5"
          style={{ borderTop: "1px solid var(--color-border-subtle)" }}
        >
          <PresenceClaimPill
            taskId={notificationId}
            stepExecutionId={item.stepExecutionId ?? notificationId}
            presenceState={toPresenceState(item.claimState)}
            claimedByDisplayName={item.claimedBy ?? null}
            canForceUnclaim={Boolean(item.canForceUnclaim)}
            readOnlyObserver={Boolean(item.readOnlyObserver)}
            sseLatencyMs={item.sseLatencyMs}
            labels={presenceClaimLabels}
            onClaim={onClaimNotification}
            onRelease={onReleaseNotification}
          />
        </div>
      ) : null}
    </li>
  );
}
