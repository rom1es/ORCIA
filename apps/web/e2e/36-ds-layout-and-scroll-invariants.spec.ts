/** @uj UJ-10, UJ-13, UJ-16, UJ-19, UJ-20 | @cap CAP-060, CAP-100, CAP-140, CAP-230 */
import type { Page } from "@playwright/test";
import { expect, test } from "./support/e2eCaptureFixture";
import {
  expectZeroVisibleErrorBanners,
  watchUnexpectedPageAndApiErrors,
} from "./support/apiErrors";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { resetDay0 } from "./support/day0";
import { expectDbRowExists } from "./support/dbAssertions";
import { configureActiveChatModelViaApi } from "./support/embeddingModel";
import { createFirstAdminViaApi } from "./support/firstAdmin";
import { openProcessesHubPage } from "./support/processAndAssistantHelpers";
import {
  activateSdlcPackWithBoundSlots,
  createOrgAndWorkspaceWithId,
} from "./support/workspaceAndCatalogHelpers";

const DEFAULT_WF_ID = "wf-01-qualification-prd";
const DEFAULT_VSM_ID = "vsm-portal-core-idea-to-prod";

interface LayoutProbeResult {
  readonly mainOverflowY: string;
  readonly headerTopDelta: number;
  readonly hasScrollableInner: boolean;
  readonly scrollableCount: number;
}

async function assertIntegratedLayoutAndScroll(page: Page, route: string): Promise<void> {
  await page.goto(route);

  const workspace = page.getByTestId("four-zone-central-workspace");
  await expect(workspace, `${route}: central workspace must be visible`).toBeVisible({
    timeout: 25000,
  });
  await expect(
    workspace,
    `${route}: data-integrated-layout must be true`,
  ).toHaveAttribute("data-integrated-layout", "true", { timeout: 15000 });

  const integratedHeaders = workspace.locator("header.orcia-ds-integrated-page-header");
  await expect(
    integratedHeaders,
    `${route}: must render exactly one header.orcia-ds-integrated-page-header`,
  ).toHaveCount(1, { timeout: 25000 });
  await expect(integratedHeaders.first()).toBeVisible();

  await expect(
    workspace.locator("header.orcia-ds-page-header:not(.orcia-ds-integrated-page-header)"),
    `${route}: must not render legacy OrciaPageHeader`,
  ).toHaveCount(0);

  await expect(
    workspace.locator("header.orcia-bento-card, header .orcia-bento-card"),
    `${route}: must not render legacy .orcia-bento-card inside header`,
  ).toHaveCount(0);

  const probe = await page.evaluate<LayoutProbeResult>(() => {
    const main = document.querySelector<HTMLElement>('[data-testid="four-zone-central-workspace"]');
    const header = main?.querySelector<HTMLElement>("header.orcia-ds-integrated-page-header");
    if (!main || !header) {
      return {
        mainOverflowY: "missing",
        headerTopDelta: 999,
        hasScrollableInner: false,
        scrollableCount: 0,
      };
    }
    const mainStyle = window.getComputedStyle(main);
    const mainRect = main.getBoundingClientRect();
    const headerRect = header.getBoundingClientRect();
    const headerTopDelta = Math.abs(headerRect.top - mainRect.top);

    const descendants = Array.from(main.querySelectorAll<HTMLElement>("*"));
    let scrollableCount = 0;
    for (const el of descendants) {
      const style = window.getComputedStyle(el);
      if (style.display === "none" || style.visibility === "hidden") continue;
      if (style.overflowY === "auto" || style.overflowY === "scroll") {
        if (el.clientHeight > 0 && el.scrollHeight >= el.clientHeight) {
          scrollableCount += 1;
        }
      }
    }

    return {
      mainOverflowY: mainStyle.overflowY,
      headerTopDelta,
      hasScrollableInner: scrollableCount > 0,
      scrollableCount,
    };
  });

  expect(probe.mainOverflowY, `${route}: main computed overflowY must be hidden`).toBe("hidden");
  expect(
    probe.headerTopDelta,
    `${route}: integrated header must sit flush at top of <main> (delta=${probe.headerTopDelta.toFixed(2)}px)`,
  ).toBeLessThanOrEqual(2);
  expect(
    probe.hasScrollableInner,
    `${route}: expected inner scrollable container with overflowY=auto|scroll and scrollHeight>=clientHeight`,
  ).toBe(true);

  await expectZeroVisibleErrorBanners(page);
}

