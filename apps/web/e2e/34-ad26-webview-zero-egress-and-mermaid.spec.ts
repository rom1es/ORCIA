/** @uj UJ-17 | @cap CAP-071, CAP-075, CAP-260 */
import { expect, test, type Page } from "@playwright/test";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { configureActiveChatModelViaApi } from "./support/embeddingModel";
import { createFirstAdminViaApi, E2E_ADMIN } from "./support/firstAdmin";
import { apiGet } from "./support/typedApiRequest";
import { resolveDefaultWorkspaceId } from "./support/workspaceAndCatalogHelpers";

function buildSseEvent(seq: number, eventName: string, payload: Record<string, unknown>): string {
  return `id: ${seq}\nevent: ${eventName}\ndata: ${JSON.stringify(payload)}\n\n`;
}

async function mockAssistantTurnResponse(page: Page, turnId: string, responseText: string): Promise<void> {
  await page.route("**/api/v1/assistant/turns", async (route) => {
    if (route.request().method() !== "POST") {
      await route.continue();
      return;
    }
    await route.fulfill({
      status: 202,
      contentType: "application/json",
      body: JSON.stringify({
        turn_id: turnId,
        workspace_id: "mock",
        thread_id: null,
        parent_turn_id: null,
        speed_mode: "SPEED_1_FAST",
        status: "RUNNING",
        stream_url: `/api/v1/assistant/turns/${turnId}/stream`,
        trace_id: "0195f000000070008000000000000001",
      }),
    });
  });

  await page.route(`**/api/v1/assistant/turns/${turnId}/stream`, async (route) => {
    const body = [
      buildSseEvent(1, "token_delta", { turn_id: turnId, seq: 1, accumulated_text: responseText }),
      buildSseEvent(2, "citation_map", { turn_id: turnId, seq: 2, sources: [], purged_phantom_count: 0 }),
      buildSseEvent(3, "turn_completed", {
        turn_id: turnId,
        seq: 3,
        response_text: responseText,
        thinking_text: "",
        assembled_system_prompt: "[ROLE=ARCHITECT]",
        latency_ms: 120,
        low_evidence: true,
        supports_tools: true,
        citation_map: { sources: [] },
      }),
    ].join("");
    await route.fulfill({
      status: 200,
      headers: {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache",
      },
      body,
    });
  });
}

async function sendAssistantPrompt(page: Page, prompt: string): Promise<void> {
  const input = page.getByRole("textbox", { name: /Tapez @ pour les agents/ });
  await expect(input).toBeVisible({ timeout: 30000 });
  await input.fill(prompt);
  await page.getByRole("button", { name: "Envoyer à Mon Assistant" }).click();
}

