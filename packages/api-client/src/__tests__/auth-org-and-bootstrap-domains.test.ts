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
    return new Response(JSON.stringify({ ok: true, id: "res-1" }), {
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

describe("authAndShell domain client", () => {
  it("handles shell navigation, auth policy, 2FA, OIDC callback, and password changes", async () => {
    const { client, calls } = createRecordingClient();

    await client.getShellNavigation("scope-1", "marc");
    await client.getPublicAuthConfig();
    await client.getSessionBootstrap();
    await client.verifyLoginTwoFactor({ challenge_token: "ch-1", code: "123456" });
    await client.resendLoginTwoFactor({ challenge_token: "ch-1" });
    await client.getOidcAuthorizeUrl();
    await client.exchangeOidcCallback({ code: "auth-code", state: "state-1" });
    await client.changePassword({
      current_password: "current-input", // pragma: allowlist secret
      new_password: "next-input", // pragma: allowlist secret
    });
    await client.getUserProfileSummary("marc");

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "GET http://localhost:8000/api/v1/navigation/shell?scope_id=scope-1&persona_key=marc",
      "GET http://localhost:8000/api/v1/auth/public-config",
      "GET http://localhost:8000/api/v1/auth/session",
      "POST http://localhost:8000/api/v1/auth/login/verify-2fa",
      "POST http://localhost:8000/api/v1/auth/login/resend-2fa",
      "GET http://localhost:8000/api/v1/auth/oidc/authorize",
      "POST http://localhost:8000/api/v1/auth/oidc/callback",
      "POST http://localhost:8000/api/v1/auth/change-password",
      "GET http://localhost:8000/api/v1/users/me/profile-summary?persona_key=marc",
    ]);
    expect(calls[3]?.body).toEqual({ challenge_token: "ch-1", code: "123456" });
  });

  it("handles workspaces and org-unit CRUD and query helpers", async () => {
    const { client, calls } = createRecordingClient();

    await client.createWorkspace({ slug: "ws-core", name: "Workspace Core" }, "marc");
    await client.patchWorkspace("ws/1", { name: "Updated Core" }, "marc");
    await client.listOrgUnits({ personaKey: "marc", q: "pay", kind: "TEAM", limit: 10 });
    await client.listOrgUnits("claire");
    await client.listOrgUnits();
    await client.searchKnownOrgUsers({ personaKey: "marc", q: "nadia", limit: 5 });
    await client.searchKnownOrgUsers("claire");
    await client.searchKnownOrgUsers();
    await client.createOrgUnit({ slug: "team-pay", name: "Team Pay", kind: "TEAM" }, "marc");
    await client.updateOrgUnit("ou/1", { name: "Team Pay Core" }, "marc");
    await client.deleteOrgUnit("ou/1", "marc");

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "POST http://localhost:8000/api/v1/workspaces?persona_key=marc",
      "PATCH http://localhost:8000/api/v1/workspaces/ws%2F1?persona_key=marc",
      "GET http://localhost:8000/api/v1/org-units?persona_key=marc&q=pay&kind=TEAM&limit=10",
      "GET http://localhost:8000/api/v1/org-units?persona_key=claire",
      "GET http://localhost:8000/api/v1/org-units",
      "GET http://localhost:8000/api/v1/org-units/known-users?persona_key=marc&q=nadia&limit=5",
      "GET http://localhost:8000/api/v1/org-units/known-users?persona_key=claire",
      "GET http://localhost:8000/api/v1/org-units/known-users",
      "POST http://localhost:8000/api/v1/org-units?persona_key=marc",
      "PATCH http://localhost:8000/api/v1/org-units/ou%2F1?persona_key=marc",
      "DELETE http://localhost:8000/api/v1/org-units/ou%2F1?persona_key=marc",
    ]);
  });
});

