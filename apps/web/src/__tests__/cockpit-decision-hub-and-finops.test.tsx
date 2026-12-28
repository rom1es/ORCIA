import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ShellContainer } from "../components/ShellContainer";
import { FinopsFeaturePanel } from "../features/finops";
import { writeRoleOnboardingDismissed } from "../features/cockpit/useCockpitDecisionHubData";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { resetShellTestState } from "./setup/shellTestHelpers";
import { seedVitestPlatformSetupState } from "./vitest.setup";

const TEAM_WS_ID = "0195f000-0000-7000-8000-000000003341";
const PERSONAL_WS_ID = "0195f000-0000-7000-8000-000000003342";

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

function seedContributorState(options?: { withCompletedRoleSteps?: boolean }) {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0192c4e0-0000-7000-8000-000000000334",
          name: "Équipe Produit",
          slug: "equipe-produit",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      ai_model_mappings: [
        {
          id: "01930000-0000-7000-8000-000000000334",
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
      workflows: options?.withCompletedRoleSteps
        ? [
            {
              workflowKey: "wf-qualif",
              title: "Qualification PRD",
              version: "1.0.0",
              status: "PUBLISHED",
              prePrompt: "Analyser",
              prePromptSha256: "a".repeat(64),
              requiredParams: [],
              requiredMarkdownSections: [],
              triggers: [],
              layers: [],
            },
          ]
        : [],
    },
    { email: "alice.secret@orcia.test", displayName: "Alice Secrète Admin", roles: ["PLATFORM_ADMIN"] },
  );
  backendState.workspaces = [
    {
      id: TEAM_WS_ID,
      slug: "ws-produit-334",
      name: "Espace Produit 33.4",
      owner_org_unit_id: "0192c4e0-0000-7000-8000-000000000334",
      owner_org_unit_name: "Équipe Produit",
      visibility_mode: "STANDARD",
      lifecycle_phase: "BUILD",
      effective_role: "CONTRIBUTOR",
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED",
      access_origin: "DIRECT_TEAM",
      is_personal: false,
      finops_cost_usd: 0,
    },
    {
      id: PERSONAL_WS_ID,
      slug: "personal-334",
      name: "Mon espace personnel",
      owner_org_unit_id: "0192c4e0-0000-7000-8000-000000000334",
      owner_org_unit_name: "Équipe Produit",
      visibility_mode: "PRIVATE_USER",
      lifecycle_phase: "BUILD",
      effective_role: "CONTRIBUTOR",
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED",
      access_origin: "DIRECT_TEAM",
      is_personal: true,
      finops_cost_usd: 0,
    },
  ];
  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    isHydrating: false,
    email: "dev.contrib@orcia.test",
    displayName: "Paul Contributeur",
    roles: ["CONTRIBUTOR"],
  });
}

