import React, { useEffect, useMemo, useRef, useState } from "react";
import { OrciaIcon } from "../components/icons";
import {
  ORCIA_SPACE_MENU_ICON_NAMES,
  type ContextualShellLabels,
  type ShellSpaceSummaryItem,
  type SpaceSectionKey,
} from "./FourZoneShellTypes";
import { SpaceSwitcherPopover } from "./SpaceSwitcherPopover";

export interface ContextualSidebarSpaceModeProps {
  readonly railCollapsed: boolean;
  readonly activeSpace: ShellSpaceSummaryItem | null;
  readonly activeSpaceSection: SpaceSectionKey | null;
  readonly spaces: readonly ShellSpaceSummaryItem[];
  readonly labels: ContextualShellLabels;
  readonly collapseLabel?: string;
  readonly expandLabel?: string;
  readonly isDrawerVariant?: boolean;
  readonly onToggleRailCollapsed?: () => void;
  readonly onBackToPlatform: () => void;
  readonly onEnterSpace: (workspaceId: string, section?: SpaceSectionKey) => void;
  readonly onSelectSpaceSection: (section: SpaceSectionKey) => void;
  readonly onOpenNewSpaceModal?: () => void;
}

const SPACE_WORK_SECTIONS: readonly SpaceSectionKey[] = [
  "assistant",
  "processes",
  "reviews",
  "deliverables",
  "sources",
];

const SPACE_CONFIG_SECTIONS: readonly SpaceSectionKey[] = [
  "process-studio",
  "agents",
  "glossary",
  "packs",
  "settings",
];

