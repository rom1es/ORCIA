import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ConfiguredOrgUnit } from "../components/platformSetupStorageHelpers";
import { CreateWorkspaceCard } from "../features/workspaces/CreateWorkspaceCard";
import { DICTIONARIES, formatI18nTemplate } from "../i18n";

const BU_UNIT: ConfiguredOrgUnit = {
  id: "0195f000-0000-7000-8000-000000000101",
  name: "Direction Produit",
  slug: "direction-produit",
  level: "BU",
  parentId: "scope-global",
};

const TEAM_ALPHA: ConfiguredOrgUnit = {
  id: "0195f000-0000-7000-8000-000000000201",
  name: "Équipe Alpha",
  slug: "equipe-alpha",
  level: "TEAM",
  parentId: BU_UNIT.id,
};

const TEAM_BETA: ConfiguredOrgUnit = {
  id: "0195f000-0000-7000-8000-000000000202",
  name: "Équipe Beta",
  slug: "equipe-beta",
  level: "TEAM",
  parentId: BU_UNIT.id,
};

describe("CreateWorkspaceCard", () => {
  it("shows no-team warning, navigates to settings, opens contextual help, and omits ownerOrgUnitId when orgUnits is empty", async () => {
    const frCopy = DICTIONARIES.fr.featureWorkspaces.createCard;
    const openHelpSection = vi.fn();
    const onNavigateToSettings = vi.fn();
    const onCreateWorkspace = vi.fn(async () => undefined);

    render(
      <CreateWorkspaceCard
        isFr={true}
        orgUnits={[]}
        activeScopeName="Plateforme Globale"
        activeScopeCategoryLabel="Global"
        openHelpSection={openHelpSection}
        onNavigateToSettings={onNavigateToSettings}
        onCreateWorkspace={onCreateWorkspace}
      />,
    );

    expect(screen.getByTestId("create-workspace-panel")).toBeDefined();
    expect(screen.getByText(frCopy.title)).toBeDefined();
    expect(screen.getByTestId("workspace-active-scope-banner").textContent).toBe(
      "Global : Plateforme Globale",
    );
    expect(screen.getByTestId("workspace-no-billing-team-warning")).toBeDefined();
    expect(screen.getByText(frCopy.noTeamBannerText)).toBeDefined();

    const submitBtn = screen.getByTestId("create-workspace-submit-btn") as HTMLButtonElement;
    expect(submitBtn.disabled).toBe(true);
    expect(submitBtn.title).toBe(frCopy.disabledReasonNoTeam);

    fireEvent.click(screen.getByTestId("contextual-info-trigger-workspace-sources"));
    expect(openHelpSection).toHaveBeenCalledWith("workspace-sources");

    fireEvent.click(screen.getByTestId("workspace-go-create-team-btn"));
    expect(onNavigateToSettings).toHaveBeenCalledTimes(1);

    const nameInput = screen.getByTestId("workspace-name-input") as HTMLInputElement;
    fireEvent.change(nameInput, { target: { value: "   " } });
    fireEvent.submit(screen.getByTestId("create-workspace-form"));
    expect(onCreateWorkspace).not.toHaveBeenCalled();

    fireEvent.change(nameInput, { target: { value: "  Core Data Lab  " } });
    expect(submitBtn.disabled).toBe(false);
    expect(submitBtn.title).toBe("");
    fireEvent.submit(screen.getByTestId("create-workspace-form"));

    await waitFor(() => {
      expect(onCreateWorkspace).toHaveBeenCalledWith({
        name: "Core Data Lab",
        slug: "core-data-lab",
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
      });
    });

    expect((screen.getByTestId("workspace-name-input") as HTMLInputElement).value).toBe("");
    expect((screen.getByTestId("workspace-slug-input") as HTMLInputElement).value).toBe("");
  });

  it("falls back to the last BU unit when no TEAM unit exists", async () => {
    const onCreateWorkspace = vi.fn(async () => undefined);

    render(
      <CreateWorkspaceCard
        isFr={false}
        orgUnits={[BU_UNIT]}
        activeScopeName="Direction Produit"
        activeScopeCategoryLabel="BU"
        openHelpSection={vi.fn()}
        onNavigateToSettings={vi.fn()}
        onCreateWorkspace={onCreateWorkspace}
      />,
    );

    const enCopy = DICTIONARIES.en.featureWorkspaces.createCard;
    expect(screen.getByText(enCopy.title)).toBeDefined();
    expect(screen.getByTestId("workspace-no-billing-team-warning")).toBeDefined();

    fireEvent.change(screen.getByTestId("workspace-name-input"), {
      target: { value: "Sandbox Space" },
    });
    fireEvent.submit(screen.getByTestId("create-workspace-form"));

    await waitFor(() => {
      expect(onCreateWorkspace).toHaveBeenCalledWith({
        name: "Sandbox Space",
        slug: "sandbox-space",
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        ownerOrgUnitId: BU_UNIT.id,
      });
    });
  });

  it("renders billing teams, submits custom slug/visibility/phase/team in English, and resets form", async () => {
    const enCopy = DICTIONARIES.en.featureWorkspaces.createCard;
    const onCreateWorkspace = vi.fn(async () => undefined);

    render(
      <CreateWorkspaceCard
        isFr={false}
        orgUnits={[BU_UNIT, TEAM_ALPHA, TEAM_BETA]}
        activeScopeName="Direction Produit"
        activeScopeCategoryLabel="Direction"
        openHelpSection={vi.fn()}
        onNavigateToSettings={vi.fn()}
        onCreateWorkspace={onCreateWorkspace}
      />,
    );

    expect(screen.queryByTestId("workspace-no-billing-team-warning")).toBeNull();

    const submitBtn = screen.getByTestId("create-workspace-submit-btn") as HTMLButtonElement;
    expect(submitBtn.disabled).toBe(true);
    expect(submitBtn.title).toBe(enCopy.disabledReasonWithTeam);

    const teamSelect = screen.getByTestId("workspace-owner-team-select") as HTMLSelectElement;
    expect(teamSelect.value).toBe(TEAM_ALPHA.id);
    expect(
      screen.getByText(
        formatI18nTemplate(enCopy.billingTeamOptionTemplate, { name: TEAM_BETA.name }),
      ),
    ).toBeDefined();

    fireEvent.change(screen.getByTestId("workspace-name-input"), {
      target: { value: "  SecOps Vault  " },
    });
    fireEvent.change(screen.getByTestId("workspace-slug-input"), {
      target: { value: "  secops-vault-custom  " },
    });
    fireEvent.change(teamSelect, { target: { value: TEAM_BETA.id } });
    fireEvent.change(screen.getByTestId("workspace-visibility-select"), {
      target: { value: "CONFIDENTIAL_RESTRICTED" },
    });
    fireEvent.change(screen.getByTestId("workspace-phase-select"), {
      target: { value: "RUN" },
    });

    fireEvent.submit(screen.getByTestId("create-workspace-form"));

    await waitFor(() => {
      expect(onCreateWorkspace).toHaveBeenCalledWith({
        name: "SecOps Vault",
        slug: "secops-vault-custom",
        visibilityMode: "CONFIDENTIAL_RESTRICTED",
        lifecyclePhase: "RUN",
        ownerOrgUnitId: TEAM_BETA.id,
      });
    });

    expect((screen.getByTestId("workspace-name-input") as HTMLInputElement).value).toBe("");
    expect((screen.getByTestId("workspace-slug-input") as HTMLInputElement).value).toBe("");
  });
});
