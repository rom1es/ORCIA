// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  FourZoneDirectionCShell,
  type FourZoneDirectionCShellLabels,
} from "../primitives/FourZoneDirectionCShell";

const SHELL_LABELS: FourZoneDirectionCShellLabels = {
  workspacePrefix: "Espace",
  searchTriggerPlaceholder: "Rechercher...",
  contextualHelpButtonLabel: "Aide",
  notificationsButtonLabel: "Notifications",
  notificationsDrawerTitle: "Notifications",
  notificationsEmptyText: "Aucune notification",
  sidebarAriaLabel: "Navigation principale",
  railCollapseLabel: "Replier le menu",
  railExpandLabel: "Déplier le menu",
  packSelectorLabel: "Pack métier",
  helpColumnTitle: "Aide contextuelle",
  helpColumnExpectedTitle: "Attendu",
  helpColumnExpectedBody: "Aide de la vue",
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
  mobileDesktopRecommendedText: "Affichage optimisé pour ordinateur",
};

afterEach(() => {
  cleanup();
});

describe("S1.2 — FourZoneDirectionCShell integratedLayout contract", () => {
  it("E01-REQ-05a: drops p-6 and uses overflow-hidden on desktop <main> when integratedLayout is true", () => {
    render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Plateforme"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={1440}
        integratedLayout={true}
        labels={SHELL_LABELS}
        onSelectMenu={vi.fn()}
      >
        <div data-testid="integrated-child">Full width content</div>
      </FourZoneDirectionCShell>,
    );

    const main = screen.getByTestId("four-zone-central-workspace");
    expect(main.getAttribute("data-integrated-layout")).toBe("true");
    expect(main.className).not.toContain("p-6");
    expect(main.className).toContain("overflow-hidden");
    expect(main.className).toContain("flex");
    expect(main.className).toContain("flex-col");
    expect(main.className).not.toContain("overflow-y-auto");
    expect(main.style.overflowY).toBe("hidden");
  });

  it("E01-REQ-05b: retains p-6 and overflow-y-auto on desktop <main> with default props", () => {
    render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Plateforme"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={1440}
        labels={SHELL_LABELS}
        onSelectMenu={vi.fn()}
      >
        <div data-testid="padded-child">Default padded content</div>
      </FourZoneDirectionCShell>,
    );

    const main = screen.getByTestId("four-zone-central-workspace");
    expect(main.getAttribute("data-integrated-layout")).toBe("false");
    expect(main.className).toContain("p-6");
    expect(main.className).toContain("overflow-y-auto");
    expect(main.style.overflowY).toBe("auto");
  });

  it("handles mobile edge-to-edge padding and keeps mobile desktop-recommended banner inset", () => {
    const first = render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Plateforme"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={390}
        isDesktopOnlyRoute={true}
        integratedLayout={true}
        labels={SHELL_LABELS}
        onSelectMenu={vi.fn()}
      >
        <div>Mobile integrated legacy</div>
      </FourZoneDirectionCShell>,
    );

    const legacyMain = screen.getByTestId("four-zone-central-workspace");
    expect(legacyMain.className.split(/\s+/)).not.toContain("p-3");
    expect(legacyMain.className).toContain("pb-20");
    expect(screen.getByTestId("mobile-desktop-recommended-banner").className).toContain("mx-3");
    first.unmount();

    const second = render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Plateforme"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={390}
        shellMode="space"
        integratedLayout={true}
        labels={SHELL_LABELS}
        onSelectMenu={vi.fn()}
      >
        <div>Mobile integrated space</div>
      </FourZoneDirectionCShell>,
    );

    const spaceMain = screen.getByTestId("four-zone-central-workspace");
    expect(spaceMain.className.split(/\s+/)).not.toContain("p-3");
    expect(spaceMain.className).not.toContain("pb-20");
    expect(spaceMain.className).toContain("overflow-hidden");
    second.unmount();

    render(
      <FourZoneDirectionCShell
        activeMenuKey="cockpit"
        activeWorkspaceName="Plateforme"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={390}
        isDesktopOnlyRoute={true}
        labels={SHELL_LABELS}
        onSelectMenu={vi.fn()}
      >
        <div>Mobile default</div>
      </FourZoneDirectionCShell>,
    );

    const defaultMobileMain = screen.getByTestId("four-zone-central-workspace");
    expect(defaultMobileMain.className.split(/\s+/)).toContain("p-3");
    expect(defaultMobileMain.className).toContain("pb-20");
    expect(screen.getByTestId("mobile-desktop-recommended-banner").className).toContain("mb-3");
  });
});
