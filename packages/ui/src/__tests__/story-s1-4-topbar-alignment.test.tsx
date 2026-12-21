import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  FourZoneDirectionCShell,
  type FourZoneDirectionCShellLabels,
  type UiNotificationCenterItem,
} from "../index";
import { FourZoneTopHeaderSection } from "../primitives/FourZoneTopHeaderSection";

const SHELL_LABELS: FourZoneDirectionCShellLabels = {
  brandName: "ORCIA",
  breadcrumbAriaLabel: "Fil d'Ariane",
  workspacePrefix: "Espace",
  searchTriggerPlaceholder: "Rechercher… (⌘K)",
  contextualHelpButtonLabel: "Aide",
  notificationsButtonLabel: "Notifications",
  notificationsDrawerTitle: "Centre de Notifications",
  notificationsEmptyText: "Aucune notification non lue.",
  notificationsOpenActivityCta: "Ouvrir le Journal d'Activité →",
  themeSwitchToDarkLabel: "Activer le thème sombre",
  themeSwitchToLightLabel: "Activer le thème clair",
  backToCockpitTitle: "Retour au Cockpit Plateforme",
  sidebarAriaLabel: "Navigation principale",
  railCollapseLabel: "Replier le menu",
  railExpandLabel: "Déplier le menu",
  packSelectorLabel: "Domaine métier actif",
  helpColumnTitle: "Aide Contextuelle",
  helpColumnExpectedTitle: "À propos de cet écran",
  helpColumnExpectedBody: "Contenu d'aide.",
  menuEntries: {
    cockpit: "Cockpit",
    assistant: "Mon Assistant",
    processes: "Mes Processus",
    agents: "Mes Agents",
    spaces: "Mes Espaces",
    organization: "Mon Organisation",
    finops: "FinOps",
    configuration: "Administration",
    help: "Aide",
  },
};

afterEach(() => {
  cleanup();
});

