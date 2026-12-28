// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f270-0000-7000-8000-000000000101";
const RUN_PENDING_A = "0195f270-0000-7000-8000-000000000a01";
const RUN_PENDING_B = "0195f270-0000-7000-8000-000000000a02";
const RUN_DECIDED_C = "0195f270-0000-7000-8000-000000000c03";
const STEP_A = "0195f270-0000-7000-8000-000000000801";
const STEP_B = "0195f270-0000-7000-8000-000000000802";
const STEP_C = "0195f270-0000-7000-8000-000000000803";

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function makeChunk(
  evalId: string,
  runId: string,
  stepExecId: string,
  key: string,
  title: string,
  status: "PENDING" | "APPROVED" | "CO_EDITED" | "CHALLENGED",
  wordCount = 650,
) {
  return {
    id: `0195f270-0000-7000-8000-${evalId.slice(-4).padStart(8, "0")}c001`,
    gate_evaluation_id: evalId,
    workspace_id: WS_ID,
    run_id: runId,
    step_execution_id: stepExecId,
    chunk_key: key,
    section_title: title,
    section_index: 0,
    content_markdown: `Contenu pour ${title}`,
    word_count: wordCount,
    human_authored_required: false,
    status,
    reviewer_user_id: status === "PENDING" ? null : "lead@orcia.test",
    human_anchor_signature_id: null,
    human_anchor_sha256: null,
    challenge_reason: null,
    reviewed_at: null,
  };
}

function makeEvaluation(options: {
  readonly id: string;
  readonly runId: string;
  readonly stepExecId: string;
  readonly stepKey: string;
  readonly status: "PENDING_HUMAN_REVIEW" | "PASS" | "FAIL";
  readonly summary: string;
  readonly wordCount?: number;
  readonly durationMs?: number;
  readonly hypothesesInspected?: boolean;
  readonly chunks?: readonly ReturnType<typeof makeChunk>[];
}) {
  return {
    id: options.id,
    workspace_id: WS_ID,
    run_id: options.runId,
    step_execution_id: options.stepExecId,
    step_key: options.stepKey,
    gate_type: "HUMAN",
    status: options.status,
    policy: "mandatory_full",
    total_word_count: options.wordCount ?? 1350,
    review_duration_ms: options.durationMs ?? 2400,
    hypotheses_block_inspected: options.hypothesesInspected ?? false,
    explicit_hypotheses_confirmation: false,
    ontology_conflicts: 0,
    stale_warnings: 0,
    briefing_4blocks_jsonb: {
      block_1_executive_summary: { summary: options.summary },
      block_3_decisions_taken: { decisions: ["Décision D1"] },
      block_4_retained_hypotheses: { hypotheses: ["Hypothèse critique H1"] },
    },
    chunks: options.chunks ?? [],
  };
}

async function mountReviewsRoute(locale: "fr" | "en" = "fr", readOnly = false) {
  resetVitestApiBackend();
  seedVitestPlatformSetupState(
    {
      workspaces: [
        {
          workspaceId: WS_ID,
          name: "Espace Revues S2.7",
          slug: "space-reviews-s27",
          visibilityMode: "STANDARD",
          ownerOrgUnitName: "Equipe Produit",
          lifecyclePhase: "BUILD",
          accessMode: readOnly ? "READ_ONLY_OBSERVER" : "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email: "lead@orcia.test", displayName: "Lead Review", roles: ["TEAM_LEAD"] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "tok-s27",
    email: "lead@orcia.test",
    readOnlyObserver: readOnly,
    roles: ["TEAM_LEAD"],
    activeHat: readOnly ? "OBSERVER" : "TEAM_LEAD",
  });

  const queryClient = createOrciaQueryClient();
  const router = createOrciaRouter({
    history: createMemoryHistory({ initialEntries: [`/spaces/${WS_ID}/reviews`] }),
    queryClient,
  });
  await router.load();
  render(
    <QueryClientProvider client={queryClient}>
      <I18nProvider initialLocale={locale}>
        <RouterProvider router={router} />
      </I18nProvider>
    </QueryClientProvider>,
  );
  return { router };
}

function mockReviewsFetch(
  evaluations: readonly ReturnType<typeof makeEvaluation>[],
  actions: readonly Record<string, unknown>[] = [],
  locale: "fr" | "en" = "fr",
) {
  const originalFetch = globalThis.fetch;
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
    const path = new URL(url, "http://localhost").pathname;
    const method = (init?.method ?? "GET").toUpperCase();
    if (path === "/api/v1/users/me/preferences" && method === "GET") {
      return jsonResponse({
        theme: "light",
        locale,
        default_assistant_hat: "TEAM_LEAD",
        auto_open_contextual_help: false,
        notifications_enabled: true,
      });
    }
    if (path === "/api/v1/gates/human/evaluations" && method === "GET") {
      return jsonResponse({ evaluations, trace_id: "0195f270000070008000000000000001" });
    }
    if (path === "/api/v1/jira/actions/staged" && method === "GET") {
      return jsonResponse({ actions, trace_id: "0195f270000070008000000000000001" });
    }
    if (path.endsWith("/finalize") && method === "POST") {
      const targetId = path.split("/").at(-2) ?? "";
      const found = evaluations.find((e) => e.id === targetId) ?? evaluations[0];
      return jsonResponse({ evaluation: { ...found, status: "PASS" } });
    }
    return originalFetch(input, init);
  });
}

