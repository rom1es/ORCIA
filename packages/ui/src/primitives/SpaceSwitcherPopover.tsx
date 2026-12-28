import React, { useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { OrciaIcon } from "../components/icons";
import { OrciaInput } from "./DesignSystemControls";
import type {
  ContextualShellLabels,
  ShellSpaceSummaryItem,
  SpaceSectionKey,
} from "./FourZoneShellTypes";

export interface SpaceSwitcherPopoverProps {
  readonly railCollapsed?: boolean;
  readonly switcherRef: React.RefObject<HTMLDivElement | null>;
  readonly popoverRef?: React.RefObject<HTMLDivElement | null>;
  readonly switcherOpen: boolean;
  readonly onToggleOpen: () => void;
  readonly switcherQuery: string;
  readonly onQueryChange: (query: string) => void;
  readonly activeSpace: ShellSpaceSummaryItem | null;
  readonly activeSpaceSection: SpaceSectionKey | null;
  readonly filteredSpaces: readonly ShellSpaceSummaryItem[];
  readonly labels: ContextualShellLabels;
  readonly onSelectSpace: (workspaceId: string, section?: SpaceSectionKey) => void;
  readonly onOpenNewSpaceModal?: () => void;
}

export function SpaceSwitcherPopover({
  railCollapsed = false,
  switcherRef,
  popoverRef,
  switcherOpen,
  onToggleOpen,
  switcherQuery,
  onQueryChange,
  activeSpace,
  activeSpaceSection,
  filteredSpaces,
  labels,
  onSelectSpace,
  onOpenNewSpaceModal,
}: SpaceSwitcherPopoverProps): React.ReactElement {
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const [portalPos, setPortalPos] = useState<{ top: number; left: number }>({
    top: 8,
    left: 68,
  });

  useLayoutEffect(() => {
    if (!railCollapsed || !switcherOpen || !triggerRef.current) return;
    const rect = triggerRef.current.getBoundingClientRect();
    setPortalPos({ top: rect.bottom + 4, left: rect.left });
  }, [railCollapsed, switcherOpen]);

  const activeSpaceLabel = activeSpace
    ? activeSpace.isPersonal
      ? labels.personalSpaceLabel
      : activeSpace.name
    : labels.personalSpaceLabel;

  const popoverBody = switcherOpen ? (
    <div
      ref={popoverRef}
      data-testid="sidebar-space-switcher-popover"
      role="listbox"
      aria-label={labels.switchSpaceAriaLabel}
      className={`orcia-space-switcher-popover p-2 ${
        railCollapsed ? "fixed w-64" : "absolute left-0 right-0 top-full mt-1"
      }`}
      style={railCollapsed ? { top: portalPos.top, left: portalPos.left } : undefined}
    >
      <OrciaInput
        type="search"
        testId="sidebar-space-switcher-search"
        aria-label={labels.filterSpacesPlaceholder}
        placeholder={labels.filterSpacesPlaceholder}
        value={switcherQuery}
        onChange={(e) => onQueryChange(e.target.value)}
        className="mb-1.5 w-full py-1 text-xs"
      />
      <div className="flex max-h-48 flex-col gap-0.5 overflow-y-auto">
        {filteredSpaces.map((sp) => {
          const isSelected = sp.workspaceId === activeSpace?.workspaceId;
          const spLabel = sp.isPersonal ? labels.personalSpaceLabel : sp.name;
          return (
            <button
              key={sp.workspaceId}
              type="button"
              role="option"
              aria-selected={isSelected}
              data-testid={`space-switcher-option-${sp.workspaceId}`}
              data-active={isSelected ? "true" : "false"}
              onClick={() =>
                onSelectSpace(sp.workspaceId, activeSpaceSection ?? "assistant")
              }
              className="orcia-sidebar-nav-btn gap-2 px-2 py-1.5"
            >
              <OrciaIcon name={sp.isPersonal ? "lock" : "workspaceFolder"} size={13} />
              <span className="flex-1 truncate">{spLabel}</span>
              {isSelected && <OrciaIcon name="check" size={12} />}
            </button>
          );
        })}
        {filteredSpaces.length === 0 && (
          <p className="px-2 py-1 text-xs" style={{ color: "var(--color-text-muted)" }}>
            {labels.noSpacesMatchLabel}
          </p>
        )}
      </div>
      {onOpenNewSpaceModal && (
        <div
          className="mt-1.5 border-t pt-1.5"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          <button
            type="button"
            data-testid="sidebar-space-switcher-new-space-btn"
            onClick={onOpenNewSpaceModal}
            className="orcia-sidebar-nav-btn gap-2 px-2 py-1.5"
            style={{ color: "var(--color-primary-cobalt)" }}
          >
            <OrciaIcon name="plus" size={13} />
            <span className="truncate">{labels.newSpaceLabel}</span>
          </button>
        </div>
      )}
    </div>
  ) : null;

  return (
    <div ref={switcherRef} className="relative px-0.5">
      <button
        ref={triggerRef}
        type="button"
        data-testid="sidebar-space-switcher-trigger"
        aria-expanded={switcherOpen}
        aria-haspopup="listbox"
        aria-label={
          railCollapsed ? `${activeSpaceLabel} — ${labels.switchSpaceAriaLabel}` : labels.switchSpaceAriaLabel
        }
        title={
          railCollapsed ? `${activeSpaceLabel} — ${labels.switchSpaceAriaLabel}` : labels.switchSpaceAriaLabel
        }
        onClick={onToggleOpen}
        className={`flex w-full items-center rounded-lg border text-left text-xs ${
          railCollapsed ? "justify-center p-2" : "justify-between gap-2 px-2.5 py-2"
        }`}
        style={{
          backgroundColor: "var(--color-bg-elevated)",
          borderColor: "var(--color-border-subtle)",
          color: "var(--color-text-primary)",
        }}
      >
        <span className={`flex min-w-0 items-center ${railCollapsed ? "justify-center" : "gap-2"}`}>
          <OrciaIcon
            name={activeSpace?.isPersonal ? "lock" : "workspaceFolder"}
            size={14}
          />
          {!railCollapsed && (
            <span className="flex min-w-0 flex-col">
              <span className="truncate font-semibold">{activeSpaceLabel}</span>
              {activeSpace?.billingTeamName && !activeSpace.isPersonal && (
                <span
                  className="truncate text-[10px]"
                  style={{ color: "var(--color-text-muted)" }}
                >
                  {activeSpace.billingTeamName}
                </span>
              )}
            </span>
          )}
        </span>
        {!railCollapsed && <OrciaIcon name="chevronDown" size={13} />}
      </button>

      {railCollapsed && popoverBody && typeof document !== "undefined"
        ? createPortal(popoverBody, document.body)
        : popoverBody}
    </div>
  );
}
