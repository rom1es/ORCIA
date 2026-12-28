import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import {
  completeFirstBootAdminModal,
  createOrgUnitViaModal,
  createWorkspaceViaModal,
  renderOrciaRoute,
  resetShellTestState,
} from "./setup/shellTestHelpers";
import { seedVitestPlatformSetupState } from "./vitest.setup";

describe("@orcia/web Organization hierarchy, Workspaces studio, and F5 survival", () => {
  beforeEach(() => {
    resetShellTestState();
  });

  it("guides workspace creation from Cockpit New Space modal and dynamically unlocks workspace-scoped modules and runs", async () => {
    seedVitestPlatformSetupState(
      {
        org_units: [
          {
            id: "0192c4e0-0000-7000-8000-000000000101",
            name: "Équipe Socle",
            slug: "equipe-socle",
            level: "TEAM",
            parentId: null,
            billingEnabled: true,
          },
        ],
        ai_model_mappings: [],
      },
      { email: "admin@orcia.test", displayName: "Admin", roles: ["PLATFORM_ADMIN"] },
    );
    const { router } = await renderOrciaRoute("/cockpit");

    expect(await screen.findByTestId("cockpit-no-workspace-empty-state")).toBeDefined();
    expect((screen.getByTestId("platform-nav-item-finops") as HTMLButtonElement).disabled).toBe(true);

    await createWorkspaceViaModal({ name: "Mon Premier Espace" });
    await waitFor(() => {
      expect(screen.getByTestId("space-nav-item-assistant")).toBeDefined();
    });
    expect(screen.getByTestId("space-nav-item-processes")).toBeDefined();
    expect(screen.getByTestId("space-nav-item-reviews")).toBeDefined();
    expect(screen.getByTestId("space-nav-item-packs")).toBeDefined();
    expect(screen.getByTestId("topbar-breadcrumb").textContent).toContain("Mon Premier Espace");

    fireEvent.click(screen.getByTestId("sidebar-back-to-platform-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/cockpit");
      expect((screen.getByTestId("platform-nav-item-finops") as HTMLButtonElement).disabled).toBe(false);
    });
    expect(screen.getByTestId("topbar-breadcrumb").textContent).not.toContain("Mon Premier Espace");
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("3 / 6 complétées");
    expect(screen.queryByTestId("cockpit-launch-run-form")).toBeNull();
    expect(screen.getByTestId("cockpit-activity-feed-section")).toBeDefined();
  });

  it("supports Day-0 1st Admin 2-step onboarding, multi-team membership, Space Switcher navigation, and orphan-safe Team deletion", async () => {
    const { router } = await renderOrciaRoute("/admin");
    await completeFirstBootAdminModal();

    fireEvent.click(screen.getByTestId("platform-nav-item-organization"));
    expect(await screen.findByTestId("iam-org-units-empty-state")).toBeDefined();
    expect(screen.queryByTestId("admin-team-membership-summary-badge")).toBeNull();

    fireEvent.click(screen.getByTestId("topbar-notifications-toggle"));
    expect(screen.getByTestId("notification-center-item-setup-billing-team-missing").textContent).toContain("Aucune Équipe de facturation rattachée");
    fireEvent.click(screen.getByTestId("topbar-notifications-close"));

    await createOrgUnitViaModal({ name: "Direction Produit", expectedRowTestId: "org-unit-row-org-1" });
    await screen.findByTestId("open-create-org-unit-modal-btn");
    fireEvent.click(screen.getByTestId("open-create-org-unit-modal-btn"));
    fireEvent.change(screen.getByTestId("org-unit-level-select"), { target: { value: "TEAM" } });
    expect(screen.queryByTestId("org-unit-attach-admin-checkbox")).toBeNull();
    fireEvent.change(screen.getByTestId("org-unit-name-input"), { target: { value: "Équipe Core IA" } });
    fireEvent.click(screen.getByTestId("create-org-unit-btn"));
    await screen.findByTestId("org-unit-row-org-2");
    expect(screen.getByTestId("org-unit-row-org-2").textContent).toContain("Équipe Core IA");
    expect(screen.getByTestId("org-unit-billing-badge-org-2").textContent).toContain("Facturation FinOps active");

    await createOrgUnitViaModal({ name: "Équipe Data", level: "TEAM", expectedRowTestId: "org-unit-row-org-3" });
    expect(screen.getByTestId("org-unit-row-org-3").textContent).toContain("Équipe Data");
    expect(screen.getByTestId("org-unit-billing-badge-org-3").textContent).toContain("Facturation FinOps active");

    fireEvent.click(screen.getByTestId("manage-members-org-unit-btn-org-2"));
    expect(screen.getByTestId("org-unit-add-member-input")).toBeDefined();
    fireEvent.change(screen.getByTestId("org-unit-add-member-input"), { target: { value: "admin@orcia.test" } });
    fireEvent.click(screen.getByTestId("org-unit-add-member-btn"));
    fireEvent.click(screen.getByTestId("save-org-unit-members-btn"));
    await act(async () => { await Promise.resolve(); });
    expect(screen.getByTestId("org-unit-members-count-org-2").textContent).toContain("1 membre");
    expect(screen.getByTestId("org-unit-row-org-1").textContent).toContain("Direction Produit");
    expect(screen.getByTestId("manage-members-org-unit-btn-org-2")).toBeDefined();

    fireEvent.click(screen.getByTestId("sidebar-new-space-btn"));
    const submitWsBtn = (await screen.findByTestId("create-space-submit-btn")) as HTMLButtonElement;
    expect(submitWsBtn.disabled).toBe(false);
    expect(screen.queryByTestId("workspace-visibility-select")).toBeNull();

    const ownerTeamSelect = screen.getByTestId("create-space-billing-team-select") as HTMLSelectElement;
    expect(ownerTeamSelect.textContent).toContain("Équipe Core IA");
    expect(ownerTeamSelect.textContent).toContain("Équipe Data");
    fireEvent.change(ownerTeamSelect, { target: { value: "org-2" } });
    fireEvent.change(screen.getByTestId("create-space-name-input"), { target: { value: "Mon Bac à Sable R&D" } });
    fireEvent.click(submitWsBtn);
    await waitFor(() => {
      expect(router.state.location.pathname).toMatch(/^\/spaces\/.+\/assistant$/);
    });
    fireEvent.click(await screen.findByTestId("space-nav-item-settings"));
    expect((await screen.findByTestId("workspaces-active-title")).textContent).toBe("Mon Bac à Sable R&D");

    await createWorkspaceViaModal({ name: "Projet Socle IA", ownerTeamId: "org-2" });
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-space-switcher-trigger").textContent).toContain("Projet Socle IA");
    });
    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    const switcherMenu = await screen.findByTestId("sidebar-space-switcher-popover");
    expect(switcherMenu.textContent).toContain("Projet Socle IA");
    expect(switcherMenu.textContent).toContain("Mon Bac à Sable R&D");
    expect(switcherMenu.textContent).not.toContain("Tous mes espaces");

    const sandboxOption = Array.from(switcherMenu.querySelectorAll('[data-testid^="space-switcher-option-"]'))
      .find((el) => el.textContent?.includes("Mon Bac à Sable R&D"));
    expect(sandboxOption).toBeDefined();
    expect(sandboxOption?.getAttribute("data-testid")).not.toBe("space-switcher-option-ws-1");
    fireEvent.click(sandboxOption!);
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-space-switcher-trigger").textContent).toContain("Mon Bac à Sable R&D");
    });

    fireEvent.click(screen.getByTestId("sidebar-back-to-platform-btn"));
    fireEvent.click(await screen.findByTestId("platform-nav-item-organization"));
    await screen.findByTestId("delete-org-unit-btn-org-2");
    fireEvent.click(screen.getByTestId("delete-org-unit-btn-org-2"));
    expect((screen.getByTestId("confirm-delete-org-unit-btn-org-2") as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByTestId("org-unit-delete-blocked-banner").textContent).toContain("2 Espaces de Travail rattachés");
    expect(screen.getByTestId("org-unit-row-org-2")).toBeDefined();
    fireEvent.click(screen.getByTestId("cancel-delete-org-unit-btn-org-2"));
    expect(screen.queryByTestId("org-unit-delete-blocked-banner")).toBeNull();
  });

  it("delivers the redesigned Workspaces studio view under /spaces/$workspaceId/settings with UUIDv7 switcher, datasource attach, integrated Glossary promotion & F5 survival", async () => {
    const { unmount, router } = await renderOrciaRoute("/admin");
    expect(screen.queryByTestId("eight-menu-item-vocabulary")).toBeNull();
    await completeFirstBootAdminModal();

    fireEvent.click(screen.getByTestId("platform-nav-item-organization"));
    await createOrgUnitViaModal({ name: "Équipe Produit IA", level: "TEAM", expectedRowTestId: "org-unit-row-org-1" });
    expect(screen.queryByTestId("settings-tab-glossary")).toBeNull();
    expect(screen.queryByTestId("workspaces-legacy-technical-panels")).toBeNull();

    await createWorkspaceViaModal({ name: "Mon Labo Perso" });
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-space-switcher-trigger").textContent).toContain("Mon Labo Perso");
    });
    expect(screen.queryByTestId("create-space-name-input")).toBeNull();

    await createWorkspaceViaModal({ name: "Espace Produit" });
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-space-switcher-trigger").textContent).toContain("Espace Produit");
    });

    fireEvent.click(screen.getByTestId("sidebar-space-switcher-trigger"));
    const popover = await screen.findByTestId("sidebar-space-switcher-popover");
    const switcherBtns = Array.from(popover.querySelectorAll('[data-testid^="space-switcher-option-"]'));
    const ws1Btn = switcherBtns.find((o) => o.textContent?.includes("Mon Labo Perso"));
    const ws2Btn = switcherBtns.find((o) => o.textContent?.includes("Espace Produit"));
    expect(ws1Btn).toBeDefined();
    expect(ws2Btn).toBeDefined();
    const ws1Id = ws1Btn!.getAttribute("data-testid")!.replace("space-switcher-option-", "");
    const ws2Id = ws2Btn!.getAttribute("data-testid")!.replace("space-switcher-option-", "");
    expect(ws1Id).not.toBe("ws-1");
    expect(ws2Id).not.toBe("ws-2");
    expect(ws1Id).toMatch(/^[0-9a-f-]{36}$/);
    expect(ws2Id).toMatch(/^[0-9a-f-]{36}$/);
    expect(screen.queryByTestId("workspaces-active-switcher-select")).toBeNull();
    fireEvent.click(ws1Btn!);
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${ws1Id}/assistant`);
    });
    fireEvent.click(await screen.findByTestId("space-nav-item-settings"));
    expect((await screen.findByTestId("space-settings-header-title")).textContent).toBe("Paramètres");
    expect(screen.getByTestId("topbar-breadcrumb-link-1").textContent).toBe("Mon Labo Perso");

    expect(screen.queryByTestId(`workspace-card-phase-select-${ws1Id}`)).toBeNull();
    expect(screen.queryByTestId(`share-private-workspace-btn-${ws1Id}`)).toBeNull();
    expect(((await screen.findByTestId(`workspace-card-visibility-select-${ws1Id}`)) as HTMLSelectElement).disabled).toBe(false);
    expect(screen.getByTestId(`workspace-settings-visibility-badge-${ws1Id}`).textContent).toContain("Collectif");

    expect(screen.queryByTestId("workspace-detail-tabs-panel")).toBeNull();
    expect(screen.queryByTestId("workspace-five-tabs-strip")).toBeNull();
    fireEvent.click(screen.getByTestId("space-nav-item-sources"));
    expect(await screen.findByTestId("workspace-sources-empty-state")).toBeDefined();
    expect(screen.queryByTestId("sources-filter-pill-all")).toBeNull();
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));
    expect(screen.getByTestId("workspace-source-attach-modal")).toBeDefined();
    await waitFor(() => { expect((screen.getByTestId("modal-source-nature-select") as HTMLSelectElement).value).toBe("SOURCE_CODE"); });
    fireEvent.change(screen.getByTestId("modal-source-alias-input"), { target: { value: "Wiki Produit Interne" } });
    fireEvent.change(screen.getByTestId("modal-source-uri-input"), { target: { value: "https://confluence.orcia.fr/spaces/PROD" } });
    fireEvent.click(screen.getByTestId("modal-source-save-btn"));
    await waitFor(() => {
      expect(screen.getAllByText("Wiki Produit Interne").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByTestId("sources-filter-pill-all")).toBeDefined();
    });

    fireEvent.click(screen.getByTestId("space-nav-item-glossary"));
    fireEvent.click(await screen.findByTestId("space-glossary-tab-cascade"));
    const cascadeBar = await screen.findByTestId("glossary-inheritance-cascade-bar");
    expect(cascadeBar.querySelectorAll("svg").length).toBeGreaterThanOrEqual(1);
    expect(cascadeBar.textContent).toContain("Entreprise (Global)");
    expect(cascadeBar.textContent).toContain("Direction (BU)");
    expect(cascadeBar.textContent).toContain("Équipe (Équipe Produit IA)");
    expect(cascadeBar.textContent).toContain("Cet Espace (Mon Labo Perso)");
    expect(cascadeBar.textContent).not.toContain("1_ENTERPRISE");
    expect(cascadeBar.textContent).not.toContain("3_WORKSPACE");

    fireEvent.click(screen.getByTestId("space-glossary-tab-l4"));
    fireEvent.change(screen.getByTestId("workspace-glossary-term-input"), { target: { value: "Marge Brute Récurrente" } });
    fireEvent.change(screen.getByTestId("workspace-glossary-definition-input"), { target: { value: "Revenu récurrent mensuel diminué des coûts directs d'infrastructure IA." } });
    fireEvent.click(screen.getByTestId("workspace-glossary-submit-btn"));
    const conceptSlug = `4-workspace-${ws1Id}-marge-brute-r-currente`;
    expect((await screen.findByTestId(`glossary-concept-card-${conceptSlug}`)).textContent).toContain("Marge Brute Récurrente");
    expect(screen.getByTestId(`glossary-concept-level-badge-${conceptSlug}`).textContent).toContain("Mon Labo Perso");

    fireEvent.click(screen.getByTestId(`promote-glossary-concept-btn-${conceptSlug}`));
    await waitFor(() => {
      expect(screen.getByTestId(`promoted-glossary-badge-${conceptSlug}`).textContent).toContain("En attente de validation");
    });

    fireEvent.click(screen.getByTestId("space-nav-item-settings"));
    fireEvent.change(await screen.findByTestId("workspace-instructions-textarea"), { target: { value: "Toujours citer la source Wiki Produit Interne." } });
    await waitFor(() => { expect(screen.getByTestId("workspace-instructions-saved-badge").textContent).toContain("Enregistré"); });

    unmount();
    await renderOrciaRoute(`/spaces/${ws1Id}/settings`);
    expect((await screen.findByTestId(`workspace-settings-visibility-badge-${ws1Id}`)).textContent).toContain("Collectif");
    fireEvent.click(screen.getByTestId("space-nav-item-sources"));
    await waitFor(() => { expect(screen.getByTestId("workspace-detail-source-row-ds-1").textContent).toContain("Wiki Produit Interne"); });
    fireEvent.click(screen.getByTestId("space-nav-item-glossary"));
    await waitFor(() => {
      expect(screen.getByTestId(`glossary-concept-level-badge-${conceptSlug}`).textContent).toContain("Mon Labo Perso");
      expect(screen.getByTestId(`promoted-glossary-badge-${conceptSlug}`).textContent).toContain("En attente de validation");
    });
  });
});
