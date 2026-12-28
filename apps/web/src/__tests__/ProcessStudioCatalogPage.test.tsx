import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { WorkflowDefinitionV2Item } from "../features/processes/processStudioV2Data";
import { ProcessStudioCatalogPage } from "../features/processes/studio/ProcessStudioCatalogPage";
import { I18nProvider } from "../i18n";
import { createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";

const mockNavigateToRoute = vi.fn();
const mockSetWorkflows = vi.fn();

const SAMPLE_WORKFLOWS: WorkflowDefinitionV2Item[] = [
  {
    id: "wf-prd",
    slug: "qualification-prd",
    title: "Qualification PRD",
    pack_id: "orcia-pack-sdlc",
    version: "1.2.0",
    status: "published",
    orchestration_type: "deterministic_dbos",
    execution_mode: "native_orcia",
    agent_ref: "@product",
    skills_refs: [],
    knowledge_base_refs: [],
    triggers: [],
    contract: { inputs: [], outputs: [], exit_criteria: [] },
    sub_steps: [
      {
        id: "s1",
        name: "Analyze brief",
        short_label: "Analyze",
        trigger_condition_label: "On start",
        role_description: "Draft PRD",
        instruction_prompt_or_ref: "Analyze",
        output_description: "PRD draft",
        mcp_tools_allowed: [],
        write_preview_required: false,
        requires_human_checkpoint: true,
        enabled: true,
      },
    ],
    controls: { deterministic_gates: [], probabilistic_evaluations: [] },
    guardrails: [],
  },
  {
    id: "wf-sec-draft",
    slug: "security-audit",
    title: "Security Audit Draft",
    pack_id: "orcia-pack-sec",
    version: "0.3.0-draft",
    status: "draft",
    orchestration_type: "non_deterministic",
    execution_mode: "native_orcia",
    agent_ref: "@secops",
    skills_refs: [],
    knowledge_base_refs: [],
    triggers: [],
    contract: { inputs: [], outputs: [], exit_criteria: [] },
    sub_steps: [],
    controls: { deterministic_gates: [], probabilistic_evaluations: [] },
    guardrails: [],
  },
  {
    id: "wf-legacy-arch",
    slug: "legacy-sync",
    title: "Legacy Sync",
    pack_id: "orcia-pack-sdlc",
    version: "0.9.0",
    status: "archived",
    orchestration_type: "deterministic_dbos",
    execution_mode: "native_orcia",
    agent_ref: "@assistant",
    skills_refs: [],
    knowledge_base_refs: [],
    triggers: [],
    contract: { inputs: [], outputs: [], exit_criteria: [] },
    sub_steps: [],
    controls: { deterministic_gates: [], probabilistic_evaluations: [] },
    guardrails: [],
  },
];

vi.mock("../components/ShellContainer", () => ({
  useShellNavigation: () => ({
    activeScopeId: "ws-alpha",
    navigateToRoute: mockNavigateToRoute,
    openHelpSection: vi.fn(),
  }),
}));

vi.mock("../components/platformSetupStore", () => ({
  useOptionalPlatformSetup: () => ({
    workspaces: [{ id: "ws-alpha", name: "Alpha" }],
    scopes: [],
    upsertWorkflow: vi.fn(),
  }),
}));

let mockHookWorkflows: WorkflowDefinitionV2Item[] = SAMPLE_WORKFLOWS;

vi.mock("../features/processes/useProcessesHubData", () => ({
  useProcessesHubData: () => ({
    workflows: mockHookWorkflows,
    setWorkflows: mockSetWorkflows,
    pendingRuns: [],
    autonomousCount: 0,
    isLoadingPendingRuns: false,
    launchingWorkflowId: null,
    hubErrorBanner: null,
    hubProblem: null,
    vsmSummary: null,
    spacePacks: {
      isLoading: false,
      activeCount: 1,
      activePacks: [],
      activeWorkspaceName: "Alpha",
      canManagePacks: true,
    },
    handleLaunchWorkflow: vi.fn(),
    handleDeleteWorkflow: vi.fn(),
  }),
}));

function renderCatalog(workspaceId = "ws-alpha", locale: "fr" | "en" = "fr") {
  return render(
    <I18nProvider initialLocale={locale}>
      <ProcessStudioCatalogPage workspaceId={workspaceId} />
    </I18nProvider>,
  );
}

describe("S5.2 — ProcessStudioCatalogPage & route contracts", () => {
  beforeEach(() => {
    mockNavigateToRoute.mockReset();
    mockSetWorkflows.mockReset();
    mockHookWorkflows = SAMPLE_WORKFLOWS;
    useAuthSessionStore.setState({ readOnlyObserver: false, email: "owner@orcia.test" });
  });

  afterEach(() => {
    cleanup();
  });

  it("filters workflows by Publiés, Brouillons, Désactivés tabs and navigates to studio deep-link", () => {
    renderCatalog("ws-alpha", "fr");

    expect(screen.getByTestId("process-studio-catalog-header").className).toContain(
      "orcia-ds-page-header",
    );
    expect(screen.getByTestId("process-studio-row-wf-prd")).toBeTruthy();
    expect(screen.queryByTestId("process-studio-row-wf-sec-draft")).toBeNull();
    expect(screen.queryByTestId("process-studio-row-wf-legacy-arch")).toBeNull();

    fireEvent.click(screen.getByTestId("process-studio-open-wf-prd"));
    expect(mockNavigateToRoute).toHaveBeenCalledWith(
      "/processes/studio/wf-prd?workspaceId=ws-alpha",
    );

    fireEvent.click(screen.getByTestId("process-studio-catalog-tab-drafts"));
    expect(screen.getByTestId("process-studio-row-wf-sec-draft")).toBeTruthy();
    expect(screen.queryByTestId("process-studio-row-wf-prd")).toBeNull();

    fireEvent.click(screen.getByTestId("process-studio-catalog-tab-disabled"));
    expect(screen.getByTestId("process-studio-row-wf-legacy-arch")).toBeTruthy();
  });

  it("supports search query + clear button and pack category filtering", () => {
    const { rerender } = renderCatalog("ws-alpha", "en");

    const search = screen.getByTestId("process-studio-search-input");
    fireEvent.change(search, { target: { value: "nonexistent" } });
    expect(screen.getByTestId("process-studio-catalog-empty")).toBeTruthy();
    expect(screen.getByTestId("process-studio-catalog-count").textContent).toContain("0");

    fireEvent.click(screen.getByTestId("process-studio-search-clear-btn"));
    expect(screen.getByTestId("process-studio-row-wf-prd")).toBeTruthy();

    fireEvent.change(screen.getByTestId("process-studio-category-select"), {
      target: { value: "orcia-pack-sec" },
    });
    expect(screen.queryByTestId("process-studio-row-wf-prd")).toBeNull();
    expect(screen.getByTestId("process-studio-catalog-empty")).toBeTruthy();

    // Switching to a workspace whose workflows lack the selected pack falls back to "all"
    mockHookWorkflows = SAMPLE_WORKFLOWS.slice(0, 1);
    rerender(
      <I18nProvider initialLocale="en">
        <ProcessStudioCatalogPage workspaceId="ws-beta" />
      </I18nProvider>,
    );
    expect((screen.getByTestId("process-studio-category-select") as HTMLSelectElement).value).toBe("all");
    expect(screen.getByTestId("process-studio-row-wf-prd")).toBeTruthy();
  });

  it("opens CreateProcessFormDialog from Nouveau processus and disables it for observers", () => {
    const { rerender } = renderCatalog("ws-alpha", "fr");
    fireEvent.click(screen.getByTestId("process-studio-new-btn"));
    expect(screen.getByTestId("create-process-modal")).toBeTruthy();

    act(() => {
      useAuthSessionStore.setState({ readOnlyObserver: true });
    });
    rerender(
      <I18nProvider initialLocale="fr">
        <ProcessStudioCatalogPage workspaceId="ws-alpha" />
      </I18nProvider>,
    );
    expect(
      (screen.getByTestId("process-studio-new-btn") as HTMLButtonElement).disabled,
    ).toBe(true);
  });

  it("registers /spaces/$workspaceId/process-studio while keeping /processes/studio/$workflowId", () => {
    const router = createOrciaRouter();
    const registeredPaths = Object.keys(router.routesByPath);

    expect(registeredPaths).toContain("/spaces/$workspaceId/process-studio");
    expect(registeredPaths).toContain("/processes/studio/$workflowId");
  });
});
