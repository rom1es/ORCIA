// @vitest-environment jsdom
import fs from "node:fs";
import path from "node:path";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  type UiWorkspacePackItem,
  WorkspacePacksPanel,
  type WorkspacePacksPanelLabels,
} from "../index";

const LABELS: WorkspacePacksPanelLabels = {
  cardTitle: "Packs actifs sur cet espace",
  cardSubtitle: "Activez les packs utiles à l'équipe.",
  emptyMessage: "Aucun pack disponible.",
  systemOriginBadge: "Système",
  customOriginBadge: "Personnalisé",
  activeBadge: "Actif",
  inactiveBadge: "Inactif",
  priorityPrefix: "Priorité #",
  moveUpAriaLabel: "Monter la priorité du pack",
  moveDownAriaLabel: "Descendre la priorité du pack",
  slotReadyBadge: "Prêt",
  slotUnboundBadge: "Sources à relier",
  slotOptionalUnboundBadge: "Connecteur optionnel libre",
  activateBtn: "Activer",
  deactivateBtn: "Désactiver",
  configureSlotsBtn: "Connecteurs",
  observerReadOnlyNotice: "Mode consultation seule.",
  activeCounterTemplate: "{active} / {total} pack(s) actif(s)",
  contributorReadOnlyNotice: "Mode consultation contributeur.",
  copyRequestBtn: "Copier la demande",
  copiedRequestFeedback: "Demande copiée.",
  connectSourcesCta: "Sources à relier →",
  connectSpecificSourcesPrefix: "Relier",
  unlockedCapabilitiesLabel: "Capacités débloquées",
  agentsCountTemplate: "{count} agent(s)",
  processesCountTemplate: "{count} processus",
  requiredSourcesLabel: "Sources attendues",
  noRequiredSourcesLabel: "Aucune source requise",
  toConnectTag: "(à relier)",
  tabsAriaLabel: "Statuts des packs",
  tabAllLabel: "Tous",
  tabActiveLabel: "Actifs",
  tabAvailableLabel: "Disponibles",
  searchPlaceholder: "Rechercher un pack, une source…",
  searchAriaLabel: "Rechercher un pack",
  clearSearchAriaLabel: "Effacer la recherche",
  viewModeAriaLabel: "Mode d’affichage des packs",
  cardsViewLabel: "Cartes",
  listViewLabel: "Liste",
  cardsViewTooltip: "Vue cartes",
  listViewTooltip: "Vue liste",
  emptyFilteredMessage: "Aucun pack ne correspond à vos filtres.",
  tableColPack: "Pack",
  tableColContent: "Contenu",
  tableColSources: "Sources attendues",
  tableColStatus: "Statut",
  tableColActions: "Actions",
  expandCatalogLabel: "Déplier",
  collapseCatalogLabel: "Replier",
};

const SAMPLE_PACKS: readonly UiWorkspacePackItem[] = [
  {
    bundleId: "b-sdlc",
    packId: "p-sdlc",
    slug: "sdlc",
    name: "Pack SDLC",
    version: "2.1.0",
    bundleKind: "SYSTEM",
    scopeType: "GLOBAL",
    scopeId: "global",
    status: "PUBLISHED",
    archiveSha256: "abc",
    description: "Ingénierie logicielle et revues PR.",
    isActive: true,
    priorityOrder: 1,
    declaredSlots: [
      {
        slotKey: "git_repo",
        scheme: "git",
        connectorKind: "GIT",
        sourceNature: "CODE",
        required: true,
        description: "Dépôt Git principal",
      },
    ],
    slotBindings: [],
    missingSlots: ["git_repo"],
    missingDatasourceSlots: [
      { slotId: "git_repo", connectorScheme: "git", required: true, label: "Dépôt Git" },
    ],
    readinessOk: false,
    agentsCount: 3,
    workflowsCount: 2,
  },
  {
    bundleId: "b-docs",
    packId: "p-docs",
    slug: "orcia-docs",
    name: "Pack Documentation",
    version: "1.4.0",
    bundleKind: "CUSTOM",
    scopeType: "WORKSPACE",
    scopeId: "ws-1",
    status: "PUBLISHED",
    archiveSha256: "def",
    description: "Bases documentaires et synthèses.",
    isActive: true,
    priorityOrder: 2,
    declaredSlots: [],
    slotBindings: [],
    missingSlots: [],
    readinessOk: true,
    agentsCount: 2,
    workflowsCount: 1,
  },
  {
    bundleId: "b-sec",
    packId: "p-sec",
    slug: "secops-audit",
    name: "Pack SecOps",
    version: "1.0.0",
    bundleKind: "SYSTEM",
    scopeType: "GLOBAL",
    scopeId: "global",
    status: "PUBLISHED",
    archiveSha256: "ghi",
    description: "Audits de sécurité et conformité.",
    isActive: false,
    priorityOrder: null,
    declaredSlots: [
      {
        slotKey: "siem_feed",
        scheme: "http",
        connectorKind: "SIEM",
        sourceNature: "LOGS",
        required: false,
        description: "Flux SIEM optionnel",
      },
    ],
    slotBindings: [],
    missingSlots: [],
    readinessOk: true,
    agentsCount: 1,
    workflowsCount: 1,
  },
];

