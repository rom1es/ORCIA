import React, { useCallback, useEffect, useRef, useState } from "react";
import type { FourZoneDirectionCShellLabels } from "./FourZoneShellTypes";
import { OrciaDrawer } from "./OrciaDrawer";

export interface FourZoneHelpAsideColumnProps {
  readonly isMobile: boolean;
  readonly labels: Pick<
    FourZoneDirectionCShellLabels,
    | "helpColumnTitle"
    | "helpColumnExpectedTitle"
    | "helpColumnExpectedBody"
    | "helpColumnScrollMoreLabel"
  >;
  readonly helpColumnContent?: React.ReactNode;
  readonly footer?: React.ReactNode;
  readonly onClose: () => void;
}

export function FourZoneHelpAsideColumn({
  isMobile,
  labels,
  helpColumnContent,
  footer,
  onClose,
}: FourZoneHelpAsideColumnProps): React.ReactElement {
  const asideRef = useRef<HTMLElement | null>(null);
  const [hasMoreBelow, setHasMoreBelow] = useState(false);

  const checkScrollOverflow = useCallback(() => {
    const el = asideRef.current;
    if (!el) return;
    const remaining = el.scrollHeight - el.clientHeight - el.scrollTop;
    setHasMoreBelow(el.scrollHeight > el.clientHeight + 4 && remaining > 8);
  }, []);

  useEffect(() => {
    checkScrollOverflow();
    const el = asideRef.current;
    if (!el) return;

    const ro =
      typeof ResizeObserver !== "undefined" ? new ResizeObserver(checkScrollOverflow) : null;
    ro?.observe(el);

    const mo =
      typeof MutationObserver !== "undefined"
        ? new MutationObserver(checkScrollOverflow)
        : null;
    mo?.observe(el, { childList: true, subtree: true, characterData: true });

    window.addEventListener("resize", checkScrollOverflow);
    return () => {
      ro?.disconnect();
      mo?.disconnect();
      window.removeEventListener("resize", checkScrollOverflow);
    };
  }, [checkScrollOverflow, helpColumnContent]);

  return (
    <OrciaDrawer
      open
      onOpenChange={(nextOpen) => {
        if (!nextOpen) onClose();
      }}
      side="right"
      mode={isMobile ? "overlay" : "docked"}
      title={labels.helpColumnTitle}
      closeLabel={labels.helpColumnTitle}
      testId="four-zone-contextual-help-column"
      closeButtonTestId="contextual-help-close-btn"
      scrollContainerRef={asideRef}
      onScroll={checkScrollOverflow}
      widthClassName={isMobile ? "w-[260px] max-w-[85vw]" : "w-[300px]"}
      style={{
        overflowY: "auto",
      }}
      footer={footer}
    >
      <div className="p-4">
        {helpColumnContent ? (
          <div style={{ paddingBottom: hasMoreBelow ? "44px" : undefined }}>
            {helpColumnContent}
          </div>
        ) : (
          <p className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
            {labels.helpColumnExpectedBody}
          </p>
        )}
        {hasMoreBelow && (
          <div
            data-testid="contextual-help-scroll-indicator"
            aria-hidden="true"
            style={{
              position: "sticky",
              bottom: "-16px",
              marginLeft: "-16px",
              marginRight: "-16px",
              marginBottom: "-16px",
              zIndex: 10,
              pointerEvents: "none",
            }}
          >
            <div
              style={{
                height: "14px",
                background: "linear-gradient(to bottom, transparent, var(--color-bg-surface))",
              }}
            />
            <div
              className="px-4 py-2 text-center text-[11px] font-medium"
              style={{
                backgroundColor: "var(--color-bg-surface)",
                color: "var(--color-text-secondary)",
                borderTop: "1px solid var(--color-border-subtle)",
              }}
            >
              {labels.helpColumnScrollMoreLabel ?? "↓"}
            </div>
          </div>
        )}
      </div>
    </OrciaDrawer>
  );
}
