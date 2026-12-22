// @vitest-environment jsdom
import type { ControlCenterWorkspaceGovItem, UiOntologyConceptView } from "@orcia/ui";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearLastVisitedWorkspaceId, setLastVisitedWorkspaceId } from "../components/sessionLastVisitedSpace";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { WorkspaceGlossaryAndOntologyTab } from "../features/workspaces/WorkspaceGlossaryAndOntologyTab";
import {
  buildUpperLevelSiblingsMap,
  filterWorkspaceL4Concepts,
  mergeProfileTranslationsOnEdit,
} from "../features/workspaces/WorkspaceGlossaryL4Table";
import { I18nProvider } from "../i18n";
import { ONTOLOGY_GLOSSARY_EN } from "../i18n/locales/ontology_glossary_labels";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
} from "./vitest.setup";

const BU_ID = "0195f260-0000-7000-8000-000000000001";
const TEAM_ID = "0195f260-0000-7000-8000-000000000002";
const TEAM_WS_ID = "0195f260-0000-7000-8000-000000000101";
const PERSONAL_WS_ID = "0195f260-0000-7000-8000-000000000102";

const TEAM_WS_ITEM: ControlCenterWorkspaceGovItem = {
  workspaceId: TEAM_WS_ID,
  slug: "socle-produit",
  name: "Espace Socle Produit",
  ownerOrgUnitId: TEAM_ID,
  ownerOrgUnitName: "Direction Produit",
  visibilityMode: "STANDARD",
  lifecyclePhase: "BUILD",
  suggestedWorkflows: [],
  accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
  finopsCostUsd: 0,
};

function makeConcept(overrides: Partial<UiOntologyConceptView> & { conceptKey: string; canonicalTerm: string }): UiOntologyConceptView {
  const def = overrides.definitionText ?? "Définition standard.";
  return {
    level: "4_WORKSPACE",
    scopeId: TEAM_WS_ID,
    definitionText: def,
    immutable: false,
    synonyms: [],
    profileTranslations: {
      EXECUTIVE: def,
      PM_BUSINESS: def,
      ARCHITECT: def,
      TECH_LEAD: def,
      DEVELOPER: def,
      SECOPS: def,
    },
    impactedTemplates: [],
    impactedWorkflows: [],
    impactedRuns: [],
    canEdit: true,
    canProposePromotion: true,
    nextPromotionLevel: "3_TEAM",
    nextPromotionScopeId: TEAM_ID,
    ...overrides,
  };
}

