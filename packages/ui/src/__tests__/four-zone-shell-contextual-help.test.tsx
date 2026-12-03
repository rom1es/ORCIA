import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import {
  ContextualHelpColumnAndCenter,
  type ContextualHelpColumnAndCenterLabels,
  ContextualInfoTriggerButton,
  FourZoneDirectionCShell,
  type FourZoneDirectionCShellLabels,
} from "../index";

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

const CONTEXTUAL_HELP_LABELS: ContextualHelpColumnAndCenterLabels = {
  columnHeaderTitle: "Aide Contextuelle",
  centerHeaderTitle: "Centre d'Aide",
  whatForSectionTitle: "À quoi sert cet écran ?",
  stepByStepAccordionTitle: "Guide pas-à-pas",
  keyTermsAccordionTitle: "Points clés",
  faqAccordionTitle: "Questions fréquentes",
  askAssistantOnScreenCta: "Poser une question à Mon Assistant",
  rollbackButtonLabel: "Revenir à la version précédente",
  rollbackCompletedPrefix: "Version précédente restaurée :",
  mergedLayersPrefix: "Origine :",
  realExampleTitle: "Un exemple réel",
  commonPitfallsTitle: "Ce qui coince souvent",
  technicalDetailsTitle: "Détails techniques",
  versionLabel: "Version",
  layerLabels: { BASE: "Base", PACK: "Pack", WORKSPACE: "Espace", USER: "Utilisateur" },
  stepsBlockPrefix: "En",
  stepsBlockSuffix: "gestes",
  targetedHelpBadgeLabel: "Aide ciblée",
};

