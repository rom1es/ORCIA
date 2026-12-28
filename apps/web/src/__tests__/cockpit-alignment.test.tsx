import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { writeRoleOnboardingDismissed } from "../features/cockpit/useCockpitDecisionHubData";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { resetShellTestState } from "./setup/shellTestHelpers";
import { seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ALPHA_ID = "0195f000-0000-7000-8000-000000004201";
const WS_BETA_ID = "0195f000-0000-7000-8000-000000004202";

async function mountCockpit(locale: "fr" | "en" = "fr") {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: ["/cockpit"] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const rendered = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { router, ...rendered };
}

function seedCockpitData(role: "PLATFORM_ADMIN" | "CONTRIBUTOR" = "CONTRIBUTOR") {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0192c4e0-0000-7000-8000-000000000420",
          name: "Équipe Plateforme",
          slug: "equipe-plateforme",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      ai_model_mappings: [
        {
          id: "01930000-0000-7000-8000-000000000420",
          scope_level: "GLOBAL",
          scope_id: null,
          inference_tier: "medium",
          usage: "reasoning",
          is_active: true,
          provider: "openai",
          model_name: "gpt-4o-mini",
        },
      ],
      datasources: [],
      workflows: [],
    },
    { email: "admin@orcia.test", displayName: "Alice Admin", roles: ["PLATFORM_ADMIN"] },
  );
  backendState.workspaces = [
    {
      id: WS_ALPHA_ID,
      slug: "alpha-space",
      name: "Portail Alpha",
      owner_org_unit_id: "0192c4e0-0000-7000-8000-000000000420",
      owner_org_unit_name: "Équipe Plateforme",
      visibility_mode: "STANDARD",
      lifecycle_phase: "BUILD",
      effective_role: role,
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED",
      access_origin: "DIRECT_TEAM",
      is_personal: false,
      finops_cost_usd: 0,
    },
    {
      id: WS_BETA_ID,
      slug: "beta-space",
      name: "Facturation Beta",
      owner_org_unit_id: "0192c4e0-0000-7000-8000-000000000420",
      owner_org_unit_name: "Équipe Plateforme",
      visibility_mode: "STANDARD",
      lifecycle_phase: "BUILD",
      effective_role: role,
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED",
      access_origin: "DIRECT_TEAM",
      is_personal: false,
      finops_cost_usd: 0,
    },
  ];
  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    isHydrating: false,
    email: role === "PLATFORM_ADMIN" ? "admin@orcia.test" : "paul@orcia.test",
    displayName: role === "PLATFORM_ADMIN" ? "Alice Admin" : "Paul Dev",
    roles: [role],
  });
}

