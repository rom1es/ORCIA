/** @uj UJ-9, UJ-14, UJ-18 | @cap CAP-050, CAP-067, CAP-080 */
import { expect, test } from "./support/e2eCaptureFixture";
import { switchUiLocaleViaUserSettings } from "./helpers/bilingualI18nHelpers";
import {
  expectZeroVisibleErrorBanners,
  watchUnexpectedPageAndApiErrors,
} from "./support/apiErrors";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { expectDbRowExists } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { createFirstAdminViaApi } from "./support/firstAdmin";
import { createBuAndTeamViaUi, createWorkspaceViaUi } from "./support/orgAndWorkspace";
import { apiGet, apiPut, reloadColdFromPg } from "./support/typedApiRequest";

test.describe("TEST-05 · 07 — My Spaces: organization, workspace and real F5", () => {
  test.beforeEach(async ({ page }) => {
    resetDay0();
    await createFirstAdminViaApi(page);
  });

  test("BU + team + workspace created via UI persist on API and survive F5 in FR and EN", async ({
    page,
  }) => {
    await createBuAndTeamViaUi(page);
    const createdWs = await createWorkspaceViaUi(
      page,
      "Espace E2E Comptabilité",
      "espace-e2e-comptabilite",
    );
    expect(createdWs.id).toBeTruthy();

    // Verify server-side persistence in PostgreSQL (not only browser state).
    const adminToken = await getBearerTokenFromSession(page);
    await expect
      .poll(
        async () => {
          const [orgRes, wsRes] = await Promise.all([
            apiGet<{ org_units: unknown[] }>(page, "/api/v1/org-units", { token: adminToken }),
            apiGet<{ workspaces: Array<{ is_personal?: boolean }> }>(page, "/api/v1/workspaces", {
              token: adminToken,
            }),
          ]);
          if (!orgRes.ok() || !wsRes.ok()) return { orgUnits: -1, workspaces: -1 };
          const orgBody = await orgRes.json();
          const wsBody = await wsRes.json();
          const nonPersonalCount = (wsBody.workspaces ?? []).filter((w) => !w.is_personal).length;
          return { orgUnits: orgBody.org_units.length, workspaces: nonPersonalCount };
        },
        { timeout: 20000 },
      )
      .toEqual({ orgUnits: 2, workspaces: 1 });

    await page.goto(`/spaces/${encodeURIComponent(createdWs.id)}/settings`);
    await reloadColdFromPg(page);
    await expect(page.getByTestId("space-settings-header")).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId("sidebar-space-mode")).toBeVisible();
    const switcher = page.getByTestId("sidebar-space-switcher-trigger");
    await expect(switcher).toBeVisible();
    await expect(switcher).toContainText("Espace E2E Comptabilité");
    await page.getByTestId("sidebar-back-to-platform-btn").click();
    await expect(page).toHaveURL(/\/cockpit$/);
    await page.getByTestId("platform-nav-item-finops").click();
    await expect(page).toHaveURL(/\/finops$/);
    // Real user F5 reload (evict server RAM cache while keeping active workspace in localStorage)
    await reloadColdFromPg(page, { clearBrowserStorage: false });
    await expect(page.getByTestId(`sidebar-space-item-${createdWs.id}`)).toBeVisible({
      timeout: 20000,
    });
    await page.getByTestId(`sidebar-space-item-${createdWs.id}`).click();
    await expect(page).toHaveURL(new RegExp(`/spaces/${createdWs.id}/assistant$`));
    await page.getByTestId("space-nav-item-settings").click();
    await expect(page).toHaveURL(new RegExp(`/spaces/${createdWs.id}/settings$`));
    await expect(page.getByTestId("space-settings-header")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("space-settings-badge")).toBeVisible();
    await expect(page.getByTestId("space-settings-header-title")).toBeVisible();
    await expect(page.getByTestId("space-nav-item-settings")).toBeVisible();
    await expect(page.getByTestId("dna-starlark-glossary-view")).toHaveCount(0);
    await expect(page.getByTestId("space-nav-item-glossary")).toBeVisible();
    await page.getByTestId("space-nav-item-glossary").click();
    await expect(page.getByTestId("space-glossary-route-view")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("space-glossary-header")).toBeVisible();
    await expect(page.getByTestId("space-glossary-badge")).toBeVisible();
    await page.getByTestId("space-glossary-tab-dna").click();
    await expect(page.getByTestId("dna-starlark-glossary-view")).toBeVisible({ timeout: 15000 });

    // Bilingual English (en) verification on /spaces/$wsId/settings & glossary, then restore French (fr)
    await switchUiLocaleViaUserSettings(page, "en");
    await expect(page.getByTestId("space-nav-item-glossary")).toContainText("Glossary");
    await page.getByTestId("space-nav-item-settings").click();
    await expect(page.getByTestId("space-settings-header-title")).toContainText("Settings");
    await switchUiLocaleViaUserSettings(page, "fr");

    expectDbRowExists(
      "SELECT id, slug, unit_type FROM org_units WHERE slug = :slug AND unit_type = 'BU'",
      { slug: "bu-e2e" },
      "BU persisted in PG18 org_units",
    );
    expectDbRowExists(
      "SELECT id, slug, unit_type FROM org_units WHERE slug = :slug AND unit_type = 'TEAM'",
      { slug: "team-e2e" },
      "Team persisted in PG18 org_units",
    );
    expectDbRowExists(
      "SELECT id, slug, name FROM workspaces WHERE name = :name",
      { name: "Espace E2E Comptabilité" },
      "Workspace persisted in PG18 workspaces",
    );
  });

  test("Workspace deliverables route verifies empty state, run-scoped @v1 CAS URIs, cross-workspace isolation, and cold F5", async ({
    page,
  }) => {
    const errors = watchUnexpectedPageAndApiErrors(page);
    await createBuAndTeamViaUi(page);
    const wsA = await createWorkspaceViaUi(
      page,
      "Espace Livrables Alpha",
      "espace-livrables-alpha",
    );
    const wsB = await createWorkspaceViaUi(
      page,
      "Espace Livrables Beta",
      "espace-livrables-beta",
    );
    expect(wsA.id).toBeTruthy();
    expect(wsB.id).toBeTruthy();
    expect(wsA.id).not.toBe(wsB.id);

    // REQ-08a: Empty state on freshly created Workspace A
    await page.goto(`/spaces/${encodeURIComponent(wsA.id)}/deliverables`);
    await expect(page.getByTestId("space-deliverables-route-view")).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId("space-deliverables-header")).toBeVisible();
    await expect(page.getByTestId("space-deliverables-header-title")).toBeVisible();
    await expect(page.getByTestId("space-deliverables-badge")).toBeVisible();
    await expect(page.getByTestId("workspace-deliverables-panel")).toBeVisible();
    await expect(page.getByTestId("workspace-deliverables-destination")).toContainText(
      `orcia://workspaces/${wsA.slug}/deliverables`,
    );
    await expect(page.getByTestId("workspace-deliverables-empty-state")).toBeVisible();
    await expect(page.getByTestId("workspace-deliverables-list")).toHaveCount(0);
    await expectZeroVisibleErrorBanners(page);

    // REQ-08b: Populate run-scoped @v1 deliverables via PG18 platform-setup-state (strict 11 keys)
    const adminToken = await getBearerTokenFromSession(page);
    const getSnapRes = await apiGet<{
      org_units: Record<string, unknown>[];
      rbac_grants: Record<string, unknown>[];
      llm_tiers: Record<string, unknown>[];
      workspaces: Record<string, unknown>[];
      datasources: Record<string, unknown>[];
      packs: Record<string, unknown>[];
      workflows: Record<string, unknown>[];
      runs: Record<string, unknown>[];
      catalog_items: Record<string, unknown>[];
      ontology_concepts: Record<string, unknown>[];
      audit_events: Record<string, unknown>[];
    }>(page, "/api/v1/bootstrap/platform-setup-state", { token: adminToken });
    expect(getSnapRes.status()).toBe(200);
    const snap = await getSnapRes.json();

    const runAlpha = {
      runId: "run-deliv-alpha",
      workspaceId: wsA.id,
      workspaceName: wsA.name,
      title: "Dossier Architecture Alpha",
      status: "COMPLETED",
      currentStepKey: "wf-deliverables-alpha",
      executionMode: "COACHING",
      accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
      budgetConsumedUsd: 0,
      blackboardSummary: "E2E run Alpha",
    };
    const runBeta = {
      runId: "run-deliv-beta",
      workspaceId: wsB.id,
      workspaceName: wsB.name,
      title: "Dossier Securite Beta",
      status: "RUNNING",
      currentStepKey: "wf-deliverables-beta",
      executionMode: "COACHING",
      accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
      budgetConsumedUsd: 0,
      blackboardSummary: "E2E run Beta",
    };

    const putSnapRes = await apiPut(page, "/api/v1/bootstrap/platform-setup-state", {
      token: adminToken,
      data: {
        org_units: snap.org_units ?? [],
        rbac_grants: snap.rbac_grants ?? [],
        llm_tiers: snap.llm_tiers ?? [],
        workspaces: snap.workspaces ?? [],
        datasources: snap.datasources ?? [],
        packs: snap.packs ?? [],
        workflows: snap.workflows ?? [],
        runs: [...(snap.runs ?? []), runAlpha, runBeta],
        catalog_items: snap.catalog_items ?? [],
        ontology_concepts: snap.ontology_concepts ?? [],
        audit_events: snap.audit_events ?? [],
      },
    });
    expect(putSnapRes.status()).toBe(200);

    // REQ-08b & REQ-08c: Cold F5 reload on Workspace A and bidirectional isolation
    await reloadColdFromPg(page);
    await expect(page.getByTestId("space-deliverables-route-view")).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId("space-deliverables-header")).toBeVisible();
    await expect(page.getByTestId("space-deliverables-badge")).toBeVisible();
    await expect(page.getByTestId("workspace-deliverables-list")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("workspace-deliverables-empty-state")).toHaveCount(0);

    const alphaItem = page.getByTestId("workspace-deliverable-item-run-deliv-alpha");
    await expect(alphaItem).toBeVisible();
    await expect(alphaItem).toContainText("Dossier Architecture Alpha");
    await expect(alphaItem).toContainText(
      `orcia://workspaces/${wsA.slug}/artifacts/dossier-architecture-alpha@v1`,
    );
    await expect(alphaItem).toContainText("@v1");
    await expect(alphaItem).toContainText("COMPLETED");
    await expect(page.getByTestId("workspace-deliverable-item-run-deliv-beta")).toHaveCount(0);
    await expect(page.getByTestId("workspace-deliverables-panel")).not.toContainText(
      "Dossier Securite Beta",
    );

    await page.goto(`/spaces/${encodeURIComponent(wsB.id)}/deliverables`);
    await expect(page.getByTestId("space-deliverables-route-view")).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId("workspace-deliverables-destination")).toContainText(
      `orcia://workspaces/${wsB.slug}/deliverables`,
    );
    const betaItem = page.getByTestId("workspace-deliverable-item-run-deliv-beta");
    await expect(betaItem).toBeVisible({ timeout: 15000 });
    await expect(betaItem).toContainText("Dossier Securite Beta");
    await expect(betaItem).toContainText(
      `orcia://workspaces/${wsB.slug}/artifacts/dossier-securite-beta@v1`,
    );
    await expect(betaItem).toContainText("@v1");
    await expect(betaItem).toContainText("RUNNING");
    await expect(page.getByTestId("workspace-deliverable-item-run-deliv-alpha")).toHaveCount(0);
    await expect(page.getByTestId("workspace-deliverables-panel")).not.toContainText(
      "Dossier Architecture Alpha",
    );

    await expectZeroVisibleErrorBanners(page);
    expect(errors, errors.join("\n")).toEqual([]);

    expectDbRowExists(
      "SELECT key FROM platform_settings WHERE key = 'platform_setup_state_v1' AND value_jsonb::text LIKE '%run-deliv-alpha%' AND value_jsonb::text LIKE '%run-deliv-beta%'",
      undefined,
      "Both runs persisted in PG18 platform_settings",
    );
    expectDbRowExists(
      "SELECT id, slug, name FROM workspaces WHERE name = :name",
      { name: wsA.name },
      "Workspace A persisted in PG18 workspaces",
    );
    expectDbRowExists(
      "SELECT id, slug, name FROM workspaces WHERE name = :name",
      { name: wsB.name },
      "Workspace B persisted in PG18 workspaces",
    );
  });
});