describe("bootstrapAndOntology and ontologyPromotions domain clients", () => {
  it("handles accostage, platform setup, welcome-setup, and wizard endpoints", async () => {
    const { client, calls } = createRecordingClient();

    await client.getAccostageStatus();
    await client.getPlatformSetupState();
    await client.savePlatformSetupState({ llm_tiers: [] });
    await client.createWelcomeSetupFirstAdmin({
      email: "admin@orcia.test",
      display_name: "Admin",
      password: "initial-value", // pragma: allowlist secret
    });
    await client.registerProgressiveLlmEndpoint({
      endpoint_key: "openai",
      provider_slug: "openai",
      model_family: "gpt-4o",
      model_name: "gpt-4o-mini",
      endpoint_uri: "https://api.openai.com/v1",
    });
    await client.testLlmEndpointConnection({
      provider_slug: "openai",
      endpoint_uri: "https://api.openai.com/v1",
      model_name: "gpt-4o-mini",
    });
    await client.listWizardSessions("marc");
    await client.getWizardSession("sess/1", "marc");
    await client.startOrResumeWizard({ wizard_type: "sdlc_tech_lead" });
    await client.saveWizardStep("sess/1", { step_index: 1, step_payload: { name: "ws" } });
    await client.stepBackWizard("sess/1", { step_index: 0 });
    await client.provisionWizardDemoWorkspace("marc");
    await client.provisionWizardDemoWorkspace();

    expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
      "GET http://localhost:8000/api/v1/bootstrap/accostage-status",
      "GET http://localhost:8000/api/v1/bootstrap/platform-setup-state",
      "PUT http://localhost:8000/api/v1/bootstrap/platform-setup-state",
      "POST http://localhost:8000/api/v1/bootstrap/welcome-setup/first-admin",
      "POST http://localhost:8000/api/v1/bootstrap/welcome-setup/progressive-llm",
      "POST http://localhost:8000/api/v1/bootstrap/welcome-setup/llm-test",
      "GET http://localhost:8000/api/v1/wizards?persona_key=marc",
      "GET http://localhost:8000/api/v1/wizards/sessions/sess%2F1?persona_key=marc",
      "POST http://localhost:8000/api/v1/wizards/sessions",
      "POST http://localhost:8000/api/v1/wizards/sessions/sess%2F1/steps",
      "POST http://localhost:8000/api/v1/wizards/sessions/sess%2F1/step-back",
      "POST http://localhost:8000/api/v1/wizards/demo-workspace?actor_persona=marc",
      "POST http://localhost:8000/api/v1/wizards/demo-workspace",
    ]);
  });

  it("handles ontology-rag, federated search, preferences, help, DNA mechanisms, MCP, and promotions", async () => {
    const { client, calls } = createRecordingClient();

    await client.getOntologyAndRagState(true);
    await client.getOntologyAndRagState();
    await client.resolveOntologyHierarchy({ workspace_scope_id: "ws-1" }, true);
    await client.getEffectiveWorkspaceOntology("ws-1", "DEVELOPER", true);
    await client.upsertOntologyConcept({
      concept_key: "order",
      canonical_term: "Order",
      definition_text: "Customer order",
      level: "3_WORKSPACE",
      scope_id: "ws-1",
    });
    await client.simulateOntologyWhatIf({
      concept_key: "order",
      proposed_change: "Rename to PurchaseOrder",
    });
    await client.promoteOntologyProposal({ proposal_key: "prop-1" });
    await client.searchHybridRag({ query_text: "checkout", workspace_id: "ws-1" });
    await client.indexDbDdlSchema({
      workspace_id: "ws-1",
      datasource_id: "ds-1",
      datasource_alias: "pg-main",
      db_uri: "postgresql://pg-main/app",
      ddl_sql: "CREATE TABLE orders (id int);",
      schema_version: "1.0.0",
    });
    await client.auditDocVsCode({
      workspace_id: "ws-1",
      code_rule_summary: "Check",
      confluence_uri: "confluence://doc/1",
      doc_rule_summary: "Check",
      git_repo_uri: "git://repo",
      git_symbol: "check",
    });
    await client.searchFederated("checkout", "GLOBAL", "ws-1", "/spaces", true, "fr");
    await client.searchFederated("orders", "CONTEXTUAL", null, "/home", false);
    await client.getUserPreferences("marc");
    await client.updateUserPreferences({ locale: "en" }, "marc");
    await client.listMcpTokens("marc");
    await client.createMcpToken({ label: "cli" }, "marc");
    await client.revokeMcpToken("tok/1", "marc");
    await client.resolveContextualHelp("/spaces", "en", "orcia-core");
    await client.resolveContextualHelp("/home");
    await client.rollbackContextualHelp({ resource_id: "res-1" }, "marc");
    await client.listDnaMechanisms("ws-1");
    await client.compileDnaStarlark("ws-1", {
      rule_id: "r-1",
      directive_title: "Guard",
      norm_title: "Norm",
      natural_language_rule_fr: "Règle",
      required_field: "owner",
    });
    await client.activateDnaMechanism("ws-1", "mech-1");
    await client.runRemoteServiceTestBench({
      endpoint_url: "https://gitlab.example.com",
      protocol: "OPENAPI_3_1_REST",
    });
    await client.getMcpExposureState("ws-1");
    await client.getMcpExposureState();
    await client.configureAgentMcpExposure({
      agent_slug: "ag-1",
      display_name: "Agent 1",
      workspace_slug: "ws-1",
      mcp_exposed: true,
    });
    await client.validateHelpArticle({ markdown_text: "# Help" });
    await client.listInstalledBusinessPacks();
    await client.listOntologyConcepts(true);
    await client.listOntologyConcepts();
    await client.listOntologyPromotions("PENDING", true);
    await client.listOntologyPromotions();
    await client.createOntologyPromotion(
      {
        concept_key: "order",
        target_scope_id: "bu-1",
      },
      true,
    );
    await client.decideOntologyPromotion("prop/1", { decision: "APPROVE" }, true);

    expect(calls.length).toBe(35);
    expect(calls[0]?.url).toBe("http://localhost:8000/api/v1/ontology-rag/state?fixture=true");
    expect(calls[10]?.url).toBe(
      "http://localhost:8000/api/v1/search?q=checkout&scope=ALL_WORKSPACES&screen_route=%2Fspaces&include_speed2=true&force_semantic=true&locale=fr&workspace_id=ws-1",
    );
    expect(calls[11]?.url).toBe(
      "http://localhost:8000/api/v1/search?q=orders&scope=WORKSPACE&screen_route=%2Fhome&include_speed2=true&force_semantic=false",
    );
    expect(calls[17]?.url).toBe(
      "http://localhost:8000/api/v1/help/resolve?route=%2Fspaces&lang=en&pack=core",
    );
    expect(calls[34]?.url).toBe(
      "http://localhost:8000/api/v1/ontology-rag/ontology/promotions/prop%2F1/decide?fixture=true",
    );
  });
});
