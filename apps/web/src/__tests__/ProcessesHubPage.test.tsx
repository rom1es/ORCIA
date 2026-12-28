import * as apiClientPkg from "@orcia/api-client";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../i18n";
import { PlatformSetupProvider } from "../components/platformSetupStore";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { CancelProcessModal } from "../features/processes/CancelProcessModal";
import { LaunchProcessModal } from "../features/processes/LaunchProcessModal";
import { ProcessesHubPage } from "../features/processes/ProcessesHubPage";
import type { WorkflowDefinitionV2Item } from "../features/processes/processStudioV2Data";
import type { HubRunSummaryItem } from "../features/processes/useProcessesHubData";

const SAMPLE_WORKFLOW: WorkflowDefinitionV2Item = {
  id: "wf-s54-prd",
  slug: "wf-s54-prd",
  title: "Qualification PRD",
  pack_id: "orcia-pack-custom",
  vsm_step_num: "02",
  version: "2.1.0",
  status: "published",
  orchestration_type: "deterministic_dbos",
  reflexive_objective: null,
  execution_mode: "native_orcia",
  agent_ref: "@orchestrateur-produit",
  skills_refs: [],
  knowledge_base_refs: [],
  triggers: [],
  contract: { inputs: [], outputs: [], exit_criteria: [] },
  sub_steps: [
    {
      id: "step-1",
      name: "Draft PRD",
      short_label: "Draft",
      enabled: true,
      trigger_condition_label: "Start",
      role_description: "Draft",
      instruction_prompt_or_ref: "draft",
      mcp_tools_allowed: [],
      output_description: "MD",
      requires_human_checkpoint: true,
      write_preview_required: false,
    },
  ],
  controls: { deterministic_gates: [], probabilistic_evaluations: [] },
  guardrails: [],
};

const ACTIVE_RUN: HubRunSummaryItem = {
  run_id: "run-s54-active-1",
  workspace_id: "0195f000-0000-7000-8000-000000000201",
  workflow_id: "wf-s54-prd",
  workflow_slug: "wf-s54-prd",
  workflow_title: "Qualification PRD",
  actor_slug: "orchestrateur-produit",
  status: "WAITING_SUBSTEP_HITL",
  raw_status: "WAITING_SUBSTEP_HITL",
  is_pending: true,
  source: "workflow_v2",
  instance_title: "PRD Portail Client",
  target_end_date: "2026-12-30",
  workflow_version: "2.1.0",
  completed_steps_count: 1,
  total_steps_count: 2,
};

const COMPLETED_RUN: HubRunSummaryItem = {
  ...ACTIVE_RUN,
  run_id: "run-s54-done-1",
  instance_title: "PRD Archive",
  status: "COMPLETED",
  raw_status: "COMPLETED_APPROVED",
  is_pending: false,
  completed_steps_count: 2,
  total_steps_count: 2,
};

