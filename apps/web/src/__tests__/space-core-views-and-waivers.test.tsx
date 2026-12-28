// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const TEAM_ID = "0195f332-0000-7000-8000-000000000020";
const TEAM_WS_ID = "0195f332-0000-7000-8000-000000000201";
const PERSONAL_WS_ID = "0195f332-0000-7000-8000-000000000202";
const CONF_WS_ID = "0195f332-0000-7000-8000-000000000203";

function seedSpaceViewsFixture(options?: {
  readonly readOnlyObserver?: boolean;
  readonly accessMode?: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
}) {
  const email = "lead332a@orcia.test";
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: TEAM_ID,
          name: "Équipe Produit",
          slug: "equipe-produit",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: TEAM_WS_ID,
          slug: "ws-produit",
          name: "Espace Produit",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: options?.accessMode ?? "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: PERSONAL_WS_ID,
          slug: `personal-${PERSONAL_WS_ID}`,
          name: "Mon Espace Perso",
          ownerUserId: email,
          visibilityMode: "PRIVATE_USER",
          lifecyclePhase: "BUILD",
          accessMode: options?.accessMode ?? "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: CONF_WS_ID,
          slug: "ws-secret",
          name: "Espace Restreint",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "CONFIDENTIAL_RESTRICTED",
          lifecyclePhase: "BUILD",
          accessMode: options?.accessMode ?? "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email, displayName: "Lead 33.2a", roles: options?.readOnlyObserver ? ["OBSERVER"] : ["TEAM_LEAD"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-332a-views", // pragma: allowlist secret
    email,
    displayName: "Lead 33.2a",
    roles: options?.readOnlyObserver ? ["OBSERVER"] : ["TEAM_LEAD"],
    activeHat: options?.readOnlyObserver ? "OBSERVER" : "TEAM_LEAD",
    readOnlyObserver: Boolean(options?.readOnlyObserver),
  });
}

async function mountSpaceRoute(path: string, locale: "fr" | "en" = "fr") {
  await createOrciaApiClient({ baseUrl: "" }).updateUserPreferences({ locale });
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { router, view };
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
});

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
  resetAuthSessionStore();
});