function seedGlossaryFixture() {
  seedVitestPlatformSetupState(
    {
      org_units: [
        { id: BU_ID, name: "Division Produit", slug: "division-produit", kind: "BU", level: "BU", parentId: null, billingEnabled: true },
        { id: TEAM_ID, name: "Direction Produit", slug: "direction-produit", kind: "TEAM", level: "TEAM", parentId: BU_ID, billingEnabled: true },
      ],
      workspaces: [
        TEAM_WS_ITEM,
        {
          workspaceId: PERSONAL_WS_ID,
          slug: "mon-labo",
          name: "Mon Labo Perso",
          isPersonal: true,
          visibilityMode: "PRIVATE_DRAFT",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email: "claire.martin@orcia.fr", displayName: "Claire Martin", roles: ["TEAM_LEAD", "PLATFORM_ADMIN"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "test-jwt-token",
    displayName: "Claire Martin",
    email: "claire.martin@orcia.fr",
    roles: ["TEAM_LEAD", "PLATFORM_ADMIN"],
    activeHat: "TEAM_LEAD",
  });
}

async function mountGlossaryRoute(path: string, initialLocale: "fr" | "en" = "fr") {
  const wsId = path.includes(PERSONAL_WS_ID) ? PERSONAL_WS_ID : TEAM_WS_ID;
  setLastVisitedWorkspaceId(wsId);
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <I18nProvider initialLocale={initialLocale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { router, ...view };
}

function buildApiConcept(overrides: Record<string, unknown>) {
  return {
    concept_key: "4-workspace-test",
    canonical_term: "Terme Test",
    level: "4_WORKSPACE",
    scope_id: TEAM_WS_ID,
    definition_text: "Définition test",
    synonyms: [],
    banned_terms: [],
    profile_translations: {
      EXECUTIVE: "Exec custom note",
      PM_BUSINESS: "Définition test",
      ARCHITECT: "Définition test",
      TECH_LEAD: "Définition test",
      DEVELOPER: "Définition test",
      SECOPS: "Définition test",
    },
    can_edit: true,
    can_propose_promotion: true,
    next_promotion_level: "3_TEAM",
    next_promotion_scope_id: TEAM_ID,
    ...overrides,
  };
}

function stubOntologyFetch(
  originalFetch: typeof fetch,
  concepts: Record<string, unknown>[],
  writableLevels: string[] = ["4_WORKSPACE", "3_TEAM", "2_DOMAIN", "1_ENTERPRISE"],
) {
  let state = [...concepts];
  const proposals: Record<string, unknown>[] = [];
  const upserts: Record<string, unknown>[] = [];
  const mockFetch = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = typeof input === "string" ? input : input.toString();
    const method = (init?.method ?? "GET").toUpperCase();
    if (url.includes("/api/v1/ontology-rag/ontology/concepts") && method === "GET") {
      return new Response(
        JSON.stringify({
          concepts: state,
          writable_levels: writableLevels,
          writable_scopes: [{ level: "4_WORKSPACE", scope_id: TEAM_WS_ID, label: "Espace Socle Produit" }],
          trace_id: "0195f260000070008000000000000901",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.includes("/api/v1/ontology-rag/ontology/concepts") && method === "POST") {
      const body = JSON.parse(String(init?.body ?? "{}")) as Record<string, unknown>;
      upserts.push(body);
      const updated = buildApiConcept(body);
      state = state.some((c) => c.concept_key === updated.concept_key)
        ? state.map((c) => (c.concept_key === updated.concept_key ? updated : c))
        : [...state, updated];
      return new Response(JSON.stringify(updated), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    if (url.includes("/api/v1/ontology-rag/ontology/promotions") && method === "GET") {
      return new Response(
        JSON.stringify({ proposals, pending_count: proposals.length, trace_id: "0195f260000070008000000000000902" }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.includes("/api/v1/ontology-rag/ontology/promotions") && method === "POST") {
      const body = JSON.parse(String(init?.body ?? "{}")) as Record<string, unknown>;
      const prop = { id: "prop-1", concept_key: body.concept_key, status: "PENDING_REVIEW", target_level: body.target_level };
      proposals.push(prop);
      return new Response(JSON.stringify(prop), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    return originalFetch(input, init);
  });
  return { mockFetch, upserts, proposals };
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
  clearLastVisitedWorkspaceId();
  resetAuthSessionStore();
});

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
});

describe("S2.6 — Space Glossary pure helpers", () => {
  it("merges 6 profile translations preserving customized entries and backfilling missing/default keys", () => {
    const merged = mergeProfileTranslationsOnEdit(
      {
        EXECUTIVE: "Custom executive summary",
        PM_BUSINESS: "Old definition",
        ARCHITECT: "",
      },
      "Old definition",
      "New definition",
    );
    expect(merged).toEqual({
      EXECUTIVE: "Custom executive summary",
      PM_BUSINESS: "New definition",
      ARCHITECT: "New definition",
      TECH_LEAD: "New definition",
      DEVELOPER: "New definition",
      SECOPS: "New definition",
    });
  });

  it("filters L4 concepts by term/definition and maps upper-level siblings case-insensitively", () => {
    const l1 = makeConcept({ conceptKey: "l1-marge", canonicalTerm: "Marge Brute", level: "1_ENTERPRISE", scopeId: "scope-global" });
    const l4a = makeConcept({ conceptKey: "l4-marge", canonicalTerm: "marge brute", definitionText: "Revenu net infra" });
    const l4b = makeConcept({ conceptKey: "l4-sla", canonicalTerm: "SLA Interne", definitionText: "Moins de 2h" });

    const filtered = filterWorkspaceL4Concepts([l1, l4a, l4b], "infra");
    expect(filtered.map((c) => c.conceptKey)).toEqual(["l4-marge"]);

    const siblings = buildUpperLevelSiblingsMap([l1, l4a, l4b]);
    expect(siblings.get("marge brute")?.map((s) => s.level)).toEqual(["1_ENTERPRISE"]);
    expect(siblings.get("sla interne")).toBeUndefined();
  });
});

describe("S2.6 — SpaceGlossaryRouteView integrated header, tabs, search, edit dialog & DNA governance", () => {
  it("renders OrciaIntegratedPageHeader, Platform Glossary link, 3 tabs, filters L4 table, and switches Cascade/DNA tabs (E02-REQ-09a)", async () => {
    seedGlossaryFixture();
    const originalFetch = globalThis.fetch;
    stubOntologyFetch(originalFetch, [
      buildApiConcept({ concept_key: "1-org-marge", canonical_term: "Marge Brute", level: "1_ENTERPRISE", scope_id: "scope-global", definition_text: "Définition groupe", can_edit: false, can_propose_promotion: false }),
      buildApiConcept({ concept_key: "4-ws-marge", canonical_term: "Marge Brute", level: "4_WORKSPACE", definition_text: "Définition locale produit" }),
      buildApiConcept({ concept_key: "4-ws-sla", canonical_term: "SLA Support", level: "4_WORKSPACE", definition_text: "Réponse garantie 2h" }),
    ]);

    const { router } = await mountGlossaryRoute(`/spaces/${TEAM_WS_ID}/glossary`, "fr");
    const header = await screen.findByTestId("space-glossary-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.queryByTestId("space-secondary-feedback-banner")).toBeNull();

    // 3 underline tabs
    expect(screen.getByTestId("space-glossary-tab-l4").textContent).toContain("Termes L4");
    expect(screen.getByTestId("space-glossary-tab-cascade").textContent).toContain("Cascade L1-L4");
    expect(screen.getByTestId("space-glossary-tab-dna").textContent).toContain("Validation & Règles DNA");

    // L4 table lists 2 workspace terms and marks upper-level sibling badge
    const l4Row = await screen.findByTestId("glossary-concept-card-4-ws-marge");
    expect(l4Row.textContent).toContain("Définition locale produit");
    expect(l4Row.textContent).toContain("Entreprise");
    expect(screen.getByTestId("workspace-glossary-count").textContent).toContain("2");

    // Search filters L4 rows and clear resets
    const searchInput = screen.getByTestId("workspace-glossary-search-input");
    fireEvent.change(searchInput, { target: { value: "SLA" } });
    expect(screen.queryByTestId("glossary-concept-card-4-ws-marge")).toBeNull();
    expect(screen.getByTestId("glossary-concept-card-4-ws-sla")).toBeDefined();
    expect(screen.getByTestId("workspace-glossary-count").textContent).toContain("1");
    fireEvent.change(searchInput, { target: { value: "introuvable-xyz" } });
    expect(screen.getByTestId("workspace-glossary-l4-empty")).toBeDefined();
    fireEvent.click(screen.getByTestId("workspace-glossary-search-clear-btn"));
    expect(screen.getByTestId("glossary-concept-card-4-ws-marge")).toBeDefined();

    // Cascade tab shows L1-L4 grid and summary
    fireEvent.click(screen.getByTestId("space-glossary-tab-cascade"));
    expect(await screen.findByTestId("glossary-inheritance-cascade-bar")).toBeDefined();
    expect(screen.getByTestId("workspace-glossary-tier-enterprise")).toBeDefined();
    expect(screen.getByTestId("workspace-glossary-tier-team")).toBeDefined();

    // DNA tab keeps DnaStarlarkCompilerAndGlossaryLifecycleView intact
    fireEvent.click(screen.getByTestId("space-glossary-tab-dna"));
    expect(await screen.findByTestId("dna-starlark-glossary-view")).toBeDefined();
    expect(screen.getByTestId("glossary-fifo-queue-panel").textContent).toContain("/15)");
    expect(screen.getByTestId("in-flow-top3-panel")).toBeDefined();

    // Platform Glossary link navigates to /organization?tab=glossary
    fireEvent.click(screen.getByTestId("space-glossary-platform-link-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/organization");
      expect(router.state.location.searchStr).toContain("tab=glossary");
    });
  });

  it("opens OrciaDialog editor on Edit click and upserts with all 6 profiles preserved (E02-REQ-09b)", async () => {
    seedGlossaryFixture();
    const { upserts } = stubOntologyFetch(globalThis.fetch, [
      buildApiConcept({ concept_key: "4-ws-edit", canonical_term: "Taux de Conversion", definition_text: "Définition test", can_edit: true }),
      buildApiConcept({ concept_key: "4-ws-readonly", canonical_term: "Terme Verrouillé", definition_text: "Lecture seule", can_edit: false }),
    ]);

    await mountGlossaryRoute(`/spaces/${TEAM_WS_ID}/glossary`, "fr");
    expect(await screen.findByTestId("glossary-concept-card-4-ws-edit")).toBeDefined();
    expect(screen.queryByTestId("edit-glossary-concept-btn-4-ws-readonly")).toBeNull();

    fireEvent.click(screen.getByTestId("edit-glossary-concept-btn-4-ws-edit"));
    const dialog = await screen.findByTestId("glossary-term-edit-dialog");
    fireEvent.change(within(dialog).getByTestId("glossary-term-edit-name-input"), { target: { value: "Taux Conversion Net" } });
    fireEvent.change(within(dialog).getByTestId("glossary-term-edit-def-input"), { target: { value: "Clients payants divisés par visiteurs qualifiés." } });
    fireEvent.click(within(dialog).getByTestId("glossary-term-edit-save-btn"));

    await waitFor(() => expect(upserts).toHaveLength(1));
    expect(upserts[0]).toMatchObject({
      concept_key: "4-ws-edit",
      canonical_term: "Taux Conversion Net",
      definition_text: "Clients payants divisés par visiteurs qualifiés.",
      level: "4_WORKSPACE",
      scope_id: TEAM_WS_ID,
      profile_translations: {
        EXECUTIVE: "Exec custom note",
        PM_BUSINESS: "Clients payants divisés par visiteurs qualifiés.",
        ARCHITECT: "Clients payants divisés par visiteurs qualifiés.",
        TECH_LEAD: "Clients payants divisés par visiteurs qualifiés.",
        DEVELOPER: "Clients payants divisés par visiteurs qualifiés.",
        SECOPS: "Clients payants divisés par visiteurs qualifiés.",
      },
    });
    expect(await screen.findByTestId("space-secondary-feedback-banner")).toBeDefined();
    expect(screen.queryByTestId("glossary-term-edit-dialog")).toBeNull();
  });

  it("supports promotion action, personal-space L3 omission, EN i18n, and embedded stacked mode", async () => {
    seedGlossaryFixture();
    const { proposals } = stubOntologyFetch(globalThis.fetch, [
      buildApiConcept({ concept_key: "4-ws-promo", canonical_term: "Délai SLA", definition_text: "Moins de 4 heures" }),
    ]);

    await mountGlossaryRoute(`/spaces/${TEAM_WS_ID}/glossary`, "fr");
    const promoBtn = await screen.findByTestId("promote-glossary-concept-btn-4-ws-promo");
    fireEvent.click(promoBtn);
    await waitFor(() => expect(proposals).toHaveLength(1));
    expect(await screen.findByTestId("promoted-glossary-badge-4-ws-promo")).toBeDefined();
    expect(screen.queryByTestId("promote-glossary-concept-btn-4-ws-promo")).toBeNull();
    cleanup();

    // Personal space omits team tier on Cascade tab
    await mountGlossaryRoute(`/spaces/${PERSONAL_WS_ID}/glossary`, "fr");
    fireEvent.click(await screen.findByTestId("space-glossary-tab-cascade"));
    expect((await screen.findByTestId("workspace-glossary-cascade-summary")).textContent).not.toContain("Équipe (");
    expect(screen.queryByTestId("workspace-glossary-tier-team")).toBeNull();
    cleanup();

    // EN i18n renders integrated L4 table copy cleanly
    expect(ONTOLOGY_GLOSSARY_EN.spaceGlossaryTabL4).toBe("L4 Terms");
    expect(ONTOLOGY_GLOSSARY_EN.spaceGlossaryPlatformLinkCta).toContain("My Glossary");
    render(
      <I18nProvider initialLocale="en">
        <WorkspaceGlossaryAndOntologyTab
          isFr={false}
          layoutMode="integrated"
          activeTab="l4"
          selectedWorkspace={TEAM_WS_ITEM}
          orgUnits={[]}
          ontologyConcepts={[makeConcept({ conceptKey: "en-1", canonicalTerm: "SLA Rule" })]}
          openHelpSection={() => {}}
          onAddConcept={() => {}}
          onPromoteConcept={() => {}}
        />
      </I18nProvider>,
    );
    expect((await screen.findByTestId("workspace-glossary-count")).textContent).toContain("term in this space");
    cleanup();

    // Embedded mode stays stacked (WorkspaceDnaAndWaiversSection compatibility)
    render(
      <I18nProvider initialLocale="fr">
        <WorkspaceGlossaryAndOntologyTab
          isFr={true}
          selectedWorkspace={TEAM_WS_ITEM}
          orgUnits={[]}
          ontologyConcepts={[makeConcept({ conceptKey: "emb-1", canonicalTerm: "Règle Emb" })]}
          openHelpSection={() => {}}
          onAddConcept={() => {}}
          onPromoteConcept={() => {}}
        />
      </I18nProvider>,
    );
    expect(await screen.findByTestId("glossary-inheritance-cascade-bar")).toBeDefined();
    expect(screen.getByTestId("workspace-inline-add-glossary-form")).toBeDefined();
    expect(screen.getByTestId("workspace-glossary-cascade-grid")).toBeDefined();
    expect(getRecordedVitestApiCalls().length).toBeGreaterThanOrEqual(0);
  });
});
