import React, { useEffect, useRef } from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaButton } from "./DesignSystemControls";
import { OrciaAlertBanner, type OrciaAlertTone } from "./OrciaAlertBanner";

export type OrciaToastTone = "info" | "success" | "warning" | "error";

export interface OrciaToastItem {
  readonly id: string;
  readonly message: string;
  readonly tone: OrciaToastTone;
  /** Optional per-toast auto-dismiss override in milliseconds (`0` disables auto-dismiss). */
  readonly durationMs?: number;
}

export interface OrciaToastContainerProps {
  /** Queue of active toast notifications. At most `maxVisible` are rendered simultaneously. */
  readonly toasts: readonly OrciaToastItem[];
  /** Callback invoked when a toast is dismissed manually or via auto-dismiss timer. */
  readonly onDismiss: (id: string) => void;
  /** Accessible label for each toast dismiss button (injected from consumer i18n). */
  readonly dismissLabel?: string;
  /** Maximum simultaneously rendered toasts (defaults to `3`). */
  readonly maxVisible?: number;
  /** Default auto-dismiss delay in ms (`0` or `null` disables auto-dismiss; defaults to `5000`). */
  readonly autoDismissMs?: number | null;
  /** Optional `data-testid` applied to the `aria-live="polite"` container. */
  readonly testId?: string;
  /** Optional extra CSS class names on the container. */
  readonly className?: string;
}

const TOAST_ALERT_TONE: Readonly<Record<OrciaToastTone, OrciaAlertTone>> = {
  info: "cobalt",
  success: "emerald",
  warning: "amber",
  error: "crimson",
};

/**
 * Global non-blocking toast stack (`@orcia/ui`).
 * Displays up to `maxVisible` (default `3`) dismissible `<OrciaAlertBanner />` alerts
 * inside an `aria-live="polite"` region with independent per-toast auto-dismiss timers.
 */
export function OrciaToastContainer({
  toasts,
  onDismiss,
  dismissLabel = "",
  maxVisible = 3,
  autoDismissMs = 5000,
  testId,
  className,
}: OrciaToastContainerProps): React.ReactElement | null {
  const onDismissRef = useRef(onDismiss);
  onDismissRef.current = onDismiss;

  const timersRef = useRef<
    Map<string, { handle: ReturnType<typeof setTimeout>; delay: number }>
  >(new Map());
  const visibleToasts = toasts.slice(0, Math.max(0, maxVisible));
  const visibleIdsKey = visibleToasts
    .map((toast) => `${toast.id}:${toast.durationMs ?? autoDismissMs ?? 0}`)
    .join("|");

  useEffect(() => {
    const activeTimers = timersRef.current;
    const currentById = new Map(
      visibleToasts.map((toast) => [
        toast.id,
        toast.durationMs ?? autoDismissMs ?? 0,
      ]),
    );

    for (const [id, entry] of activeTimers.entries()) {
      const nextDelay = currentById.get(id);
      if (nextDelay === undefined || nextDelay !== entry.delay) {
        clearTimeout(entry.handle);
        activeTimers.delete(id);
      }
    }

    for (const [id, delay] of currentById.entries()) {
      if (delay > 0 && Number.isFinite(delay) && !activeTimers.has(id)) {
        const handle = setTimeout(() => {
          activeTimers.delete(id);
          onDismissRef.current(id);
        }, delay);
        activeTimers.set(id, { handle, delay });
      }
    }
  }, [visibleIdsKey, autoDismissMs]);

  useEffect(() => {
    const activeTimers = timersRef.current;
    return () => {
      for (const entry of activeTimers.values()) {
        clearTimeout(entry.handle);
      }
      activeTimers.clear();
    };
  }, []);

  if (visibleToasts.length === 0) return null;

  const containerClassName = ["orcia-ds-toast-container", className]
    .filter(Boolean)
    .join(" ");

  return (
    <div
      data-testid={testId}
      className={containerClassName}
      aria-live="polite"
    >
      {visibleToasts.map((toast) => (
        <div
          key={toast.id}
          data-testid={testId ? `${testId}-item-${toast.id}` : undefined}
          className="orcia-ds-toast-item"
        >
          <OrciaAlertBanner
            tone={TOAST_ALERT_TONE[toast.tone]}
            action={
              <OrciaButton
                variant="ghost"
                size="sm"
                onClick={() => onDismiss(toast.id)}
                aria-label={dismissLabel}
              >
                <OrciaIcon name="close" size={13} />
              </OrciaButton>
            }
          >
            {toast.message}
          </OrciaAlertBanner>
        </div>
      ))}
    </div>
  );
}