test.describe("S6 — DS Integrated Layout, Flush Geometry, Scroll & Direct Sidebar Navigation", () => {
  test("verifies 10 key routes for flush integrated headers, real inner scrolling, and zero-hop sidebar clicks", async ({
    page,
  }) => {
    const unexpectedApiErrors = watchUnexpectedPageAndApiErrors(page);
    const consoleErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") {
        consoleErrors.push(msg.text());
      }
    });

    resetDay0();
    await createFirstAdminViaApi(page);
    await configureActiveChatModelViaApi(page);
    const ws = await createOrgAndWorkspaceWithId(page, {
      name: "Espace Layout S6",
      slug: "espace-layout-s6",
    });
    const token = await getBearerTokenFromSession(page);
    await activateSdlcPackWithBoundSlots(page, {
      token,
      workspacePgId: ws.pgWorkspaceId,
      suffix: "s6-layout",
    });

    const wsEncoded = encodeURIComponent(ws.uiWorkspaceId);

    // Real sidebar click: Platform -> Glossary (zero redirect hops) before creating a v2 run
    // (avoids pre-existing cockpit polling of orchestration blackboard on workflow-v2 runs).
    await page.goto("/cockpit");
    await expect(page.getByTestId("platform-nav-item-glossary")).toBeVisible({ timeout: 20000 });
    await page.getByTestId("platform-nav-item-glossary").click();
    await page.waitForURL((url) => url.pathname === "/glossary", { timeout: 15000 });
    const glossaryUrl = new URL(page.url());
    expect(glossaryUrl.pathname).toBe("/glossary");
    expect(glossaryUrl.search).toBe("");
    await expect(page.getByTestId("topbar-breadcrumb")).toContainText(/Glossaire|Glossary/i);

    // Real sidebar click: Space -> Process Studio (zero redirect hops).
    await page.goto(`/spaces/${wsEncoded}/assistant`);
    await expect(page.getByTestId("space-nav-item-process-studio")).toBeVisible({
      timeout: 20000,
    });
    await page.getByTestId("space-nav-item-process-studio").click();
    await page.waitForURL(
      (url) => url.pathname === `/spaces/${ws.uiWorkspaceId}/process-studio`,
      { timeout: 15000 },
    );
    const studioCatalogUrl = new URL(page.url());
    expect(studioCatalogUrl.pathname).toBe(`/spaces/${ws.uiWorkspaceId}/process-studio`);
    expect(studioCatalogUrl.search).toBe("");
    await expect(page.getByTestId("topbar-breadcrumb")).toContainText(/Processus|Processes/i);

    // Trigger one real run so /processes/runs/$id renders backed by PG18.
    await openProcessesHubPage(page, ws.uiWorkspaceId);
    const [runResp] = await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes(`/api/v1/workflows/v2/${DEFAULT_WF_ID}/runs`) &&
          res.request().method() === "POST" &&
          res.status() === 200,
        { timeout: 25000 },
      ),
      page.getByTestId(`execute-workflow-btn-${DEFAULT_WF_ID}`).click(),
    ]);
    const runBody = (await runResp.json()) as { run?: { run_id?: string }; run_id?: string };
    const runId = runBody.run?.run_id ?? runBody.run_id;
    expect(runId).toBeTruthy();
    await expect(page.getByTestId("process-run-focus-review-page")).toBeVisible({ timeout: 25000 });

    const routesToAudit: readonly string[] = [
      "/finops",
      `/spaces/${wsEncoded}/processes`,
      "/glossary",
      "/admin",
      "/activity",
      "/profile",
      `/spaces/${wsEncoded}/process-studio`,
      `/processes/studio/${DEFAULT_WF_ID}?workspaceId=${wsEncoded}`,
      `/processes/runs/${encodeURIComponent(runId!)}?workspaceId=${wsEncoded}`,
      `/processes/vsm/${DEFAULT_VSM_ID}?workspaceId=${wsEncoded}`,
    ];

    for (const route of routesToAudit) {
      await assertIntegratedLayoutAndScroll(page, route);
    }

    // Verify default Studio canvas mode in real browser.
    await page.goto(`/processes/studio/${DEFAULT_WF_ID}?workspaceId=${wsEncoded}`);
    await expect(page.getByTestId("studio-view-mode-canvas")).toHaveAttribute(
      "aria-selected",
      "true",
      { timeout: 20000 },
    );
    await expect(page.getByTestId("workflow-2d-canvas")).toBeVisible({ timeout: 20000 });

    expectDbRowExists(
      "SELECT id, slug FROM workspaces WHERE id = CAST(:ws_id AS uuid) AND slug = :slug",
      { ws_id: ws.pgWorkspaceId, slug: "espace-layout-s6" },
      "S6 layout workspace persisted in PG18 workspaces",
    );
    expectDbRowExists(
      "SELECT run_id FROM workflow_v2_runs WHERE run_id = :run_id AND workspace_id = CAST(:ws_id AS uuid)",
      { run_id: runId!, ws_id: ws.pgWorkspaceId },
      "S6 workflow v2 run persisted in PG18 workflow_v2_runs",
    );

    expect(unexpectedApiErrors, unexpectedApiErrors.join("\n")).toEqual([]);
    expect(consoleErrors, consoleErrors.join("\n")).toEqual([]);
  });
});
