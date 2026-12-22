import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";
import { seedVitestOntologyState } from "./vitestOntologyMockHandlers";

const BU_FIN = "0195f410-0000-7000-8000-000000000001";
const TEAM_COMPTA = "0195f410-0000-7000-8000-000000000002";
const WS_FIN = "0195f410-0000-7000-8000-000000000003";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  clearPlatformSetupStorage();
  resetAuthSessionStore();
  resetVitestApiBackend();
});

function seedFixture() {
  seedVitestPlatformSetupState(
    {
      org_units: [
        { id: BU_FIN, name: "BU Finance", slug: "bu-finance", level: "BU", parentId: null, billingEnabled: true },
        { id: TEAM_COMPTA, name: "Équipe Compta", slug: "team-compta", level: "TEAM", parentId: BU_FIN, billingEnabled: true },
      ],
      workspaces: [
        {
          workspaceId: WS_FIN,
          name: "Espace Clôture",
          visibilityMode: "STANDARD",
          ownerOrgUnitName: "Équipe Compta",
          lifecyclePhase: "RUN",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email: "admin@orcia.test", displayName: "Admin", roles: ["PLATFORM_ADMIN"] },
  );
  seedVitestOntologyState(
    [
      {
        id: "c-l1",
        concept_key: "1-ent-ebitda",
        canonical_term: "EBITDA",
        level: "1_ENTERPRISE",
        scope_id: "scope-global",
        definition_text: "Définition globale EBITDA.",
        parent_concept_id: null,
        synonyms: ["EBE"],
        banned_terms: [],
        profile_translations: { EXECUTIVE: "Définition globale EBITDA.", TECH_LEAD: "Tech custom EBITDA" },
        expected_schema: {},
        introduced_in_snapshot_id: null,
        snapshot_branch_status: "ACTIVE",
      },
      {
        id: "c-l2",
        concept_key: "2-dom-ebitda",
        canonical_term: "EBITDA",
        level: "2_DOMAIN",
        scope_id: BU_FIN,
        definition_text: "Définition BU Finance EBITDA.",
        parent_concept_id: null,
        synonyms: [],
        banned_terms: [],
        profile_translations: {},
        expected_schema: {},
        introduced_in_snapshot_id: null,
        snapshot_branch_status: "ACTIVE",
      },
      {
        id: "c-l3",
        concept_key: "3-team-cut-off",
        canonical_term: "Cut-off",
        level: "3_TEAM",
        scope_id: TEAM_COMPTA,
        definition_text: "Arrêté mensuel J+3.",
        parent_concept_id: null,
        synonyms: [],
        banned_terms: [],
        profile_translations: {},
        expected_schema: {},
        introduced_in_snapshot_id: null,
        snapshot_branch_status: "ACTIVE",
      },
      {
        id: "c-l4",
        concept_key: "4-ws-tva",
        canonical_term: "TVA Collectée",
        level: "4_WORKSPACE",
        scope_id: WS_FIN,
        definition_text: "Taxe facturée aux clients.",
        parent_concept_id: null,
        synonyms: [],
        banned_terms: [],
        profile_translations: {},
        expected_schema: {},
        introduced_in_snapshot_id: null,
        snapshot_branch_status: "ACTIVE",
      },
    ],
    [
      {
        id: "prop-s41-1",
        proposal_key: "pk-s41-1",
        concept_key: "3-team-cut-off",
        canonical_term: "Cut-off",
        source_level: "3_TEAM",
        target_level: "2_DOMAIN",
        target_scope_id: BU_FIN,
        proposed_by_user_id: "alice@orcia.test",
        status: "PENDING_REVIEW",
        source_concept_id: "c-l3",
        source_scope_id: TEAM_COMPTA,
        definition_text: "Arrêté mensuel J+3 proposé en BU.",
        reviewed_by_user_id: null,
        review_comment: null,
        collision_detected: true,
        colliding_definition: "Règle existante J+5.",
      },
    ],
  );
  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    email: "admin@orcia.test",
    displayName: "Admin",
    roles: ["PLATFORM_ADMIN"],
    activeHat: "PLATFORM_ADMIN",
  });
}

async function mountAt(initialPath: string) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { router };
}

