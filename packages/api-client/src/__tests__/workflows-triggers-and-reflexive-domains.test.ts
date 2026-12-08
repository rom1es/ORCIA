import { describe, expect, it, vi } from "vitest";
import { createOrciaApiClient, createWorkflowsV2DomainClient, OrciaClientError } from "../index";
import { createRequestJson } from "../helpers";

interface RecordedCall {
  url: string;
  method: string;
  body?: unknown;
  headers?: HeadersInit;
}

function makeSseStreamResponse(chunks: readonly string[]): Response {
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk));
      }
      controller.close();
    },
  });
  return new Response(stream, {
    status: 200,
    headers: { "Content-Type": "text/event-stream" },
  });
}

function createRecordingClient() {
  const calls: RecordedCall[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input.toString();
    const method = init?.method ?? "GET";
    const body = typeof init?.body === "string" ? JSON.parse(init.body) : undefined;
    calls.push({ url, method, body, headers: init?.headers });
    if (url.includes("/packs/export/")) {
      return new Response(new Blob(["PK\x05\x06"]), {
        status: 200,
        headers: {
          "Content-Type": "application/zip",
          "Content-Disposition": 'attachment; filename="sdlc-pack.zip"',
        },
      });
    }
    if (url.includes("/stream") || url.includes("/trace-stream")) {
      return makeSseStreamResponse(['id: 1\nevent: status\ndata: {"phase":"done"}\n\n']);
    }
    return new Response(JSON.stringify({ ok: true, turn_id: "turn-42" }), {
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

describe("workflowsV2 domain client", () => {
  it("handles packs, V2 workflows, VSMs, runs, HITL signals, and binary export", async () => {
    const { client, calls } = createRecordingClient();

    await client.listDeclarativePacks();
    await client.getPacksHealth();
    await client.importPackArchive({ zip_base64: "UEsFBg==" });
    await client.deletePackBundle("bundle/1");
    const zip = await client.exportWorkspacePackZip("ws/1", "orcia-pack-sdlc");
    expect(zip.filename).toBe("sdlc-pack.zip");
    await client.listWorkflowsV2();
    await client.listProcessPendingRuns({
      workspaceId: "ws-1",
      scopeType: "WORKSPACE",
      scopeId: "ws-1",
      includeCompleted: true,
      limit: 25,
      window: "7d",
      personaKey: "marc",
    });
    await client.listProcessPendingRuns();
    await client.listValueStreamMaps();
    await client.getValueStreamMap("vsm/1");
    await client.getWorkflowV2("wf/1");
    const wfDef = { id: "wf/1", pack_id: "core", slug: "build", title: "Build Pipeline" };
    await client.saveWorkflowV2("wf/1", { publish: false, workflow: wfDef }, "ws-1");
    await client.saveWorkflowV2("wf/1", { publish: false, workflow: wfDef }, { personaKey: "marc" });
    await client.runWorkflowV2WhatIf("wf/1", { sample_inputs: { branch: "main" } });
    await client.startWorkflowV2Run("wf/1", { inputs: { branch: "main" } }, "marc");
    await client.getWorkflowV2Run("run/1");
    await client.sendWorkflowV2HitlSignal("run/1", { action: "APPROVE" }, "marc");
    await client.deleteWorkflowV2("wf/1", { personaKey: "marc", unlinkFromDraftPacks: true });
    await client.deleteVsmV2("vsm/1", { personaKey: "marc" });

    expect(calls.length).toBe(19);
    expect(calls[4]?.url).toBe("http://localhost:8000/api/v1/packs/export/ws%2F1?pack_id=orcia-pack-sdlc");
    expect(calls[6]?.url).toBe(
      "http://localhost:8000/api/v1/workflows/v2/runs?workspace_id=ws-1&scope_type=WORKSPACE&scope_id=ws-1&include_completed=true&limit=25&window=7d&persona_key=marc",
    );
    expect(calls[11]?.headers).toEqual(expect.objectContaining({ "X-Orcia-Workspace-Id": "ws-1" }));
    expect(calls[17]?.url).toBe(
      "http://localhost:8000/api/v1/workflows/v2/wf%2F1?unlink_from_draft_packs=true&persona_key=marc",
    );
  });

  it("throws OrciaClientError when exportWorkspacePackZip is called without requestBinary", () => {
    const requestJson = createRequestJson({ baseUrl: "http://localhost:8000" });
    const standalone = createWorkflowsV2DomainClient(requestJson);
    expect(() => standalone.exportWorkspacePackZip("ws-1")).toThrow(OrciaClientError);
  });
});

describe("workflowTriggers and reflexiveExecution domain clients", () => {
  it("handles workflow trigger CRUD, manual fire, and circuit reset", async () => {
    const { client, calls } = createRecordingClient();

    await client.listWorkflowTriggers("ws/1", "wf/1");
    await client.createWorkflowTrigger("ws/1", "wf/1", {
      trigger_key: "nightly",
      trigger_type: "CRON",
      cron_expr: "0 2 * * *",
    });
    await client.updateWorkflowTrigger("ws/1", "wf/1", "trg/1", { status: "PAUSED" });
    await client.fireManualWorkflowTrigger("ws/1", "wf/1", "trg/1", { payload: { env: "staging" } });
    await client.fireManualWorkflowTrigger("ws/1", "wf/1", "trg/1");
    await client.resetWorkflowTriggerCircuit("ws/1", "wf/1", "trg/1");
    await client.deleteWorkflowTrigger("ws/1", "wf/1", "trg/1");

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "GET http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers",
      "PATCH http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers/trg%2F1",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers/trg%2F1/fire",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers/trg%2F1/fire",
      "POST http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers/trg%2F1/reset-circuit",
      "DELETE http://localhost:8000/api/v1/workspaces/ws%2F1/workflows/wf%2F1/triggers/trg%2F1",
    ]);
  });

  it("handles reflexive source inspection, execution lifecycle, and SSE streaming", async () => {
    const { client, calls } = createRecordingClient();
    const events: Array<{ name: string; id?: string }> = [];

    await client.inspectSourceLines({
      uri: "git://repo/file.py",
      startLine: 10,
      endLine: 40,
      workspaceId: "ws-1",
      personaKey: "marc",
    });
    await client.executeSurgicalExplore(
      { primitive: "search_workspace_snippets", query: "find auth", workspace_id: "ws-1" },
      "marc",
    );
    await client.startReflexiveExecution({ objective: "Refactor auth", workspace_id: "ws-1" }, "marc");
    await client.getReflexiveExecutionSnapshot("exec/1", "marc");
    expect(client.buildReflexiveTraceStreamUrl("exec/1", "marc")).toBe(
      "http://localhost:8000/api/v1/executions/exec%2F1/trace-stream?persona_key=marc",
    );
    await client.synthesizeReflexiveExecutionNow("exec/1", "marc");
    await client.cancelReflexiveExecution("exec/1", "marc");
    await client.approveReflexiveWrite("exec/1", { preview_id: "prev-1", approved: true }, "marc");

    await client.listActiveAssistantTurns("ws-1");
    await client.stopAssistantTurn("turn-1");
    await client.synthesizeAssistantTurnNow("turn-1");
    await client.approveAssistantTurnProposal(
      "turn-1",
      { proposal_id: "prop-1", workspace_id: "ws-1", approved: true },
    );
    await client.recordAssistantTurnFeedback("turn-1", { workspace_id: "ws-1", rating: "up" });
    const accepted = await client.streamAssistantTurnSse(
      { workspace_id: "ws-1", user_prompt: "Summarize" },
      {
        after: "0",
        onTurnCreated: (res) => expect(res.turn_id).toBe("turn-42"),
        onEvent: (name, _data, id) => events.push({ name, id }),
      },
    );
    expect(accepted.turn_id).toBe("turn-42");
    await client.streamReflexiveExecutionTraceSse("exec/1", { personaKey: "marc" });
    await client.streamWorkspaceEventsSse("ws-1", { live: true, personaKey: "marc" });
    await client.listAssistantFolders("ws-1");
    await client.createAssistantFolder({ workspace_id: "ws-1", title: "Ops" });
    await client.configureAssistantFolderSharing("fld/1", {
      workspace_id: "ws-1",
      visibility_mode: "WORKSPACE_OPEN",
    });
    await client.createAssistantThread({ workspace_id: "ws-1", title: "Thread 1" });
    await client.launchProcessFromFolder("fld/1", {
      workspace_id: "ws-1",
      target_workflow_uri: "db://orcia/wf-1",
    });

    expect(events).toEqual([{ name: "status", id: "1" }]);
    expect(calls[0]?.url).toBe(
      "http://localhost:8000/api/v1/sources/inspect-lines?uri=git%3A%2F%2Frepo%2Ffile.py&start_line=10&end_line=40&workspace_id=ws-1&persona_key=marc",
    );
    expect(calls.some((c) => c.url.endsWith("/api/v1/events/stream?workspace_id=ws-1&live=true&persona_key=marc"))).toBe(true);
  });
});