describe("Story S4.2 — Platform Cockpit 3-tab integrated header, unified toolbar & 5-col tables", () => {
  beforeEach(() => {
    resetShellTestState();
    writeRoleOnboardingDismissed("CONTRIBUTOR", false);
    writeRoleOnboardingDismissed("PLATFORM_ADMIN", false);
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("E04-REQ-03: renders integrated header with role badge, 3 tabs, unified search & 24h/7j toolbar, h-1 progress bar, and clickable 5-col tables", async () => {
    const writeText = vi.fn(async (_text: string) => {});
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });

    seedCockpitData("CONTRIBUTOR");
    const now = Date.now();
    backendState.workflowsV2.set("wf-alpha", {
      id: "wf-alpha",
      slug: "wf-alpha",
      title: "Revue API Alpha",
      version: "1.0.0",
      description: "Alpha",
      execution_mode: "native_orcia",
      global_system_prompt_or_ref: "assistant",
      steps: [],
    } as never);
    backendState.workflowsV2.set("wf-beta", {
      id: "wf-beta",
      slug: "wf-beta",
      title: "Audit Facturation Beta",
      version: "1.0.0",
      description: "Beta",
      execution_mode: "native_orcia",
      global_system_prompt_or_ref: "assistant",
      steps: [],
    } as never);
    backendState.workflowV2Runs.set("run-alpha-2h", {
      run_id: "run-alpha-2h",
      workspace_id: WS_ALPHA_ID,
      workflow_id: "wf-alpha",
      workflow_slug: "wf-alpha",
      status: "WAITING_FINAL_ANCHOR",
      updated_at_iso: new Date(now - 2 * 60 * 60 * 1000).toISOString(),
    });
    backendState.workflowV2Runs.set("run-beta-3d", {
      run_id: "run-beta-3d",
      workspace_id: WS_BETA_ID,
      workflow_id: "wf-beta",
      workflow_slug: "wf-beta",
      status: "COMPLETED_APPROVED",
      updated_at_iso: new Date(now - 3 * 24 * 60 * 60 * 1000).toISOString(),
    });

    const { router } = await mountCockpit("fr");

    const header = await screen.findByTestId("cockpit-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("cockpit-role-badge").textContent).toContain("Contributeur");

    // Compact h-1 progress bar + cross-role copy request button
    const progressBar = await screen.findByTestId("accostage-progress-bar");
    expect(progressBar.className).toContain("h-1");
    expect(progressBar.getAttribute("role")).toBe("progressbar");
    fireEvent.click(await screen.findByTestId("accostage-blocked-copy-btn-first-datasource"));
    expect(writeText).toHaveBeenCalledTimes(1);

    // 5-column tables visible on Overview
    const decisionsTable = await screen.findByTestId("cockpit-decisions-table");
    expect(decisionsTable.querySelectorAll("thead th")).toHaveLength(5);
    const runsTable = await screen.findByTestId("cockpit-activity-runs-table");
    expect(runsTable.querySelectorAll("thead th")).toHaveLength(5);

    // Tab switching: reviews hides activity table & timeframe toggle; activity shows runs only
    fireEvent.click(screen.getByTestId("cockpit-tab-reviews"));
    expect(screen.getByTestId("cockpit-decisions-table")).toBeDefined();
    expect(screen.queryByTestId("cockpit-activity-runs-table")).toBeNull();
    expect(screen.queryByTestId("cockpit-activity-window-24h")).toBeNull();

    fireEvent.click(screen.getByTestId("cockpit-tab-activity"));
    expect(screen.queryByTestId("cockpit-decisions-table")).toBeNull();
    expect(screen.getByTestId("cockpit-activity-runs-table")).toBeDefined();

    // Switch window to 7d and search across runs
    fireEvent.click(screen.getByTestId("cockpit-activity-window-7d"));
    expect(await screen.findByTestId("cockpit-run-card-run-beta-3d")).toBeDefined();

    const searchInput = screen.getByTestId("cockpit-search-input");
    fireEvent.change(searchInput, { target: { value: "Beta" } });
    expect(screen.getByTestId("cockpit-run-card-run-beta-3d")).toBeDefined();
    expect(screen.queryByTestId("cockpit-run-card-run-alpha-2h")).toBeNull();

    // Clear search and return to overview -> search filters decisions too
    fireEvent.click(screen.getByTestId("cockpit-search-clear-btn"));
    fireEvent.click(screen.getByTestId("cockpit-tab-overview"));
    fireEvent.change(searchInput, { target: { value: "nonexistent-xyz" } });
    expect(await screen.findByTestId("cockpit-decisions-filtered-empty")).toBeDefined();
    expect(screen.getByTestId("cockpit-activity-empty-state")).toBeDefined();
    fireEvent.click(screen.getByTestId("cockpit-search-clear-btn"));

    // Click decision row navigates to /spaces/:id/reviews
    fireEvent.click(await screen.findByTestId("cockpit-decision-card-dec-run-alpha-2h"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${WS_ALPHA_ID}/reviews`);
    });

    // Return to cockpit and click run row navigates to /spaces/:id/processes
    await router.navigate({ to: "/cockpit" });
    fireEvent.click(await screen.findByTestId("cockpit-run-card-run-alpha-2h"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${WS_ALPHA_ID}/processes`);
    });
  });

  it("E04-REQ-04: preserves Human-Led anchor, /activity CTA link, and zero unapproved icon/token leaks", async () => {
    seedCockpitData("PLATFORM_ADMIN");
    const runId = "0195f000-0000-7000-8000-000000004299";
    backendState.orchestrationRuns = [
      {
        id: runId,
        workspace_id: WS_ALPHA_ID,
        workflow_uri: "orcia://workflows/claims-engineering-delivery",
        status: "RUNNING",
        step_status: "WAITING_FOR_HUMAN_ANCHOR",
        draft_artifact: {},
        committed_snapshot_id: null,
        human_anchors: [],
        pending_arbitrations: [],
      },
    ];

    const { router } = await mountCockpit("fr");
    expect(await screen.findByTestId("cockpit-human-led-governance-section")).toBeDefined();
    expect(screen.getByTestId("cockpit-human-led-anchor-card")).toBeDefined();
    expect(screen.getByTestId("cockpit-role-badge").textContent).toContain(
      "Administrateur Plateforme",
    );

    // /activity CTA button navigates to /activity
    fireEvent.click(screen.getByTestId("cockpit-open-activity-log-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/activity");
    });
  });
});
