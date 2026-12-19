import http from "node:http";
import type { AddressInfo } from "node:net";
import { expect, type Page } from "@playwright/test";

export function startLocalLlmCassetteServer(): Promise<{
  baseUrl: string;
  slowFailBaseUrl: string;
  slowStreamBaseUrl: string;
  close: () => Promise<void>;
}> {
  const activeTimers = new Set<ReturnType<typeof setTimeout>>();
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const url = req.url ?? "";
      if (url.startsWith("/slow-fail/")) {
        const timer = setTimeout(() => {
          activeTimers.delete(timer);
          res.statusCode = 500;
          res.setHeader("Content-Type", "application/json");
          res.end(JSON.stringify({ error: { message: "Simulated provider failure 500" } }));
        }, 700);
        activeTimers.add(timer);
        req.on("close", () => {
          clearTimeout(timer);
          activeTimers.delete(timer);
        });
        return;
      }
      if (url.startsWith("/slow-stream/")) {
        res.statusCode = 200;
        res.setHeader("Content-Type", "text/event-stream");
        res.setHeader("Cache-Control", "no-cache");
        res.setHeader("Connection", "keep-alive");
        let idx = 0;
        let closed = false;
        let timer: ReturnType<typeof setTimeout> | null = null;
        const cleanup = () => {
          closed = true;
          if (timer !== null) {
            clearTimeout(timer);
            activeTimers.delete(timer);
            timer = null;
          }
        };
        res.on("close", cleanup);
        const sendNext = () => {
          if (closed || res.writableEnded) return;
          idx += 1;
          const chunk = `SLOW_SSE_CHUNK_${String(idx).padStart(2, "0")}: deterministic stream fragment.\n`;
          res.write(
            `data: ${JSON.stringify({ id: "chatcmpl-slow", object: "chat.completion.chunk", choices: [{ index: 0, delta: { content: chunk }, finish_reason: null }] })}\n\n`,
          );
          if (idx >= 10) {
            res.write(
              `data: ${JSON.stringify({ id: "chatcmpl-slow", object: "chat.completion.chunk", choices: [{ index: 0, delta: {}, finish_reason: "stop" }] })}\n\n`,
            );
            res.write("data: [DONE]\n\n");
            res.end();
            cleanup();
            return;
          }
          timer = setTimeout(() => {
            activeTimers.delete(timer!);
            timer = null;
            sendNext();
          }, 300);
          activeTimers.add(timer);
        };
        sendNext();
        return;
      }
      res.setHeader("Content-Type", "application/json");
      if (url.endsWith("/models")) {
        res.end(
          JSON.stringify({
            object: "list",
            data: [{ id: "qwen2.5:14b" }, { id: "bge-m3:latest" }],
          }),
        );
        return;
      }
      if (url.endsWith("/embeddings")) {
        const bodyChunks: Buffer[] = [];
        req.on("data", (chunk: Buffer) => bodyChunks.push(chunk));
        req.on("end", () => {
          let count = 1;
          try {
            const parsed = JSON.parse(Buffer.concat(bodyChunks).toString("utf8")) as {
              input?: unknown;
            };
            if (Array.isArray(parsed.input) && parsed.input.length > 0) {
              count = parsed.input.length;
            }
          } catch {
            count = 1;
          }
          const vector = Array(1024).fill(0.01);
          res.end(
            JSON.stringify({
              object: "list",
              model: "bge-m3:latest",
              data: Array.from({ length: count }, (_, index) => ({
                object: "embedding",
                index,
                embedding: vector,
              })),
            }),
          );
        });
        return;
      }
      res.end(
        JSON.stringify({
          id: "chatcmpl-e2e",
          object: "chat.completion",
          choices: [
            { index: 0, message: { role: "assistant", content: "OK" }, finish_reason: "stop" },
          ],
        }),
      );
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address() as AddressInfo;
      resolve({
        baseUrl: `http://127.0.0.1:${addr.port}/v1`,
        slowFailBaseUrl: `http://127.0.0.1:${addr.port}/slow-fail/v1`,
        slowStreamBaseUrl: `http://127.0.0.1:${addr.port}/slow-stream/v1`,
        close: () => {
          for (const t of activeTimers) clearTimeout(t);
          activeTimers.clear();
          server.closeAllConnections?.();
          return new Promise<void>((done) => server.close(() => done()));
        },
      });
    });
  });
}

export async function createOllamaAiModelViaModal(
  page: Page,
  params: {
    readonly displayName: string;
    readonly modelId: string;
    readonly endpointUrl: string;
    readonly usage?: "chat" | "embedding";
    readonly saveAndTest?: boolean;
  },
): Promise<void> {
  await page.getByTestId("open-create-ai-model-modal-btn").click();
  await page.getByTestId("ai-model-config-modal").getByTestId("llm-provider-preset-ollama").click();
  if (params.usage === "embedding") {
    await page.getByTestId("ai-model-usage-embedding-btn").click();
  }
  await page.getByTestId("ai-model-display-name-input").fill(params.displayName);
  await page.getByTestId("ai-model-primary-model-input").fill(params.modelId);
  await page.getByTestId("ai-model-endpoint-uri-input").fill(params.endpointUrl);
  await page.getByTestId("ai-model-auth-mode-select").selectOption("none_local");
  const submitTestId = params.saveAndTest ? "save-and-test-ai-model-btn" : "save-ai-model-btn";
  await page.getByTestId(submitTestId).click();
  await expect(page.getByTestId("ai-model-display-name-input")).toBeHidden({ timeout: 15000 });
}