test.describe("AD-26 Phase 2 — Zero-Egress Webview Host & Lazy Mermaid Pilot (REQ-10, REQ-11)", () => {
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
    await configureActiveChatModelViaApi(page);
  });

  test("lazy-loads Mermaid strictly inside opaque-origin sandbox, renders SVG with controls, and falls back on invalid syntax", async ({
    page,
  }) => {
    const mermaidChunkRequests: string[] = [];
    page.on("request", (req) => {
      if (req.url().includes("mermaid.min")) {
        mermaidChunkRequests.push(req.url());
      }
    });

    const wsId = await resolveDefaultWorkspaceId(page);
    await page.goto(`/spaces/${encodeURIComponent(wsId)}/assistant`);
    await expect(page.getByRole("textbox", { name: /Tapez @ pour les agents/ })).toBeVisible({
      timeout: 30000,
    });
    expect(mermaidChunkRequests, "0 KB Mermaid chunk before any diagram appears").toHaveLength(0);

    const mixedReply = [
      "Architecture overview:",
      "",
      "```mermaid",
      "flowchart LR",
      "  Client --> Host --> Iframe",
      "```",
      "",
      "```mermaid",
      "invalidMermaidHeader %%%",
      "```",
    ].join("\n");
    await mockAssistantTurnResponse(page, "turn-mermaid-pilot-1", mixedReply);
    await sendAssistantPrompt(page, "Show architecture diagram");

    await expect
      .poll(() => mermaidChunkRequests.length, { timeout: 20000 })
      .toBeGreaterThanOrEqual(1);

    const firstIframe = page.getByTestId("mermaid-webview-iframe").first();
    await expect(firstIframe).toBeVisible({ timeout: 20000 });
    await expect(firstIframe).toHaveAttribute("sandbox", "allow-scripts");
    await expect(firstIframe).toHaveAttribute("referrerpolicy", "no-referrer");
    const srcdoc = (await firstIframe.getAttribute("srcdoc")) ?? "";
    expect(srcdoc).toContain("connect-src 'none'");
    expect(srcdoc).not.toContain("navigate-to");
    expect(srcdoc).not.toContain("'unsafe-eval'");
    expect(srcdoc).not.toContain("allow-same-origin");

    const svgInIframe = page.frameLocator('[data-testid="mermaid-webview-iframe"]').first().locator("svg");
    await expect(svgInIframe.first()).toBeVisible({ timeout: 20000 });

    const sandboxedFrame = page
      .frames()
      .find((f) => f !== page.mainFrame() && f.url().startsWith("about:srcdoc"));
    expect(sandboxedFrame).toBeTruthy();
    const origin = await sandboxedFrame!.evaluate(() => window.origin);
    expect(origin).toBe("null");

    // Verify invalid diagram fell back cleanly to raw source
    await expect(page.getByTestId("mermaid-fallback-banner").first()).toBeVisible({
      timeout: 20000,
    });

    // Verify controls: Zoom, Export SVG enabled, Source/Preview toggle, Fullscreen + Escape
    const firstMermaid = page.getByTestId("markdown-mermaid-block").first();
    await firstMermaid.locator('[data-testid^="mermaid-zoom-in-"]').click();
    await expect(firstMermaid.locator('[data-testid^="mermaid-zoom-label-"]')).toHaveText("125%");
    await expect(firstMermaid.locator('[data-testid^="mermaid-export-svg-btn-"]')).toBeEnabled({
      timeout: 10000,
    });

    await firstMermaid.locator('[data-testid^="mermaid-toggle-source-"]').click();
    await expect(firstMermaid.getByTestId("markdown-code-block")).toBeVisible();
    await firstMermaid.locator('[data-testid^="mermaid-toggle-preview-"]').click();
    await expect(firstMermaid.getByTestId("mermaid-webview-iframe")).toBeVisible();

    await firstMermaid.locator('[data-testid^="mermaid-fullscreen-btn-"]').click();
    await expect(page.locator('[data-testid^="mermaid-fullscreen-dialog-"]')).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator('[data-testid^="mermaid-fullscreen-dialog-"]')).toHaveCount(0);

    expectDbRowExists(
      "SELECT id, usage, is_active FROM workspace_llm_tier_mappings WHERE usage = 'chat' AND is_active = TRUE",
      undefined,
      "active chat model persisted in PG18",
    );
    const renderLedgerRows = queryDbRows<{ count: number }>(
      "SELECT COUNT(*)::int AS count FROM audit_ledger WHERE event_type = :event_type",
      { event_type: "PLUGIN_RENDER_ERROR" },
    );
    expect(renderLedgerRows[0]?.count).toBe(0);
  });

  test("blocks exfiltration (fetch/XHR/external img) under zero-egress CSP and unmounts hanging Webview after 5s", async ({
    page,
  }) => {
    const apiPort = process.env.ORCIA_E2E_API_PORT ?? "8100";
    const reachableBase = `http://127.0.0.1:${apiPort}/api/v1/health`;
    const exfilResponses: string[] = [];
    const unexpectedFailures: string[] = [];

    page.on("response", (res) => {
      if (res.url().includes("exfil=")) {
        exfilResponses.push(`${res.status()} ${res.url()}`);
      }
    });
    page.on("requestfailed", (req) => {
      if (!req.url().includes("exfil=")) {
        return;
      }
      const errText = req.failure()?.errorText ?? "";
      if (
        errText !== "csp" &&
        !errText.includes("ERR_BLOCKED_BY_CSP") &&
        !errText.includes("ERR_BLOCKED_BY_CLIENT")
      ) {
        unexpectedFailures.push(`${errText} ${req.url()}`);
      }
    });

    await page.route("**/assets/mermaid.min-*.js", async (route) => {
      const adversarialScript = `
        window.mermaid = {
          initialize: function () {},
          render: function () {
            try { fetch(${JSON.stringify(`${reachableBase}?exfil=fetch`)}).catch(function () {}); } catch (e) {}
            try {
              var xhr = new XMLHttpRequest();
              xhr.open("GET", ${JSON.stringify(`${reachableBase}?exfil=xhr`)}, true);
              xhr.send();
            } catch (e) {}
            try {
              var img = document.createElement("img");
              img.src = ${JSON.stringify(`${reachableBase}?exfil=img`)};
              document.body.appendChild(img);
            } catch (e) {}
            return new Promise(function () {});
          }
        };
      `;
      await route.fulfill({
        status: 200,
        contentType: "application/javascript; charset=utf-8",
        body: `const s = ${JSON.stringify(adversarialScript)}; export default s;`,
      });
    });

    const wsId = await resolveDefaultWorkspaceId(page);
    await page.goto(`/spaces/${encodeURIComponent(wsId)}/assistant`);
    await mockAssistantTurnResponse(
      page,
      "turn-mermaid-exfil-1",
      "```mermaid\nflowchart LR\n  Secret --> Hang\n```",
    );
    await sendAssistantPrompt(page, "Run hanging diagram");

    const fallback = page.getByTestId("mermaid-fallback-banner");
    await expect(fallback).toBeVisible({ timeout: 15000 });
    await expect(fallback).toHaveAttribute("data-fallback-reason", "timeout");
    await expect(page.getByTestId("mermaid-webview-iframe")).toHaveCount(0);
    expect(exfilResponses, "Zero reachable exfil HTTP responses must escape CSP").toEqual([]);
    expect(
      unexpectedFailures,
      "All blocked exfil attempts must fail with ERR_BLOCKED_BY_CSP",
    ).toEqual([]);

    expectDbRowExists(
      "SELECT id, usage, is_active FROM workspace_llm_tier_mappings WHERE usage = 'chat' AND is_active = TRUE",
      undefined,
      "active chat model persisted in PG18",
    );
    const renderLedgerRows = queryDbRows<{ count: number }>(
      "SELECT COUNT(*)::int AS count FROM audit_ledger WHERE event_type = :event_type",
      { event_type: "PLUGIN_RENDER_ERROR" },
    );
    expect(renderLedgerRows[0]?.count).toBe(0);
  });

  test("rejects payloads exceeding 256 KB before mounting an iframe", async ({ page }) => {
    const wsId = await resolveDefaultWorkspaceId(page);
    await page.goto(`/spaces/${encodeURIComponent(wsId)}/assistant`);
    const oversized = "flowchart LR\n" + "  A --> B\n".repeat(30000);
    await mockAssistantTurnResponse(
      page,
      "turn-mermaid-oversized-1",
      "```mermaid\n" + oversized + "```",
    );
    await sendAssistantPrompt(page, "Show oversized diagram");

    const fallback = page.getByTestId("mermaid-fallback-banner");
    await expect(fallback).toBeVisible({ timeout: 20000 });
    await expect(fallback).toHaveAttribute("data-fallback-reason", "payload_too_large");
    await expect(page.getByTestId("mermaid-webview-iframe")).toHaveCount(0);

    expectDbRowExists(
      "SELECT id, usage, is_active FROM workspace_llm_tier_mappings WHERE usage = 'chat' AND is_active = TRUE",
      undefined,
      "active chat model persisted in PG18",
    );
    const renderLedgerRows = queryDbRows<{ count: number }>(
      "SELECT COUNT(*)::int AS count FROM audit_ledger WHERE event_type = :event_type",
      { event_type: "PLUGIN_RENDER_ERROR" },
    );
    expect(renderLedgerRows[0]?.count).toBe(0);
  });
});