describe("4-Zone Direction C Shell — Hybrid Contextual Help & Scroll Isolation", () => {
  it("Story 9.5 — renders Hybrid Contextual Help (340px column + /help center) with 4-layer merge, 3 accordions, assistant screen link, and 1-click Rollback @v(N-1)", () => {
    const helpLabels: ContextualHelpColumnAndCenterLabels = {
      columnHeaderTitle: "❓ Aide Contextuelle (340px)",
      centerHeaderTitle: "Centre d'Aide & Gouvernance (/help)",
      whatForSectionTitle: "À quoi sert cet écran ?",
      stepByStepAccordionTitle: "Pas-à-pas opérationnel",
      keyTermsAccordionTitle: "Termes clés du Pack",
      faqAccordionTitle: "Questions fréquentes",
      askAssistantOnScreenCta:
        "Poser une question à l'assistant sur cet écran →",
      rollbackButtonLabel: "⏪ Rollback",
      rollbackCompletedPrefix: "Version restaurée :",
      mergedLayersPrefix: "Fusion 4 couches :",
      realExampleTitle: "Un exemple réel",
      commonPitfallsTitle: "Ce qui coince souvent",
      technicalDetailsTitle: "Détails techniques",
      versionLabel: "Version",
      layerLabels: { BASE: "Base", PACK: "Pack", WORKSPACE: "Espace", USER: "Utilisateur" },
      stepsBlockPrefix: "En",
      stepsBlockSuffix: "gestes",
      targetedHelpBadgeLabel: "Aide ciblée",
    };

    const onAskAssistantOnScreen = vi.fn();
    const onRollbackVersion = vi.fn();

    render(
      <ContextualHelpColumnAndCenter
        mode="COLUMN_340PX"
        route="/mes-espaces/$id/sources"
        pack="orcia-pack-sdlc"
        redisCacheKey="help:route:/mes-espaces/$id/sources:orcia-pack-sdlc:fr"
        mergedLayers={["BASE", "PACK", "WORKSPACE"]}
        rollbackAvailable={true}
        isAdmin={true}
        article={{
          resourceId: "orcia://pack/sdlc/help/fr/spaces-sources",
          uri: "orcia://pack/sdlc/help/fr/spaces-sources@2.0.0",
          title: "Brancher & synchroniser vos Sources (Pack SDLC)",
          version: "2.0.0",
          previousVersion: "1.1.0",
          lang: "fr",
          layer: "PACK",
          packName: "orcia-pack-sdlc",
          boundRoutes: ["/mes-espaces/$id/sources", "/spaces/sources"],
          summaryWhatFor:
            "Configurez les dépôts Git, projets Jira et espaces Confluence pour l'ontologie N1–N4.",
          stepByStepItems: [
            "Connectez votre dépôt Git via un jeton Passthrough.",
            "Lancez l'indexation incrémentale SHA-256.",
          ],
          keyTermsItems: [
            "Passthrough OIDC : jeton individuel utilisateur.",
            "CAS SHA-256 : stockage adressable par le contenu.",
          ],
          faqItems: [
            "Comment forcer une resynchronisation ? Cliquez sur Tester la connexion.",
          ],
          casKey: "cas/aaaa0000aaaa0000",
          sha256: "a".repeat(64),
        }}
        labels={helpLabels}
        onAskAssistantOnScreen={onAskAssistantOnScreen}
        onRollbackVersion={onRollbackVersion}
      />,
    );

    const panel = screen.getByTestId("contextual-help-hybrid-panel");
    expect(panel.getAttribute("data-mode")).toBe("COLUMN_340PX");
    expect(
      screen.getByTestId("contextual-help-merged-layers").textContent,
    ).toContain("Base / Pack / Espace");
    expect(
      screen.getByTestId("contextual-help-what-for-box").textContent,
    ).toContain("À quoi sert cet écran ?");

    // Toggle FAQ accordion (closed by default -> open)
    expect(screen.queryByTestId("help-accordion-faq-content")).toBeNull();
    fireEvent.click(screen.getByTestId("help-accordion-faq-btn"));
    expect(
      screen.getByTestId("help-accordion-faq-content").textContent,
    ).toContain("resynchronisation");

    // 1-click Rollback to @v(N-1) (1.1.0)
    fireEvent.click(screen.getByTestId("contextual-help-rollback-btn"));
    expect(onRollbackVersion).toHaveBeenCalledWith(
      "orcia://pack/sdlc/help/fr/spaces-sources",
    );
    expect(
      screen.getByTestId("contextual-help-version-pill").textContent,
    ).toBe("v1.1.0");
    expect(
      screen.getByTestId("contextual-help-rollback-banner").textContent,
    ).toContain("v1.1.0");

    // Ask Assistant about current screen
    fireEvent.click(screen.getByTestId("contextual-help-ask-assistant-btn"));
    expect(onAskAssistantOnScreen).toHaveBeenCalledWith(
      "/mes-espaces/$id/sources",
      expect.stringContaining("/mes-espaces/$id/sources"),
    );
  });

  it("renders ContextualInfoTriggerButton ('i'), opens controlled FourZoneDirectionCShell help column on click, and highlights activeSectionId in ContextualHelpColumnAndCenter", () => {
    function ControlledShellHarness() {
      const [helpOpen, setHelpOpen] = React.useState(false);
      const [activeSectionId, setActiveSectionId] = React.useState<string | null>(null);

      return (
        <FourZoneDirectionCShell
          activeMenuKey="configuration"
          activeWorkspaceName="Portail Paiement"
          activePackKey="orcia-pack-sdlc"
          availablePacks={["orcia-pack-sdlc"]}
          userDisplayName="Hélène PM"
          userHatLabel="Product Manager"
          pendingDecisionsTotal={2}
          viewportWidth={1280}
          helpColumnOpen={helpOpen}
          onHelpColumnOpenChange={setHelpOpen}
          onSelectMenu={vi.fn()}
          labels={SHELL_LABELS}
          helpColumnContent={
            <ContextualHelpColumnAndCenter
              mode="COLUMN_340PX"
              route="/settings"
              pack="orcia-pack-sdlc"
              redisCacheKey="help:route:/settings:orcia-pack-sdlc:fr"
              mergedLayers={["BASE"]}
              rollbackAvailable={false}
              isAdmin={true}
              activeSectionId={activeSectionId}
              article={{
                resourceId: "orcia://system/help/fr/settings",
                uri: "orcia://system/help/fr/settings@1.0.0",
                title: "Organisation & Habilitations",
                version: "1.0.0",
                previousVersion: "1.0.0",
                lang: "fr",
                layer: "BASE",
                packName: "orcia-pack-sdlc",
                boundRoutes: ["/settings"],
                summaryWhatFor: "Gérez votre organigramme et les droits d'accès.",
                stepByStepItems: ["Créez une BU puis une Équipe."],
                keyTermsItems: ["6 actions : Créer, Consulter, Modifier, Supprimer, Exécuter, Déléguer."],
                faqItems: ["Comment supprimer une BU ? Retirez d'abord ses équipes."],
                sections: [
                  {
                    sectionId: "iam-org-tree",
                    title: "Organigramme (BU & Équipes)",
                    body: "Structurez vos Directions (BU) et Équipes rattachées.",
                    category: "steps",
                  },
                  {
                    sectionId: "iam-role-grants",
                    title: "Attribution des droits",
                    body: "Attribuez les 6 actions (Créer, Consulter, Modifier, Supprimer, Exécuter, Déléguer).",
                    category: "terms",
                  },
                ],
                casKey: "cas/settings",
                sha256: "b".repeat(64),
              }}
              labels={CONTEXTUAL_HELP_LABELS}
            />
          }
        >
          <div>
            <h2>
              Organigramme{" "}
              <ContextualInfoTriggerButton
                sectionId="iam-org-tree"
                label="Voir l'aide sur l'organigramme"
                onOpenHelpSection={(secId) => {
                  setActiveSectionId(secId);
                  setHelpOpen(true);
                }}
              />
            </h2>
          </div>
        </FourZoneDirectionCShell>
      );
    }

    render(<ControlledShellHarness />);

    // Initially closed
    expect(screen.queryByTestId("four-zone-contextual-help-column")).toBeNull();

    // Click the 'i' info trigger button (wireframe SVG)
    const triggerBtn = screen.getByTestId("contextual-info-trigger-iam-org-tree");
    expect(triggerBtn.querySelector("svg")).not.toBeNull();
    expect(triggerBtn.getAttribute("aria-label")).toBe("Voir l'aide sur l'organigramme");
    fireEvent.click(triggerBtn);

    // Right-hand contextual help column is now open and the targeted section is highlighted
    const helpColumn = screen.getByTestId("four-zone-contextual-help-column");
    const centralWorkspace = screen.getByTestId("four-zone-central-workspace");
    expect(helpColumn).toBeDefined();
    expect(centralWorkspace.style.overflowY).toBe("auto");
    expect(helpColumn.style.overflowY).toBe("auto");

    const activeSection = screen.getByTestId("help-section-iam-org-tree");
    expect(activeSection.getAttribute("data-active")).toBe("true");
    expect(activeSection.textContent).toContain("Organigramme (BU & Équipes)");

    const inactiveSection = screen.getByTestId("help-section-iam-role-grants");
    expect(inactiveSection.getAttribute("data-active")).toBe("false");
  });

  it("isolates vertical scrolling between Zone 3 (main workspace) and Zone 4 (contextual help) and pins the activeSectionId triggered via 'i' to the top of the help sections list without scrolling window", () => {
    const windowScrollSpy = vi.spyOn(window, "scrollTo");

    function PinnedHelpHarness() {
      const [activeSectionId, setActiveSectionId] = React.useState<string | null>(null);
      return (
        <FourZoneDirectionCShell
          activeMenuKey="configuration"
          activeWorkspaceName="Plateforme Globale"
          activePackKey="orcia-core"
          availablePacks={[]}
          userDisplayName="Romain"
          userHatLabel="Administrateur"
          pendingDecisionsTotal={0}
          viewportWidth={1440}
          helpColumnOpen={true}
          onSelectMenu={vi.fn()}
          labels={SHELL_LABELS}
          helpColumnContent={
            <ContextualHelpColumnAndCenter
              mode="COLUMN_340PX"
              route="/settings"
              pack="orcia-core"
              redisCacheKey="help:route:/settings:core:fr"
              mergedLayers={["BASE", "PACK"]}
              activeSectionId={activeSectionId}
              article={{
                resourceId: "help-configuration",
                uri: "orcia://packs/core/help/configuration/fr",
                title: "Configuration",
                version: "1.0.0",
                lang: "fr",
                layer: "PACK",
                packName: "orcia-core",
                boundRoutes: ["/settings"],
                summaryWhatFor: "Paramétrez votre plateforme.",
                stepByStepItems: ["Étape 1"],
                keyTermsItems: ["Terme 1"],
                faqItems: ["FAQ 1"],
                sections: [
                  {
                    sectionId: "iam-org-tree",
                    title: "Structure de l'organisation",
                    body: "Directions et Espaces.",
                    category: "steps",
                  },
                  {
                    sectionId: "ai-models-overview",
                    title: "Modèles IA : Fournisseur & URL API",
                    body: "Configurez et testez vos modèles IA.",
                    category: "steps",
                  },
                  {
                    sectionId: "audit-overview",
                    title: "Journal d'activité",
                    body: "Consultez l'historique.",
                    category: "faq",
                  },
                ],
                casKey: "cas/help_v1",
                sha256: "c".repeat(64),
              }}
              labels={CONTEXTUAL_HELP_LABELS}
            />
          }
        >
          <div>
            <ContextualInfoTriggerButton
              sectionId="audit-overview"
              label="Voir l'aide sur le journal d'activité"
              onOpenHelpSection={(secId) => setActiveSectionId(secId)}
            />
          </div>
        </FourZoneDirectionCShell>
      );
    }

    render(<PinnedHelpHarness />);

    const sectionsList = screen.getByTestId("contextual-help-sections-list");
    // Before clicking 'i', sections are in original order: iam-org-tree first, audit-overview last
    expect(sectionsList.children[0]?.getAttribute("data-testid")).toBe(
      "help-section-iam-org-tree",
    );
    expect(sectionsList.children[2]?.getAttribute("data-testid")).toBe(
      "help-section-audit-overview",
    );

    windowScrollSpy.mockClear();

    // Click 'i' for audit-overview (originally at the bottom)
    fireEvent.click(screen.getByTestId("contextual-info-trigger-audit-overview"));

    // 1. audit-overview is now pinned at the very top (index 0) of contextual-help-sections-list with the "Aide ciblée" badge
    expect(sectionsList.children[0]?.getAttribute("data-testid")).toBe(
      "help-section-audit-overview",
    );
    expect(sectionsList.children[0]?.getAttribute("data-active")).toBe("true");
    expect(screen.getByTestId("contextual-help-pinned-active-badge").textContent).toBe(
      "Aide ciblée",
    );

    // 2. Window scroll was NEVER called (main screen never loses its scroll position)
    expect(windowScrollSpy).not.toHaveBeenCalled();
  });
});
