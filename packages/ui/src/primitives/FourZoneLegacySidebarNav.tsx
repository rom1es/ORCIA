import React from "react";
import { DisabledButtonAlertIndicator } from "../components/DisabledButtonAlertIndicator";
import { OrciaIcon } from "../components/icons";
import {
  DEFAULT_EIGHT_FIXED_MENU_ENTRIES,
  type DoubleScopeSelectorLabels,
  type EightFixedMenuKey,
  type FourZoneDirectionCShellLabels,
  type ScopeOptionItem,
  type UnifiedScopeOptionGroup,
} from "./FourZoneShellTypes";

export interface FourZoneLegacySidebarNavProps {
  readonly railCollapsed: boolean;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly labels: FourZoneDirectionCShellLabels;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly hiddenMenuKeys?: readonly EightFixedMenuKey[];
  readonly onSelectMenu: (key: EightFixedMenuKey, route: string) => void;
  readonly workspaceSelectorOptions?: readonly ScopeOptionItem[];
  readonly activeWorkspaceSelectorId?: string;
  readonly onSelectWorkspaceFromSidebar?: (scopeId: string) => void;
  readonly unifiedScopeGroups?: readonly UnifiedScopeOptionGroup[];
  readonly unifiedAllSpacesOption?: ScopeOptionItem;
  readonly unifiedScopeLabel?: string;
  readonly activeUnifiedScopeId?: string;
  readonly onSelectUnifiedScope?: (scopeId: string) => void;
  readonly doubleSelectorLabels?: DoubleScopeSelectorLabels;
}

export function FourZoneLegacySidebarNav({
  railCollapsed,
  activeMenuKey,
  labels,
  disabledMenuKeys,
  hiddenMenuKeys,
  onSelectMenu,
  workspaceSelectorOptions,
  activeWorkspaceSelectorId,
  onSelectWorkspaceFromSidebar,
  unifiedScopeGroups,
  unifiedAllSpacesOption,
  unifiedScopeLabel,
  activeUnifiedScopeId,
  onSelectUnifiedScope,
  doubleSelectorLabels,
}: FourZoneLegacySidebarNavProps): React.ReactElement {
  const selectorLabels = doubleSelectorLabels ?? labels.doubleSelector;
  const usesUnifiedGroups = Boolean(unifiedScopeGroups || unifiedAllSpacesOption);
  const hasScopeSelector =
    usesUnifiedGroups || Boolean(workspaceSelectorOptions && workspaceSelectorOptions.length > 0);
  const unifiedFlatOptions = (unifiedScopeGroups ?? []).flatMap((g) => g.options);
  const effectiveUnifiedValue = activeUnifiedScopeId ?? unifiedAllSpacesOption?.id ?? "";
  const effectiveUnifiedTitle =
    unifiedFlatOptions.find((o) => o.id === effectiveUnifiedValue)?.label ??
    (unifiedAllSpacesOption?.id === effectiveUnifiedValue ? unifiedAllSpacesOption.label : undefined);

  return (
    <>
      {!railCollapsed && hasScopeSelector && (
        <div
          data-testid="sidebar-unified-scope-selector"
          className="mb-1.5 flex flex-col gap-1 border-b pb-2"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          <label className="flex flex-col gap-0.5 text-[11px] font-medium">
            <span style={{ color: "var(--color-text-secondary)" }}>
              {unifiedScopeLabel ?? selectorLabels?.workspaceLabel ?? labels.workspacePrefix}
            </span>
            {usesUnifiedGroups ? (
              <select
                data-testid="sidebar-workspace-selector"
                value={effectiveUnifiedValue}
                title={effectiveUnifiedTitle}
                onChange={(e) => onSelectUnifiedScope?.(e.target.value)}
                className="w-full min-w-0 rounded border px-2 py-1 text-xs"
                style={{
                  backgroundColor: "var(--color-bg-elevated)",
                  borderColor: "var(--color-border-subtle)",
                  color: "var(--color-text-primary)",
                }}
              >
                {(unifiedScopeGroups ?? []).map((group) => (
                  <optgroup key={group.label} label={group.label}>
                    {group.options.map((opt) => (
                      <option key={opt.id} value={opt.id}>
                        {opt.label}
                      </option>
                    ))}
                  </optgroup>
                ))}
                {unifiedAllSpacesOption && (
                  <option value={unifiedAllSpacesOption.id}>
                    {unifiedAllSpacesOption.label}
                  </option>
                )}
              </select>
            ) : (
              <select
                data-testid="sidebar-workspace-selector"
                value={activeWorkspaceSelectorId ?? ""}
                title={
                  (workspaceSelectorOptions ?? []).find(
                    (o) => o.id === activeWorkspaceSelectorId,
                  )?.label ??
                  selectorLabels?.allWorkspacesOption ??
                  ""
                }
                onChange={(e) => onSelectWorkspaceFromSidebar?.(e.target.value)}
                className="w-full min-w-0 rounded border px-2 py-1 text-xs"
                style={{
                  backgroundColor: "var(--color-bg-elevated)",
                  borderColor: "var(--color-border-subtle)",
                  color: "var(--color-text-primary)",
                }}
              >
                <option value="">{selectorLabels?.allWorkspacesOption ?? ""}</option>
                {(workspaceSelectorOptions ?? []).map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            )}
          </label>
        </div>
      )}

      {DEFAULT_EIGHT_FIXED_MENU_ENTRIES.filter(
        (entry) => !hiddenMenuKeys?.includes(entry.key),
      ).map((entry) => {
        const disabledReason =
          entry.key === "cockpit" ? undefined : disabledMenuKeys?.[entry.key];
        const isDisabled = Boolean(disabledReason);
        const isActive = !isDisabled && activeMenuKey !== null && entry.key === activeMenuKey;
        const entryLabel =
          labels.menuEntries[entry.key] ?? labels.organizationMenuLabel ?? entry.key;
        return (
          <button
            key={entry.key}
            type="button"
            data-testid={`eight-menu-item-${entry.key}`}
            data-active={isActive ? "true" : "false"}
            disabled={isDisabled}
            aria-disabled={isDisabled ? "true" : undefined}
            aria-label={railCollapsed ? entryLabel : undefined}
            title={disabledReason ?? (railCollapsed ? entryLabel : undefined)}
            data-disabled-reason={disabledReason}
            aria-current={isActive ? "page" : undefined}
            onClick={() => {
              if (!isDisabled) onSelectMenu(entry.key, entry.route);
            }}
            className={`orcia-sidebar-nav-btn ${
              railCollapsed ? "justify-center px-0 py-1.5" : "gap-2.5 px-2.5 py-1.5"
            }`}
          >
            <OrciaIcon name={entry.iconName} />
            {!railCollapsed && <span className="flex-1">{entryLabel}</span>}
            {!isActive && (
              <DisabledButtonAlertIndicator
                disabled={isDisabled}
                reason={disabledReason}
                testIdSuffix={`eight-menu-item-${entry.key}`}
              />
            )}
          </button>
        );
      })}
    </>
  );
}
