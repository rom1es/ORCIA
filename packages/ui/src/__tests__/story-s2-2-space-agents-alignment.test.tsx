import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React, { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AgentsAndSkillsManagerView,
  type UiManagedAgentItem,
  type UiManagedSkillItem,
} from "../index";
import { TEST_AGENTS_AND_SKILLS_LABELS as TEST_LABELS } from "./agentsAndSkillsLabelsFixture";

const SKILLS_FIXTURE: readonly UiManagedSkillItem[] = [
  {
    skillId: "skill-arch",
    slug: "revue-arch",
    commandHandle: "/revue-arch",
    name: "Revue Architecture",
    objective: "Contrôler les patterns",
    inputParameters: ["dossier"],
    instructions: "Analyser le repo",
    expectedOutputFormat: "Markdown",
    visibilityScope: "PACK",
    sourcePackKey: "orcia-pack-sdlc",
  },
  {
    skillId: "skill-sec",
    slug: "audit-sec",
    commandHandle: "/audit-sec",
    name: "Audit Sécurité",
    objective: "Détecter les failles",
    inputParameters: ["diff"],
    instructions: "Vérifier OWASP",
    expectedOutputFormat: "Rapport",
    visibilityScope: "PACK",
    sourcePackKey: "orcia-pack-secops",
  },
];

const AGENTS_FIXTURE: readonly UiManagedAgentItem[] = [
  {
    agentId: "agent-arch",
    slug: "arch",
    handle: "@arch",
    name: "Architecte Solution",
    roleMission: "Valider l'architecture logicielle",
    instructions: "Analyser les choix techniques",
    thinkingLevel: "complex",
    skillIds: ["skill-arch"],
    visibilityScope: "PACK",
    sourcePackKey: "orcia-pack-sdlc",
    packSlug: "sdlc",
    lifecycleStatus: "ACTIVE",
    testBenchStatus: "PASSED",
    enabledOnWorkspace: true,
  },
  {
    agentId: "agent-sec",
    slug: "secops",
    handle: "@secops",
    name: "Analyste Sécurité",
    roleMission: "Auditer les vulnérabilités OWASP",
    instructions: "Scanner le diff",
    thinkingLevel: "medium",
    skillIds: ["skill-sec"],
    visibilityScope: "PACK",
    sourcePackKey: "orcia-pack-secops",
    packSlug: "secops",
    lifecycleStatus: "ACTIVE",
    testBenchStatus: "UNTESTED",
    enabledOnWorkspace: true,
  },
  {
    agentId: "agent-draft",
    slug: "veille-draft",
    handle: "@veille-draft",
    name: "Brouillon Veille",
    roleMission: "Synthèse produit interne",
    instructions: "Résumer les notes",
    thinkingLevel: "simple",
    skillIds: [],
    visibilityScope: "TEAM",
    lifecycleStatus: "DRAFT",
    testBenchStatus: "UNTESTED",
    enabledOnWorkspace: true,
  },
];