export async function deleteAiModelAndAssertRemoved(page: Page, modelId: string): Promise<void> {
  await page.getByTestId(`ai-model-row-actions-${modelId}-trigger`).click();
  await page.getByTestId(`delete-ai-model-item-${modelId}`).click();
  await expect(page.getByTestId("ai-model-delete-dialog")).toBeVisible({ timeout: 10000 });
  const confirmBtn = page.getByTestId("confirm-delete-ai-model-btn");
  await expect(confirmBtn).toBeEnabled({ timeout: 10000 });
  await Promise.all([
    page.waitForResponse(
      (res) =>
        res.url().includes(`/api/v1/settings/ai-models/mappings/${modelId}`) &&
        res.request().method() === "DELETE",
      { timeout: 15000 },
    ),
    confirmBtn.click(),
  ]);
  await expect(page.getByTestId(`llm-tier-row-${modelId}`)).toHaveCount(0);
}

export async function registerGitLabConnectorAndAssertBadge(
  page: Page,
  adminSecretPlaceholder: string,
): Promise<string> {
  await page.getByTestId("connector-kind-select").selectOption("GITLAB");
  await page.getByTestId("connector-name-input").fill("GitLab Entreprise E2E");
  await page.getByTestId("connector-base-url-input").fill("https://gitlab.e2e.internal");
  await page.getByTestId("connector-auth-mode-select").selectOption("OAUTH2_PASSTHROUGH");
  await page.getByTestId("connector-admin-secret-input").fill(adminSecretPlaceholder);
  await Promise.all([
    page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/settings/connectors") && res.request().method() === "POST",
      { timeout: 15000 },
    ),
    page.getByTestId("register-connector-submit-btn").click(),
  ]);

  const connectorRow = page.locator("[data-testid^='enterprise-connector-row-']").first();
  await expect(connectorRow).toBeVisible({ timeout: 15000 });
  const rowTestId = (await connectorRow.getAttribute("data-testid")) ?? "";
  const connectorId = rowTestId.replace("enterprise-connector-row-", "");
  await expect(page.getByTestId(`connector-secret-badge-${connectorId}`)).toBeVisible();
  await expect(page.getByTestId("settings-connectors-section")).not.toContainText(
    adminSecretPlaceholder,
  );
  return connectorId;
}

export async function registerEnterpriseConnectorViaUi(
  page: Page,
  opts: {
    kind: "GITLAB" | "JIRA" | "CONFLUENCE" | "SMTP_MAIL";
    name: string;
    baseUrl: string;
    authMode: "OAUTH2_PASSTHROUGH" | "PERSONAL_ACCESS_TOKEN" | "SERVICE_SECRET";
    adminSecret: string;
  },
): Promise<{ id: string; fingerprint: string }> {
  await page.getByTestId("connector-kind-select").selectOption(opts.kind);
  if (opts.kind === "SMTP_MAIL") {
    const authSelect = page.getByTestId("connector-auth-mode-select");
    await expect(authSelect).toHaveValue("SERVICE_SECRET");
    await expect(authSelect.locator("option")).toHaveCount(1);
  }
  await page.getByTestId("connector-name-input").fill(opts.name);
  await page.getByTestId("connector-base-url-input").fill(opts.baseUrl);
  await page.getByTestId("connector-auth-mode-select").selectOption(opts.authMode);
  await page.getByTestId("connector-admin-secret-input").fill(opts.adminSecret);
  const [createRes] = await Promise.all([
    page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/settings/connectors") && res.request().method() === "POST",
      { timeout: 15000 },
    ),
    page.getByTestId("register-connector-submit-btn").click(),
  ]);
  expect(createRes.status()).toBe(201);
  const rawBody = await createRes.text();
  expect(rawBody).not.toContain(opts.adminSecret);
  const parsed = JSON.parse(rawBody) as {
    id: string;
    connector_kind: string;
    admin_secret_status: { configured: boolean; fingerprint: string | null };
  };
  expect(parsed.id).toBeTruthy();
  expect(parsed.connector_kind).toBe(opts.kind);
  expect(parsed.admin_secret_status.configured).toBe(true);
  expect(parsed.admin_secret_status.fingerprint).toBeTruthy();

  const row = page.getByTestId(`enterprise-connector-row-${parsed.id}`);
  await expect(row).toBeVisible({ timeout: 15000 });
  await expect(row).toContainText(opts.name);
  await expect(row).toContainText(`[${opts.kind}]`);
  await expect(row).toContainText(opts.baseUrl);
  await expect(page.getByTestId(`connector-secret-badge-${parsed.id}`)).toBeVisible();
  await expect(page.getByTestId("settings-connectors-section")).not.toContainText(
    opts.adminSecret,
  );
  await expect(page.getByTestId("connector-admin-secret-input")).toHaveValue("");
  return { id: parsed.id, fingerprint: parsed.admin_secret_status.fingerprint ?? "" };
}