export function ContextualSidebarSpaceMode({
  railCollapsed,
  activeSpace,
  activeSpaceSection,
  spaces,
  labels,
  collapseLabel,
  expandLabel,
  isDrawerVariant = false,
  onToggleRailCollapsed,
  onBackToPlatform,
  onEnterSpace,
  onSelectSpaceSection,
  onOpenNewSpaceModal,
}: ContextualSidebarSpaceModeProps): React.ReactElement {
  const [switcherOpen, setSwitcherOpen] = useState(false);
  const [switcherQuery, setSwitcherQuery] = useState("");
  const switcherRef = useRef<HTMLDivElement | null>(null);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!switcherOpen) return undefined;
    const handleOutside = (event: MouseEvent): void => {
      const target = event.target as Node;
      if (
        switcherRef.current &&
        !switcherRef.current.contains(target) &&
        (!popoverRef.current || !popoverRef.current.contains(target))
      ) {
        setSwitcherOpen(false);
      }
    };
    const handleKey = (event: KeyboardEvent): void => {
      if (event.key === "Escape") setSwitcherOpen(false);
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [switcherOpen]);

  const sortedSpaces = useMemo(() => {
    const personal = spaces.filter((sp) => sp.isPersonal);
    const team = spaces.filter((sp) => !sp.isPersonal);
    return [...personal, ...team];
  }, [spaces]);

  const filteredSpaces = useMemo(() => {
    const query = switcherQuery.trim().toLowerCase();
    if (!query) return sortedSpaces;
    return sortedSpaces.filter(
      (sp) =>
        sp.name.toLowerCase().includes(query) ||
        (sp.billingTeamName ?? "").toLowerCase().includes(query) ||
        (sp.isPersonal && labels.personalSpaceLabel.toLowerCase().includes(query)),
    );
  }, [labels.personalSpaceLabel, sortedSpaces, switcherQuery]);

  const renderSpaceSectionBadge = (section: SpaceSectionKey): React.ReactNode => {
    if (!activeSpace || railCollapsed) return null;
    if (
      section === "processes" &&
      (activeSpace.hasUnreadProcessStateChange || (activeSpace.pendingProcessesCount ?? 0) > 0)
    ) {
      return (
        <span className="flex shrink-0 items-center gap-1.5">
          {activeSpace.hasUnreadProcessStateChange && (
            <span
              data-testid="space-nav-dot-processes-unread"
              className="h-2 w-2 shrink-0 rounded-full"
              style={{ backgroundColor: "var(--color-primary-cobalt)" }}
            />
          )}
          {(activeSpace.pendingProcessesCount ?? 0) > 0 && (
            <span
              data-testid="space-nav-badge-processes"
              className="tabular-nums inline-flex items-center justify-center rounded-full border px-1.5 py-0.5 text-[10px] font-semibold"
              style={{
                backgroundColor: "var(--color-arbitration-bg)",
                borderColor: "var(--color-arbitration-amber)",
                color: "var(--color-arbitration-amber)",
                lineHeight: 1,
              }}
            >
              {activeSpace.pendingProcessesCount}
            </span>
          )}
        </span>
      );
    }
    if (section === "reviews" && (activeSpace.pendingReviewsCount ?? 0) > 0) {
      return (
        <span
          data-testid="space-nav-badge-reviews"
          className="tabular-nums inline-flex items-center justify-center rounded-full border px-1.5 py-0.5 text-[10px] font-semibold"
          style={{
            backgroundColor: "var(--color-arbitration-bg)",
            borderColor: "var(--color-arbitration-amber)",
            color: "var(--color-arbitration-amber)",
            lineHeight: 1,
          }}
        >
          {activeSpace.pendingReviewsCount}
        </span>
      );
    }
    if (section === "sources" && activeSpace.connectedSourcesCount !== undefined) {
      return (
        <span
          data-testid="space-nav-badge-sources"
          className="tabular-nums inline-flex items-center justify-center rounded-full px-1.5 py-0.5 text-[10px] font-semibold"
          style={{
            backgroundColor: "var(--color-surface-muted)",
            color: "var(--color-text-secondary)",
            lineHeight: 1,
          }}
        >
          {activeSpace.connectedSourcesCount}
        </span>
      );
    }
    if (section === "packs" && activeSpace.activePacksCount !== undefined) {
      return (
        <span
          data-testid="space-nav-badge-packs"
          className="tabular-nums inline-flex items-center justify-center rounded-full px-1.5 py-0.5 text-[10px] font-semibold"
          style={{
            backgroundColor: "var(--color-action-primary-subtle)",
            color: "var(--color-sidebar-active-fg)",
            lineHeight: 1,
          }}
        >
          {activeSpace.activePacksCount}
        </span>
      );
    }
    return null;
  };

  const renderGroup = (groupLabel: string, items: readonly SpaceSectionKey[]) => (
    <div className="flex flex-col gap-0.5">
      {!railCollapsed && (
        <div
          className="px-2.5 pb-1 pt-1 text-[10px] font-semibold uppercase tracking-wider"
          style={{ color: "var(--color-sidebar-muted)" }}
        >
          {groupLabel}
        </div>
      )}
      {items.map((section) => {
        const label = labels.spaceSections[section];
        const isActive = activeSpaceSection === section;
        const hasUnreadProcess =
          section === "processes" && Boolean(activeSpace?.hasUnreadProcessStateChange);
        const pendingProcessCount =
          section === "processes" ? (activeSpace?.pendingProcessesCount ?? 0) : 0;
        const pendingReviewCount =
          section === "reviews" ? (activeSpace?.pendingReviewsCount ?? 0) : 0;
        const collapsedTitle = railCollapsed
          ? [
              label,
              pendingProcessCount > 0 ? `(${pendingProcessCount})` : null,
              pendingReviewCount > 0 ? `(${pendingReviewCount})` : null,
              hasUnreadProcess ? "•" : null,
            ]
              .filter(Boolean)
              .join(" ")
          : undefined;
        return (
          <button
            key={section}
            type="button"
            data-testid={`space-nav-item-${section}`}
            data-active={isActive ? "true" : "false"}
            aria-current={isActive ? "page" : undefined}
            aria-label={railCollapsed ? collapsedTitle : undefined}
            title={collapsedTitle}
            onClick={() => onSelectSpaceSection(section)}
            className={`orcia-sidebar-nav-btn relative ${
              railCollapsed ? "justify-center px-0 py-1.5" : "gap-2.5 px-2.5 py-1.5"
            }`}
          >
            <OrciaIcon name={ORCIA_SPACE_MENU_ICON_NAMES[section]} size={15} />
            {!railCollapsed && <span className="flex-1 truncate">{label}</span>}
            {renderSpaceSectionBadge(section)}
            {railCollapsed && hasUnreadProcess && (
              <span
                data-testid="space-nav-dot-processes-unread"
                className="absolute right-1 top-1 h-1.5 w-1.5 rounded-full"
                style={{ backgroundColor: "var(--color-primary-cobalt)" }}
              />
            )}
            {railCollapsed && pendingProcessCount > 0 && (
              <span
                data-testid="space-nav-dot-processes-pending"
                className={`absolute right-1 h-1.5 w-1.5 rounded-full ${
                  hasUnreadProcess ? "bottom-1" : "top-1"
                }`}
                style={{ backgroundColor: "var(--color-arbitration-amber)" }}
              />
            )}
            {railCollapsed && pendingReviewCount > 0 && (
              <span
                data-testid="space-nav-dot-reviews-pending"
                className="absolute right-1 top-1 h-1.5 w-1.5 rounded-full"
                style={{ backgroundColor: "var(--color-arbitration-amber)" }}
              />
            )}
          </button>
        );
      })}
    </div>
  );

  const showInlineCollapse = !isDrawerVariant && Boolean(onToggleRailCollapsed);
  const collapseAria = collapseLabel ? `${collapseLabel} ([)` : undefined;
  const expandAria = expandLabel ? `${expandLabel} ([)` : undefined;

  return (
    <div data-testid="sidebar-space-mode" className="flex flex-col gap-2">
      <div className="flex flex-col gap-1">
        <div
          className={`flex items-center ${
            railCollapsed ? "justify-center" : "justify-between gap-1"
          }`}
        >
          <button
            type="button"
            data-testid="sidebar-back-to-platform-btn"
            aria-label={railCollapsed ? labels.backToPlatformLabel : undefined}
            title={railCollapsed ? labels.backToPlatformLabel : undefined}
            onClick={onBackToPlatform}
            className={`orcia-sidebar-nav-btn ${
              railCollapsed ? "justify-center px-2 py-1.5" : "min-w-0 flex-1 gap-2 px-2 py-1.5"
            }`}
            style={{ color: "var(--color-text-secondary)" }}
          >
            <OrciaIcon name="arrowLeft" size={14} />
            {!railCollapsed && <span className="truncate">{labels.backToPlatformLabel}</span>}
          </button>

          {showInlineCollapse && !railCollapsed && (
            <button
              type="button"
              data-testid="sidebar-rail-toggle-btn"
              aria-label={collapseAria}
              title={collapseAria}
              onClick={onToggleRailCollapsed}
              className="orcia-sidebar-rail-header shrink-0 justify-center p-1.5"
              style={{ width: "auto" }}
            >
              <OrciaIcon name="nav.collapse" size={14} />
            </button>
          )}
        </div>

        {showInlineCollapse && railCollapsed && (
          <div className="flex justify-center">
            <button
              type="button"
              data-testid="sidebar-rail-toggle-btn"
              aria-label={expandAria}
              title={expandAria}
              onClick={onToggleRailCollapsed}
              className="orcia-sidebar-rail-header justify-center p-1.5"
              style={{ width: "auto" }}
            >
              <OrciaIcon name="nav.expand" size={14} />
            </button>
          </div>
        )}
      </div>

      <SpaceSwitcherPopover
        railCollapsed={railCollapsed}
        switcherRef={switcherRef}
        popoverRef={popoverRef}
        switcherOpen={switcherOpen}
        onToggleOpen={() => setSwitcherOpen((prev) => !prev)}
        switcherQuery={switcherQuery}
        onQueryChange={setSwitcherQuery}
        activeSpace={activeSpace}
        activeSpaceSection={activeSpaceSection}
        filteredSpaces={filteredSpaces}
        labels={labels}
        onSelectSpace={(wsId, sec) => {
          setSwitcherOpen(false);
          setSwitcherQuery("");
          onEnterSpace(wsId, sec);
        }}
        onOpenNewSpaceModal={
          onOpenNewSpaceModal
            ? () => {
                setSwitcherOpen(false);
                onOpenNewSpaceModal();
              }
            : undefined
        }
      />

      <div className="border-t pt-1.5" style={{ borderColor: "var(--color-border-subtle)" }}>
        {renderGroup(labels.spaceWorkGroupLabel, SPACE_WORK_SECTIONS)}
      </div>

      <div className="border-t pt-1.5" style={{ borderColor: "var(--color-border-subtle)" }}>
        {renderGroup(labels.spaceConfigGroupLabel, SPACE_CONFIG_SECTIONS)}
      </div>
    </div>
  );
}
