import React, { useMemo, useState } from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaInput } from "./DesignSystemControls";
import {
  ORCIA_PLATFORM_MENU_ICON_NAMES,
  type ContextualShellLabels,
  type PlatformSectionKey,
  type ShellSpaceSummaryItem,
} from "./FourZoneShellTypes";

export interface ContextualSidebarPlatformModeProps {
  readonly railCollapsed: boolean;
  readonly activePlatformSection: PlatformSectionKey | null;
  readonly spaces: readonly ShellSpaceSummaryItem[];
  readonly showAdminNav: boolean;
  readonly disabledSections?: Partial<Record<PlatformSectionKey | "new_space", string>>;
  readonly labels: ContextualShellLabels;
  readonly onNavigatePlatform: (section: PlatformSectionKey) => void;
  readonly onEnterSpace: (workspaceId: string) => void;
  readonly onOpenNewSpaceModal?: () => void;
}

const PLATFORM_SECTIONS_ORDER: readonly PlatformSectionKey[] = [
  "cockpit",
  "organization",
  "glossary",
  "finops",
  "admin",
  "help",
];

export function ContextualSidebarPlatformMode({
  railCollapsed,
  activePlatformSection,
  spaces,
  showAdminNav,
  disabledSections,
  labels,
  onNavigatePlatform,
  onEnterSpace,
  onOpenNewSpaceModal,
}: ContextualSidebarPlatformModeProps): React.ReactElement {
  const [spaceFilter, setSpaceFilter] = useState("");

  const visiblePlatformSections = PLATFORM_SECTIONS_ORDER.filter(
    (section) => section !== "admin" || showAdminNav,
  );

  const sortedSpaces = useMemo(() => {
    const personal = spaces.filter((sp) => sp.isPersonal);
    const team = spaces.filter((sp) => !sp.isPersonal);
    return [...personal, ...team];
  }, [spaces]);

  const filteredSpaces = useMemo(() => {
    const query = spaceFilter.trim().toLowerCase();
    if (!query) return sortedSpaces;
    return sortedSpaces.filter(
      (sp) =>
        sp.name.toLowerCase().includes(query) ||
        (sp.billingTeamName ?? "").toLowerCase().includes(query) ||
        (sp.isPersonal && labels.personalSpaceLabel.toLowerCase().includes(query)),
    );
  }, [labels.personalSpaceLabel, sortedSpaces, spaceFilter]);

  return (
    <div data-testid="sidebar-platform-mode" className="flex flex-col gap-2">
      <div>
        {!railCollapsed && (
          <div
            className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-wider"
            style={{ color: "var(--color-sidebar-muted)" }}
          >
            {labels.platformGroupLabel}
          </div>
        )}
        <div className="flex flex-col gap-0.5">
          {visiblePlatformSections.map((section) => {
            const label = labels.platformSections[section];
            const isActive = activePlatformSection === section;
            const disabledReason = disabledSections?.[section];
            return (
              <button
                key={section}
                type="button"
                data-testid={`platform-nav-item-${section}`}
                data-active={isActive ? "true" : "false"}
                aria-current={isActive ? "page" : undefined}
                disabled={Boolean(disabledReason)}
                data-disabled-reason={disabledReason ?? undefined}
                aria-label={railCollapsed ? label : undefined}
                title={disabledReason ?? (railCollapsed ? label : undefined)}
                onClick={() => {
                  if (!disabledReason) onNavigatePlatform(section);
                }}
                className={`orcia-sidebar-nav-btn ${
                  railCollapsed ? "justify-center px-0 py-1.5" : "gap-2.5 px-2.5 py-1.5"
                }`}
              >
                <OrciaIcon name={ORCIA_PLATFORM_MENU_ICON_NAMES[section]} size={15} />
                {!railCollapsed && <span className="flex-1 truncate">{label}</span>}
              </button>
            );
          })}
        </div>
      </div>

      <div className="border-t pt-2" style={{ borderColor: "var(--color-border-subtle)" }}>
        {(!railCollapsed || onOpenNewSpaceModal) && (
          <div
            className={`mb-1 flex items-center ${
              railCollapsed ? "justify-center" : "justify-between px-2.5"
            }`}
          >
            {!railCollapsed && (
              <span
                className="text-[10px] font-semibold uppercase tracking-wider"
                style={{ color: "var(--color-sidebar-muted)" }}
              >
                {labels.mySpacesGroupLabel}
              </span>
            )}
            {onOpenNewSpaceModal && (
              <button
                type="button"
                data-testid="sidebar-new-space-btn"
                aria-label={labels.newSpaceLabel}
                disabled={Boolean(disabledSections?.new_space)}
                data-disabled-reason={disabledSections?.new_space ?? undefined}
                title={disabledSections?.new_space ?? labels.newSpaceLabel}
                onClick={() => {
                  if (!disabledSections?.new_space) onOpenNewSpaceModal();
                }}
                className="inline-flex h-5 w-5 items-center justify-center rounded border text-xs"
                style={{
                  backgroundColor: "var(--color-bg-elevated)",
                  borderColor: "var(--color-border-subtle)",
                  color: "var(--color-text-secondary)",
                }}
              >
                <OrciaIcon name="plus" size={12} />
              </button>
            )}
          </div>
        )}

        {!railCollapsed && spaces.length > 4 && (
          <div className="mb-1.5 px-1">
            <OrciaInput
              type="search"
              testId="sidebar-spaces-filter-input"
              aria-label={labels.filterSpacesPlaceholder}
              placeholder={labels.filterSpacesPlaceholder}
              value={spaceFilter}
              onChange={(e) => setSpaceFilter(e.target.value)}
              className="w-full py-1 text-xs"
            />
          </div>
        )}

        <div data-testid="sidebar-spaces-list" className="flex flex-col gap-0.5">
          {filteredSpaces.map((sp) => {
            const displayName = sp.isPersonal ? labels.personalSpaceLabel : sp.name;
            const pendingCount = sp.pendingReviewsCount ?? 0;
            return (
              <button
                key={sp.workspaceId}
                type="button"
                data-testid={`sidebar-space-item-${sp.workspaceId}`}
                data-personal={sp.isPersonal ? "true" : "false"}
                aria-label={railCollapsed ? displayName : undefined}
                title={railCollapsed ? displayName : undefined}
                onClick={() => onEnterSpace(sp.workspaceId)}
                className={`orcia-sidebar-nav-btn ${
                  railCollapsed ? "justify-center px-0 py-1.5" : "gap-2 px-2.5 py-1.5"
                }`}
              >
                <OrciaIcon name={sp.isPersonal ? "lock" : "workspaceFolder"} size={14} />
                {!railCollapsed && (
                  <>
                    <span className="flex-1 truncate">{displayName}</span>
                    {pendingCount > 0 && (
                      <span
                        data-testid={`sidebar-space-pending-${sp.workspaceId}`}
                        className="tabular-nums inline-flex items-center justify-center rounded-full border px-1.5 py-0.5 text-[10px] font-semibold"
                        style={{
                          backgroundColor: "var(--color-arbitration-bg)",
                          borderColor: "var(--color-arbitration-amber)",
                          color: "var(--color-arbitration-amber)",
                          lineHeight: 1,
                        }}
                      >
                        {pendingCount}
                      </span>
                    )}
                  </>
                )}
              </button>
            );
          })}
          {!railCollapsed && filteredSpaces.length === 0 && (
            <p
              data-testid="sidebar-spaces-empty-filter"
              className="px-2.5 py-1 text-xs"
              style={{ color: "var(--color-text-muted)" }}
            >
              {labels.noSpacesMatchLabel}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
