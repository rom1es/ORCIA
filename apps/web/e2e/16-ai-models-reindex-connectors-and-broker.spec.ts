/** @uj UJ-7, UJ-15 | @cap CAP-003, CAP-052, CAP-053, CAP-054, CAP-190 */
import { expect, test } from "./support/e2eCaptureFixture";
import { resetDay0 } from "./support/day0";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import {
  bootstrapAdminSession,
  getBearerTokenFromSession,
  openSettingsTabViaUi,
  openUserSettingsTab,
} from "./support/authAndOrgHelpers";
import {
  assertModalActionClickableViaElementFromPoint,
  assertNoHorizontalOverflow,
  assertVisibleErrorBannerOnHttpError,
} from "./support/layoutGeometryAssertions";
import {
  createOllamaAiModelViaModal,
  deleteAiModelAndAssertRemoved,
  registerEnterpriseConnectorViaUi,
  registerGitLabConnectorAndAssertBadge,
  startLocalLlmCassetteServer,
} from "./support/localLlmCassetteServer";
import { apiGet, apiPost, reloadColdFromPg } from "./support/typedApiRequest";
import { resolveDefaultWorkspaceId } from "./support/workspaceAndCatalogHelpers";

test.describe("Hub modèles IA, réindexation sémantique, connecteurs et Permission Broker", () => {
  test.beforeEach(() => {
    resetDay0();
  });

  test("Jour 0 sans embedding, garde SSRF, modèles Chat/Embedding 1024 et réindexation survivent à F5", async ({
    page,
  }) => {
    const mockLlm = await startLocalLlmCassetteServer();
    try {
      await bootstrapAdminSession(page);
      const wsId = await resolveDefaultWorkspaceId(page);
      const assistantRoute = `/spaces/${encodeURIComponent(wsId)}/assistant`;

      await page.goto(assistantRoute);
      await expect(page.getByTestId("assistant-no-chat-model-banner")).toBeVisible({ timeout: 20000 });
      await expect(page.getByTestId("assistant-three-speed-input")).toBeDisabled();

      await openSettingsTabViaUi(page, "models");
      await expect(page.getByTestId("ai-models-empty-state")).toBeVisible({ timeout: 15000 });

      await page.getByTestId("open-create-ai-model-modal-btn").click();
      await expect(page.getByTestId("ai-model-display-name-input")).toHaveValue("");
      await expect(page.getByTestId("ai-model-primary-model-input")).toHaveValue("");
      await assertModalActionClickableViaElementFromPoint(page, "save-and-test-ai-model-btn");

      await page.getByTestId("ai-model-config-modal").getByTestId("llm-provider-preset-ollama").click();
      await page.getByTestId("ai-model-display-name-input").fill("SSRF Probe");
      await page.getByTestId("ai-model-primary-model-input").fill("qwen2.5:14b");
      await page
        .getByTestId("ai-model-endpoint-uri-input")
        .fill("http://169.254.169.254/latest/meta-data/");
      await page.getByTestId("ai-model-auth-mode-select").selectOption("none_local");
      await assertVisibleErrorBannerOnHttpError(
        page,
        () => page.getByTestId("save-ai-model-btn").click(),
        {
          urlIncludes: "/api/v1/settings/ai-models",
          alertSelector: '[role="alert"][data-testid="ai-model-config-error"]',
        },
      );

      await page.getByTestId("ai-model-display-name-input").fill("Chat E2E Local");
      await page.getByTestId("ai-model-endpoint-uri-input").fill(mockLlm.baseUrl);
      await page.getByTestId("save-and-test-ai-model-btn").click();
      await expect(page.getByTestId("ai-model-display-name-input")).toBeHidden({ timeout: 15000 });

      // Story 25.5: avec 1 modèle chat actif et 0 embedding, Mon Assistant est déverrouillé avec notice sobre.
      await page.goto(assistantRoute);
      await expect(page.getByTestId("assistant-no-chat-model-banner")).toHaveCount(0);
      await expect(page.getByTestId("assistant-rag-inactive-notice")).toBeVisible({ timeout: 15000 });
      await expect(page.getByTestId("assistant-three-speed-input")).toBeEnabled();
      await openSettingsTabViaUi(page, "models");

      await createOllamaAiModelViaModal(page, {
        displayName: "Embedding 1024 E2E",
        modelId: "bge-m3:latest",
        endpointUrl: mockLlm.baseUrl,
        usage: "embedding",
        saveAndTest: true,
      });

      // Story 25.4: avec 0 document / 0 chunk en PG18, le panneau réindexation est masqué même avec un embedding actif.
      await expect(page.getByTestId("ai-model-reindex-panel")).toHaveCount(0);
      await expect(page.locator("body")).not.toContainText("Ready (0%)");
      const adminToken = await getBearerTokenFromSession(page);
      const statusRes = await apiGet<{
        status: string;
        indexed_chunks_count: number;
        indexed_documents_count: number;
      }>(page, "/api/v1/settings/ai-models/reindex-status", { token: adminToken });
      expect(statusRes.status()).toBe(200);
      const statusJson = await statusRes.json();
      expect(statusJson.indexed_chunks_count).toBe(0);
      expect(statusJson.indexed_documents_count).toBe(0);

      // L'endpoint manuel reste fonctionnel côté API et passe à COMPLETED immédiatement sur corpus vide.
      const reindexRes = await apiPost<{ status: string }>(
        page,
        "/api/v1/settings/ai-models/reindex-embeddings",
        { token: adminToken },
      );
      expect(reindexRes.status()).toBe(200);
      expect((await reindexRes.json()).status).toBe("COMPLETED");

      await page.goto(assistantRoute);
      await expect(page.getByTestId("assistant-three-speed-input")).toBeEnabled({ timeout: 15000 });
      await expect(page.getByTestId("assistant-no-chat-model-banner")).toHaveCount(0);
      await expect(page.getByTestId("assistant-rag-inactive-notice")).toHaveCount(0);

      await page.goto("/admin?tab=models");
      await expect(page.getByTestId("ai-models-master-table")).toBeVisible({ timeout: 15000 });
      await reloadColdFromPg(page);
      await expect(page.getByTestId("ai-models-master-table")).toContainText("Chat E2E Local", {
        timeout: 20000,
      });
      await expect(page.getByTestId("ai-models-master-table")).toContainText("Embedding 1024 E2E");

      expectDbRowExists(
        "SELECT id, usage, display_name, endpoint_uri, is_active FROM workspace_llm_tier_mappings WHERE display_name = :name AND usage = 'chat' AND is_active = TRUE",
        { name: "Chat E2E Local" },
        "modèle Chat persisté dans workspace_llm_tier_mappings",
      );
      expectDbRowExists(
        "SELECT id, usage, display_name, endpoint_uri, is_active FROM workspace_llm_tier_mappings WHERE display_name = :name AND usage = 'embedding' AND is_active = TRUE",
        { name: "Embedding 1024 E2E" },
        "modèle Embedding 1024 persisté dans workspace_llm_tier_mappings",
      );
      expectDbRowExists(
        "SELECT id, target_model_name, status FROM rag_reindexing_jobs WHERE target_model_name = :model",
        { model: "bge-m3:latest" },
        "job de réindexation persisté dans rag_reindexing_jobs",
      );
    } finally {
      await mockLlm.close();
    }
  });

  test("connecteur socle (secret write-only) et jeton Passthrough personnel persistent après F5", async ({
    page,
  }, testInfo) => {
    await bootstrapAdminSession(page);
    await openSettingsTabViaUi(page, "connectors");
    await expect(page.getByTestId("settings-connectors-section")).toBeVisible({ timeout: 15000 });

    const adminSecretPlaceholder = "e2e-connector-secret-placeholder"; // pragma: allowlist secret
    const connectorId = await registerGitLabConnectorAndAssertBadge(page, adminSecretPlaceholder);

    const passthroughSecretPlaceholder = "e2e-passthrough-credential-value"; // pragma: allowlist secret
    await openUserSettingsTab(page, "PASSTHROUGH_SOURCES");
    await expect(page.getByTestId(`user-passthrough-card-${connectorId}`)).toBeVisible({
      timeout: 15000,
    });
    await page.getByTestId(`passthrough-configure-btn-${connectorId}`).click();
    await page.getByTestId(`passthrough-login-input-${connectorId}`).fill("alice.gitlab");
    await page.getByTestId(`passthrough-token-input-${connectorId}`).fill(passthroughSecretPlaceholder);
    await assertModalActionClickableViaElementFromPoint(page, `passthrough-save-btn-${connectorId}`);
    await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/api/v1/") &&
          (res.request().method() === "POST" || res.request().method() === "PUT"),
        { timeout: 15000 },
      ),
      page.getByTestId(`passthrough-save-btn-${connectorId}`).click(),
    ]);
    await expect(page.getByTestId(`passthrough-connected-badge-${connectorId}`)).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("user-settings-panel-PASSTHROUGH_SOURCES")).not.toContainText(passthroughSecretPlaceholder);

    await reloadColdFromPg(page);
    await openUserSettingsTab(page, "PASSTHROUGH_SOURCES");
    await expect(page.getByTestId(`passthrough-connected-badge-${connectorId}`)).toBeVisible({ timeout: 15000 });
    if (testInfo.project.name === "mobile-companion") {
      await assertNoHorizontalOverflow(page, "16-ai-models #2 mobile");
    }

    expectDbRowExists(
      "SELECT id, connector_kind, name, base_url FROM enterprise_connectors WHERE name = :name",
      { name: "GitLab Entreprise E2E" },
      "connecteur socle persisté dans enterprise_connectors",
    );
    expectDbRowExists(
      "SELECT id, external_author_login, status FROM user_connector_passthrough_tokens WHERE external_author_login = :login AND status = 'ACTIVE'",
      { login: "alice.gitlab" },
      "jeton passthrough persisté dans user_connector_passthrough_tokens",
    );
  });

  test("interception Permission Broker affiche la carte de procédure et persiste permission_broker_tickets", async ({
    page,
  }) => {
    await bootstrapAdminSession(page);
    const adminToken = await getBearerTokenFromSession(page);
    const restrictedUri = "git://gitlab.internal/platform/infra-core";

    const brokerRes = await apiPost<{
      status: string;
      ticket?: { request_url?: string } | null;
    }>(page, "/api/v1/permissions/broker/check-access", {
      token: adminToken,
      data: {
        target_uri: restrictedUri,
        execution_identity: "passthrough",
        step_key: "fetch_repo",
        step_number: 1,
        simulated_upstream_status: 403,
        raise_on_denied: false,
      },
    });
    expect(brokerRes.status()).toBe(200);
    const brokerPayload = await brokerRes.json();
    expect(brokerPayload.status).toBe("WAITING_FOR_PERMISSION");
    expect(brokerPayload.ticket?.request_url).toBeTruthy();

    const wsId = await resolveDefaultWorkspaceId(page);
    await page.goto(`/spaces/${encodeURIComponent(wsId)}/assistant`);
    await expect(page.getByTestId("permission-broker-card")).toBeVisible({ timeout: 10000 });
    await expect(page.getByTestId("permission-broker-card-procedure")).toBeVisible();
    await expect(page.getByTestId("permission-broker-jira-link")).toBeVisible();

    expectDbRowExists(
      "SELECT id, target_uri, request_url, status FROM permission_broker_tickets WHERE target_uri = :target_uri",
      { target_uri: restrictedUri },
      "ticket Permission Broker persisté dans permission_broker_tickets",
    );
  });

  test("Story 25.4 : spinner unifié OrciaSpinner, erreur localisée sous le modèle testé et suppression fiable sans résurrection F5", async ({
    page,
  }) => {
    const mockLlm = await startLocalLlmCassetteServer();
    try {
      await bootstrapAdminSession(page);
      const wsId = await resolveDefaultWorkspaceId(page);
      const assistantRoute = `/spaces/${encodeURIComponent(wsId)}/assistant`;
      await openSettingsTabViaUi(page, "models");
      await expect(page.getByTestId("ai-models-empty-state")).toBeVisible({ timeout: 15000 });
      await expect(page.getByTestId("ai-model-reindex-panel")).toHaveCount(0);

      // 1. Create healthy model and slow-failing model (700 ms -> 500)
      await createOllamaAiModelViaModal(page, {
        displayName: "Healthy Model E2E",
        modelId: "qwen2.5:14b",
        endpointUrl: mockLlm.baseUrl,
      });
      await createOllamaAiModelViaModal(page, {
        displayName: "Failing Model E2E",
        modelId: "qwen2.5:14b",
        endpointUrl: mockLlm.slowFailBaseUrl,
      });

      const healthyRow = page.locator('[data-testid^="llm-tier-row-"]', { hasText: "Healthy Model E2E" });
      const failingRow = page.locator('[data-testid^="llm-tier-row-"]', { hasText: "Failing Model E2E" });
      await expect(healthyRow).toBeVisible({ timeout: 15000 });
      await expect(failingRow).toBeVisible({ timeout: 15000 });

      const healthyId = ((await healthyRow.getAttribute("data-testid")) ?? "").replace("llm-tier-row-", "");
      const failingId = ((await failingRow.getAttribute("data-testid")) ?? "").replace("llm-tier-row-", "");

      // 2. Tester Failing Model -> OrciaSpinner visible sans "...", puis erreur localisée sous Failing Model uniquement
      const testFailingBtn = page.getByTestId(`test-ai-model-btn-${failingId}`);
      await testFailingBtn.click();
      await expect(testFailingBtn.getByTestId("orcia-spinner")).toBeVisible({ timeout: 5000 });
      await expect(testFailingBtn).not.toContainText("...");

      const localErr = page.getByTestId(`ai-model-test-error-${failingId}`);
      await expect(localErr).toBeVisible({ timeout: 15000 });
      await expect(localErr).toHaveAttribute("role", "alert");
      await expect(page.getByTestId(`ai-model-test-error-${healthyId}`)).toHaveCount(0);
      await expect(page.getByTestId("ai-model-operation-error")).toHaveCount(0);

      // 3. Delete both models (including the last one of the tier) -> 0 PG18 rows and no F5 resurrection
      for (const id of [failingId, healthyId]) {
        await deleteAiModelAndAssertRemoved(page, id);
      }

      await expect(page.getByTestId("ai-models-empty-state")).toBeVisible({ timeout: 15000 });
      await page.goto(assistantRoute);
      await expect(page.getByTestId("assistant-no-chat-model-banner")).toBeVisible({ timeout: 15000 });

      const countBeforeReload = queryDbRows<{ count: number }>(
        "SELECT COUNT(*)::int AS count FROM workspace_llm_tier_mappings",
      );
      expect(countBeforeReload[0]?.count).toBe(0);

      await page.goto("/admin?tab=models");
      await expect(page.getByTestId("ai-models-empty-state")).toBeVisible({ timeout: 20000 });
      await page.reload();
      await expect(page.getByTestId("ai-models-empty-state")).toBeVisible({ timeout: 20000 });
      await reloadColdFromPg(page);
      await expect(page.getByTestId("ai-models-empty-state")).toBeVisible({ timeout: 20000 });
      await page.goto(assistantRoute);
      await expect(page.getByTestId("assistant-no-chat-model-banner")).toBeVisible({ timeout: 15000 });
    } finally {
      await mockLlm.close();
    }
  });

  test("connecteurs JIRA, CONFLUENCE et SMTP_MAIL persistent après F5 avec masquage write-only des secrets", async ({
    page,
  }) => {
    await bootstrapAdminSession(page);
    await openSettingsTabViaUi(page, "connectors");
    await expect(page.getByTestId("settings-connectors-section")).toBeVisible({ timeout: 15000 });

    const targets = [
      {
        kind: "JIRA" as const,
        name: "Jira Entreprise E2E",
        baseUrl: "https://jira.e2e.internal",
        authMode: "PERSONAL_ACCESS_TOKEN" as const,
        adminSecret: "e2e-jira-admin-secret-placeholder", // pragma: allowlist secret
      },
      {
        kind: "CONFLUENCE" as const,
        name: "Confluence Entreprise E2E",
        baseUrl: "https://confluence.e2e.internal",
        authMode: "OAUTH2_PASSTHROUGH" as const,
        adminSecret: "e2e-confluence-admin-secret-placeholder", // pragma: allowlist secret
      },
      {
        kind: "SMTP_MAIL" as const,
        name: "SMTP Relais E2E",
        baseUrl: "smtp://smtp.e2e.internal:587",
        authMode: "SERVICE_SECRET" as const,
        adminSecret: "e2e-smtp-admin-secret-placeholder", // pragma: allowlist secret
      },
    ];

    const registered: Array<(typeof targets)[number] & { id: string; fingerprint: string }> = [];
    for (const entry of targets) {
      const created = await registerEnterpriseConnectorViaUi(page, entry);
      registered.push({ ...entry, ...created });
    }

    await reloadColdFromPg(page);
    await openSettingsTabViaUi(page, "connectors");
    await expect(page.getByTestId("settings-connectors-section")).toBeVisible({ timeout: 15000 });

    for (const item of registered) {
      const row = page.getByTestId(`enterprise-connector-row-${item.id}`);
      await expect(row).toBeVisible({ timeout: 15000 });
      await expect(row).toContainText(item.name);
      await expect(row).toContainText(`[${item.kind}]`);
      await expect(row).toContainText(item.baseUrl);
      await expect(page.getByTestId(`connector-secret-badge-${item.id}`)).toBeVisible();
      await expect(page.getByTestId("settings-connectors-section")).not.toContainText(
        item.adminSecret,
      );
    }

    const adminToken = await getBearerTokenFromSession(page);
    const listRes = await apiGet<unknown>(page, "/api/v1/settings/connectors", {
      token: adminToken,
    });
    expect(listRes.status()).toBe(200);
    const listBodyText = await listRes.text();
    for (const item of registered) {
      expect(listBodyText).not.toContain(item.adminSecret);
    }
    const listJson = JSON.parse(listBodyText) as {
      items: Array<{
        id: string;
        connector_kind: string;
        admin_secret_status: { configured: boolean; fingerprint: string | null };
      }>;
    };
    for (const item of registered) {
      const found = listJson.items.find((c) => c.id === item.id);
      expect(found?.connector_kind).toBe(item.kind);
      expect(found?.admin_secret_status.configured).toBe(true);
      expect(found?.admin_secret_status.fingerprint).toBe(item.fingerprint);

      const rows = queryDbRows<{
        id: string;
        name: string;
        base_url: string;
        auth_mode: string;
        admin_secret_fingerprint: string | null;
        encrypted_admin_secret: string | null;
      }>(
        "SELECT id::text AS id, connector_kind, name, base_url, auth_mode, enabled, admin_secret_fingerprint, encrypted_admin_secret FROM enterprise_connectors WHERE id = CAST(:id AS uuid) AND connector_kind = :kind AND enabled = TRUE",
        { id: item.id, kind: item.kind },
      );
      expect(rows).toHaveLength(1);
      expect(rows[0]?.name).toBe(item.name);
      expect(rows[0]?.base_url).toBe(item.baseUrl);
      expect(rows[0]?.auth_mode).toBe(item.authMode);
      expect(rows[0]?.admin_secret_fingerprint).toBe(item.fingerprint);
      expect(Boolean(rows[0]?.encrypted_admin_secret)).toBe(true);
      expect(rows[0]?.encrypted_admin_secret ?? "").not.toContain(item.adminSecret);
    }
  });
});
