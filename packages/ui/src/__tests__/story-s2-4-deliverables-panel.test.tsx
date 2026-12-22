import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it } from "vitest";
import type {
  WorkspaceDeliverableItem,
  WorkspaceFiveTabsLabels,
} from "../primitives/WorkspaceFiveTabsAndExternalRebaseView";
import { DeliverablesTabPanel } from "../primitives/WorkspaceFiveTabsDeliverablesAndMembersPanels";

const LABELS_FR: WorkspaceFiveTabsLabels = {
  heading: "Mes Espaces",
  tabOverview: "Vue d'ensemble",
  tabDocumentsSources: "Documents & Sources",
  tabDeliverablesArtifacts: "Livrables & Artefacts",
  tabGlossaryRules: "Glossaire & Règles Métiers",
  tabMembersTeam: "Membres & Équipe",
  defaultDestinationTitle: "Emplacement d'enregistrement des livrables :",
  roleReferenceBadge: "RÉFÉRENCE",
  roleActiveBadge: "TRAVAIL EN COURS",
  modeReadOnlyBadge: "Consultation seule",
  modeReadWriteBadge: "Publication autorisée",
  waiverSectionTitle: "Adaptations Locales",
  inviolableEnterpriseLockNotice: "Règles générales verrouillées.",
  externalRebaseTitle: "Modifications Directes",
  humanAmendedBadge: "Modifié directement — Protégé",
  supersededMemlogNotice: "Les brouillons précédents ont été archivés.",
  registerWaiverCta: "Demander une adaptation",
  emptyDeliverablesText: "Aucun document livrable pour le moment.",
  deliverablesCatalogTitle: "Livrables validés de l'espace",
  deliverablesStatusTabsAriaLabel: "Statuts des livrables",
  deliverablesFilterAll: "Tous",
  deliverablesFilterValidated: "Validés",
  deliverablesFilterInReview: "En revue",
  deliverablesFilterDraft: "Brouillons",
  deliverablesSearchPlaceholder: "Rechercher un livrable, une URI CAS, un auteur…",
  deliverablesSearchAriaLabel: "Rechercher dans les livrables",
  deliverablesClearSearchAriaLabel: "Effacer la recherche",
  deliverablesFilteredCountZero: "0 livrable affiché",
  deliverablesFilteredCountSingular: "{count} livrable affiché",
  deliverablesFilteredCountPlural: "{count} livrables affichés",
  deliverablesNoMatchText: "Aucun livrable ne correspond à vos filtres.",
  deliverablesColDocument: "Document",
  deliverablesColVersion: "Version / Type",
  deliverablesColStatus: "Statut",
  deliverablesColAuthor: "Auteur",
  deliverablesColUpdated: "Mis à jour",
  deliverablesColActions: "Actions",
  deliverablesPreviewTooltip: "Aperçu du livrable",
  deliverablesPreviewAriaTemplate: "Aperçu {title}",
  deliverablesPreviewTitle: "Aperçu du livrable",
  deliverablesPreviewClose: "Fermer",
  deliverablesPreviewCasLabel: "URI CAS",
  deliverablesPreviewVersionLabel: "Version",
  deliverablesPreviewNoContent: "Aucun aperçu détaillé disponible pour ce livrable.",
  deliverablesPreviewAuthorLabel: "Auteur",
};

const RAW_UUID = "0195f000-0000-7000-8000-000000000244";

const SAMPLE_DELIVERABLES: readonly WorkspaceDeliverableItem[] = [
  {
    deliverableId: "deliv-1",
    title: "Dossier Architecture Cible",
    casUri: `orcia://workspaces/personal-${RAW_UUID}/artifacts/dossier-architecture@v1`,
    versionLabel: "@v1",
    status: "COMPLETED",
    type: "COACHING",
    sourceProcess: "wf-arch",
    author: "Alice Lead",
    updatedAt: "2026-12-20",
    previewContent: "Synthèse d'architecture validée avec ADR-012.",
  },
  {
    deliverableId: "deliv-2",
    title: "Revue Sécurité API",
    casUri: `orcia://workspaces/personal-${RAW_UUID}/artifacts/revue-securite@v1`,
    versionLabel: "@v1",
    status: "RUNNING",
    type: "FAST_PATH",
    sourceProcess: "wf-sec",
    author: "Bob SecOps",
    updatedAt: "2026-12-21",
    previewContent: "Contrôle OWASP en cours de revue humaine.",
  },
  {
    deliverableId: "deliv-3",
    title: "Note Produit Q1",
    casUri: `orcia://workspaces/personal-${RAW_UUID}/artifacts/note-produit@v1`,
    versionLabel: "@v1",
    status: "DRAFT",
    type: "COACHING",
    sourceProcess: "wf-prd",
    author: "Claire PM",
    updatedAt: "2026-12-22",
    previewContent: "Brouillon initial en cours de rédaction.",
  },
];

