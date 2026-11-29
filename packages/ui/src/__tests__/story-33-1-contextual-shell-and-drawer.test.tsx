// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React, { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ContextualHelpColumnAndCenter,
  FourZoneDirectionCShell,
  type FourZoneDirectionCShellLabels,
  type PlatformSectionKey,
  type ShellSpaceSummaryItem,
  type SpaceSectionKey,
} from "../index";

afterEach(() => cleanup());

const LABELS: FourZoneDirectionCShellLabels = {
  brandName: "ORCIA",
  breadcrumbAriaLabel: "Fil d'Ariane",
  workspacePrefix: "Espace",
  searchTriggerPlaceholder: "Rechercher… (⌘K)",
  contextualHelpButtonLabel: "Aide",
  notificationsButtonLabel: "Notifications",
  notificationsDrawerTitle: "Notifications",
  notificationsEmptyText: "Aucune notification",
  sidebarAriaLabel: "Navigation principale",
  railCollapseLabel: "Replier le menu",
  railExpandLabel: "Déplier le menu",
  packSelectorLabel: "Pack",
  helpColumnTitle: "Aide Contextuelle",
  helpColumnExpectedTitle: "À propos",
  helpColumnExpectedBody: "Contenu d'aide",
  menuEntries: {
    cockpit: "Cockpit",
    assistant: "Assistant",
    processes: "Processus",
    agents: "Agents",
    spaces: "Espaces",
    organization: "Mon Organisation",
    finops: "FinOps",
    configuration: "Administration",
    help: "Aide",
  },
  contextual: {
    platformGroupLabel: "Plateforme",
    mySpacesGroupLabel: "Mes Espaces",
    personalSpaceLabel: "Mon espace personnel",
    backToPlatformLabel: "Retour Plateforme",
    newSpaceLabel: "Nouvel espace",
    filterSpacesPlaceholder: "Filtrer les espaces…",
    noSpacesMatchLabel: "Aucun espace",
    spaceWorkGroupLabel: "TRAVAIL",
    spaceConfigGroupLabel: "CONFIGURATION",
    switchSpaceAriaLabel: "Changer d'espace",
    platformSections: {
      cockpit: "Cockpit",
      organization: "Mon Organisation",
      finops: "FinOps",
      admin: "Administration",
      help: "Aide",
    },
    spaceSections: {
      assistant: "Assistant",
      processes: "Processus",
      reviews: "Revues",
      deliverables: "Livrables",
      sources: "Sources",
      agents: "Agents",
      glossary: "Glossaire",
      packs: "Packs",
      settings: "Paramètres",
    },
  },
};

const SPACES: readonly ShellSpaceSummaryItem[] = [
  { workspaceId: "ws-team-1", name: "Portail Paiement", isPersonal: false, billingTeamName: "Équipe Checkout", pendingReviewsCount: 3, connectedSourcesCount: 2, activePacksCount: 1 },
  { workspaceId: "ws-personal", name: "Mon espace privé", isPersonal: true, pendingReviewsCount: 0, connectedSourcesCount: 1, activePacksCount: 0 },
  { workspaceId: "ws-team-2", name: "Core Ledger", isPersonal: false, billingTeamName: "Équipe Core", pendingReviewsCount: 0, connectedSourcesCount: 0, activePacksCount: 2 },
  { workspaceId: "ws-team-3", name: "Facturation", isPersonal: false, billingTeamName: "Équipe Billing" },
  { workspaceId: "ws-team-4", name: "Conformité", isPersonal: false, billingTeamName: "Équipe Risk" },
];

