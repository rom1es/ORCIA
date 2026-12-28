import { describe, expect, it, vi } from "vitest";
import { createOrciaApiClient } from "../index";

interface RecordedCall {
  url: string;
  method: string;
  body?: unknown;
}

function createRecordingClient() {
  const calls: RecordedCall[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input.toString();
    const method = init?.method ?? "GET";
    const body = typeof init?.body === "string" ? JSON.parse(init.body) : undefined;
    calls.push({ url, method, body });
    return new Response(JSON.stringify({ ok: true, items: [] }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  });
  const client = createOrciaApiClient({
    baseUrl: "http://localhost:8000",
    locale: "en",
    fetchImpl: fetchMock as unknown as typeof fetch,
  });
  return { client, calls };
}

describe("assistantGovernanceAndThreads and workspaceGovernance domain clients", () => {
  it("handles assistant governance mode-a, thread messages, five-tabs state, and waivers", async () => {
    const { client, calls } = createRecordingClient();

    await client.listAssistantThreadMessages("thr/1", "ws-1", 50);
    await client.listAssistantThreadMessages("thr/2", "ws-1");
    await client.getAssistantGovernance("ws-1", "sdlc");
    await client.getAssistantGovernance("ws-1");
    await client.updateAssistantUserPreferences({
      workspace_id: "ws-1",
      default_hat: "ARCHITECT",
    });
    await client.updateAssistantWorkspaceSettings({
      workspace_id: "ws-1",
      workspace_instructions: "Follow workspace guardrails.",
      mcp_expose_assistant: true,
    });
    await client.getWorkspaceFiveTabsState("ws/1", "core-ws");
    await client.getWorkspaceFiveTabsState("ws/1");
    await client.listWorkspaceExceptionWaivers("ws/1", true);
    await client.listWorkspaceExceptionWaivers("ws/1");
    await client.registerWorkspaceExceptionWaiver("ws/1", {
      conflict_rule_id: "R-SEC-01",
      reason: "Temporary migration window",
      source_sha256: "a".repeat(64),
      source_uri: "git://repo/rule.md",
    });

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "GET http://localhost:8000/api/v1/assistant/threads/thr%2F1/messages?workspace_id=ws-1&limit=50",
      "GET http://localhost:8000/api/v1/assistant/threads/thr%2F2/messages?workspace_id=ws-1&limit=200",
      "GET http://localhost:8000/api/v1/assistant/governance?workspace_id=ws-1&pack_key=sdlc",
      "GET http://localhost:8000/api/v1/assistant/governance?workspace_id=ws-1",
      "PUT http://localhost:8000/api/v1/assistant/governance/mode-a/user",
      "PUT http://localhost:8000/api/v1/assistant/governance/mode-a/workspace",
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/five-tabs?workspace_slug=core-ws",
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/five-tabs",
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/exception-waivers?active_only=true",
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/exception-waivers",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/exception-waivers",
    ]);
  });
});