describe("Story 33.2a — Dedicated Space Core Views, Personal Cleanup & Waiver Removal", () => {
  it("renders dedicated Sources, Deliverables, and Reviews views without 5-tab chrome or dummy waivers", async () => {
    seedSpaceViewsFixture();

    await mountSpaceRoute(`/spaces/${TEAM_WS_ID}/sources`, "fr");
    expect((await screen.findByTestId("space-sources-header-title")).textContent).toBe("Sources");
    expect(screen.queryByTestId("workspace-five-tabs-strip")).toBeNull();
    expect(screen.queryByTestId("register-waiver-btn-workspace-default")).toBeNull();
    expect(screen.queryByTestId("spaces-open-glossary-link")).toBeNull();
    cleanup();

    await mountSpaceRoute(`/spaces/${TEAM_WS_ID}/deliverables`, "en");
    expect((await screen.findByTestId("space-deliverables-header-title")).textContent).toBe("Deliverables");
    expect(screen.getByTestId("workspace-deliverables-panel")).toBeDefined();
    expect(screen.queryByTestId("workspace-five-tabs-strip")).toBeNull();
    cleanup();

    const { router } = await mountSpaceRoute(`/spaces/${TEAM_WS_ID}/reviews`, "fr");
    expect((await screen.findByTestId("space-reviews-header-title")).textContent).toBe("Revues");
    expect(screen.getByTestId("gates-active-scope-badge").textContent).toContain("Espace Produit");
    expect(screen.queryByTestId("module-header-gates")).toBeNull();
    fireEvent.click(screen.getByTestId("gates-open-settings-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${TEAM_WS_ID}/processes`);
    });
  });

  it("blocks review mutations and passes readOnly to header, briefing, and chunks for READ_ONLY_OBSERVER", async () => {
    seedSpaceViewsFixture({ readOnlyObserver: true, accessMode: "READ_ONLY_OBSERVER" });
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      const method = (init?.method ?? "GET").toUpperCase();
      if (path === "/api/v1/gates/human/evaluations" && method === "GET") {
        return new Response(
          JSON.stringify({
            evaluations: [
              {
                id: "0195f332-0000-7000-8000-00000000e101",
                workspace_id: TEAM_WS_ID,
                run_id: "0195f332-0000-7000-8000-00000000r101",
                step_execution_id: "0195f332-0000-7000-8000-00000000s101",
                step_key: "frame-architecture-intent",
                gate_type: "HUMAN",
                status: "PENDING_HUMAN_REVIEW",
                policy: "mandatory_full",
                total_word_count: 1200,
                review_duration_ms: 0,
                hypotheses_block_inspected: false,
                explicit_hypotheses_confirmation: false,
                ontology_conflicts: 0,
                stale_warnings: 0,
                briefing_4blocks_jsonb: {
                  block_1_executive_summary: { summary: "Synthèse lecture seule." },
                  block_3_decisions_taken: { decisions: ["Décision D1"] },
                  block_4_retained_hypotheses: { hypotheses: ["Hypothèse H1"] },
                },
                chunks: [
                  {
                    id: "0195f332-0000-7000-8000-00000000c101",
                    gate_evaluation_id: "0195f332-0000-7000-8000-00000000e101",
                    workspace_id: TEAM_WS_ID,
                    run_id: "0195f332-0000-7000-8000-00000000r101",
                    step_execution_id: "0195f332-0000-7000-8000-00000000s101",
                    chunk_key: "sec-architecture",
                    section_title: "Architecture",
                    section_index: 0,
                    content_markdown: "Contenu lecture seule",
                    word_count: 1200,
                    human_authored_required: false,
                    status: "PENDING",
                    reviewer_user_id: null,
                    human_anchor_signature_id: null,
                    human_anchor_sha256: null,
                    challenge_reason: null,
                    reviewed_at: null,
                  },
                ],
              },
            ],
            trace_id: "0195f000000070008000000000000111",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (path === "/api/v1/jira/actions/staged" && method === "GET") {
        return new Response(
          JSON.stringify({ actions: [], trace_id: "0195f000000070008000000000000111" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return originalFetch(input, init);
    });

    await mountSpaceRoute(`/spaces/${TEAM_WS_ID}/reviews`, "fr");

    const inspectBtn = (await screen.findByTestId("inspect-hypotheses-btn")) as HTMLButtonElement;
    const finalizeBtn = screen.getByTestId("finalize-human-gate-btn") as HTMLButtonElement;
    const approveBtn = screen.getByTestId("chunk-approve-btn-sec-architecture") as HTMLButtonElement;
    expect(screen.queryByTestId("gates-open-human-review-btn")).toBeNull();
    expect(inspectBtn.disabled).toBe(true);
    expect(finalizeBtn.disabled).toBe(true);
    expect(approveBtn.disabled).toBe(true);
  });

  it("omits 3_TEAM ('Équipe ()') on Personal Space Glossary and renders 'Proposer L4 → L3' on Team Space", async () => {
    seedSpaceViewsFixture();

    await mountSpaceRoute(`/spaces/${PERSONAL_WS_ID}/glossary`, "fr");
    expect(screen.queryByTestId("workspace-five-tabs-strip")).toBeNull();
    const scopeSelect = await screen.findByTestId("workspace-glossary-scope-select");
    expect(scopeSelect.textContent).not.toContain("Équipe (");
    fireEvent.click(screen.getByTestId("space-glossary-tab-cascade"));
    const summary = await screen.findByTestId("workspace-glossary-cascade-summary");
    expect(summary.textContent).not.toContain("Équipe (");
    expect(screen.queryByTestId("workspace-glossary-tier-team")).toBeNull();
    cleanup();

    await mountSpaceRoute(`/spaces/${TEAM_WS_ID}/glossary`, "fr");
    fireEvent.click(await screen.findByTestId("space-glossary-tab-cascade"));
    expect(await screen.findByTestId("workspace-glossary-tier-team")).toBeDefined();
    fireEvent.click(screen.getByTestId("space-glossary-tab-l4"));
    fireEvent.change(screen.getByTestId("workspace-glossary-term-input"), {
      target: { value: "Règle Taux" },
    });
    fireEvent.change(screen.getByTestId("workspace-glossary-definition-input"), {
      target: { value: "Définition produit" },
    });
    fireEvent.click(screen.getByTestId("workspace-glossary-submit-btn"));
    const promoteBtn = await screen.findByTestId(
      `promote-glossary-concept-btn-4-workspace-${TEAM_WS_ID}-r-gle-taux`,
    );
    expect(promoteBtn.textContent).toContain("Proposer L4 → L3");
  });

  it("gates Personal Space Settings, hides CONFIDENTIAL_RESTRICTED on STANDARD, and preserves existing CONFIDENTIAL_RESTRICTED", async () => {
    seedSpaceViewsFixture();

    await mountSpaceRoute(`/spaces/${PERSONAL_WS_ID}/settings`, "fr");
    expect((await screen.findByTestId("space-settings-header-title")).textContent).toBe("Paramètres");
    expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
    expect(screen.queryByTestId("workspace-members-roster-card")).toBeNull();
    expect(screen.queryByTestId("workspace-settings-summary-card")).toBeNull();
    expect(screen.queryByTestId("workspace-packs-tab-section")).toBeNull();
    expect(screen.getByTestId("workspace-detail-members-content").textContent).not.toContain(
      "Équipe propriétaire (Facturation IA)",
    );
    cleanup();

    await mountSpaceRoute(`/spaces/${TEAM_WS_ID}/settings`, "fr");
    const stdSelect = (await screen.findByTestId(
      `workspace-card-visibility-select-${TEAM_WS_ID}`,
    )) as HTMLSelectElement;
    const stdValues = Array.from(stdSelect.options).map((o) => o.value);
    expect(stdValues).not.toContain("CONFIDENTIAL_RESTRICTED");
    expect(screen.queryByTestId("workspace-packs-tab-section")).toBeNull();
    cleanup();

    await mountSpaceRoute(`/spaces/${CONF_WS_ID}/settings`, "fr");
    const confSelect = (await screen.findByTestId(
      `workspace-card-visibility-select-${CONF_WS_ID}`,
    )) as HTMLSelectElement;
    expect(confSelect.value).toBe("CONFIDENTIAL_RESTRICTED");
    expect(screen.getByTestId(`workspace-visibility-confidential-preserved-${CONF_WS_ID}`)).toBeDefined();
  });

  it("fails closed (null) in SpaceSecondaryRouteViews when workspaceId matches no workspace instead of falling back to workspaces[0]", async () => {
    seedSpaceViewsFixture();
    const UNKNOWN_WS_ID = "0195f332-0000-7000-8000-999999999999";

    await mountSpaceRoute(`/spaces/${UNKNOWN_WS_ID}/settings`, "fr");
    expect((await screen.findByTestId("space-settings-header-title")).textContent).toBe("Paramètres");
    expect(screen.queryByTestId("workspace-detail-members-content")).toBeNull();
    expect(screen.queryByTestId(`workspace-card-visibility-select-${TEAM_WS_ID}`)).toBeNull();
    cleanup();

    await mountSpaceRoute(`/spaces/${UNKNOWN_WS_ID}/sources`, "fr");
    expect((await screen.findByTestId("space-sources-header-title")).textContent).toBe("Sources");
    expect(screen.queryByTestId("space-sources-missing-pack-slots-banner")).toBeNull();
    expect(screen.queryByTestId("workspace-sources-rag-tab")).toBeNull();
    cleanup();

    await mountSpaceRoute(`/spaces/${UNKNOWN_WS_ID}/deliverables`, "en");
    expect((await screen.findByTestId("space-deliverables-header-title")).textContent).toBe("Deliverables");
    expect(screen.queryByTestId("workspace-deliverables-panel")).toBeNull();
  });
});