describe("S2.2 — AgentsAndSkillsManagerView integrated alignment (@orcia/ui)", () => {
  afterEach(() => cleanup());

  it("renders OrciaIntegratedPageHeader, Manage packs CTA, pack filter pills, search + clear, and 3-col Cards/List toggle", () => {
    const onManagePacks = vi.fn();

    render(
      <AgentsAndSkillsManagerView
        agents={AGENTS_FIXTURE}
        skills={SKILLS_FIXTURE}
        labels={TEST_LABELS}
        availablePacks={[
          { key: "sdlc", label: "SDLC" },
          { key: "secops", label: "SecOps" },
        ]}
        onManagePacks={onManagePacks}
        onCreateAgent={() => undefined}
        onToggleAgentSkill={() => undefined}
        onExecuteAgent={() => undefined}
        onDeleteAgent={() => undefined}
        onCreateSkill={() => undefined}
        onExecuteSkill={() => undefined}
        onDeleteSkill={() => undefined}
      />,
    );

    const header = screen.getByTestId("agents-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");

    const managePacksBtn = screen.getByTestId("manage-packs-btn");
    fireEvent.click(managePacksBtn);
    expect(onManagePacks).toHaveBeenCalledTimes(1);

    // @assistant pinned card stays mounted above grid
    expect(screen.getByTestId("workspace-assistant-pinned-card")).toBeDefined();

    // 3-column card grid by default
    const grid = screen.getByTestId("agents-cards-grid");
    expect(grid.className).toContain("xl:grid-cols-3");
    expect(screen.getByTestId("agents-filtered-count").textContent).toContain("3");

    // Pack filter pills narrow to SDLC
    expect(screen.getByTestId("agents-pack-filter-group")).toBeDefined();
    fireEvent.click(screen.getByTestId("agents-pack-filter-sdlc"));
    expect(screen.getByTestId("agent-card-agent-arch")).toBeDefined();
    expect(screen.queryByTestId("agent-card-agent-sec")).toBeNull();
    expect(screen.queryByTestId("agent-card-agent-draft")).toBeNull();
    expect(screen.getByTestId("agents-filtered-count").textContent).toContain("1");

    // Reset pack filter to all
    fireEvent.click(screen.getByTestId("agents-pack-filter-all"));
    expect(screen.getByTestId("agent-card-agent-sec")).toBeDefined();

    // Search + clear button
    const searchInput = screen.getByTestId("agents-skills-search-input") as HTMLInputElement;
    fireEvent.change(searchInput, { target: { value: "OWASP" } });
    expect(screen.getByTestId("agent-card-agent-sec")).toBeDefined();
    expect(screen.queryByTestId("agent-card-agent-arch")).toBeNull();
    fireEvent.click(screen.getByTestId("agents-skills-search-clear-btn"));
    expect(searchInput.value).toBe("");
    expect(screen.getByTestId("agent-card-agent-arch")).toBeDefined();

    // Toggle to List view
    fireEvent.click(screen.getByTestId("agents-view-list"));
    expect(screen.getByTestId("agents-list-table")).toBeDefined();
    expect(screen.queryByTestId("agents-cards-grid")).toBeNull();
    expect(screen.getByTestId("agent-row-agent-arch")).toBeDefined();
    expect(screen.getByTestId("agent-row-agent-sec")).toBeDefined();
    expect(screen.getByTestId("agent-row-agent-draft")).toBeDefined();

    // Search in List view showing no-match state
    fireEvent.change(searchInput, { target: { value: "nonexistent-xyz" } });
    expect(screen.getByTestId("agents-filtered-empty-state")).toBeDefined();
    fireEvent.click(screen.getByTestId("agents-skills-search-clear-btn"));
    expect(screen.getByTestId("agents-list-table")).toBeDefined();

    // Connections tab hides integrated filter toolbar
    fireEvent.click(screen.getByTestId("agents-subview-tab-connections"));
    expect(screen.queryByTestId("agents-kpi-and-filters-card")).toBeNull();
    expect(screen.queryByTestId("agents-view-mode-toggle")).toBeNull();
  });

  it("preserves PACK read-only protection and DRAFT/ACTIVE lifecycle inside the Liste table view", async () => {
    const activated: string[] = [];
    const duplicated: string[] = [];
    const deleted: string[] = [];

    function Harness() {
      const [agents, setAgents] = useState<readonly UiManagedAgentItem[]>(AGENTS_FIXTURE);
      return (
        <AgentsAndSkillsManagerView
          agents={agents}
          skills={SKILLS_FIXTURE}
          labels={TEST_LABELS}
          onCreateAgent={() => undefined}
          onToggleAgentSkill={() => undefined}
          onExecuteAgent={() => undefined}
          onDeleteAgent={(id) => {
            deleted.push(id);
            setAgents((prev) => prev.filter((a) => a.agentId !== id));
          }}
          onDuplicateAgent={(ag) => {
            duplicated.push(ag.agentId);
          }}
          onUpdateAgentLifecycle={(id, next) => {
            activated.push(`${id}:${next}`);
            setAgents((prev) =>
              prev.map((a) =>
                a.agentId === id ? { ...a, lifecycleStatus: next } : a,
              ),
            );
            return true;
          }}
          onUseAgentInAssistant={() => undefined}
          onCreateSkill={() => undefined}
          onExecuteSkill={() => undefined}
          onDeleteSkill={() => undefined}
        />
      );
    }

    render(<Harness />);
    fireEvent.click(screen.getByTestId("agents-view-list"));

    // PACK row has no delete button, disabled toggle, enabled duplicate
    expect(screen.queryByTestId("delete-agent-btn-agent-arch")).toBeNull();
    expect(
      (screen.getByTestId("toggle-agent-enabled-btn-agent-arch") as HTMLButtonElement).disabled,
    ).toBe(true);
    fireEvent.click(screen.getByTestId("duplicate-agent-btn-agent-arch"));
    expect(duplicated).toEqual(["agent-arch"]);

    // DRAFT row disables assistant handoff until activated
    expect(
      (screen.getByTestId("use-agent-in-assistant-btn-agent-draft") as HTMLButtonElement).disabled,
    ).toBe(true);
    fireEvent.click(screen.getByTestId("activate-agent-btn-agent-draft"));
    await waitFor(() => {
      expect(activated).toEqual(["agent-draft:ACTIVE"]);
      expect(
        (screen.getByTestId("use-agent-in-assistant-btn-agent-draft") as HTMLButtonElement).disabled,
      ).toBe(false);
    });

    // Custom TEAM row can be deleted
    fireEvent.click(screen.getByTestId("delete-agent-btn-agent-draft"));
    expect(deleted).toEqual(["agent-draft"]);
    expect(screen.queryByTestId("agent-row-agent-draft")).toBeNull();
  });
});