describe("S2.4 — DeliverablesTabPanel & DeliverablePreviewDialog", () => {
  it("E02-REQ-07a: filters 4 status tabs and search query across 6-column table with tabular count", () => {
    render(
      <DeliverablesTabPanel
        workspaceSlug="mon-espace-tech"
        defaultArtifactDestinationUri={`orcia://workspaces/personal-${RAW_UUID}/deliverables`}
        deliverables={SAMPLE_DELIVERABLES}
        rebasedChunks={[]}
        labels={LABELS_FR}
      />,
    );

    const dest = screen.getByTestId("workspace-deliverables-destination");
    expect(dest.textContent).toContain("orcia://workspaces/mon-espace-tech/deliverables");
    expect(dest.textContent).not.toContain(`personal-${RAW_UUID}`);

    const table = screen.getByTestId("workspace-deliverables-list");
    expect(table.tagName).toBe("TABLE");
    expect(table.querySelectorAll("thead th")).toHaveLength(6);

    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "3 livrables affichés",
    );

    // Filter to Validated
    fireEvent.click(screen.getByTestId("deliverables-status-tab-VALIDATED"));
    expect(screen.getByTestId("workspace-deliverable-item-deliv-1")).toBeDefined();
    expect(screen.queryByTestId("workspace-deliverable-item-deliv-2")).toBeNull();
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "1 livrable affiché",
    );

    // Back to ALL then search
    fireEvent.click(screen.getByTestId("deliverables-status-tab-ALL"));
    const searchInput = screen.getByTestId("deliverables-search-input");
    fireEvent.change(searchInput, { target: { value: "Bob SecOps" } });
    expect(screen.getByTestId("workspace-deliverable-item-deliv-2")).toBeDefined();
    expect(screen.queryByTestId("workspace-deliverable-item-deliv-1")).toBeNull();
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "1 livrable affiché",
    );

    // No match state
    fireEvent.change(searchInput, { target: { value: "zzz-introuvable" } });
    expect(screen.queryByTestId("workspace-deliverables-list")).toBeNull();
    expect(screen.getByTestId("workspace-deliverables-no-match")).toBeDefined();
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "0 livrable affiché",
    );

    // Clear restores all 3
    fireEvent.click(screen.getByTestId("deliverables-search-clear-btn"));
    expect(screen.getByTestId("deliverables-filtered-count").textContent).toBe(
      "3 livrables affichés",
    );
  });

  it("E02-REQ-07b: opens OrciaDialog preview with sanitized CAS URI, @v1 tag, status badge, and preview content", () => {
    render(
      <DeliverablesTabPanel
        workspaceSlug="mon-espace-tech"
        defaultArtifactDestinationUri="orcia://workspaces/mon-espace-tech/deliverables"
        deliverables={SAMPLE_DELIVERABLES}
        rebasedChunks={[]}
        labels={LABELS_FR}
      />,
    );

    fireEvent.click(screen.getByTestId("deliverable-preview-btn-deliv-1"));

    const dialog = screen.getByTestId("deliverable-preview-dialog");
    expect(dialog).toBeDefined();
    expect(dialog.textContent).toContain("Dossier Architecture Cible");
    expect(dialog.textContent).toContain("COMPLETED");
    expect(screen.getByTestId("deliverable-preview-cas-uri").textContent).toBe(
      "orcia://workspaces/mon-espace-tech/artifacts/dossier-architecture@v1",
    );
    expect(screen.getByTestId("deliverable-preview-cas-uri").textContent).not.toContain(
      `personal-${RAW_UUID}`,
    );
    expect(screen.getByTestId("deliverable-preview-version").textContent).toBe("@v1");
    expect(screen.getByTestId("deliverable-preview-content").textContent).toContain(
      "ADR-012",
    );

    fireEvent.click(screen.getByTestId("deliverable-preview-close-btn"));
    expect(screen.queryByTestId("deliverable-preview-dialog")).toBeNull();
  });

  it("E02-REQ-07c: renders HUMAN_AMENDED_EXTERNAL section with locked badge and deliverablesTabSlot intact", () => {
    render(
      <DeliverablesTabPanel
        workspaceSlug="mon-espace-tech"
        defaultArtifactDestinationUri="orcia://workspaces/mon-espace-tech/deliverables"
        deliverables={[]}
        rebasedChunks={[
          {
            chunkKey: "sec-auth",
            sectionTitle: "2. Authentification",
            status: "HUMAN_AMENDED_EXTERNAL",
            lockedAgainstAgentOverwrite: true,
          },
        ]}
        deliverablesTabSlot={<div data-testid="custom-deliverables-slot">Custom slot</div>}
        labels={LABELS_FR}
      />,
    );

    expect(screen.getByTestId("custom-deliverables-slot")).toBeDefined();
    expect(screen.getByTestId("workspace-external-rebase-section")).toBeDefined();
    expect(screen.getByTestId("rebased-chunk-sec-auth")).toBeDefined();
    const badge = screen.getByTestId("human-amended-badge-sec-auth");
    expect(badge.textContent).toContain("Modifié directement — Protégé");
    expect(badge.querySelector('[data-orcia-icon="lock"]')).not.toBeNull();
    expect(screen.queryByTestId("workspace-deliverables-empty-state")).toBeNull();
  });
});