afterEach(() => {
  cleanup();
});

describe("S2.1 — WorkspacePacksPanel integrated layout, tabs, search & Cards/List switcher", () => {
  it("preserves default card layout mode for Admin /admin?tab=packs compatibility", () => {
    render(
      <WorkspacePacksPanel
        packs={SAMPLE_PACKS}
        labels={LABELS}
        onToggleActivate={vi.fn()}
        onMovePriority={vi.fn()}
        onOpenSlotDrawer={vi.fn()}
      />,
    );

    const panel = screen.getByTestId("workspace-packs-panel");
    expect(panel.textContent).toContain("Packs actifs sur cet espace");
    expect(screen.queryByTestId("workspace-packs-search-input")).toBeNull();
    expect(screen.getByTestId("workspace-packs-active-counter").textContent).toBe(
      "2 / 3 pack(s) actif(s)",
    );
  });

  it("filters by status tabs, searches with clear button, and toggles Cartes / Liste with intact row actions", () => {
    const onToggleActivate = vi.fn();
    const onMovePriority = vi.fn();
    const onOpenSlotDrawer = vi.fn();
    const onNavigateToSources = vi.fn();

    render(
      <WorkspacePacksPanel
        layoutMode="integrated"
        integratedHeader={{
          testId: "space-packs-header",
          icon: "pack",
          title: "Packs de l'espace",
          subtitle: "Activez des packs métiers.",
        }}
        packs={SAMPLE_PACKS}
        labels={LABELS}
        onToggleActivate={onToggleActivate}
        onMovePriority={onMovePriority}
        onOpenSlotDrawer={onOpenSlotDrawer}
        onNavigateToSources={onNavigateToSources}
      />,
    );

    // Header & tabs
    const header = screen.getByTestId("space-packs-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("workspace-packs-active-counter").textContent).toBe(
      "2 / 3 pack(s) actif(s)",
    );

    // Status tab counts
    expect(screen.getByTestId("workspace-packs-tab-badge-all").textContent).toBe("3");
    expect(screen.getByTestId("workspace-packs-tab-badge-active").textContent).toBe("2");
    expect(screen.getByTestId("workspace-packs-tab-badge-available").textContent).toBe("1");

    // Filter active
    fireEvent.click(screen.getByTestId("workspace-packs-tab-active"));
    expect(screen.getByTestId("workspace-pack-row-sdlc")).toBeDefined();
    expect(screen.getByTestId("workspace-pack-row-orcia-docs")).toBeDefined();
    expect(screen.queryByTestId("workspace-pack-row-secops-audit")).toBeNull();

    // Filter available
    fireEvent.click(screen.getByTestId("workspace-packs-tab-available"));
    expect(screen.queryByTestId("workspace-pack-row-sdlc")).toBeNull();
    expect(screen.getByTestId("workspace-pack-row-secops-audit")).toBeDefined();

    // Back to all + search by slot description
    fireEvent.click(screen.getByTestId("workspace-packs-tab-all"));
    const searchInput = screen.getByTestId("workspace-packs-search-input") as HTMLInputElement;
    fireEvent.change(searchInput, { target: { value: "SIEM" } });
    expect(screen.getByTestId("workspace-pack-row-secops-audit")).toBeDefined();
    expect(screen.queryByTestId("workspace-pack-row-sdlc")).toBeNull();

    // Clear search
    fireEvent.click(screen.getByTestId("workspace-packs-search-clear"));
    expect(searchInput.value).toBe("");
    expect(screen.getByTestId("workspace-pack-row-sdlc")).toBeDefined();

    // Switch to List view
    fireEvent.click(screen.getByTestId("workspace-packs-view-list"));
    const table = screen.getByTestId("workspace-packs-table");
    const headers = within(table).getAllByRole("columnheader").map((h) => h.textContent);
    expect(headers).toEqual([
      "Pack",
      "Contenu",
      "Sources attendues",
      "Statut",
      "Actions",
    ]);

    // Actions in dense table
    fireEvent.click(screen.getByTestId("workspace-pack-move-down-sdlc"));
    expect(onMovePriority).toHaveBeenCalledWith("sdlc", "down");

    fireEvent.click(screen.getByTestId("workspace-pack-slots-btn-sdlc"));
    expect(onOpenSlotDrawer).toHaveBeenCalledWith(SAMPLE_PACKS[0]);

    fireEvent.click(screen.getByTestId("workspace-pack-toggle-secops-audit"));
    expect(onToggleActivate).toHaveBeenCalledWith(SAMPLE_PACKS[2]);

    fireEvent.click(screen.getByTestId("workspace-pack-connect-sources-sdlc"));
    expect(onNavigateToSources).toHaveBeenCalledTimes(1);

    // Compact 32x32 icon actions
    const slotsBtn = screen.getByTestId("workspace-pack-slots-btn-sdlc");
    expect(slotsBtn.className).toContain("w-8");
    expect(slotsBtn.className).toContain("h-8");

    // Empty filtered message
    fireEvent.change(searchInput, { target: { value: "does-not-exist-xyz" } });
    expect(screen.getByTestId("workspace-packs-empty").textContent).toBe(
      "Aucun pack ne correspond à vos filtres.",
    );
  });

  it("enforces read-only disabled controls in List mode for observers and contributors", () => {
    const { rerender } = render(
      <WorkspacePacksPanel
        layoutMode="integrated"
        packs={SAMPLE_PACKS}
        readOnlyObserver={true}
        labels={LABELS}
        onToggleActivate={vi.fn()}
        onMovePriority={vi.fn()}
        onOpenSlotDrawer={vi.fn()}
        onCopyRequest={vi.fn()}
      />,
    );

    expect(screen.getByTestId("workspace-packs-observer-banner")).toBeDefined();
    fireEvent.click(screen.getByTestId("workspace-packs-view-list"));
    expect((screen.getByTestId("workspace-pack-toggle-sdlc") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("workspace-pack-move-down-sdlc") as HTMLButtonElement).disabled).toBe(true);

    rerender(
      <WorkspacePacksPanel
        layoutMode="integrated"
        packs={SAMPLE_PACKS}
        readOnlyObserver={false}
        canManagePacks={false}
        labels={LABELS}
        onToggleActivate={vi.fn()}
        onMovePriority={vi.fn()}
        onOpenSlotDrawer={vi.fn()}
        onCopyRequest={vi.fn()}
      />,
    );

    expect(screen.getByTestId("workspace-packs-contributor-notice")).toBeDefined();
    expect((screen.getByTestId("workspace-pack-toggle-secops-audit") as HTMLButtonElement).disabled).toBe(true);
  });

  it("contains zero lucide-react imports, raw hex, rgba(), or text-white in WorkspacePacks primitives", () => {
    const files = [
      "WorkspacePacksPanel.tsx",
      "WorkspacePackCard.tsx",
      "WorkspacePacksTable.tsx",
    ];
    for (const file of files) {
      const content = fs.readFileSync(
        path.resolve(__dirname, "../primitives", file),
        "utf8",
      );
      expect(content).not.toContain("lucide-react");
      expect(content).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
      expect(content).not.toContain("rgba(");
      expect(content).not.toContain("text-white");
    }
  });
});
