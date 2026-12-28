/** @uj UJ-17 | @cap CAP-070, CAP-071, CAP-073, CAP-074, CAP-075 */
import { watchUnexpectedPageAndApiErrors } from "./support/apiErrors";
import { expect, test } from "./support/e2eCaptureFixture";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { configureActiveChatModelViaApi } from "./support/embeddingModel";
import { createFirstAdminViaApi, E2E_ADMIN } from "./support/firstAdmin";
import { createBuAndTeamViaUi, createWorkspaceViaUi } from "./support/orgAndWorkspace";
import { openAssistantPage } from "./support/processAndAssistantHelpers";
import { apiGet, apiPost, reloadColdFromPg } from "./support/typedApiRequest";
import {
  resolveDefaultWorkspaceId,
  selectWorkspaceInSidebar,
} from "./support/workspaceAndCatalogHelpers";

test.describe("TEST-04 · 02 — Mon Assistant : flux réel (cassette LLM) et dossiers", () => {
  test.beforeEach(async ({ page }) => {
    resetDay0();
    await createFirstAdminViaApi(page);
    const adminToken = await getBearerTokenFromSession(page);
    await expect
      .poll(async () => {
        const res = await apiGet<{ first_admin_email: string | null }>(
          page,
          "/api/v1/bootstrap/accostage-status",
          { token: adminToken },
        );
        return (await res.json()).first_admin_email;
      })
      .toBe(E2E_ADMIN.email);
  });

  test("un tour d'assistant traverse le navigateur, l'API et la cassette LLM (0 $) sans modèle d'embedding et affiche une réponse", async ({
    page,
  }) => {
    await configureActiveChatModelViaApi(page);
    const wsId = await resolveDefaultWorkspaceId(page);
    await page.goto(`/spaces/${encodeURIComponent(wsId)}/assistant`);
    await expect(page.getByTestId("assistant-rag-inactive-notice")).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId("assistant-no-chat-model-banner")).toHaveCount(0);
    const input = page.getByRole("textbox", { name: /Tapez @ pour les agents/ });
    await expect(input).toBeVisible({ timeout: 30000 });
    await expect(input).toBeEnabled();
    await input.fill("Bonjour, présente-toi en une phrase.");

    const apiTurn = page.waitForResponse(
      (r) => r.url().includes("/api/v1/assistant/turns") && r.request().method() === "POST",
      { timeout: 30000 },
    );
    await page.getByRole("button", { name: "Envoyer à Mon Assistant" }).click();
    const response = await apiTurn;
    expect(response.status(), `tour assistant: ${response.url()}`).toBeLessThan(400);

    // The deterministic cassette reply is displayed (either active stream box or persisted bubble).
    await expect(
      page
        .getByTestId("assistant-streamed-response-box")
        .or(page.getByTestId("assistant-reply-bubble"))
        .first(),
    ).not.toBeEmpty({
      timeout: 30000,
    });
    expectDbRowExists(
      "SELECT id, usage, is_active FROM workspace_llm_tier_mappings WHERE usage = 'chat' AND is_active = TRUE",
      undefined,
      "modèle chat actif persisté dans workspace_llm_tier_mappings PG18",
    );
    expectDbRowExists(
      "SELECT id, event_type FROM audit_ledger WHERE event_type = :event_type",
      { event_type: "ASSISTANT_TURN_COMPLETED" },
      "trace ASSISTANT_TURN_COMPLETED enregistrée dans audit_ledger PG18",
    );
  });

  test("un dossier créé dans un espace est réhydraté depuis PG18 après un vrai F5 à froid (cache navigateur vidé)", async ({
    page,
  }) => {
    // A folder belongs to a real workspace (never a synthetic fallback space).
    await createBuAndTeamViaUi(page);
    const ws = await createWorkspaceViaUi(page, "Espace E2E Dossiers", "espace-e2e-dossiers");
    const token = await getBearerTokenFromSession(page);

    await page.goto(`/spaces/${encodeURIComponent(ws.id)}/assistant`);
    const folderRes = await apiPost<{ folder_id?: string; title?: string }>(
      page,
      "/api/v1/assistant/folders",
      { token, data: { workspace_id: ws.id, title: "Dossier E2E persistant" } },
    );
    expect(folderRes.status()).toBeLessThan(400);
    const createdFolder = await folderRes.json();
    expect(createdFolder.folder_id).toBeTruthy();
    expect(createdFolder.title).toBe("Dossier E2E persistant");

    await reloadColdFromPg(page);
    await selectWorkspaceInSidebar(
      page,
      { workspaceId: ws.id, workspaceName: ws.name },
      { waitForAssistantOverview: true },
    );
    await expect(page.getByTestId("assistant-history-drawer-toggle-btn")).toBeVisible({ timeout: 15000 });
    const listRes = await apiGet<{
      folders_count?: number;
      folders?: Array<{ folder_id?: string; title: string }>;
    }>(
      page,
      `/api/v1/assistant/workspaces/${encodeURIComponent(ws.id)}/overview`,
      { token },
    );
    expect(listRes.status()).toBe(200);
    const overview = await listRes.json();
    expect(overview.folders_count).toBeGreaterThanOrEqual(1);
    const persistedFolder = overview.folders?.find((f) => f.title === "Dossier E2E persistant");
    expect(persistedFolder).toBeDefined();
    expect(persistedFolder?.folder_id).toBe(createdFolder.folder_id);
    expectDbRowExists(
      "SELECT folder_id, title, visibility_mode FROM assistant_folders WHERE title = :title",
      { title: "Dossier E2E persistant" },
      "dossier Assistant persisté dans assistant_folders PG18",
    );
  });

  test("interrompt un flux SSE lent via Stop, persiste la réponse partielle et libère le verrou V5 après F5", async ({
    page,
  }) => {
    const errors = watchUnexpectedPageAndApiErrors(page);
    await configureActiveChatModelViaApi(page);
    const wsId = await resolveDefaultWorkspaceId(page);
    await openAssistantPage(page, { workspaceId: wsId });

    const input = page.getByTestId("assistant-three-speed-input");
    await expect(input).toBeEnabled({ timeout: 20000 });
    await input.fill("[CASSETTE_SLOW_STREAM] Génère une analyse détaillée étape par étape.");

    const [threadRes, turn1Res] = await Promise.all([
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
    expect(threadRes.status()).toBeLessThan(400);
    expect(turn1Res.status()).toBe(202);
    const acceptedTurn1 = (await turn1Res.json()) as { turn_id: string };
    expect(acceptedTurn1.turn_id).toBeTruthy();

    await expect(page.getByTestId("assistant-stop-square-icon")).toBeVisible({ timeout: 15000 });
    const streamBox = page.getByTestId("assistant-streamed-response-box");
    await expect(streamBox).toContainText("SLOW_CHUNK_01", { timeout: 15000 });

    const [stopRes] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes(`/api/v1/assistant/turns/${acceptedTurn1.turn_id}/stop`) &&
          r.request().method() === "POST",
        { timeout: 15000 },
      ),
      page.getByTestId("assistant-three-speed-send-btn").click(),
    ]);
    expect(stopRes.status()).toBeLessThan(400);
    await expect(page.getByTestId("assistant-generation-stopped-badge")).toBeVisible({
      timeout: 15000,
    });
    await expect(page.getByTestId("assistant-send-play-icon")).toBeVisible({ timeout: 15000 });
    await expect(streamBox).not.toContainText("SLOW_CHUNK_20");

    await expect
      .poll(
        () =>
          queryDbRows<{ role: string; content: string }>(
            "SELECT role, content FROM assistant_thread_messages WHERE turn_id = CAST(:turn_id AS uuid)",
            { turn_id: acceptedTurn1.turn_id },
          ).length,
        { timeout: 15000 },
      )
      .toBe(2);
    expectDbRowExists(
      "SELECT role, content FROM assistant_thread_messages WHERE turn_id = CAST(:turn_id AS uuid) AND role = 'assistant' AND content LIKE '%SLOW_CHUNK_01%'",
      { turn_id: acceptedTurn1.turn_id },
      "réponse partielle persistée dans assistant_thread_messages après Stop",
    );
    expectDbRowExists(
      "SELECT event_type, aggregate_id FROM domain_events_outbox WHERE event_type = 'AssistantTurnStopped' AND aggregate_id = :turn_id",
      { turn_id: acceptedTurn1.turn_id },
      "événement AssistantTurnStopped émis dans domain_events_outbox",
    );

    // Immediate follow-up turn proves Lock V5 is released cleanly (no 409 deadlock).
    await input.fill("Confirmation post-arrêt Lock V5.");
    const [turn2Res] = await Promise.all([
      page.waitForResponse(
        (r) => r.url().endsWith("/api/v1/assistant/turns") && r.request().method() === "POST",
        { timeout: 25000 },
      ),
      page.getByTestId("assistant-three-speed-send-btn").click(),
    ]);
    expect(turn2Res.status()).toBe(202);
    const acceptedTurn2 = (await turn2Res.json()) as { turn_id: string };
    await expect(
      page.getByTestId("assistant-reply-bubble").filter({ hasText: "DETERMINISTIC_ACK:" }).first(),
    ).toBeVisible({ timeout: 20000 });

    await reloadColdFromPg(page);
    await openAssistantPage(page, { workspaceId: wsId });
    await expect(page.getByTestId("inbox-feature-panel")).toContainText("SLOW_CHUNK_01", {
      timeout: 20000,
    });
    await expect(page.getByTestId("inbox-feature-panel")).toContainText("DETERMINISTIC_ACK:", {
      timeout: 20000,
    });

    // Post-F5 follow-up turn confirms durable recovery end-to-end.
    await input.fill("Vérification après F5 à froid.");
    const [turn3Res] = await Promise.all([
      page.waitForResponse(
        (r) => r.url().endsWith("/api/v1/assistant/turns") && r.request().method() === "POST",
        { timeout: 25000 },
      ),
      page.getByTestId("assistant-three-speed-send-btn").click(),
    ]);
    expect(turn3Res.status()).toBe(202);
    const acceptedTurn3 = (await turn3Res.json()) as { turn_id: string };
    await expect
      .poll(
        () =>
          queryDbRows<{ role: string }>(
            "SELECT role FROM assistant_thread_messages WHERE turn_id = CAST(:turn_id AS uuid) AND role = 'assistant'",
            { turn_id: acceptedTurn3.turn_id },
          ).length,
        { timeout: 20000 },
      )
      .toBe(1);
    expectDbRowExists(
      "SELECT role FROM assistant_thread_messages WHERE turn_id = CAST(:turn_id AS uuid) AND role = 'assistant'",
      { turn_id: acceptedTurn2.turn_id },
      "tour de suivi immédiat persisté dans assistant_thread_messages",
    );
    expect(errors).toEqual([]);
  });
});
