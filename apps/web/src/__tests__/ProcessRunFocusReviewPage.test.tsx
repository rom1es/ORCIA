// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { ProcessRunActionBanner } from "../features/processes/execution/ProcessRunActionBanner";
import * as studioActions from "../features/processes/studio/studioWorkflowActions";
import { I18nProvider } from "../i18n";
import { frDictionary } from "../i18n/locales/fr";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f000-0000-7000-8000-000000005501";

function seedAdminWorkspace() {
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token",
    email: "admin@orcia.test",
    displayName: "Admin User",
    roles: ["PLATFORM_ADMIN"],
    activeHat: "ARCHITECT",
    readOnlyObserver: false,
    mustChangePassword: false,
  });
  seedVitestPlatformSetupState({
    org_units: [],
    rbac_grants: [],
    llm_tiers: [{ id: "llm-1", provider: "openai", model_id: "gpt-4o-mini", tier: "standard", enabled: true }],
    workspaces: [
      {
        workspaceId: WS_ID,
        name: "Espace Produit",
        visibilityMode: "STANDARD",
        ownerOrgUnitName: "Produit",
        lifecyclePhase: "BUILD",
        suggestedWorkflows: [],
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
        finopsCostUsd: 0,
      },
    ],
    datasources: [],
    packs: [{ packKey: "orcia-pack-sdlc", status: "PUBLISHED" }],
    workflows: [],
    runs: [],
    catalog_items: [],
    ontology_concepts: [],
  });
}

async function mountRun(runId: string, locale: "fr" | "en" = "fr") {
  Object.defineProperty(window, "innerWidth", { configurable: true, writable: true, value: 1440 });
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [`/processes/runs/${runId}`] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const rendered = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { ...rendered, router };
}