describe("Story 33.1 — Contextual Shell Alternative A & OrciaDrawer (@orcia/ui)", () => {
  it("renders Platform Mode with personal pinned first, admin RBAC gating, >4 search filter, and breadcrumb isolation", () => {
    const onNavigatePlatform = vi.fn();
    const onEnterSpace = vi.fn();
    const onOpenNewSpaceModal = vi.fn();

    const { rerender } = render(
      <FourZoneDirectionCShell
        shellMode="platform"
        activePlatformSection="cockpit"
        spaces={SPACES}
        showAdminNav={false}
        onNavigatePlatform={onNavigatePlatform}
        onEnterSpace={onEnterSpace}
        onOpenNewSpaceModal={onOpenNewSpaceModal}
        activeMenuKey="cockpit"
        breadcrumbItems={[{ label: "Cockpit", route: "/cockpit" }]}
        activeWorkspaceName="ORCIA"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={1440}
        labels={LABELS}
        onSelectMenu={vi.fn()}
      >
        <div>Platform Body</div>
      </FourZoneDirectionCShell>,
    );

    expect(screen.getByTestId("sidebar-platform-mode")).toBeDefined();
    expect(screen.queryByTestId("platform-nav-item-admin")).toBeNull();
    expect(screen.getByTestId("sidebar-spaces-filter-input")).toBeDefined();
    expect(screen.getByTestId("sidebar-space-pending-ws-team-1").textContent).toBe("3");
    expect(screen.getByTestId("topbar-breadcrumb").textContent).not.toContain("Portail Paiement");
    expect(screen.getByTestId("topbar-breadcrumb").textContent).toContain("Cockpit");

    const spaceItems = Array.from(document.querySelectorAll('[data-testid^="sidebar-space-item-"]'));
    expect(spaceItems[0]?.getAttribute("data-testid")).toBe("sidebar-space-item-ws-personal");
    expect(spaceItems[0]?.getAttribute("data-personal")).toBe("true");

    fireEvent.click(screen.getByTestId("sidebar-new-space-btn"));
    expect(onOpenNewSpaceModal).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByTestId("sidebar-space-item-ws-team-1"));
    expect(onEnterSpace).toHaveBeenCalledWith("ws-team-1", "assistant");

    rerender(
      <FourZoneDirectionCShell
        shellMode="platform"
        activePlatformSection="cockpit"
        spaces={SPACES.slice(0, 2)}
        showAdminNav
        onNavigatePlatform={onNavigatePlatform}
        onEnterSpace={onEnterSpace}
        activeMenuKey="cockpit"
        breadcrumbItems={[{ label: "Cockpit", route: "/cockpit" }]}
        activeWorkspaceName="ORCIA"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={1440}
        labels={LABELS}
        onSelectMenu={vi.fn()}
      >
        <div>Platform Body</div>
      </FourZoneDirectionCShell>,
    );

    expect(screen.getByTestId("platform-nav-item-admin")).toBeDefined();
    expect(screen.queryByTestId("sidebar-spaces-filter-input")).toBeNull();
  });

  it("transitions to Space Mode with zero 'Tous mes espaces', searchable switcher, badges, '[' collapse (240->64px), and Space breadcrumbs", () => {
    function Harness() {
      const [section, setSection] = useState<SpaceSectionKey>("assistant");
      const [mode, setMode] = useState<"platform" | "space">("space");
      const [platformSec, setPlatformSec] = useState<PlatformSectionKey>("cockpit");
      const activeSpace = SPACES[0]!;
      return (
        <FourZoneDirectionCShell
          shellMode={mode}
          activePlatformSection={platformSec}
          activeSpaceSection={section}
          activeSpace={activeSpace}
          spaces={SPACES}
          showAdminNav
          onNavigatePlatform={(sec) => { setPlatformSec(sec); setMode("platform"); }}
          onEnterSpace={vi.fn()}
          onSelectSpaceSection={setSection}
          onOpenNewSpaceModal={vi.fn()}
          activeMenuKey="assistant"
          breadcrumbItems={
            mode === "space"
              ? [
                  { label: activeSpace.billingTeamName! },
                  { label: activeSpace.name, route: "/spaces/ws-team-1/assistant" },
                  { label: LABELS.contextual!.spaceSections[section] },
                ]
              : [{ label: "Cockpit", route: "/cockpit" }]
          }
          activeWorkspaceName={activeSpace.name}
          activePackKey=""
          availablePacks={[]}
          pendingDecisionsTotal={3}
          viewportWidth={1440}
          labels={LABELS}
          onSelectMenu={vi.fn()}
        >
          <input data-testid="editable-probe-input" aria-label="draft" />
        </FourZoneDirectionCShell>
      );
    }

    render(<Harness />);

    const sidebar = screen.getByTestId("four-zone-sidebar");
    expect(sidebar.style.width).toBe("var(--sidebar-expanded-width, 240px)");
    expect(screen.getByTestId("sidebar-space-mode")).toBeDefined();
    expect(screen.getByTestId("space-nav-badge-reviews").textContent).toBe("3");
    expect(screen.getByTestId("space-nav-badge-sources").textContent).toBe("2");
    expect(screen.getByTestId("space-nav-badge-packs").textContent).toBe("1");
    expect(screen.getByTestId("topbar-breadcrumb").textContent).toContain("Équipe Checkout");
    expect(screen.getByTestId("topbar-breadcrumb").textContent).toContain("Portail Paiement");

    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    const popover = screen.getByTestId("sidebar-space-switcher-popover");
    expect(popover.textContent).not.toContain("Tous mes espaces");
    expect(popover.textContent).not.toContain("scope-global");
    expect(screen.getByTestId("sidebar-space-switcher-new-space-btn")).toBeDefined();
    fireEvent.keyDown(document, { key: "Escape" });

    fireEvent.keyDown(screen.getByTestId("editable-probe-input"), { key: "[" });
    expect(sidebar.style.width).toBe("var(--sidebar-expanded-width, 240px)");
    fireEvent.keyDown(window, { key: "[" });
    expect(sidebar.style.width).toBe("var(--sidebar-collapsed-width, 64px)");

    fireEvent.click(screen.getByTestId("sidebar-back-to-platform-btn"));
    expect(screen.getByTestId("sidebar-platform-mode")).toBeDefined();
  });

  it("renders 300px OrciaDrawer help panel and <768px 260px single mobile drawer without bottom tab bar", () => {
    const helpNode = (
      <ContextualHelpColumnAndCenter
        mode="COLUMN_340PX" route="/spaces/ws-team-1/assistant" pack="default"
        redisCacheKey="help:ws-team-1" mergedLayers={["BASE"]} activeSectionId="sec-1"
        article={{
          resourceId: "help-1", uri: "orcia://help/assistant", title: "Aide", version: "1.0.0",
          lang: "fr", layer: "BASE", packName: null, boundRoutes: ["/spaces/ws-team-1/assistant"],
          summaryWhatFor: "Expliquer", stepByStepItems: ["Étape 1"], keyTermsItems: ["Terme"],
          faqItems: ["Question"], realExampleText: "Ex", commonPitfallsItems: ["Piège"],
          sections: [{ sectionId: "sec-1", title: "Section 1", body: "Corps" }], casKey: "cas-1", sha256: "abc",
        }}
        labels={{
          columnHeaderTitle: "Aide", centerHeaderTitle: "Centre", whatForSectionTitle: "À quoi ça sert",
          stepByStepAccordionTitle: "Étapes", keyTermsAccordionTitle: "Termes", faqAccordionTitle: "FAQ",
          askAssistantOnScreenCta: "Assistant", rollbackButtonLabel: "Annuler", rollbackCompletedPrefix: "OK",
          mergedLayersPrefix: "Couches", realExampleTitle: "Exemple", commonPitfallsTitle: "Pièges",
          technicalDetailsTitle: "Détails", versionLabel: "v", stepsBlockPrefix: "Étape",
          stepsBlockSuffix: "", targetedHelpBadgeLabel: "Ciblé",
          layerLabels: { BASE: "SYS", PACK: "PACK", WORKSPACE: "WS", USER: "USER" },
        }}
        onAskAssistantOnScreen={vi.fn()} onRollbackVersion={vi.fn()}
      />
    );

    const { rerender } = render(
      <FourZoneDirectionCShell
        shellMode="space" activeSpaceSection="assistant" activeSpace={SPACES[0]!} spaces={SPACES}
        showAdminNav={false} activeMenuKey="assistant" activeWorkspaceName="Portail Paiement"
        activePackKey="" availablePacks={[]} pendingDecisionsTotal={0} viewportWidth={1440}
        labels={LABELS} helpColumnContent={helpNode} onSelectMenu={vi.fn()}
      >
        <div>Body</div>
      </FourZoneDirectionCShell>,
    );

    const helpCol = screen.getByTestId("four-zone-contextual-help-column");
    expect(helpCol.style.width).toBe("var(--help-drawer-width, 300px)");
    expect(screen.getByTestId("contextual-help-hybrid-panel")).toBeDefined();

    fireEvent.click(screen.getByTestId("topbar-contextual-help-toggle"));
    expect(screen.queryByTestId("four-zone-contextual-help-column")).toBeNull();

    rerender(
      <FourZoneDirectionCShell
        shellMode="space"
        activeSpaceSection="assistant"
        activeSpace={SPACES[0]!}
        spaces={SPACES}
        showAdminNav={false}
        activeMenuKey="assistant"
        activeWorkspaceName="Portail Paiement"
        activePackKey=""
        availablePacks={[]}
        pendingDecisionsTotal={0}
        viewportWidth={390}
        labels={LABELS}
        onSelectMenu={vi.fn()}
      >
        <div>Mobile Body</div>
      </FourZoneDirectionCShell>,
    );

    expect(screen.queryByTestId("mobile-bottom-tab-bar")).toBeNull();
    fireEvent.click(screen.getByTestId("mobile-menu-drawer-toggle"));
    const mobileDrawer = screen.getByTestId("mobile-navigation-drawer");
    expect(mobileDrawer.className).toContain("w-[260px]");
    expect(mobileDrawer.className).toContain("max-w-[85vw]");
  });
});