describe("S5.4 ProcessesHubPage, LaunchProcessModal & CancelProcessModal", () => {
  beforeEach(() => {
    window.history.replaceState({}, "", "/spaces/0195f000-0000-7000-8000-000000000201/processes");
    useAuthSessionStore.setState({ readOnlyObserver: false });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
  });

  it("renders LaunchProcessModal and blocks submit when milestone exceeds target date or URL is invalid", () => {
    const onConfirmLaunch = vi.fn();
    render(
      <I18nProvider initialLocale="fr">
        <LaunchProcessModal
          workflow={SAMPLE_WORKFLOW}
          onClose={vi.fn()}
          onConfirmLaunch={onConfirmLaunch}
        />
      </I18nProvider>,
    );

    const submitBtn = screen.getByTestId("launch-submit-btn") as HTMLButtonElement;
    fireEvent.change(screen.getByTestId("launch-target-date-input"), {
      target: { value: "2026-12-10" },
    });
    fireEvent.click(screen.getByTestId("launch-add-milestone-btn"));
    fireEvent.change(screen.getByTestId("launch-milestone-date-0"), {
      target: { value: "2026-12-15" },
    });

    expect(screen.getByTestId("launch-milestone-warning")).toBeDefined();
    expect(submitBtn.disabled).toBe(true);

    fireEvent.change(screen.getByTestId("launch-milestone-date-0"), {
      target: { value: "2026-12-09" },
    });
    fireEvent.change(screen.getByTestId("launch-ticket-url-input"), {
      target: { value: "javascript:alert(1)" },
    });
    expect(screen.getByTestId("launch-url-warning")).toBeDefined();
    expect(submitBtn.disabled).toBe(true);

    fireEvent.change(screen.getByTestId("launch-ticket-url-input"), {
      target: { value: "https://jira.example/PRD-42" },
    });
    expect(submitBtn.disabled).toBe(false);
    fireEvent.click(submitBtn);
    expect(onConfirmLaunch).toHaveBeenCalledTimes(1);
    expect(onConfirmLaunch.mock.calls[0]?.[1]).toMatchObject({
      target_end_date: "2026-12-10",
      ticket_url: "https://jira.example/PRD-42",
    });
  });

  it("keeps CancelProcessModal submit disabled until exact localized ANNULER (FR) or CANCEL (EN)", async () => {
    const onConfirmCancel = vi.fn().mockResolvedValue(true);
    const { unmount } = render(
      <I18nProvider initialLocale="fr">
        <CancelProcessModal
          run={ACTIVE_RUN}
          onClose={vi.fn()}
          onConfirmCancel={onConfirmCancel}
        />
      </I18nProvider>,
    );

    const submitFr = screen.getByTestId("cancel-process-submit-btn") as HTMLButtonElement;
    expect(submitFr.disabled).toBe(true);
    fireEvent.change(screen.getByTestId("cancel-process-confirm-input"), {
      target: { value: "annuler" },
    });
    expect(submitFr.disabled).toBe(true);
    fireEvent.change(screen.getByTestId("cancel-process-confirm-input"), {
      target: { value: "ANNULER" },
    });
    expect(submitFr.disabled).toBe(false);
    fireEvent.click(submitFr);
    await waitFor(() => {
      expect(onConfirmCancel).toHaveBeenCalledWith("run-s54-active-1", "ANNULER", undefined);
    });

    unmount();
    render(
      <I18nProvider initialLocale="en">
        <CancelProcessModal
          run={ACTIVE_RUN}
          onClose={vi.fn()}
          onConfirmCancel={onConfirmCancel}
        />
      </I18nProvider>,
    );
    const submitEn = screen.getByTestId("cancel-process-submit-btn") as HTMLButtonElement;
    fireEvent.change(screen.getByTestId("cancel-process-confirm-input"), {
      target: { value: "ANNULER" },
    });
    expect(submitEn.disabled).toBe(true);
    fireEvent.change(screen.getByTestId("cancel-process-confirm-input"), {
      target: { value: "CANCEL" },
    });
    expect(submitEn.disabled).toBe(false);
  });

  it("renders ProcessesHubPage integrated header, tabs, dense tables, progress bars, cancel flow & CreateProcessFormDialog", async () => {
    const cancelSpy = vi.fn().mockResolvedValue({
      run: { ...ACTIVE_RUN, status: "CANCELLED" },
    });
    vi.spyOn(apiClientPkg, "createOrciaApiClient").mockReturnValue({
      listWorkflowsV2: vi.fn().mockResolvedValue({
        items: [
          {
            ...SAMPLE_WORKFLOW,
            linked_vsm_step_nums: [2],
            global_system_prompt_or_ref: SAMPLE_WORKFLOW.agent_ref,
            knowledge_feedback_target_agent: null,
            model_override: "team_default",
            effort: "default",
            contract: { parameters: [], required_markdown_sections: [], output_schema_uri: null },
            sub_steps: SAMPLE_WORKFLOW.sub_steps.map((s) => ({
              ...s,
              step_executor_type: "agent_executor",
              toolbox_mcp_permissions: [],
              skill_refs: [],
              checkpoint_label: s.short_label,
              approver_rbac_role: "workspace:member",
            })),
            controls: { deterministic: [], non_deterministic: [], strategy: "FAIL_FAST" },
          },
        ],
      }),
      listValueStreamMaps: vi.fn().mockResolvedValue({ items: [] }),
      listProcessPendingRuns: vi.fn().mockResolvedValue({
        items: [ACTIVE_RUN, COMPLETED_RUN],
        pending_count: 1,
        total_count: 2,
      }),
      listAutonomousRuns: vi.fn().mockResolvedValue({ runs: [] }),
      listWorkspaceAutonomousRuns: vi.fn().mockResolvedValue({ runs: [] }),
      cancelWorkflowV2Run: cancelSpy,
    } as unknown as ReturnType<typeof apiClientPkg.createOrciaApiClient>);

    render(
      <I18nProvider initialLocale="fr">
        <PlatformSetupProvider>
          <ProcessesHubPage />
        </PlatformSetupProvider>
      </I18nProvider>,
    );

    expect(await screen.findByTestId("processes-hub-v2-page")).toBeDefined();
    expect(screen.getByTestId("processes-configure-studio-btn")).toBeDefined();
    expect(await screen.findByTestId("pending-run-row-run-s54-active-1")).toBeDefined();
    expect(screen.getByTestId("run-version-badge-run-s54-active-1").textContent).toContain("v2.1.0");
    expect(screen.getByTestId("run-progress-bar-run-s54-active-1").textContent).toContain("50%");

    fireEvent.click(screen.getByTestId("cancel-run-btn-run-s54-active-1"));
    expect(await screen.findByTestId("orcia-cancel-process-dialog")).toBeDefined();
    fireEvent.change(screen.getByTestId("cancel-process-confirm-input"), {
      target: { value: "ANNULER" },
    });
    fireEvent.click(screen.getByTestId("cancel-process-submit-btn"));

    await waitFor(() => {
      expect(cancelSpy).toHaveBeenCalledWith("run-s54-active-1", {
        confirmation_token: "ANNULER",
      });
    });

    fireEvent.click(screen.getByTestId("processes-tab-completed"));
    expect(await screen.findByTestId("pending-run-row-run-s54-active-1")).toBeDefined();
    expect(screen.getByTestId("pending-run-status-run-s54-active-1").textContent).toContain("Annulé");

    fireEvent.click(screen.getByTestId("open-create-process-modal-btn"));
    expect(await screen.findByRole("dialog")).toBeDefined();
  });
});
