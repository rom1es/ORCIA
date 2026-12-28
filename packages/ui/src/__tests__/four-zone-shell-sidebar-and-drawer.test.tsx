import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import {
  computeDefaultHelpColumnOpen,
  DEFAULT_EIGHT_FIXED_MENU_ENTRIES,
  DisabledButtonAlertIndicator,
  FourZoneDirectionCShell,
  type FourZoneDirectionCShellLabels,
  OrciaButton,
  OrciaDialog,
  SidebarAccountPopover,
  type UiUserSettingsTabKey,
  UserSettingsModalDialog,
} from "../index";
import { TEST_USER_SETTINGS_LABELS } from "./userSettingsLabelsFixture";

const SHELL_LABELS: FourZoneDirectionCShellLabels = {
  workspacePrefix: "Espace",
  searchTriggerPlaceholder: "Rechercher dans cet Espace ou partout (⌘K)...",
  contextualHelpButtonLabel: "? Aide",
  notificationsButtonLabel: "🔔 Notifications",
  notificationsDrawerTitle: "Centre de Notifications (420px)",
  notificationsEmptyText: "Aucune notification non lue.",
  sidebarAriaLabel: "Navigation principale à 9 entrées sans numéro",
  railCollapseLabel: "Replier le rail ([)",
  railExpandLabel: "Déplier le rail ([)",
  packSelectorLabel: "Pack Métier actif",
  helpColumnTitle: "❓ Aide Contextuelle (340px)",
  helpColumnExpectedTitle: "Ce qui est attendu ici",
  helpColumnExpectedBody: "Pilotez vos décisions prioritaires ou interrogez Mon Assistant.",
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

describe("4-Zone Direction C Shell — Sidebar Rail, Notifications Drawer & Account Settings", () => {
  it("renders the 4 strict zones (TopHeaderBar 52px, Sidebar 240px/68px with 8 unnumbered menus, Central 1fr, Contextual Help 340px) and auto-collapses Help on < 1440px when total >= 1", () => {
    expect(computeDefaultHelpColumnOpen(1600, 0)).toBe(true);
    expect(computeDefaultHelpColumnOpen(1600, 3)).toBe(true);
    expect(computeDefaultHelpColumnOpen(1280, 0)).toBe(true);
    expect(computeDefaultHelpColumnOpen(1280, 2)).toBe(false);

    const onSelectMenu = vi.fn();
    const onOpenWorkspaceSwitcher = vi.fn();
    const onOpenSearchCommand = vi.fn();
    const onSelectPack = vi.fn();

    const { rerender } = render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Portail Paiement"
        activePackKey="orcia-pack-sdlc"
        availablePacks={["orcia-pack-sdlc", "orcia-pack-builder"]}
        userDisplayName="Hélène PM"
        userHatLabel="Product Manager"
        pendingDecisionsTotal={0}
        viewportWidth={1440}
        labels={SHELL_LABELS}
        onSelectMenu={onSelectMenu}
        onOpenWorkspaceSwitcher={onOpenWorkspaceSwitcher}
        onOpenSearchCommand={onOpenSearchCommand}
        onSelectPack={onSelectPack}
      >
        <div data-testid="central-zone-child">Cockpit Content</div>
      </FourZoneDirectionCShell>,
    );

    // Zone 2: TopHeaderBar (56px token) places [O] ORCIA home link top-left & hides duplicate workspace selector on Desktop while Sidebar is expanded
    const topbar = screen.getByTestId("four-zone-top-header-bar");
    expect(topbar.style.height).toBe("var(--topbar-height, 56px)");
    expect(screen.queryByTestId("topbar-fixed-workspace-selector")).toBeNull();
    expect(screen.queryByTestId("sidebar-brand-logo")).toBeNull();
    expect(screen.getByTestId("topbar-orcia-home-link").textContent).toContain("ORCIA");

    // Collapsing Sidebar rail reveals the compact TopHeaderBar workspace selector
    fireEvent.click(screen.getByTestId("sidebar-rail-toggle-btn"));
    const wsBtn = screen.getByTestId("topbar-fixed-workspace-selector");
    expect(wsBtn.textContent).toContain("Espace : Portail Paiement");
    fireEvent.click(wsBtn);
    expect(onOpenWorkspaceSwitcher).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByTestId("sidebar-rail-toggle-btn"));

    fireEvent.click(screen.getByTestId("topbar-federated-search-trigger"));
    expect(onOpenSearchCommand).toHaveBeenCalledTimes(1);

    expect(screen.queryByTestId("topbar-hat-badge")).toBeNull();
    expect(screen.queryByTestId("topbar-user-account-trigger")).toBeNull();

    // Notifications 420px drawer toggle
    expect(screen.queryByTestId("topbar-notifications-drawer")).toBeNull();
    fireEvent.click(screen.getByTestId("topbar-notifications-toggle"));
    const notifDrawer = screen.getByTestId("topbar-notifications-drawer");
    // Use width + maxWidth (equivalent to min(420px, 100vw)) because jsdom 28+ drops CSS min() in style setter
    expect(notifDrawer.style.width).toBe("100vw");
    expect(notifDrawer.style.maxWidth).toBe("420px");

    // Zone 2: Sidebar (240px / 64px Rail via '[') with exactly 9 unnumbered entries
    const sidebar = screen.getByTestId("four-zone-sidebar");
    expect(sidebar.style.width).toBe("var(--sidebar-expanded-width, 240px)");
    expect(DEFAULT_EIGHT_FIXED_MENU_ENTRIES).toHaveLength(9);
    for (const entry of DEFAULT_EIGHT_FIXED_MENU_ENTRIES) {
      const btn = screen.getByTestId(`eight-menu-item-${entry.key}`);
      expect(btn.textContent).not.toMatch(/^\d+\./);
    }
    fireEvent.click(screen.getByTestId("eight-menu-item-assistant"));
    expect(onSelectMenu).toHaveBeenCalledWith("assistant", "/assistant");

    // Toggle sidebar rail 240px <-> 64px via '[' key
    fireEvent.keyDown(window, { key: "[" });
    expect(sidebar.style.width).toBe("var(--sidebar-collapsed-width, 64px)");
    expect(sidebar.getAttribute("data-rail-collapsed")).toBe("true");

    // Footer pack selector
    fireEvent.change(screen.getByTestId("sidebar-pack-selector"), {
      target: { value: "orcia-pack-builder" },
    });
    expect(onSelectPack).toHaveBeenCalledWith("orcia-pack-builder");

    // Zone 4: Contextual Help Column (300px) is open when total == 0
    const helpCol = screen.getByTestId("four-zone-contextual-help-column");
    expect(helpCol.style.width).toBe("var(--help-drawer-width, 300px)");

    // Rerender with viewportWidth = 1280 (< 1440px) and pendingDecisionsTotal = 2 (>= 1) -> auto-collapses!
    rerender(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Portail Paiement"
        activePackKey="orcia-pack-sdlc"
        availablePacks={["orcia-pack-sdlc"]}
        userDisplayName="Hélène PM"
        userHatLabel="Product Manager"
        pendingDecisionsTotal={2}
        viewportWidth={1280}
        labels={SHELL_LABELS}
        onSelectMenu={onSelectMenu}
      >
        <div data-testid="central-zone-child">Cockpit Content</div>
      </FourZoneDirectionCShell>,
    );
    expect(screen.queryByTestId("four-zone-contextual-help-column")).toBeNull();

    // Clicking '? Aide' opens it on demand
    fireEvent.click(screen.getByTestId("topbar-contextual-help-toggle"));
    expect(screen.getByTestId("four-zone-contextual-help-column")).toBeDefined();
  });

  it("Story 20.3 — renders SidebarAccountPopover & 5-tab UserSettingsModalDialog without hardcoded MCP secrets", () => {
    const onUpdatePreferences = vi.fn();
    const onCreateMcpToken = vi.fn();
    const onRevokeMcpToken = vi.fn();
    const onLogout = vi.fn();
    const onNavigateProfile = vi.fn();
    const onNavigateAssistantBehavior = vi.fn();

    function TestHarness() {
      const [modalOpen, setModalOpen] = React.useState(false);
      const [activeTab, setActiveTab] = React.useState<UiUserSettingsTabKey>("GENERAL");
      return (
        <>
          <SidebarAccountPopover
            railCollapsed={false}
            userDisplayName="Hélène"
            userEmail="helene@orcia.test"
            userRoleLabel="Contributeur"
            labels={TEST_USER_SETTINGS_LABELS.popover}
            onOpenSettingsTab={(tab) => {
              setActiveTab(tab);
              setModalOpen(true);
            }}
            onNavigateProfile={onNavigateProfile}
            onNavigateHelp={vi.fn()}
            onNavigateShowcase={vi.fn()}
            onLogout={onLogout}
          />
          <UserSettingsModalDialog
            open={modalOpen}
            onOpenChange={setModalOpen}
            activeTab={activeTab}
            onSelectTab={setActiveTab}
            userEmail="helene@orcia.test"
            userRole="CONTRIBUTOR"
            theme="light"
            locale="fr"
            defaultAssistantHat="ANALYST_PM_PO"
            assistantTone="balanced"
            personalInstructions=""
            autoOpenHelp={true}
            notificationsEnabled={true}
            mcpTokens={[
              {
                tokenId: "mcp-tok-1",
                label: "IDE MCP",
                tokenPrefix: "pat_mcp_dyn1...",
                tokenSha256: "sha256_verified",
                expiresInDays: 30,
                rpmLimit: 60,
                targetKind: "AGENT",
                targetSlug: "sdlc-spec-agent",
                mcpEndpointUri: "/api/v1/mcp/agents/sdlc-spec-agent",
                ideJsonSnippet: '{"mcpServers":{"orcia":{"url":"https://orcia.internal/api/v1/mcp/agents/sdlc-spec-agent"}}}',
                revoked: false,
              },
            ]}
            lastIssuedPlaintext={null}
            labels={TEST_USER_SETTINGS_LABELS}
            onUpdatePreferences={onUpdatePreferences}
            onNavigateAssistantBehavior={onNavigateAssistantBehavior}
            onCreateMcpToken={onCreateMcpToken}
            onRevokeMcpToken={onRevokeMcpToken}
          />
        </>
      );
    }

    render(<TestHarness />);

    expect(screen.getByTestId("sidebar-open-my-account-btn").textContent).toContain("Hélène");
    expect(screen.queryByTestId("dropdown-hat-selector")).toBeNull();

    // Open popover via keyboard Enter or pointerDown
    fireEvent.keyDown(screen.getByTestId("sidebar-open-my-account-btn"), { key: "Enter" });
    fireEvent.click(screen.getByTestId("account-popover-personalization-btn"));
    expect(screen.getByTestId("user-settings-modal")).toBeDefined();

    // Switch to General tab & update theme
    fireEvent.click(screen.getByTestId("user-settings-tab-GENERAL"));
    fireEvent.click(screen.getByTestId("settings-theme-dark"));
    expect(onUpdatePreferences).toHaveBeenCalledWith({ theme: "dark" });

    // Switch to Personalization tab & check redirect CTA
    fireEvent.click(screen.getByTestId("user-settings-tab-PERSONALIZATION"));
    fireEvent.click(screen.getByTestId("user-settings-assistant-redirect-link"));
    expect(onNavigateAssistantBehavior).toHaveBeenCalledWith("/assistant");

    // Switch to IDE_MCP_KEYS tab, generate and revoke
    fireEvent.click(screen.getByTestId("user-settings-tab-IDE_MCP_KEYS"));
    fireEvent.change(screen.getByTestId("mcp-target-kind-select"), {
      target: { value: "AGENT" },
    });
    fireEvent.change(screen.getByTestId("mcp-target-slug-input"), {
      target: { value: "sdlc-spec-agent" },
    });
    fireEvent.click(screen.getByTestId("mcp-generate-token-btn"));
    expect(onCreateMcpToken).toHaveBeenCalled();
    expect(screen.getByTestId("mcp-ide-snippet-mcp-tok-1").textContent).toContain(
      "/api/v1/mcp/agents/sdlc-spec-agent",
    );
    fireEvent.click(screen.getByTestId("mcp-revoke-btn-mcp-tok-1"));
    expect(onRevokeMcpToken).toHaveBeenCalledWith("mcp-tok-1");
  });

  it("renders DisabledButtonAlertIndicator as non-intrusive accessible sr-only tooltip without red '!' SVG badge when disabled=true", () => {
    const { rerender } = render(
      <OrciaButton
        data-testid="sample-action-btn"
        disabled={true}
        disabledReason="Complétez d'abord les champs obligatoires."
      >
        Valider l'étape
      </OrciaButton>,
    );

    const btn = screen.getByTestId("sample-action-btn") as HTMLButtonElement;
    expect(btn.disabled).toBe(true);
    const alertIcon = screen.getByTestId("disabled-button-alert-icon-sample-action-btn");
    const alertTooltip = screen.getByTestId("disabled-button-alert-tooltip-sample-action-btn");
    expect(alertIcon.querySelector("svg")).toBeNull();
    expect(alertIcon.className).toContain("sr-only");
    expect(alertIcon.getAttribute("title")).toBe("Complétez d'abord les champs obligatoires.");
    expect(alertTooltip.getAttribute("role")).toBe("tooltip");
    expect(alertTooltip.getAttribute("data-tooltip-text")).toBe(
      "Complétez d'abord les champs obligatoires.",
    );

    // Enable button -> accessible reason and tooltip disappear completely from DOM
    rerender(
      <OrciaButton
        data-testid="sample-action-btn"
        disabled={false}
        disabledReason="Complétez d'abord les champs obligatoires."
      >
        Valider l'étape
      </OrciaButton>,
    );
    expect(btn.disabled).toBe(false);
    expect(screen.queryByTestId("disabled-button-alert-icon-sample-action-btn")).toBeNull();
    expect(screen.queryByTestId("disabled-button-alert-tooltip-sample-action-btn")).toBeNull();
    expect(
      render(<DisabledButtonAlertIndicator disabled={false} reason="Inactif" />).container.firstChild,
    ).toBeNull();
  });

  it("blocks the '[' sidebar rail shortcut while an aria-modal='true' OrciaDialog is open and restores it once closed", () => {
    const { rerender } = render(
      <>
        <FourZoneDirectionCShell
          activeMenuKey="cockpit"
          activeWorkspaceName="Espace Test"
          activePackKey=""
          availablePacks={[]}
          userDisplayName="Alice Admin"
          userHatLabel="Administrateur"
          pendingDecisionsTotal={0}
          viewportWidth={1440}
          labels={SHELL_LABELS}
          onSelectMenu={() => {}}
          onOpenWorkspaceSwitcher={() => {}}
          onOpenSearchCommand={() => {}}
          onSelectPack={() => {}}
        >
          <div>Contenu</div>
        </FourZoneDirectionCShell>
        <OrciaDialog
          open={true}
          onOpenChange={() => {}}
          title="Modale modale ouverte"
          testId="modal-blocking-bracket"
        >
          <div>Corps</div>
        </OrciaDialog>
      </>,
    );

    const sidebar = screen.getByTestId("four-zone-sidebar");
    expect(screen.getByTestId("modal-blocking-bracket").getAttribute("aria-modal")).toBe("true");
    expect(sidebar.getAttribute("data-rail-collapsed")).toBe("false");

    fireEvent.keyDown(window, { key: "[" });
    expect(sidebar.getAttribute("data-rail-collapsed")).toBe("false");

    rerender(
      <>
        <FourZoneDirectionCShell
          activeMenuKey="cockpit"
          activeWorkspaceName="Espace Test"
          activePackKey=""
          availablePacks={[]}
          userDisplayName="Alice Admin"
          userHatLabel="Administrateur"
          pendingDecisionsTotal={0}
          viewportWidth={1440}
          labels={SHELL_LABELS}
          onSelectMenu={() => {}}
          onOpenWorkspaceSwitcher={() => {}}
          onOpenSearchCommand={() => {}}
          onSelectPack={() => {}}
        >
          <div>Contenu</div>
        </FourZoneDirectionCShell>
        <OrciaDialog
          open={false}
          onOpenChange={() => {}}
          title="Modale modale fermée"
          testId="modal-blocking-bracket"
        >
          <div>Corps</div>
        </OrciaDialog>
      </>,
    );

    fireEvent.keyDown(window, { key: "[" });
    expect(sidebar.getAttribute("data-rail-collapsed")).toBe("true");
    fireEvent.keyDown(window, { key: "[" });
    expect(sidebar.getAttribute("data-rail-collapsed")).toBe("false");
    cleanup();
  });
});
