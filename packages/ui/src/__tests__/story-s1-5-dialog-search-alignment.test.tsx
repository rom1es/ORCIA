import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  RgaaModalDialog,
  TopHeaderSearchCommand,
  type RgaaModalDialogLabels,
  type TopHeaderSearchCommandLabels,
  type TopSearchHitItem,
} from "../index";

afterEach(() => {
  cleanup();
});

const MODAL_LABELS: RgaaModalDialogLabels = {
  cancelButtonLabel: "Annuler",
  submitButtonLabel: "Créer l'espace",
  closeButtonLabel: "Fermer",
  cancelCta: "Annuler",
  submitCta: "Créer l'espace",
  unsavedAlertTitle: "Modifications non enregistrées",
  unsavedAlertMessage: "Voulez-vous abandonner vos modifications ?",
  unsavedStayCta: "Continuer l'édition",
  unsavedDiscardCta: "Abandonner",
};

const SEARCH_LABELS: TopHeaderSearchCommandLabels = {
  modalTitle: "Recherche Globale (⌘K)",
  inputPlaceholder: "Rechercher…",
  scopeScreenLabel: "Cet écran",
  scopeWorkspaceLabel: "Cet Espace",
  scopeAllWorkspacesLabel: "Tous mes Espaces",
  speed1SectionTitle: "Correspondances exactes",
  speed2SectionTitle: "Passages proches par le sens",
  semanticCloseMatchBadge: "Passage proche",
  emptyResultsLabel: "Aucun résultat.",
  previewPaneTitle: "Aperçu rapide",
  deepLinkActionLabel: "Ouvrir ↵",
  openHelpColumnActionLabel: "Ouvrir l'aide",
  askAssistantFooterPrefix: "Poser",
  askAssistantFooterSuffix: "à Mon Assistant →",
  deepSearchCtaLabel: "Recherche sémantique",
  closeCta: "Fermer",
  familyLabels: {
    FOLDERS_DISCUSSIONS: "Dossiers",
    PROCESSES_EXECUTIONS: "Processus",
    AGENTS_TOOLS: "Agents",
    DELIVERABLES_ARTIFACTS: "Livrables",
    SOURCES_SNIPPETS: "Sources",
    ONTOLOGY_GLOSSARY: "Glossaire",
    HELP_ACTIONS: "Aide",
  },
};

const SPEED1_HITS: readonly TopSearchHitItem[] = [
  {
    itemId: "plat-cockpit",
    family: "HELP_ACTIONS",
    title: "Cockpit",
    snippet: "Hub de décision",
    workspaceId: "",
    screenRoute: "/cockpit",
    deepLinkUri: "/cockpit",
    speedTier: 1,
    lockedTop: true,
    score: 0.96,
    badge: null,
    highlightDurationMs: 2000,
    opensContextualHelpColumn: false,
  },
  {
    itemId: "plat-finops",
    family: "HELP_ACTIONS",
    title: "FinOps",
    snippet: "Suivi budgétaire",
    workspaceId: "",
    screenRoute: "/finops",
    deepLinkUri: "/finops",
    speedTier: 1,
    lockedTop: true,
    score: 0.95,
    badge: null,
    highlightDurationMs: 2000,
    opensContextualHelpColumn: false,
  },
];

describe("S1.5 — RgaaModalDialog token backdrop & TopHeaderSearchCommand OrciaDialog alignment", () => {
  it("uses var(--color-modal-backdrop) and forwards isSubmitting on RgaaModalDialog", () => {
    render(
      <RgaaModalDialog
        testId="create-workspace-modal"
        testIdPrefix="create-space"
        isOpen={true}
        title="Nouvel espace"
        isDirty={false}
        isSubmitting={true}
        labels={MODAL_LABELS}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
      >
        <div>Contenu</div>
      </RgaaModalDialog>,
    );

    const dialog = screen.getByTestId("create-workspace-modal");
    expect(dialog.getAttribute("style")).toContain("var(--color-modal-backdrop)");
    expect(dialog.getAttribute("style")).not.toContain("rgba(");

    const submitBtn = screen.getByTestId("create-space-submit-btn") as HTMLButtonElement;
    expect(submitBtn.disabled).toBe(true);
    expect(screen.getByTestId("create-space-submit-spinner")).toBeDefined();
  });

  it("applies OrciaDialog overlay/content/header styling to TopHeaderSearchCommand with a single cancel button", () => {
    const onClose = vi.fn();
    render(
      <TopHeaderSearchCommand
        labels={SEARCH_LABELS}
        speed1Hits={SPEED1_HITS}
        onClose={onClose}
      />,
    );

    const dialog = screen.getByTestId("top-header-search-command");
    expect(dialog.className).toContain("orcia-ds-dialog-content");
    expect(dialog.querySelector(".orcia-ds-header")).not.toBeNull();
    expect(dialog.querySelector(".orcia-ds-dialog-title")?.textContent).toBe(
      "Recherche Globale (⌘K)",
    );

    const overlay = document.querySelector(".orcia-ds-dialog-overlay");
    expect(overlay).not.toBeNull();

    // Only 1 close/cancel button inside the dialog (E2E assertMaxOneDialogCloseOrCancelButton invariant)
    const buttons = Array.from(dialog.querySelectorAll("button"));
    const closeOrCancelButtons = buttons.filter((btn) =>
      /fermer|annuler|close|cancel/i.test(btn.textContent ?? ""),
    );
    expect(closeOrCancelButtons).toHaveLength(1);
    expect(closeOrCancelButtons[0]?.getAttribute("data-testid")).toBe("cmdk-cancel-btn");

    // Clicking overlay closes cleanly when not dirty
    fireEvent.click(overlay!);
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("resets selectedIndex when query changes while preserving Speed 2 append stability", () => {
    const { rerender } = render(
      <TopHeaderSearchCommand
        labels={SEARCH_LABELS}
        speed1Hits={SPEED1_HITS}
        speed2Hits={[]}
        onQueryChange={vi.fn()}
      />,
    );

    const dialog = screen.getByTestId("top-header-search-command");
    fireEvent.keyDown(dialog, { key: "ArrowDown" });
    expect(screen.getByTestId("cmdk-results-list").getAttribute("data-selected-index")).toBe("1");

    // Speed 2 append does NOT reset selectedIndex
    rerender(
      <TopHeaderSearchCommand
        labels={SEARCH_LABELS}
        speed1Hits={SPEED1_HITS}
        speed2Hits={[
          {
            itemId: "s2-doc",
            family: "SOURCES_SNIPPETS",
            title: "Contrat",
            snippet: "Extrait sémantique",
            workspaceId: "ws-1",
            screenRoute: "/cockpit",
            deepLinkUri: "/cockpit",
            speedTier: 2,
            lockedTop: false,
            score: 0.88,
            badge: "Passage proche",
            highlightDurationMs: 2000,
            opensContextualHelpColumn: false,
          },
        ]}
        onQueryChange={vi.fn()}
      />,
    );
    expect(screen.getByTestId("cmdk-results-list").getAttribute("data-selected-index")).toBe("1");

    // Typing resets selectedIndex to 0
    fireEvent.change(screen.getByTestId("cmdk-search-input"), { target: { value: "fin" } });
    expect(screen.getByTestId("cmdk-results-list").getAttribute("data-selected-index")).toBe("0");
  });
});
