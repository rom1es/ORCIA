import React from "react";
import { OrciaIcon } from "../components/icons";
import { OrciaButton } from "./DesignSystemControls";
import type {
  FourZoneDirectionCShellLabels,
  ShellBreadcrumbItem,
  WorkspaceSwitcherOption,
} from "./FourZoneShellTypes";
import { FourZoneTopHeaderWorkspaceSelector } from "./FourZoneTopHeaderSelectors";

export interface FourZoneTopHeaderSectionProps {
  readonly isMobile?: boolean;
  readonly railCollapsed?: boolean;
  readonly mobileMenuOpen?: boolean;
  readonly onToggleMobileMenu?: () => void;
  readonly breadcrumbItems?: readonly ShellBreadcrumbItem[];
  readonly onNavigateBreadcrumb?: (route: string) => void;
  readonly onNavigateHome?: () => void;
  readonly activeWorkspaceName: string;
  readonly activeScopeId?: string;
  readonly workspaceOptions?: readonly WorkspaceSwitcherOption[];
  readonly workspaceDropdownOpen: boolean;
  readonly onToggleWorkspaceDropdown: () => void;
  readonly onCloseWorkspaceDropdown: () => void;
  readonly onOpenWorkspaceSwitcher?: () => void;
  readonly onSelectWorkspace?: (scopeId: string) => void;
  readonly onOpenSearchCommand?: () => void;
  readonly theme?: "light" | "dark" | "system";
  readonly onToggleTheme?: () => void;
  readonly helpColumnOpen: boolean;
  readonly helpColumnToggleDisabled?: boolean;
  readonly onToggleHelpColumn: () => void;
  readonly notificationsOpen: boolean;
  readonly onToggleNotifications: () => void;
  readonly effectiveNotificationCount: number;
  readonly labels: FourZoneDirectionCShellLabels;
  readonly hideLegacyWorkspaceSelector?: boolean;
}