describe("auditFinops and finops domain clients", () => {
  it("handles audit ledger queries, provenance, and finops budgets/cognitive-impact/connectors", async () => {
    const { client, calls } = createRecordingClient();

    await client.listAuditLedger({
      scope_path: "bu:pay",
      workspace_id: "ws-1",
      actor_type: "USER",
      actor_id: "u-1",
      actor_query: "marc",
      event_type: "RUN_STARTED",
      run_id: "run-1",
      time_window: "7D",
      date_from: "2026-12-01",
      date_to: "2026-12-08",
      limit: 50,
      offset: 10,
    });
    await client.listAuditLedger();
    await client.getRunProvenance("run/1");
    await client.exportRunProvenance("run/1", "md");
    await client.exportRunProvenance("run/1");

    await client.getFinopsDashboard({ scopeType: "WORKSPACE", scopeId: "ws-1", personaKey: "karim" });
    await client.getFinopsDashboard();
    await client.updateScopeBudget(
      { scope_type: "WORKSPACE", scope_id: "ws-1", monthly_budget_usd: 500 },
      "karim",
    );
    await client.setWorkflowBaseline(
      { workflow_definition_id: "wf-1", manual_cost_usd: 1.5, manual_time_minutes: 30 },
      "karim",
    );
    await client.applyBudgetOverride("run/1", { override_amount_usd: 10, reason: "Urgent" }, "karim");
    await client.getCognitiveImpact({
      scopeType: "BU",
      scopeId: "bu-1",
      timeWindow: "30D",
      personaKey: "karim",
    });
    await client.getCognitiveImpact();
    await client.applyGatePolicyRecommendation("rec/1", "karim");
    await client.getFinopsRemoteServices({ scopeType: "TEAM", scopeId: "t-1", personaKey: "karim" });
    await client.getFinopsRemoteServices();
    await client.updateConnectorQuota("git/main", { max_daily_calls: 120 }, "karim");
    await client.resetConnectorCircuit("git/main", { target_state: "HALF_OPEN" }, "karim");
    await client.resetConnectorCircuit("git/main");

    expect(calls.length).toBe(18);
    expect(calls[0]?.url).toBe(
      "http://localhost:8000/api/v1/audit/ledger?scope_path=bu%3Apay&workspace_id=ws-1&actor_type=USER&actor_id=u-1&actor_query=marc&event_type=RUN_STARTED&run_id=run-1&time_window=7D&date_from=2026-12-01&date_to=2026-12-08&limit=50&offset=10",
    );
    expect(calls[3]?.url).toBe("http://localhost:8000/api/v1/audit/ledger/run%2F1/export?format=md");
    expect(calls[10]?.url).toBe(
      "http://localhost:8000/api/v1/finops/cognitive-impact?scope_type=BU&scope_id=bu-1&time_window=30D&persona_key=karim",
    );
    expect(calls[16]?.body).toEqual({ target_state: "HALF_OPEN" });
    expect(calls[17]?.body).toEqual({ target_state: "CLOSED" });
  });
});

describe("autonomousSupervision and autonomyContracts domain clients", () => {
  it("handles autonomous supervision actions and autonomy contract lifecycle", async () => {
    const { client, calls } = createRecordingClient();

    await client.listAutonomousRuns({ scopeId: "ws/1" });
    await client.listAutonomousRuns();
    await client.listWorkspaceAutonomousRuns("ws/1");
    await client.emergencyStopAutonomousRun("run/1", { reason: "Drift", suspend_trigger: true });
    await client.emergencyStopAutonomousRun("run/1");
    await client.invalidateAndRestoreAutonomousRun("run/1", { comment: "Revert state" });
    await client.invalidateAndRestoreAutonomousRun("run/1");
    await client.reviewPostHocAutonomousRun("run/1", { decision: "VALIDATED", comment: "Looks good" });

    await client.getAutonomyContractState("ws/1", "wf/1");
    await client.signAutonomyContract("ws/1", "wf/1", {
      scope_path: "ws:1",
      service_principal_id: "sp-1",
      max_cost_per_run_usd: 5,
    });
    await client.revokeAutonomyContract("ws/1", "wf/1", { scope_path: "ws:1" });
    await client.revokeAutonomyContract("ws/1", "wf/1");
    await client.startAutonomousRun("ws/1", "wf/1", { actions: [{ action_key: "notify" }] });

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "GET http://localhost:8000/api/v1/autonomous-runs?scope_id=ws%2F1",
      "GET http://localhost:8000/api/v1/autonomous-runs",
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/autonomous-runs",
      "POST http://localhost:8000/api/v1/runs/run%2F1/emergency-stop",
      "POST http://localhost:8000/api/v1/runs/run%2F1/emergency-stop",
      "POST http://localhost:8000/api/v1/runs/run%2F1/invalidate-and-restore",
      "POST http://localhost:8000/api/v1/runs/run%2F1/invalidate-and-restore",
      "POST http://localhost:8000/api/v1/runs/run%2F1/post-hoc-review",
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/autonomy-contract",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/autonomy-contract",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/autonomy-contract/revoke",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/autonomy-contract/revoke",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/runs/autonomous",
    ]);
    expect(calls[4]?.body).toEqual({ reason: "", suspend_trigger: true });
    expect(calls[6]?.body).toEqual({ comment: "" });
    expect(calls[11]?.body).toEqual({ scope_path: "GLOBAL" });
  });
});