describe("Story 33.4 — Cockpit Decision Hub, blocked_by_profile, 24h/7j Activity Feed & FinOps", () => {
  beforeEach(() => {
    resetShellTestState();
    writeRoleOnboardingDismissed("CONTRIBUTOR", false);
    writeRoleOnboardingDismissed("PLATFORM_ADMIN", false);
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders blocked_by_profile with Copy Request & zero Admin PII even when role steps complete, and supports per-role dismissal", async () => {
    const writeText = vi.fn(async (_text: string) => {});
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });

    seedContributorState({ withCompletedRoleSteps: true });
    const first = await mountCockpit("fr");

    const banner = await screen.findByTestId("progressive-day0-accostage-banner");
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("2 / 2 complétées");
    const blockedRow = await screen.findByTestId("accostage-blocked-prereq-first-datasource");
    expect(blockedRow.textContent).toContain(
      "En attente d'un Administrateur de plateforme : indexation documentaire",
    );
    expect(banner.textContent).not.toContain("alice.secret@orcia.test");
    expect(banner.textContent).not.toContain("Alice Secrète Admin");

    fireEvent.click(screen.getByTestId("accostage-blocked-copy-btn-first-datasource"));
    expect(writeText).toHaveBeenCalledTimes(1);
    expect(writeText.mock.calls[0]?.[0]).not.toContain("alice.secret@orcia.test");
    expect(screen.getByTestId("accostage-blocked-copied-first-datasource").textContent).toContain(
      "Demande copiée",
    );

    // Dismiss onboarding for CONTRIBUTOR -> survives remount, does NOT dismiss for PLATFORM_ADMIN
    fireEvent.click(screen.getByTestId("accostage-dismiss-btn"));
    await waitFor(() => {
      expect(screen.queryByTestId("progressive-day0-accostage-banner")).toBeNull();
    });
    first.unmount();

    const remountContrib = await mountCockpit("en");
    await screen.findByTestId("cockpit-empty-first-panel");
    expect(screen.queryByTestId("progressive-day0-accostage-banner")).toBeNull();
    remountContrib.unmount();

    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      isHydrating: false,
      email: "alice.secret@orcia.test",
      displayName: "Alice Secrète Admin",
      roles: ["PLATFORM_ADMIN"],
    });
    await mountCockpit("en");
    expect(await screen.findByTestId("progressive-day0-accostage-banner")).toBeDefined();
    expect(screen.queryByTestId("accostage-blocked-prereq-first-datasource")).toBeNull();
  });

  it("deep-links pending reviews to /spaces/$workspaceId/reviews, filters 24h/7j activity runs to /spaces/$workspaceId/processes, and retires Quick Access", async () => {
    seedContributorState({ withCompletedRoleSteps: false });
    const now = Date.now();
    backendState.workflowsV2.set("wf-qualif", {
      id: "wf-qualif",
      slug: "wf-qualif",
      title: "Qualification PRD",
      version: "1.0.0",
      description: "Qualification",
      execution_mode: "native_orcia",
      global_system_prompt_or_ref: "assistant",
      steps: [],
    } as never);
    backendState.workflowV2Runs.set("run-pending-2h", {
      run_id: "run-pending-2h",
      workspace_id: TEAM_WS_ID,
      workflow_id: "wf-qualif",
      workflow_slug: "wf-qualif",
      status: "WAITING_FINAL_ANCHOR",
      updated_at_iso: new Date(now - 2 * 60 * 60 * 1000).toISOString(),
    });
    backendState.workflowV2Runs.set("run-done-3d", {
      run_id: "run-done-3d",
      workspace_id: TEAM_WS_ID,
      workflow_id: "wf-qualif",
      workflow_slug: "wf-qualif",
      status: "COMPLETED_APPROVED",
      updated_at_iso: new Date(now - 3 * 24 * 60 * 60 * 1000).toISOString(),
    });

    const { router } = await mountCockpit("fr");

    expect(await screen.findByTestId("cockpit-decision-card-dec-run-pending-2h")).toBeDefined();
    expect(screen.queryByTestId("cockpit-launch-run-form")).toBeNull();
    expect(screen.queryByTestId("cockpit-orientation-card-assistant")).toBeNull();
    expect(screen.getByTestId("cockpit-activity-feed-section").textContent).toContain(
      "Activité récente & Exécutions",
    );

    // Default 24h shows run-pending-2h but not 3-day-old run-done-3d
    await waitFor(() => {
      expect(screen.getByTestId("cockpit-run-card-run-pending-2h")).toBeDefined();
    });
    expect(screen.queryByTestId("cockpit-run-card-run-done-3d")).toBeNull();

    // Switching to 7j fetches server window=7d and reveals run-done-3d
    fireEvent.click(screen.getByTestId("cockpit-activity-window-7d"));
    expect(await screen.findByTestId("cockpit-run-card-run-done-3d")).toBeDefined();

    // Clicking activity run opens /spaces/$workspaceId/processes
    fireEvent.click(screen.getByTestId("cockpit-activity-open-process-run-done-3d"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${TEAM_WS_ID}/processes`);
    });

    // Navigate back to Cockpit and click pending review -> /spaces/$workspaceId/reviews
    await router.navigate({ to: "/cockpit" });
    fireEvent.click(await screen.findByTestId("cockpit-open-focus-review-btn-dec-run-pending-2h"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${TEAM_WS_ID}/reviews`);
    });
  });

  it("displays personal-space budget exclusion notice on /finops in FR and EN", async () => {
    seedContributorState({ withCompletedRoleSteps: true });
    const qc = createOrciaQueryClient();
    const history = createMemoryHistory({ initialEntries: ["/finops"] });
    const router = createOrciaRouter({ queryClient: qc, history });
    await router.load();
    const first = render(
      <I18nProvider initialLocale="fr">
        <QueryClientProvider client={qc}>
          <ShellContainer>
            <FinopsFeaturePanel />
          </ShellContainer>
        </QueryClientProvider>
      </I18nProvider>,
    );
    expect(screen.getByTestId("finops-personal-space-exclusion-notice").textContent).toContain(
      "Les espaces personnels (Mon espace personnel) sont exclus des budgets d'équipe et de la plateforme.",
    );
    first.unmount();

    render(
      <I18nProvider initialLocale="en">
        <QueryClientProvider client={qc}>
          <ShellContainer>
            <FinopsFeaturePanel />
          </ShellContainer>
        </QueryClientProvider>
      </I18nProvider>,
    );
    expect(screen.getByTestId("finops-personal-space-exclusion-notice").textContent).toContain(
      "Personal spaces (My Personal Space) are excluded from team and platform budgets.",
    );
  });
});