describe("S4.1 — Dedicated /glossary Route, Filters, Edit Modal, Tripartite Tab & Org Redirect", () => {
  it("redirects /organization?tab=glossary to /glossary cleanly (E04-REQ-02)", async () => {
    seedFixture();
    const { router } = await mountAt("/organization?tab=glossary");
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/glossary");
    });
    expect(await screen.findByTestId("platform-glossary-view")).toBeDefined();
    expect(screen.getByTestId("organization-glossary-tab-panel")).toBeDefined();
    expect(document.querySelectorAll("h1").length).toBe(1);
  });

  it("filters by <optgroup> entity selector, L1–L4 pills, search, reset, and displays sibling badges (E04-REQ-01)", async () => {
    seedFixture();
    await mountAt("/glossary");

    expect(await screen.findByTestId("ontology-card-1-ent-ebitda")).toBeDefined();
    expect(screen.getByTestId("ontology-card-4-ws-tva")).toBeDefined();

    // Sibling-level badge on EBITDA (present in L1 and L2)
    const siblings = screen.getByTestId("ontology-siblings-1-ent-ebitda");
    expect(siblings.textContent).toContain("L2");

    // Entity filter select has <optgroup> for L1–L4
    const entitySelect = screen.getByTestId("glossary-entity-filter-select") as HTMLSelectElement;
    expect(entitySelect.querySelectorAll("optgroup").length).toBe(4);

    // Filter by L3 pill
    fireEvent.click(screen.getByTestId("glossary-level-pill-L3"));
    expect(screen.getByTestId("ontology-card-3-team-cut-off")).toBeDefined();
    expect(screen.queryByTestId("ontology-card-1-ent-ebitda")).toBeNull();
    expect(screen.getByTestId("glossary-displayed-count").textContent).toContain("1");

    // Reset filters
    fireEvent.click(screen.getByTestId("glossary-reset-filters-btn"));
    expect(screen.getByTestId("ontology-card-1-ent-ebitda")).toBeDefined();

    // Filter by specific L4 workspace entity
    fireEvent.change(entitySelect, { target: { value: `L4:${WS_FIN}` } });
    expect(screen.getByTestId("ontology-card-4-ws-tva")).toBeDefined();
    expect(screen.queryByTestId("ontology-card-3-team-cut-off")).toBeNull();

    // Search + clear
    fireEvent.click(screen.getByTestId("glossary-reset-filters-btn"));
    const search = screen.getByTestId("glossary-search-input");
    fireEvent.change(search, { target: { value: "TVA" } });
    expect(screen.getByTestId("ontology-card-4-ws-tva")).toBeDefined();
    expect(screen.queryByTestId("ontology-card-1-ent-ebitda")).toBeNull();
    fireEvent.click(screen.getByTestId("glossary-search-clear-btn"));
    expect(screen.getByTestId("ontology-card-1-ent-ebitda")).toBeDefined();
  });

  it("opens GlossaryTermEditDialog and preserves customized profile translations on save (E04-REQ-01)", async () => {
    seedFixture();
    const upsertBodies: Array<Record<string, unknown>> = [];
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const urlStr = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      if (urlStr.includes("/ontology/concepts") && init?.method === "POST" && typeof init.body === "string") {
        upsertBodies.push(JSON.parse(init.body) as Record<string, unknown>);
      }
      return origFetch(input, init);
    });

    await mountAt("/glossary");
    const editBtn = await screen.findByTestId("edit-ontology-concept-btn-1-ent-ebitda");
    fireEvent.click(editBtn);

    const dialog = await screen.findByTestId("glossary-term-edit-dialog");
    const nameInput = within(dialog).getByTestId("glossary-term-edit-name-input");
    const defInput = within(dialog).getByTestId("glossary-term-edit-def-input");
    fireEvent.change(nameInput, { target: { value: "EBITDA Consolidé" } });
    fireEvent.change(defInput, { target: { value: "Nouvelle définition globale." } });
    fireEvent.click(within(dialog).getByTestId("glossary-term-edit-save-btn"));

    await waitFor(() => {
      expect(upsertBodies.length).toBe(1);
    });
    expect(upsertBodies[0]?.canonical_term).toBe("EBITDA Consolidé");
    const profiles = upsertBodies[0]?.profile_translations as Record<string, string>;
    expect(profiles.TECH_LEAD).toBe("Tech custom EBITDA");
    expect(profiles.EXECUTIVE).toBe("Nouvelle définition globale.");
  });

  it("preserves collision warnings, decision comments, and tripartite Doc-vs-Code audit tab (E04-REQ-01)", async () => {
    seedFixture();
    await mountAt("/glossary");

    // Promotions tab
    const proposalsTab = await screen.findByTestId("ontology-tab-proposals");
    await waitFor(() => {
      expect(proposalsTab.textContent).toContain("(1)");
    });
    fireEvent.click(proposalsTab);
    expect(await screen.findByTestId("promotion-collision-alert-prop-s41-1")).toBeDefined();
    const commentInput = screen.getByTestId("promotion-comment-input-prop-s41-1");
    fireEvent.change(commentInput, { target: { value: "Aligné après arbitrage Finance" } });
    fireEvent.click(screen.getByTestId("approve-promotion-btn-prop-s41-1"));
    await waitFor(() => {
      expect(screen.getByTestId("ontology-feedback-banner")).toBeDefined();
    });

    // Tripartite audit tab
    fireEvent.click(screen.getByTestId("ontology-tab-tripartite"));
    expect(await screen.findByTestId("ontology-tripartite-tab-panel")).toBeDefined();
    expect(screen.getByTestId("tripartite-graph-section")).toBeDefined();
    fireEvent.change(screen.getByTestId("tripartite-confluence-uri-input"), {
      target: { value: "confluence://fin/spec-1" },
    });
    fireEvent.change(screen.getByTestId("tripartite-git-uri-input"), {
      target: { value: "git://orcia/fin.git" },
    });
    fireEvent.click(screen.getByTestId("tripartite-audit-submit-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("tripartite-graph-section").textContent).toContain("confluence://fin/spec-1");
    });
  });
});