export function FourZoneTopHeaderSection({
  isMobile = false,
  railCollapsed = false,
  mobileMenuOpen = false,
  onToggleMobileMenu,
  breadcrumbItems = [],
  onNavigateBreadcrumb,
  onNavigateHome,
  activeWorkspaceName,
  activeScopeId,
  workspaceOptions,
  workspaceDropdownOpen,
  onToggleWorkspaceDropdown,
  onCloseWorkspaceDropdown,
  onOpenWorkspaceSwitcher,
  onSelectWorkspace,
  onOpenSearchCommand,
  theme = "light",
  onToggleTheme,
  helpColumnOpen,
  helpColumnToggleDisabled = false,
  onToggleHelpColumn,
  notificationsOpen,
  onToggleNotifications,
  effectiveNotificationCount,
  labels,
  hideLegacyWorkspaceSelector = false,
}: FourZoneTopHeaderSectionProps): React.ReactElement {
  const brandName = labels.brandName ?? "ORCIA";
  const trailingBreadcrumbItems = breadcrumbItems.filter(
    (item, idx) => !(idx === 0 && item.label.trim().toUpperCase() === brandName.toUpperCase()),
  );
  const compactSearchLabel =
    labels.searchTriggerPlaceholder.replace(/\s*\(⌘K\)/gi, "").trim() ||
    labels.searchTriggerPlaceholder;
  const effectiveTheme: "light" | "dark" =
    theme === "dark" ||
    (theme === "system" &&
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-color-scheme: dark)").matches)
      ? "dark"
      : "light";
  const themeToggleLabel =
    effectiveTheme === "light"
      ? labels.themeSwitchToDarkLabel
      : labels.themeSwitchToLightLabel;

  return (
    <header
      data-testid="four-zone-top-header-bar"
      className={`z-30 flex shrink-0 flex-nowrap items-center justify-between border-b min-w-0 ${isMobile ? "gap-1.5 px-2.5" : "gap-4 px-4"}`}
      style={{
        height: "var(--topbar-height, 56px)",
        backgroundColor: "var(--color-surface-card)",
        borderColor: "var(--color-border-subtle)",
        color: "var(--color-text-primary)",
      }}
    >
      <div className="relative flex min-w-0 flex-1 items-center gap-2.5">
        {isMobile && onToggleMobileMenu && (
          <button
            type="button"
            data-testid="mobile-menu-drawer-toggle"
            aria-label={labels.mobileTabs?.menuLabel ?? labels.sidebarAriaLabel}
            aria-expanded={mobileMenuOpen}
            onClick={onToggleMobileMenu}
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border text-xs font-semibold"
            style={{
              backgroundColor: mobileMenuOpen
                ? "var(--color-action-primary-subtle)"
                : "var(--color-bg-elevated)",
              borderColor: "var(--color-border-subtle)",
              color: "var(--color-text-primary)",
            }}
          >
            <OrciaIcon name={mobileMenuOpen ? "close" : "menu"} size={14} />
          </button>
        )}

        <nav
          aria-label={labels.breadcrumbAriaLabel}
          data-testid="topbar-breadcrumb"
          className="flex min-w-0 items-center gap-1.5 overflow-hidden text-sm"
          style={{ color: "var(--color-text-secondary)" }}
        >
          <button
            type="button"
            data-testid="topbar-orcia-home-link"
            title={labels.backToCockpitTitle ?? brandName}
            onClick={() => {
              if (onNavigateHome) onNavigateHome();
              else onNavigateBreadcrumb?.("/cockpit");
            }}
            className="inline-flex shrink-0 items-center gap-2 rounded-lg pr-1 text-sm font-bold tracking-tight hover:opacity-90"
            style={{ color: "var(--color-text-primary)", cursor: "pointer" }}
          >
            <span
              className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg"
              style={{
                backgroundColor: "var(--color-primary-cobalt)",
                color: "var(--color-primary-foreground)",
              }}
            >
              <OrciaIcon name="brandLogo" size={16} />
            </span>
            <span className="whitespace-nowrap text-sm font-bold tracking-tight">{brandName}</span>
          </button>

          {trailingBreadcrumbItems.map((item, idx) => {
            const isLast = idx === trailingBreadcrumbItems.length - 1;
            return (
              <React.Fragment key={`${item.label}-${idx}`}>
                <OrciaIcon name="chevronRight" size={13} />
                {item.route && !isLast && onNavigateBreadcrumb ? (
                  <button
                    type="button"
                    data-testid={`topbar-breadcrumb-link-${idx}`}
                    onClick={() => onNavigateBreadcrumb(item.route!)}
                    className="truncate rounded px-1 py-0.5 hover:underline"
                    style={{ color: "var(--color-text-secondary)", cursor: "pointer" }}
                  >
                    {item.label}
                  </button>
                ) : (
                  <span
                    data-testid={`topbar-breadcrumb-item-${idx}`}
                    className={`truncate ${isLast ? "font-semibold" : ""}`}
                    style={{
                      color: isLast
                        ? "var(--color-text-primary)"
                        : "var(--color-text-secondary)",
                    }}
                  >
                    {item.label}
                  </span>
                )}
              </React.Fragment>
            );
          })}
        </nav>

        {!hideLegacyWorkspaceSelector && (
          <FourZoneTopHeaderWorkspaceSelector
            isMobile={isMobile}
            railCollapsed={railCollapsed}
            activeWorkspaceName={activeWorkspaceName}
            activeScopeId={activeScopeId}
            workspaceOptions={workspaceOptions}
            workspaceDropdownOpen={workspaceDropdownOpen}
            onToggleWorkspaceDropdown={onToggleWorkspaceDropdown}
            onCloseWorkspaceDropdown={onCloseWorkspaceDropdown}
            onOpenWorkspaceSwitcher={onOpenWorkspaceSwitcher}
            onSelectWorkspace={onSelectWorkspace}
            labels={labels}
          />
        )}
      </div>

      <div className="flex shrink-0 items-center gap-2">
        <button
          type="button"
          data-testid="topbar-federated-search-trigger"
          aria-label={compactSearchLabel}
          onClick={onOpenSearchCommand}
          className={`flex h-9 shrink-0 items-center justify-between gap-2.5 whitespace-nowrap rounded-lg border text-xs font-medium transition-colors ${
            isMobile ? "px-2.5" : "w-56 px-3 lg:w-72"
          }`}
          style={{
            backgroundColor: "var(--color-sidebar-search-bg)",
            borderColor: "var(--color-border-subtle)",
            color: "var(--color-text-secondary)",
          }}
        >
          <span className="inline-flex min-w-0 items-center gap-2">
            <OrciaIcon name="search" size={14} />
            {!isMobile && <span className="truncate">{compactSearchLabel}</span>}
          </span>
          {!isMobile && <kbd className="orcia-kbd-badge">⌘K</kbd>}
        </button>

        {onToggleTheme && (
          <OrciaButton
            variant="secondary"
            size="sm"
            testId="topbar-theme-toggle"
            onClick={onToggleTheme}
            aria-label={themeToggleLabel}
            title={themeToggleLabel}
            style={{ height: "36px", padding: "0 10px" }}
          >
            <OrciaIcon name={effectiveTheme === "light" ? "moon" : "sun"} size={15} />
          </OrciaButton>
        )}

        <OrciaButton
          variant="secondary"
          size="sm"
          testId="topbar-contextual-help-toggle"
          aria-label={labels.contextualHelpButtonLabel}
          aria-current={helpColumnToggleDisabled ? "page" : undefined}
          aria-pressed={helpColumnToggleDisabled ? false : helpColumnOpen}
          aria-expanded={helpColumnToggleDisabled ? false : helpColumnOpen}
          disabled={helpColumnToggleDisabled}
          onClick={onToggleHelpColumn}
          className={
            helpColumnToggleDisabled || helpColumnOpen ? "orcia-ds-btn-cobalt-outline" : undefined
          }
          style={{
            height: "36px",
            padding: isMobile ? "0 10px" : "0 12px",
            opacity: helpColumnToggleDisabled ? 0.72 : 1,
            cursor: helpColumnToggleDisabled ? "default" : "pointer",
          }}
        >
          <OrciaIcon name="compass" size={14} />
          {!isMobile && <span>{labels.contextualHelpButtonLabel}</span>}
        </OrciaButton>

        <button
          type="button"
          data-testid="topbar-notifications-toggle"
          aria-label={labels.notificationsButtonLabel}
          onClick={onToggleNotifications}
          aria-expanded={notificationsOpen}
          className={`inline-flex h-9 items-center gap-1.5 rounded-lg border text-xs font-medium ${
            isMobile ? "px-2.5" : "px-3"
          }`}
          style={{
            backgroundColor: notificationsOpen
              ? "var(--color-action-primary-subtle)"
              : "var(--color-bg-elevated)",
            borderColor: "var(--color-border-subtle)",
            color: "var(--color-text-primary)",
          }}
        >
          <OrciaIcon name="notifications" size={14} />
          {!isMobile && <span>{labels.notificationsButtonLabel}</span>}
          {effectiveNotificationCount > 0 && (
            <span
              data-testid="topbar-notifications-badge"
              className="inline-flex items-center justify-center rounded-full px-1.5 py-0.5 text-[10px] font-bold"
              style={{
                backgroundColor: "var(--color-arbitration-amber)",
                color: "var(--color-surface-card)",
                minWidth: "18px",
                lineHeight: 1,
              }}
            >
              {effectiveNotificationCount}
            </span>
          )}
        </button>
      </div>
    </header>
  );
}