describe("S2.7 — Space Reviews integrated header, status tabs, search toolbar, 5-column master table & anti-rubber-stamping", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
    resetVitestApiBackend();
    useAuthSessionStore.setState({
      isAuthenticated: false,
      isHydrating: false,
      accessToken: null,
      email: null,
      readOnlyObserver: false,
    });
  });

  it("renders OrciaIntegratedPageHeader, underline status tabs, search toolbar, and 5-column master table replacing <select>", async () => {
    const evalA = makeEvaluation({
      id: "eval-a-1001",
      runId: RUN_PENDING_A,
      stepExecId: STEP_A,
      stepKey: "frame-architecture-intent",
      status: "PENDING_HUMAN_REVIEW",
      summary: "Architecture OIDC multi-tenant",
      chunks: [makeChunk("eval-a-1001", RUN_PENDING_A, STEP_A, "sec-arch", "Architecture", "PENDING")],
    });
    const evalB = makeEvaluation({
      id: "eval-b-1002",
      runId: RUN_PENDING_B,
      stepExecId: STEP_B,
      stepKey: "post-deploy-verification",
      status: "PENDING_HUMAN_REVIEW",
      summary: "Contrôle sécurité API partenaire",
      chunks: [makeChunk("eval-b-1002", RUN_PENDING_B, STEP_B, "sec-sec", "Sécurité", "APPROVED")],
    });
    const evalC = makeEvaluation({
      id: "eval-c-1003",
      runId: RUN_DECIDED_C,
      stepExecId: STEP_C,
      stepKey: "step-architecture-gate",
      status: "PASS",
      summary: "Validation historique socle PG18",
      hypothesesInspected: true,
      chunks: [makeChunk("eval-c-1003", RUN_DECIDED_C, STEP_C, "sec-pg", "Stockage PG18", "APPROVED")],
    });
    mockReviewsFetch([evalA, evalB, evalC], [
      {
        staged_action_id: "jira-a",
        workspace_id: WS_ID,
        run_id: RUN_PENDING_A,
        step_execution_id: STEP_A,
        project_alias: "jira:core",
        action_type: "transition_issue",
        issue_key: "ORCIA-701",
        target_transition: "Review",
        status: "STAGED",
      },
    ]);

    await mountReviewsRoute("fr");

    const header = await screen.findByTestId("space-reviews-header");
    expect(header.tagName).toBe("HEADER");
    expect(screen.getByTestId("space-reviews-header-title").textContent).toBe("Revues");
    expect(screen.getByTestId("space-reviews-badge")).toBeDefined();

    // Master table replaces legacy <select> queue (wait for async hydration before checking tab counts)
    const queue = await screen.findByTestId("gates-pending-review-queue");
    expect(queue.tagName).not.toBe("SELECT");

    // Status tabs: Pending (2), Decided (1), All (3)
    await waitFor(() => {
      expect(screen.getByTestId("space-reviews-tab-pending").textContent).toContain("En attente");
      expect(screen.getByTestId("space-reviews-tab-pending").textContent).toContain("2");
      expect(screen.getByTestId("space-reviews-tab-decided").textContent).toContain("Traitées");
      expect(screen.getByTestId("space-reviews-tab-decided").textContent).toContain("1");
      expect(screen.getByTestId("space-reviews-tab-all").textContent).toContain("Toutes");
      expect(screen.getByTestId("space-reviews-tab-all").textContent).toContain("3");
    });
    const table = within(queue).getByRole("table");
    expect(within(table).getAllByRole("columnheader")).toHaveLength(5);
    expect(screen.getByTestId("review-row-eval-a-1001")).toBeDefined();
    expect(screen.getByTestId("review-row-eval-b-1002")).toBeDefined();
    expect(screen.queryByTestId("review-row-eval-c-1003")).toBeNull();
    expect(screen.getByTestId("gates-reviews-count").textContent).toContain("2");

    // Search filter narrows rows and clear restores them
    const searchInput = screen.getByTestId("gates-reviews-search-input") as HTMLInputElement;
    fireEvent.change(searchInput, { target: { value: "ORCIA-701" } });
    expect(screen.getByTestId("review-row-eval-a-1001")).toBeDefined();
    expect(screen.queryByTestId("review-row-eval-b-1002")).toBeNull();
    expect(screen.getByTestId("gates-reviews-count").textContent).toContain("1");

    fireEvent.click(screen.getByTestId("gates-reviews-search-clear-btn"));
    expect(searchInput.value).toBe("");
    expect(screen.getByTestId("review-row-eval-b-1002")).toBeDefined();

    // Clicking decided tab and row opens decided evaluation even while pending reviews exist
    fireEvent.click(screen.getByTestId("space-reviews-tab-decided"));
    const decidedRow = screen.getByTestId("review-row-eval-c-1003");
    expect(decidedRow).toBeDefined();
    fireEvent.click(decidedRow);
    await waitFor(() => {
      expect(screen.getByTestId("review-briefing-grid").textContent).toContain("Validation historique socle PG18");
      expect(screen.getByTestId("gates-human-evaluation-status-badge").getAttribute("data-status")).toBe("PASS");
    });

    // Switching to All shows all 3 rows
    fireEvent.click(screen.getByTestId("space-reviews-tab-all"));
    expect(screen.getByTestId("review-row-eval-a-1001")).toBeDefined();
    expect(screen.getByTestId("review-row-eval-b-1002")).toBeDefined();
    expect(screen.getByTestId("review-row-eval-c-1003")).toBeDefined();
  });

  it("blocks 1-click row approval on unvalidated/uninspected reviews and triggers <15s ChunkValidationGuardModal", async () => {
    const evalPending = makeEvaluation({
      id: "eval-guard-1",
      runId: RUN_PENDING_A,
      stepExecId: STEP_A,
      stepKey: "frame-architecture-intent",
      status: "PENDING_HUMAN_REVIEW",
      summary: "Refonte moteur de paiement",
      wordCount: 1450,
      durationMs: 2400,
      hypothesesInspected: true,
      chunks: [makeChunk("eval-guard-1", RUN_PENDING_A, STEP_A, "sec-payment", "Paiement", "APPROVED", 1450)],
    });
    const evalBlocked = makeEvaluation({
      id: "eval-blocked-2",
      runId: RUN_PENDING_B,
      stepExecId: STEP_B,
      stepKey: "post-deploy-verification",
      status: "PENDING_HUMAN_REVIEW",
      summary: "Revue avec section en attente",
      wordCount: 1200,
      durationMs: 2400,
      hypothesesInspected: false,
      chunks: [makeChunk("eval-blocked-2", RUN_PENDING_B, STEP_B, "sec-open", "Architecture", "PENDING", 1200)],
    });
    mockReviewsFetch([evalPending, evalBlocked], [], "en");

    await mountReviewsRoute("en");
    await screen.findByTestId("review-row-eval-guard-1");

    // No 1-click approve button on either pending row
    expect(screen.queryByTestId("review-row-approve-btn-eval-guard-1")).toBeNull();
    expect(screen.queryByTestId("review-row-approve-btn-eval-blocked-2")).toBeNull();
    await waitFor(() => {
      expect(screen.getByTestId("space-reviews-tab-pending").textContent).toContain("Pending");
    });
    expect(screen.getByTestId("review-row-inspect-btn-eval-blocked-2")).toBeDefined();

    // Selecting blocked row disables finalize button
    fireEvent.click(screen.getByTestId("review-row-eval-blocked-2"));
    await waitFor(() => {
      expect(screen.getByTestId("review-briefing-grid").textContent).toContain("Revue avec section en attente");
      expect((screen.getByTestId("finalize-human-gate-btn") as HTMLButtonElement).disabled).toBe(true);
    });

    // Selecting guard row (approved chunk + inspected hypotheses, but <15s on >1000 words) opens guard modal
    fireEvent.click(screen.getByTestId("review-row-eval-guard-1"));
    await waitFor(() => {
      expect(screen.getByTestId("review-briefing-grid").textContent).toContain("Refonte moteur de paiement");
    });
    const finalizeBtn = screen.getByTestId("finalize-human-gate-btn") as HTMLButtonElement;
    expect(finalizeBtn.disabled).toBe(false);
    fireEvent.click(finalizeBtn);
    await waitFor(() => {
      expect(screen.getByTestId("anti-rubber-stamping-guard-modal")).toBeDefined();
    });
    expect((screen.getByTestId("rubber-stamp-confirm-submit-btn") as HTMLButtonElement).disabled).toBe(true);
  });
});
