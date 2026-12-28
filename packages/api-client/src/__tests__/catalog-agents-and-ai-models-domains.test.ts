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

describe("catalogAndPermissions domain client", () => {
  it("handles IAM role matrix, accounts, grants, and org-unit user invitations", async () => {
    const { client, calls } = createRecordingClient();

    await client.inviteOrgUnitUser(
      { target_org_unit_id: "ou-1", email: "dev@orcia.test", display_name: "Dev", assignment_role: "MEMBER" },
      "marc",
    );
    await client.getIamRoleMatrix();
    await client.listIamAccounts("karim");
    await client.createIamAccount(
      { email: "user@orcia.test", display_name: "User" },
      "karim",
    );
    await client.updateIamAccount("acc/1", { display_name: "Updated User" }, "karim");
    await client.deleteIamAccount("acc/1", "karim");
    await client.resetIamAccountTemporaryPassword("acc/1", "karim");
    await client.listIamGrants("bu:pay");
    await client.listIamGrants();
    await client.createIamGrant({
      subject_id: "u-1",
      verbs: ["read"],
      scope_path: "ws:core",
    });
    await client.deleteIamGrant("gr/1", "karim");
    await client.deleteIamGrant("gr/2");

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "POST http://localhost:8000/api/v1/org-units/invite-user?persona_key=marc",
      "GET http://localhost:8000/api/v1/settings/iam/role-matrix",
      "GET http://localhost:8000/api/v1/settings/iam/accounts?persona_key=karim",
      "POST http://localhost:8000/api/v1/settings/iam/accounts?persona_key=karim",
      "PATCH http://localhost:8000/api/v1/settings/iam/accounts/acc%2F1?persona_key=karim",
      "DELETE http://localhost:8000/api/v1/settings/iam/accounts/acc%2F1?persona_key=karim",
      "POST http://localhost:8000/api/v1/settings/iam/accounts/acc%2F1/temporary-password?persona_key=karim",
      "GET http://localhost:8000/api/v1/settings/iam/grants?scope_path=bu%3Apay",
      "GET http://localhost:8000/api/v1/settings/iam/grants",
      "POST http://localhost:8000/api/v1/settings/iam/grants",
      "DELETE http://localhost:8000/api/v1/settings/iam/grants/gr%2F1?actor_persona=karim",
      "DELETE http://localhost:8000/api/v1/settings/iam/grants/gr%2F2",
    ]);
  });

  it("handles enterprise connectors, passthrough tokens, datasources, and platform auth settings", async () => {
    const { client, calls } = createRecordingClient();

    await client.getPermissionBrokerState();
    await client.listEnterpriseConnectors("karim");
    await client.createEnterpriseConnector(
      {
        connector_kind: "GITLAB",
        auth_mode: "PERSONAL_ACCESS_TOKEN",
        base_url: "https://gitlab.internal",
        name: "GitLab",
      },
      "karim",
    );
    await client.updateEnterpriseConnector("conn/1", { name: "GitLab EU" }, "karim");
    await client.deleteEnterpriseConnector("conn/1", "karim");
    await client.getUserAccountProfile("marc");
    await client.listUserPassthroughTokens("marc");
    await client.upsertUserPassthroughToken(
      "conn/1",
      { secret_value: "pat-demo-val" }, // pragma: allowlist secret
      "marc",
    );
    await client.revokeUserPassthroughToken("conn/1", "marc");
    await client.listWorkspaceDatasources("ws-1", "marc");
    await client.createWorkspaceDatasource(
      "ws-1",
      { alias: "repo", scheme: "git", uri: "git://gitlab.internal/app" },
      "marc",
    );
    await client.updateWorkspaceDatasource("ws-1", "ds/1", { alias: "repo-v2" }, "marc");
    await client.deleteWorkspaceDatasource("ws-1", "ds/1", "marc");
    await client.triggerWorkspaceDatasourceSync("ws-1", "ds/1", "marc");
    await client.reconcileWorkspaceStaleness("ws-1", "marc");
    await client.getPlatformAuthSettings("karim");
    await client.updatePlatformAuthSettings({ auth_mode: "LOCAL" }, "karim");
    await client.testOidcDiscovery({ issuer_url: "https://idp.example.com" }, "karim");

    expect(calls.length).toBe(18);
    expect(calls[0]?.url).toBe("http://localhost:8000/api/v1/permissions/broker/state");
    expect(calls[7]?.method).toBe("PUT");
    expect(calls[14]?.url).toBe(
      "http://localhost:8000/api/v1/workspaces/ws-1/datasources/reconcile-staleness?persona_key=marc",
    );
    expect(calls[17]?.url).toBe(
      "http://localhost:8000/api/v1/settings/authentication/test-oidc?persona_key=karim",
    );
  });
});

