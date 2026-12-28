import React from "react";

export type WorkflowPortAnchorTone =
  | "cobalt"
  | "emerald"
  | "amber"
  | "crimson"
  | "neutral";

export interface WorkflowPortAnchorProps {
  /** Ref forwarded to the anchor button for exact SVG wire coordinate measurement. */
  readonly anchorRef?: React.Ref<HTMLButtonElement>;
  /** Semantic color tone mapped strictly to ORCIA design tokens. */
  readonly tone?: WorkflowPortAnchorTone;
  /** True when at least one edge is attached to this anchor. */
  readonly connected?: boolean;
  /** True when this anchor is the active origin of a wire being drawn. */
  readonly active?: boolean;
  /** True when this anchor is a valid target for the wire currently being drawn. */
  readonly validTarget?: boolean;
  /** Accessible label describing the port. */
  readonly ariaLabel: string;
  /** Optional tooltip text (defaults to `ariaLabel`). */
  readonly title?: string;
  /** Optional positioning classes (e.g. absolute placement on a card or choice edge). */
  readonly className?: string;
  /** Optional `data-testid` attribute. */
  readonly testId?: string;
  readonly onMouseDown?: (event: React.MouseEvent<HTMLButtonElement>) => void;
  readonly onMouseUp?: (event: React.MouseEvent<HTMLButtonElement>) => void;
  readonly onClick?: (event: React.MouseEvent<HTMLButtonElement>) => void;
}

function getToneClasses(tone: WorkflowPortAnchorTone, filled: boolean): string {
  switch (tone) {
    case "emerald":
      return filled
        ? "bg-[var(--color-gate-emerald)] border-[var(--color-surface-card)] ring-1 ring-[var(--color-gate-emerald)]"
        : "bg-[var(--color-surface-card)] border-[var(--color-gate-emerald)] hover:bg-[var(--color-gate-emerald)]";
    case "amber":
      return filled
        ? "bg-[var(--color-arbitration-amber)] border-[var(--color-surface-card)] ring-1 ring-[var(--color-arbitration-amber)]"
        : "bg-[var(--color-surface-card)] border-[var(--color-arbitration-amber)] hover:bg-[var(--color-arbitration-amber)]";
    case "crimson":
      return filled
        ? "bg-[var(--color-stale-crimson)] border-[var(--color-surface-card)] ring-1 ring-[var(--color-stale-crimson)]"
        : "bg-[var(--color-surface-card)] border-[var(--color-stale-crimson)] hover:bg-[var(--color-stale-crimson)]";
    case "cobalt":
      return filled
        ? "bg-[var(--color-primary-cobalt)] border-[var(--color-surface-card)] ring-1 ring-[var(--color-primary-cobalt)]"
        : "bg-[var(--color-surface-card)] border-[var(--color-primary-cobalt)] hover:bg-[var(--color-primary-cobalt)]";
    case "neutral":
    default:
      return filled
        ? "bg-[var(--color-primary-cobalt)] border-[var(--color-surface-card)] ring-1 ring-[var(--color-primary-cobalt)]"
        : "bg-[var(--color-surface-card)] border-[var(--color-border-strong)] hover:border-[var(--color-primary-cobalt)] hover:bg-[var(--color-primary-cobalt)]";
  }
}

/**
 * Circular port anchor handle for 2D workflow canvas nodes and choice outputs.
 * Uses strictly ORCIA semantic CSS tokens with accessible focus and pressed states.
 */
export function WorkflowPortAnchor({
  anchorRef,
  tone = "neutral",
  connected = false,
  active = false,
  validTarget = false,
  ariaLabel,
  title,
  className = "",
  testId,
  onMouseDown,
  onMouseUp,
  onClick,
}: WorkflowPortAnchorProps): React.ReactElement {
  const isFilled = connected || active || validTarget;
  const effectiveTone: WorkflowPortAnchorTone =
    active || validTarget ? "cobalt" : tone;
  const stateClasses =
    active || validTarget
      ? "scale-125 ring-4 ring-[var(--color-action-primary-subtle)] shadow-sm"
      : "hover:scale-125 shadow-xs";

  return (
    <button
      ref={anchorRef}
      type="button"
      data-testid={testId}
      data-tone={effectiveTone}
      data-connected={connected ? "true" : "false"}
      data-active={active ? "true" : "false"}
      data-valid-target={validTarget ? "true" : "false"}
      aria-label={ariaLabel}
      aria-pressed={active || undefined}
      title={title ?? ariaLabel}
      onMouseDown={onMouseDown}
      onMouseUp={onMouseUp}
      onClick={onClick}
      className={[
        "w-3.5 h-3.5 rounded-full border-2 transition-all duration-150 cursor-crosshair focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-border-focus)]",
        getToneClasses(effectiveTone, isFilled),
        stateClasses,
        className,
      ]
        .filter(Boolean)
        .join(" ")}
    />
  );
}
