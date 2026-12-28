/** @uj UJ-17, UJ-18 | @cap CAP-180, CAP-260, CAP-330 */
import { expect, test } from "./support/e2eCaptureFixture";
import { watchUnexpectedPageAndApiErrors } from "./support/apiErrors";
import { bootstrapAdminSession, getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { resetDay0 } from "./support/day0";
import { expectDbRowCount, expectDbRowExists } from "./support/dbAssertions";
import { configureActiveChatModelViaApi } from "./support/embeddingModel";
import {
  runCodegraphIndexerOnE2eStack,
  seedIsolatedRagE2eContext,
  startLocalGitRepoFixture,
} from "./support/localGitRepoFixture";
import { startLocalLlmCassetteServer } from "./support/localLlmCassetteServer";
import { openAssistantPage } from "./support/processAndAssistantHelpers";
import { apiGet, apiPost, reloadColdFromPg } from "./support/typedApiRequest";
import {
  createOrgAndWorkspaceWithId,
  openWorkspaceSourcesPage,
  selectWorkspaceInSidebar,
} from "./support/workspaceAndCatalogHelpers";

const DEFAULT_BASE_URL = process.env.ORCIA_E2E_WEB_HOST
  ? `http://${process.env.ORCIA_E2E_WEB_HOST}:${process.env.ORCIA_E2E_WEB_PORT ?? "3101"}`
  : "http://127.0.0.1:3101";

test.describe("Source Code RAG indexing, cross-workspace URI authorization, and governed CodeGraph Assistant tools", () => {
  test.beforeEach(() => {
    resetDay0();
  });

  test("REQ-10a/b/c: doc+AST indexing sync state, cross-workspace 403 isolation, and governed CodeGraph [S1]/[G1] citations across cold F5", async ({
    page,
    baseURL,
  }) => {
    const errors = watchUnexpectedPageAndApiErrors(page, {
      allowedApiStatuses: [
        { pathIncludes: "/datasources", status: 403 },
        { pathIncludes: "/codegraph/tools", status: 403 },
        { pathIncludes: "/codegraph/invoke", status: 403 },
        { pathIncludes: "/codegraph/invoke", status: 404 },
        { pathIncludes: "/api/v1/assistant/turns", status: 403 },
      ],
    });
    const cassetteLlm = await startLocalLlmCassetteServer();
    const fixtureGit = await startLocalGitRepoFixture();
    const resolvedBaseUrl = baseURL ?? DEFAULT_BASE_URL;

    try {
      // 1. Bootstrap admin, configure $0 chat + local embedding endpoint, create isolated wsA & wsB.
      await bootstrapAdminSession(page);
      const adminToken = await getBearerTokenFromSession(page);
      await configureActiveChatModelViaApi(page);

      const wsA = await createOrgAndWorkspaceWithId(page, {
        name: "Workspace Alpha RAG",
        slug: "ws-alpha-rag-e2e",
      });
      const { wsBId, wsBToken } = await seedIsolatedRagE2eContext(page, {
        baseUrl: resolvedBaseUrl,
        adminToken,
        wsAPgWorkspaceId: wsA.pgWorkspaceId,
        embeddingBaseUrl: cassetteLlm.baseUrl,
      });

      // 2. REQ-10b: Attach local fixture Git repo via API (UI modal blocks loopback 127.0.0.1 by design),
      //    verify truthful INDEXING state in PG18 & /spaces/$wsA/sources, sync via UI, and run doc+AST indexer.
      const attachRes = await apiPost<{ id: string }>(
        page,
        `/api/v1/workspaces/${wsA.pgWorkspaceId}/datasources`,
        {
          token: adminToken,
          data: {
            alias: "fixture-repo",
            scheme: "git",
            uri: fixtureGit.repoUrl,
            source_nature: "SOURCE_CODE",
            target_scope: "main",
            target_ref: "refs/heads/main",
            sync_mode: "POLLING_24H",
            codegraph_enabled: true,
          },
        },
      );
      expect([200, 201]).toContain(attachRes.status());

      await openWorkspaceSourcesPage(page, wsA.uiWorkspaceId);

      const initialRow = expectDbRowExists(
        "SELECT id::text AS id, source_nature, codegraph_enabled, freshness_status, codegraph_status FROM workspace_datasources WHERE workspace_id = :ws_id AND alias = 'fixture-repo'",
        { ws_id: wsA.pgWorkspaceId },
        "Initial SOURCE_CODE row in workspace_datasources",
      );
      const dsId = String(initialRow.id);
      expect(initialRow.source_nature).toBe("SOURCE_CODE");
      expect(initialRow.codegraph_enabled).toBe(true);
      expect(initialRow.freshness_status).toBe("PENDING_INITIAL_SYNC");
      expect(initialRow.codegraph_status).not.toBe("READY");

      await expect(page.getByTestId(`workspace-detail-source-row-${dsId}`)).toBeVisible({ timeout: 15000 });
      const [syncRes] = await Promise.all([
        page.waitForResponse(
          (r) =>
            r.url().includes(`/api/v1/workspaces/${wsA.pgWorkspaceId}/datasources/${dsId}/sync`) &&
            r.request().method() === "POST",
          { timeout: 15000 },
        ),
        page.getByTestId(`sync-datasource-btn-${dsId}`).click(),
      ]);
      expect(syncRes.status()).toBeLessThan(400);
      const syncBody = (await syncRes.json()) as {
        datasource?: { freshness_status?: string; codegraph_status?: string };
      };
      expect(syncBody.datasource?.freshness_status).toBe("PENDING_INITIAL_SYNC");
      expect(syncBody.datasource?.codegraph_status).toBe("INDEXING");

      const indexOut = await runCodegraphIndexerOnE2eStack({
        workspaceId: wsA.pgWorkspaceId,
        datasourceId: dsId,
      });
      expect(indexOut.freshness_status).toBe("SYNCED");
      expect(indexOut.status).toBe("READY");
      expect(indexOut.head_sha).toBe(fixtureGit.headSha);

      const syncedRow = expectDbRowExists(
        "SELECT freshness_status, codegraph_status, codegraph_head_sha FROM workspace_datasources WHERE id = :ds_id",
        { ds_id: dsId },
        "Synced fixture datasource state in PG18",
      );
      expect(syncedRow.freshness_status).toBe("SYNCED");
      expect(syncedRow.codegraph_status).toBe("READY");
      expect(syncedRow.codegraph_head_sha).toBe(fixtureGit.headSha);

      expectDbRowCount(
        "SELECT COUNT(*)::int AS count FROM kb_documents WHERE workspace_id = :ws_id AND datasource_id = :ds_id",
        { ws_id: wsA.pgWorkspaceId, ds_id: dsId },
        2,
        "Indexed README.md and src/billing.py kb_documents",
      );
      expectDbRowCount(
        "SELECT COUNT(*)::int AS count FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id WHERE c.workspace_id = :ws_id AND d.indexing_regime = 'DOC_PARENT_CHILD' AND c.chunk_role = 'CHILD' AND c.embedding IS NOT NULL",
        { ws_id: wsA.pgWorkspaceId },
        1,
        "Embedded DOC_PARENT_CHILD chunks",
      );
      expectDbRowCount(
        "SELECT COUNT(*)::int AS count FROM kb_chunks WHERE workspace_id = :ws_id AND chunk_role = 'AST_SYMBOL'",
        { ws_id: wsA.pgWorkspaceId },
        1,
        "Extracted AST_SYMBOL chunks",
      );
      expectDbRowCount(
        "SELECT COUNT(*)::int AS count FROM code_graph_edges WHERE workspace_id = :ws_id",
        { ws_id: wsA.pgWorkspaceId },
        1,
        "Persisted code_graph_edges for compute_invoice -> apply_tax",
      );

      await reloadColdFromPg(page);
      await expect(page.getByTestId(`workspace-detail-source-row-${dsId}`)).toBeVisible({ timeout: 20000 });
      await expect(page.getByTestId(`source-unified-health-badge-${dsId}`)).toBeVisible();

      // 3. REQ-10a: Cross-workspace URI authorization (403 on wsA, 404 on unattached alias in wsB).
      const crossDsRes = await apiGet(page, `/api/v1/workspaces/${wsA.pgWorkspaceId}/datasources`, {
        token: wsBToken,
      });
      expect(crossDsRes.status()).toBe(403);

      const crossToolsRes = await apiGet(
        page,
        `/api/v1/workspaces/${wsA.pgWorkspaceId}/codegraph/tools`,
        { token: wsBToken },
      );
      expect(crossToolsRes.status()).toBe(403);

      const crossInvokeRes = await apiPost(
        page,
        `/api/v1/workspaces/${wsA.pgWorkspaceId}/codegraph/invoke`,
        {
          token: wsBToken,
          data: {
            tool_name: "codegraph_locate_symbol",
            arguments: { repo_alias: "fixture-repo", query: "compute_invoice" },
          },
        },
      );
      expect(crossInvokeRes.status()).toBe(403);

      const crossTurnRes = await apiPost(page, "/api/v1/assistant/turns", {
        token: wsBToken,
        data: { workspace_id: wsA.pgWorkspaceId, user_prompt: "compute_invoice billing invoice" },
      });
      expect(crossTurnRes.status()).toBe(403);

      const unattachedRes = await apiPost(
        page,
        `/api/v1/workspaces/${wsBId}/codegraph/invoke`,
        {
          token: wsBToken,
          data: {
            tool_name: "codegraph_locate_symbol",
            arguments: { repo_alias: "fixture-repo", query: "compute_invoice" },
          },
        },
      );
      expect(unattachedRes.status()).toBe(404);

      const wsBThreadRes = await apiPost<{ thread_id: string }>(page, "/api/v1/assistant/threads", {
        token: wsBToken,
        data: { workspace_id: wsBId, title: "WS B Isolation Probe" },
      });
      expect([200, 201]).toContain(wsBThreadRes.status());
      const wsBThreadId = (await wsBThreadRes.json()).thread_id;
      const wsBTurnRes = await apiPost<{ turn_id: string }>(page, "/api/v1/assistant/turns", {
        token: wsBToken,
        data: {
          workspace_id: wsBId,
          thread_id: wsBThreadId,
          user_prompt: "compute_invoice billing invoice",
        },
      });
      expect(wsBTurnRes.status()).toBe(202);
      const wsBTurnId = (await wsBTurnRes.json()).turn_id;
      const wsBStreamRes = await apiGet(
        page,
        `/api/v1/assistant/turns/${wsBTurnId}/stream?after=0-0`,
        { token: wsBToken, headers: { Accept: "text/event-stream" } },
      );
      expect(wsBStreamRes.status()).toBe(200);
      expect(await wsBStreamRes.text()).not.toContain(fixtureGit.baseUrl);

      const wsAToolsRes = await apiGet<{
        provider: string;
        tools: Array<{ name: string; read_only: boolean }>;
        active_repositories: Array<{ alias: string; codegraph_status: string }>;
      }>(page, `/api/v1/workspaces/${wsA.pgWorkspaceId}/codegraph/tools`, { token: adminToken });
      expect(wsAToolsRes.status()).toBe(200);
      const wsATools = await wsAToolsRes.json();
      expect(wsATools.provider).toBe("pg_ast");
      expect(wsATools.tools.every((t) => t.read_only)).toBe(true);
      expect(
        wsATools.active_repositories.some(
          (r) => r.alias === "fixture-repo" && r.codegraph_status === "READY",
        ),
      ).toBe(true);

      // 4. REQ-10c: Governed CodeGraph Assistant tool execution + verified [S1]/[G1] across cold F5.
      await openAssistantPage(page, { workspaceId: wsA.uiWorkspaceId });
      const promptInput = page.getByTestId("assistant-three-speed-input");
      await promptInput.fill(
        "[CASSETTE_TOOL_LOOP] [CASSETTE_TOOL_NAME:codegraph_locate_symbol] [CASSETTE_CITE_EVIDENCE] compute_invoice",
      );
      const [wsAThreadRes, wsATurnRes] = await Promise.all([
        page.waitForResponse(
          (r) => r.url().endsWith("/api/v1/assistant/threads") && r.request().method() === "POST",
          { timeout: 25000 },
        ),
        page.waitForResponse(
          (r) => r.url().endsWith("/api/v1/assistant/turns") && r.request().method() === "POST",
          { timeout: 25000 },
        ),
        page.getByTestId("assistant-three-speed-send-btn").click(),
      ]);
      expect(wsAThreadRes.status()).toBeLessThan(400);
      expect(wsATurnRes.status()).toBe(202);
      const createdThreadA = (await wsAThreadRes.json()) as { thread_id: string };

      const turn1 = page.getByTestId("assistant-conversation-turn-1");
      await expect(turn1).toBeVisible({ timeout: 30000 });
      const toolTrace = turn1.getByTestId("assistant-tool-call-trace");
      await expect(toolTrace).toBeVisible({ timeout: 20000 });
      await expect(toolTrace).toContainText("codegraph_locate_symbol");

      const replyBubble = page.getByTestId("assistant-reply-bubble").first();
      await expect(replyBubble).toContainText("compute_invoice", { timeout: 20000 });
      await expect(replyBubble).toContainText("[S1]");
      await expect(replyBubble).toContainText("[G1]");
      await expect(replyBubble).not.toContainText("[UNVERIFIED]");

      const citationsToggle = page.getByTestId("assistant-citations-toggle-btn").first();
      await expect(citationsToggle).toBeVisible({ timeout: 15000 });
      await citationsToggle.click();
      await expect(page.getByTestId("assistant-rag-citations-list").first()).toContainText(
        "README",
        { timeout: 10000 },
      );

      const messagesRes = await apiGet<{
        messages: Array<{
          role: string;
          citation_map?: {
            sources?: Array<{ tag: string; uri: string }>;
            glossary_items?: Array<{ tag: string }>;
            tool_outputs?: Array<{ tag: string; tool_name: string }>;
            stripped_phantom_tags?: string[];
          };
        }>;
      }>(
        page,
        `/api/v1/assistant/threads/${createdThreadA.thread_id}/messages?workspace_id=${wsA.pgWorkspaceId}`,
        { token: adminToken },
      );
      expect(messagesRes.status()).toBe(200);
      const assistantMsg = (await messagesRes.json()).messages.find((m) => m.role === "assistant");
      expect(assistantMsg?.citation_map?.sources?.some((s) => s.tag === "S1" && s.uri.startsWith(fixtureGit.baseUrl))).toBe(true);
      expect(assistantMsg?.citation_map?.glossary_items?.some((g) => g.tag === "G1")).toBe(true);
      expect(
        assistantMsg?.citation_map?.tool_outputs?.some(
          (t) => t.tag === "O1" && t.tool_name === "codegraph_locate_symbol",
        ),
      ).toBe(true);
      expect(assistantMsg?.citation_map?.stripped_phantom_tags ?? []).toEqual([]);

      expectDbRowExists(
        "SELECT event_type FROM audit_ledger WHERE workspace_id = :ws_id AND event_type = 'ASSISTANT_TOOL_INVOKED'",
        { ws_id: wsA.pgWorkspaceId },
        "Governed CodeGraph tool invocation logged in audit_ledger",
      );

      await reloadColdFromPg(page);
      await selectWorkspaceInSidebar(
        page,
        { workspaceId: wsA.uiWorkspaceId, workspaceName: wsA.name },
        { waitForAssistantOverview: true },
      );
      const persistedTurn = page.getByTestId("assistant-conversation-turn-1");
      await expect(persistedTurn).toBeVisible({ timeout: 30000 });
      await expect(persistedTurn).toContainText("compute_invoice");
      await expect(persistedTurn).toContainText("[S1]");
      await expect(persistedTurn).toContainText("[G1]");
      await page.getByTestId("assistant-citations-toggle-btn").first().click();
      await expect(page.getByTestId("assistant-rag-citations-list").first()).toContainText("README");

      expect(errors).toEqual([]);
    } finally {
      await fixtureGit.close();
      await cassetteLlm.close();
    }
  });
});
