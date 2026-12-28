import * as DialogPrimitive from "@radix-ui/react-dialog";
import React from "react";
import { OrciaIcon } from "../components/icons";

export interface OrciaDrawerProps {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
  readonly side?: "left" | "right";
  readonly mode?: "overlay" | "docked";
  readonly title: string;
  readonly closeLabel: string;
  readonly testId?: string;
  readonly closeButtonTestId?: string;
  readonly scrollContainerRef?: React.RefObject<HTMLElement | null>;
  readonly onScroll?: () => void;
  readonly widthClassName?: string;
  readonly className?: string;
  readonly style?: React.CSSProperties;
  readonly headerActions?: React.ReactNode;
  readonly footer?: React.ReactNode;
  readonly hideHeader?: boolean;
  readonly children: React.ReactNode;
}

export function OrciaDrawer({
  open,
  onOpenChange,
  side = "right",
  mode = "overlay",
  title,
  closeLabel,
  testId,
  closeButtonTestId,
  scrollContainerRef,
  onScroll,
  widthClassName,
  className,
  style,
  headerActions,
  footer,
  hideHeader = false,
  children,
}: OrciaDrawerProps): React.ReactElement | null {
  if (!open) {
    return null;
  }

  const borderSideClass = side === "left" ? "border-r" : "border-l";
  const resolvedWidthClass =
    widthClassName ??
    (mode === "docked" ? "w-[300px]" : "w-[260px] max-w-[85vw]");

  const headerBlock = !hideHeader ? (
    <div
      className="flex shrink-0 items-center justify-between gap-2 border-b px-4 py-3"
      style={{ borderColor: "var(--color-border-subtle)" }}
    >
      <span
        className="truncate text-xs font-semibold"
        style={{ color: "var(--color-text-primary)" }}
      >
        {title}
      </span>
      <div className="flex shrink-0 items-center gap-1.5">
        {headerActions}
        <button
          type="button"
          data-testid={closeButtonTestId}
          aria-label={closeLabel}
          onClick={() => onOpenChange(false)}
          className="inline-flex h-7 w-7 items-center justify-center rounded border text-xs"
          style={{
            backgroundColor: "var(--color-bg-elevated)",
            borderColor: "var(--color-border-subtle)",
            color: "var(--color-text-secondary)",
          }}
        >
          <OrciaIcon name="close" size={14} />
        </button>
      </div>
    </div>
  ) : null;

  if (mode === "docked") {
    return (
      <aside
        ref={scrollContainerRef as React.RefObject<HTMLElement>}
        data-testid={testId}
        aria-label={title}
        onScroll={onScroll}
        className={`relative flex h-full min-h-0 shrink-0 flex-col overflow-x-hidden overflow-y-auto ${borderSideClass} ${resolvedWidthClass} ${className ?? ""}`}
        style={{
          width: "var(--help-drawer-width, 300px)",
          overflowY: "auto",
          backgroundColor: "var(--color-bg-surface)",
          borderColor: "var(--color-border-subtle)",
          ...style,
        }}
      >
        {headerBlock}
        <div className="min-h-0 flex-1">{children}</div>
        {footer ? (
          <div
            className="shrink-0 border-t px-4 py-2.5"
            style={{ borderColor: "var(--color-border-subtle)" }}
          >
            {footer}
          </div>
        ) : null}
      </aside>
    );
  }

  const sidePositionClass = side === "left" ? "left-0" : "right-0";

  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay
          data-testid={testId ? `${testId}-backdrop` : "orcia-drawer-backdrop"}
          className="orcia-drawer-overlay fixed inset-0"
        />
        <DialogPrimitive.Content
          ref={scrollContainerRef as React.RefObject<HTMLDivElement>}
          data-testid={testId}
          aria-label={title}
          onScroll={onScroll}
          className={`orcia-drawer-panel fixed inset-y-0 ${sidePositionClass} flex h-full flex-col overflow-x-hidden ${borderSideClass} ${resolvedWidthClass} shadow-2xl ${className ?? ""}`}
          style={{
            overflowY: "auto",
            ...style,
          }}
        >
          <DialogPrimitive.Title className="sr-only">{title}</DialogPrimitive.Title>
          <DialogPrimitive.Description className="sr-only">
            {title}
          </DialogPrimitive.Description>
          {headerBlock}
          <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
          {footer ? (
            <div
              className="shrink-0 border-t px-4 py-2.5"
              style={{ borderColor: "var(--color-border-subtle)" }}
            >
              {footer}
            </div>
          ) : null}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