describe("agentsAndSkills, aiModelsHub, and codegraphMcp domain clients", () => {
  it("handles agents and skills listing, resolution, execution, governance, and deletes", async () => {
    const { client, calls } = createRecordingClient();

    await client.listAgentsAndSkills("marc", "ws-1");
    await client.listAgentsAndSkills();
    await client.resolveAgentOrSkill({
      ref: "analyst",
      kind: "agent",
      workspaceId: "ws-1",
      strictDisambiguation: true,
      personaKey: "marc",
    });
    await client.upsertSkill({ name: "Lint", instructions: "# Lint", objective: "Lint code" }, "marc");
    await client.executeSkill("sk/1", { input_text: "src", parameters: { path: "src" } }, "marc");
    await client.deleteSkill("sk/1", "marc");
    await client.upsertAgent(
      { name: "Reviewer", instructions: "Review code", role_mission: "Review PRs" },
      "marc",
    );
    await client.duplicateAgent("ag/1", { new_name: "Reviewer Copy" }, "marc");
    await client.duplicateAgent("ag/1");
    await client.updateAgentGovernance("ag/1", { mcp_exposed: true }, "marc");
    await client.updateAgentSkills("ag/1", { skill_ids: ["sk/1"] }, "marc");
    await client.executeAgent("ag/1", { prompt: "Check diff" }, "marc");
    await client.deleteAgent("ag/1", { personaKey: "marc", unlinkFromDraftPacks: true });

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "GET http://localhost:8000/api/v1/agents-and-skills?persona_key=marc&workspace_id=ws-1",
      "GET http://localhost:8000/api/v1/agents-and-skills",
      "GET http://localhost:8000/api/v1/agents-and-skills/resolve?ref=analyst&kind=agent&workspace_id=ws-1&strict_disambiguation=true&persona_key=marc",
      "POST http://localhost:8000/api/v1/agents-and-skills/skills?persona_key=marc",
      "POST http://localhost:8000/api/v1/agents-and-skills/skills/sk%2F1/execute?persona_key=marc",
      "DELETE http://localhost:8000/api/v1/agents-and-skills/skills/sk%2F1?persona_key=marc",
      "POST http://localhost:8000/api/v1/agents-and-skills/agents?persona_key=marc",
      "POST http://localhost:8000/api/v1/agents-and-skills/agents/ag%2F1/duplicate?persona_key=marc",
      "POST http://localhost:8000/api/v1/agents-and-skills/agents/ag%2F1/duplicate",
      "PATCH http://localhost:8000/api/v1/agents-and-skills/agents/ag%2F1/governance?persona_key=marc",
      "PATCH http://localhost:8000/api/v1/agents-and-skills/agents/ag%2F1/skills?persona_key=marc",
      "POST http://localhost:8000/api/v1/agents-and-skills/agents/ag%2F1/execute?persona_key=marc",
      "DELETE http://localhost:8000/api/v1/agents-and-skills/agents/ag%2F1?unlink_from_draft_packs=true&persona_key=marc",
    ]);
  });

  it("handles AI models hub mappings, discovery, reindexing, and codegraph MCP", async () => {
    const { client, calls } = createRecordingClient();
    const controller = new AbortController();

    await client.listAiModelMappings({
      scope_level: "WORKSPACE",
      scope_id: "ws-1",
      inference_tier: "complex",
      is_active: true,
      usage: "chat",
    });
    await client.listAiModelMappings();
    await client.createAiModelMapping(
      {
        scope_level: "GLOBAL",
        inference_tier: "medium",
        provider_slug: "openai",
        model_family: "gpt-4o",
        model_name: "gpt-4o",
        endpoint_uri: "https://api.openai.com/v1",
      },
      "karim",
    );
    await client.updateAiModelMapping("map/1", { is_active: false }, "karim");
    await client.testAiModelMapping("map/1", { signal: controller.signal });
    await client.discoverAiModels({ provider_slug: "openai", endpoint_uri: "https://api.openai.com/v1" }, "karim");
    await client.getAiModelDeleteImpact("map/1");
    await client.deleteAiModelMapping("map/1", "drain", "karim");
    await client.deleteAiModelMapping("map/1");
    await client.getReindexStatus();
    await client.reindexEmbeddings("karim");
    await client.listCodegraphTools("ws/1", "marc");
    await client.invokeCodegraphTool("ws/1", { tool_name: "query", arguments: { q: "auth" } }, "marc");

    expect(calls.length).toBe(13);
    expect(calls[0]?.url).toBe(
      "http://localhost:8000/api/v1/settings/ai-models/mappings?scope_level=WORKSPACE&scope_id=ws-1&inference_tier=complex&is_active=true&usage=chat",
    );
    expect(calls[7]?.url).toBe(
      "http://localhost:8000/api/v1/settings/ai-models/mappings/map%2F1?mode=drain&actor_persona=karim",
    );
    expect(calls[12]?.url).toBe(
      "http://localhost:8000/api/v1/workspaces/ws%2F1/codegraph/invoke?persona_key=marc",
    );
  });
});