describe("S1.4 — TopBar Brand Mark, Quick Theme Toggle, Compact Search & Help Button", () => {
  it("renders w-7 h-7 SVG brandLogo, text-sm breadcrumb, deduplicated ⌘K trigger, menu mobile icon, and OrciaButton Help toggle", () => {
    const onToggleHelp = vi.fn();
    const onToggleTheme = vi.fn();
    const onOpenSearch = vi.fn();

    render(
      <FourZoneTopHeaderSection
        isMobile={false}
        activeWorkspaceName="Espace Paiement"
        breadcrumbItems={[{ label: "Cockpit" }]}
        workspaceDropdownOpen={false}
        onToggleWorkspaceDropdown={() => {}}
        onCloseWorkspaceDropdown={() => {}}
        onOpenSearchCommand={onOpenSearch}
        theme="light"
        onToggleTheme={onToggleTheme}
        helpColumnOpen={true}
        onToggleHelpColumn={onToggleHelp}
        notificationsOpen={false}
        onToggleNotifications={() => {}}
        effectiveNotificationCount={2}
        labels={SHELL_LABELS}
      />,
    );

    const homeLink = screen.getByTestId("topbar-orcia-home-link");
    expect(homeLink.getAttribute("title")).toBe("Retour au Cockpit Plateforme");
    const brandSvg = homeLink.querySelector("svg");
    expect(brandSvg).not.toBeNull();
    const brandBadge = homeLink.querySelector("span");
    expect(brandBadge?.className).toContain("h-7");
    expect(brandBadge?.className).toContain("w-7");
    expect(homeLink.textContent).toBe("ORCIA");

    const breadcrumb = screen.getByTestId("topbar-breadcrumb");
    expect(breadcrumb.className).toContain("text-sm");
    expect(breadcrumb.textContent).toContain("Cockpit");

    const searchBtn = screen.getByTestId("topbar-federated-search-trigger");
    expect(searchBtn.textContent).toContain("Rechercher…");
    expect(searchBtn.textContent).not.toContain("(⌘K)");
    const matches = searchBtn.textContent?.match(/⌘K/g) ?? [];
    expect(matches).toHaveLength(1);
    fireEvent.click(searchBtn);
    expect(onOpenSearch).toHaveBeenCalledTimes(1);

    const themeBtn = screen.getByTestId("topbar-theme-toggle");
    expect(themeBtn.className).toContain("orcia-ds-btn");
    expect(themeBtn.getAttribute("aria-label")).toBe("Activer le thème sombre");
    fireEvent.click(themeBtn);
    expect(onToggleTheme).toHaveBeenCalledTimes(1);

    const helpBtn = screen.getByTestId("topbar-contextual-help-toggle");
    expect(helpBtn.className).toContain("orcia-ds-btn");
    expect(helpBtn.className).toContain("orcia-ds-btn-cobalt-outline");
    expect(helpBtn.getAttribute("aria-pressed")).toBe("true");
    expect(helpBtn.getAttribute("aria-expanded")).toBe("true");
    fireEvent.click(helpBtn);
    expect(onToggleHelp).toHaveBeenCalledTimes(1);
  });

  it("switches theme button labels in dark mode and preserves disabled /help guard", () => {
    render(
      <FourZoneTopHeaderSection
        isMobile={true}
        mobileMenuOpen={false}
        onToggleMobileMenu={() => {}}
        activeWorkspaceName="Espace Paiement"
        breadcrumbItems={[{ label: "Aide" }]}
        workspaceDropdownOpen={false}
        onToggleWorkspaceDropdown={() => {}}
        onCloseWorkspaceDropdown={() => {}}
        theme="dark"
        onToggleTheme={() => {}}
        helpColumnOpen={false}
        helpColumnToggleDisabled={true}
        onToggleHelpColumn={() => {}}
        notificationsOpen={false}
        onToggleNotifications={() => {}}
        effectiveNotificationCount={0}
        labels={SHELL_LABELS}
      />,
    );

    const themeBtn = screen.getByTestId("topbar-theme-toggle");
    expect(themeBtn.getAttribute("aria-label")).toBe("Activer le thème clair");

    const helpBtn = screen.getByTestId("topbar-contextual-help-toggle") as HTMLButtonElement;
    expect(helpBtn.disabled).toBe(true);
    expect(helpBtn.getAttribute("aria-current")).toBe("page");
    expect(helpBtn.getAttribute("aria-pressed")).toBe("false");
    expect(helpBtn.className).toContain("orcia-ds-btn-cobalt-outline");

    const mobileToggle = screen.getByTestId("mobile-menu-drawer-toggle");
    expect(mobileToggle.querySelector("svg")).not.toBeNull();
  });

  it("preserves FourZoneNotificationsDrawer with claim/release and /activity link (E01-REQ-09)", () => {
    const onClaim = vi.fn();
    const onRelease = vi.fn();
    const onSelectActivity = vi.fn();
    const notifications: readonly UiNotificationCenterItem[] = [
      {
        id: "notif-1",
        notificationId: "notif-1",
        kind: "ACTION_REQUIRED",
        badgeLabel: "Décision",
        title: "Valider la spec technique",
        description: "Revue attendue sur le workflow pilote.",
        targetRoute: "/processes/runs/run-1",
        claimable: true,
        claimState: "UNCLAIMED",
      },
    ];

    render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Espace Paiement"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={1}
        notifications={notifications}
        onClaimNotification={onClaim}
        onReleaseNotification={onRelease}
        onSelectActivityMenu={onSelectActivity}
        viewportWidth={1440}
        labels={SHELL_LABELS}
        onSelectMenu={() => {}}
      >
        <div>Body</div>
      </FourZoneDirectionCShell>,
    );

    expect(screen.getByTestId("topbar-notifications-badge").textContent).toBe("1");
    fireEvent.click(screen.getByTestId("topbar-notifications-toggle"));
    expect(screen.getByTestId("topbar-notifications-drawer")).toBeDefined();
    expect(screen.getByTestId("topbar-notifications-list").textContent).toContain(
      "Valider la spec technique",
    );

    fireEvent.click(screen.getByTestId("notifications-open-activity-log-btn"));
    expect(onSelectActivity).toHaveBeenCalledWith("/activity");
  });
});