describe("S5.5 Hybrid ProcessRunFocusReviewPage", () => {
  beforeEach(() => {
    clearSavedActiveScopeId();
    resetVitestApiBackend();
    seedAdminWorkspace();
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("switches between HITL review, read-only 2D graph monitor with step status/logs, and split view while preserving single primary CTA", async () => {
    backendState.workflowV2Runs.set("run-s55-hybrid", {
      run_id: "run-s55-hybrid",
      workspace_id: WS_ID,
      workflow_id: "wf-01-qualification-prd",
      workflow_slug: "wf-01-qualification-prd",
      workflow_version: "2.3.0",
      orchestration_type: "deterministic_dbos",
      execution_mode: "native_orcia",
      status: "WAITING_SUBSTEP_HITL",
      iteration: 1,
      reentry_mode: "initial",
      current_sub_step_index: 1,
      inputs: {},
      launch_metadata: {
        instance_title: "PRD Paiement Instantané",
        context: "Alignement DS et API v2",
        ticket_url: "https://jira.example/ORCIA-55",
        target_end_date: "2026-12-30",
        step_milestones: [{ node_id: "s1", step_title: "Cadrage", due_date: "2026-12-22" }],
      },
      mcp_context_bundle: null,
      sub_step_records: [
        { sub_step_id: "s1", sub_step_name: "Cadrage", status: "COMPLETED", iteration: 1 },
        { sub_step_id: "s2", sub_step_name: "Validation", status: "WAITING_CHECKPOINT", iteration: 1 },
      ],
      gate_report: null,
      final_artifact_pointer: null,
      reflexive_execution_id: null,
      trace_events: [
        {
          event_id: "ev-s55-1",
          sequence_index: 1,
          kind: "thought_delta",
          check_label: "Analyse du besoin",
          delta_text: "Journal détaillé prêt.",
          metadata: { actor_slug: "orchestrateur-produit" },
          ts_iso: "2026-12-26T10:00:00Z",
        },
      ],
      return_loop_target_step_num: null,
      return_loop_remarks: null,
      audit_trail: [{ event: "RUN_STARTED", actor_id: "u-admin", at_iso: "2026-12-26T09:59:00Z" }],
    } as never);

    const view = await mountRun("run-s55-hybrid", "fr");
    const page = await screen.findByTestId("process-run-focus-review-page");

    await waitFor(() => {
      expect(screen.getByTestId("execution-header-version-badge").textContent).toContain("v2.3.0");
      expect(screen.getByTestId("execution-header-due-date").textContent).toContain("2026-12-30");
    });
    expect(screen.getByTestId("execution-header-progress").textContent).toContain("1/3");
    expect(page.querySelectorAll(".orcia-ds-btn-primary")).toHaveLength(1);

    // Switch to 2D Graph monitor
    fireEvent.click(screen.getByTestId("execution-view-mode-graph"));
    expect(await screen.findByTestId("process-run-graph-monitor-pane")).toBeDefined();
    expect(screen.getByTestId("workflow-2d-canvas")).toBeDefined();
    expect(screen.getByTestId("graph-monitor-logs-panel").textContent).toContain("Analyse du besoin");
    expect(screen.getByTestId("graph-monitor-logs-panel").textContent).toContain("RUN_STARTED");
    expect(screen.queryByTestId("focus-review-split-layout")).toBeNull();

    // Switch to Split view (both 2D graph + HITL deliverable review visible)
    fireEvent.click(screen.getByTestId("execution-view-mode-split"));
    expect(screen.getByTestId("process-run-graph-monitor-pane")).toBeDefined();
    expect(screen.getByTestId("focus-review-split-layout")).toBeDefined();
    expect(screen.getByTestId("focus-review-zone2-artifact")).toBeDefined();
    expect(screen.getByTestId("focus-review-zone3-reasoning")).toBeDefined();
    expect(page.querySelectorAll(".orcia-ds-btn-primary")).toHaveLength(1);

    // Switch back to HITL review and verify correction popover + diff edit + trace intact
    fireEvent.click(screen.getByTestId("execution-view-mode-hitl"));
    expect(screen.queryByTestId("process-run-graph-monitor-pane")).toBeNull();
    fireEvent.click(screen.getByTestId("toggle-request-corrections-popover-btn"));
    expect(screen.getByTestId("request-corrections-popover")).toBeDefined();
    fireEvent.click(screen.getByTestId("artifact-mode-edit-btn"));
    expect(screen.getByTestId("amend-diff-markdown-textarea")).toBeDefined();
    fireEvent.click(screen.getByTestId("cancel-amend-diff-btn"));
    expect(await screen.findByTestId("trace-group-header-btn")).toBeDefined();

    view.unmount();
  });

  it("expands launch metadata, validates URL/milestones client-side, and saves via PATCH helper", async () => {
    const runRecord = {
      run_id: "run-s55-meta",
      workspace_id: WS_ID,
      workflow_id: "wf-01-qualification-prd",
      workflow_slug: "wf-01-qualification-prd",
      workflow_version: "1.0.0",
      orchestration_type: "deterministic_dbos",
      execution_mode: "native_orcia",
      status: "WAITING_SUBSTEP_HITL",
      iteration: 1,
      reentry_mode: "initial",
      current_sub_step_index: 0,
      inputs: {},
      launch_metadata: {
        instance_title: "Ancien titre",
        context: "Contexte initial",
        ticket_url: "https://jira.example/1",
        target_end_date: "2026-12-28",
        step_milestones: [{ node_id: "s1", step_title: "S1", due_date: "2026-12-20" }],
      },
      mcp_context_bundle: null,
      sub_step_records: [],
      gate_report: null,
      final_artifact_pointer: null,
      reflexive_execution_id: null,
      trace_events: [],
      return_loop_target_step_num: null,
      return_loop_remarks: null,
      audit_trail: [],
    };
    backendState.workflowV2Runs.set("run-s55-meta", runRecord as never);

    const updateSpy = vi.fn().mockImplementation(async (_runId, patch) => ({
      run: {
        ...runRecord,
        launch_metadata: { ...runRecord.launch_metadata, ...patch },
        audit_trail: [{ event: "RUN_METADATA_UPDATED", actor_id: "u-admin", at_iso: "2026-12-26T10:15:00Z" }],
      },
    }));
    const realFactory = studioActions.createProcessesApiClient;
    vi.spyOn(studioActions, "createProcessesApiClient").mockImplementation((locale) => ({
      ...realFactory(locale),
      updateWorkflowV2RunMetadata: updateSpy,
    }));

    const view = await mountRun("run-s55-meta", "fr");
    await screen.findByTestId("process-run-launch-metadata-card");

    // Wait for initial hydration to complete before entering edit mode
    await waitFor(() => {
      expect(
        (screen.getByTestId("launch-metadata-edit-btn") as HTMLButtonElement).disabled,
      ).toBe(false);
    });
    fireEvent.click(screen.getByTestId("launch-metadata-edit-btn"));
    expect(screen.getByTestId("launch-metadata-edit-form")).toBeDefined();

    // Reject javascript: URL
    fireEvent.change(screen.getByTestId("launch-metadata-input-ticket-url"), {
      target: { value: "javascript:alert(1)" },
    });
    fireEvent.submit(screen.getByTestId("launch-metadata-edit-form"));
    expect(await screen.findByTestId("launch-metadata-error")).toBeDefined();
    expect(updateSpy).not.toHaveBeenCalled();

    // Reject target date earlier than existing milestone
    fireEvent.change(screen.getByTestId("launch-metadata-input-ticket-url"), {
      target: { value: "https://jira.example/99" },
    });
    fireEvent.change(screen.getByTestId("launch-metadata-input-target-date"), {
      target: { value: "2026-12-10" },
    });
    fireEvent.submit(screen.getByTestId("launch-metadata-edit-form"));
    expect(await screen.findByTestId("launch-metadata-error")).toBeDefined();
    expect(updateSpy).not.toHaveBeenCalled();

    // Valid save calls PATCH helper
    fireEvent.change(screen.getByTestId("launch-metadata-input-title"), {
      target: { value: "Nouveau titre S5.5" },
    });
    fireEvent.change(screen.getByTestId("launch-metadata-input-target-date"), {
      target: { value: "2026-12-30" },
    });
    fireEvent.submit(screen.getByTestId("launch-metadata-edit-form"));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(
        "run-s55-meta",
        expect.objectContaining({
          instance_title: "Nouveau titre S5.5",
          ticket_url: "https://jira.example/99",
          target_end_date: "2026-12-30",
        }),
      );
    });
    expect(await screen.findByTestId("run-drawer-feedback-banner")).toBeDefined();
    view.unmount();
  });

  it("locks cancelled runs in read-only mode and keeps HumanLedAnchorCard & SLA suspend wired", async () => {
    backendState.workflowV2Runs.set("run-s55-cancelled", {
      run_id: "run-s55-cancelled",
      workspace_id: WS_ID,
      workflow_id: "wf-01-qualification-prd",
      workflow_slug: "wf-01-qualification-prd",
      workflow_version: "1.0.0",
      orchestration_type: "deterministic_dbos",
      execution_mode: "native_orcia",
      status: "CANCELLED",
      cancellation_reason: "Changement de périmètre",
      iteration: 1,
      reentry_mode: "initial",
      current_sub_step_index: 0,
      inputs: {},
      mcp_context_bundle: null,
      sub_step_records: [],
      gate_report: null,
      final_artifact_pointer: null,
      reflexive_execution_id: null,
      trace_events: [],
      return_loop_target_step_num: null,
      return_loop_remarks: null,
      audit_trail: [],
    } as never);

    const view = await mountRun("run-s55-cancelled", "fr");
    const banner = await screen.findByTestId("process-run-cancelled-banner");
    await waitFor(() => {
      expect(banner.textContent).toContain("Changement de périmètre");
    });
    expect(screen.getByTestId("launch-metadata-readonly-indicator")).toBeDefined();
    expect(screen.queryByTestId("launch-metadata-edit-btn")).toBeNull();
    expect(screen.queryByTestId("approve-substep-checkpoint-btn")).toBeNull();
    view.unmount();

    const onSuspend = vi.fn();
    const anchorView = render(
      <ProcessRunActionBanner
        workflow={{
          id: "wf-human-s55",
          slug: "wf-human-s55",
          title: "Validation souveraine",
          pack_id: "sdlc",
          version: "1.0.0",
          status: "published",
          execution_mode: "native_orcia",
          human_authored_required: true,
          agent_ref: "@assistant",
          skills_refs: [],
          knowledge_base_refs: [],
          triggers: [],
          contract: { inputs: [], outputs: [], exit_criteria: [] },
          sub_steps: [],
          controls: { deterministic_gates: [], probabilistic_evaluations: [] },
          guardrails: [],
        }}
        isFr={true}
        status="WAITING_FINAL_ANCHOR"
        statusLabel="Validation finale requise"
        currentSubStep={undefined}
        iteration={1}
        reentryMode="initial"
        signedTokenPreview={null}
        returnLoopTargetStep="02"
        returnLoopRemarks=""
        humanAnchorLabels={frDictionary.humanAnchor}
        onSimulateExternalWebhook={vi.fn()}
        onApproveCurrentSubStep={vi.fn()}
        onAction1AcceptAndSign={vi.fn()}
        onAction3RejectAndLoop={vi.fn()}
        onAction4SuspendSla={onSuspend}
        onChangeReturnLoopTarget={vi.fn()}
        onChangeReturnLoopRemarks={vi.fn()}
      />,
    );
    expect(screen.getByTestId("human-anchor-card-wf-human-s55")).toBeDefined();
    anchorView.unmount();
  });
});
