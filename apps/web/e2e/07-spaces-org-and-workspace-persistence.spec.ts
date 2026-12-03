/** @uj UJ-9, UJ-14, UJ-18 | @cap CAP-050, CAP-067, CAP-080 */
import { expect, test } from "./support/e2eCaptureFixture";
import { switchUiLocaleViaUserSettings } from "./helpers/bilingualI18nHelpers";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { expectDbRowExists } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { createFirstAdminViaUi } from "./support/firstAdmin";
import { createBuAndTeamViaUi, createWorkspaceViaUi } from "./support/orgAndWorkspace";
import { apiGet, reloadColdFromPg } from "./support/typedApiRequest";

test.describe("TEST-05 · 07 — My Spaces: organization, workspace and real F5", () => {
  test.beforeEach(async ({ page }) => {
    resetDay0();
    await createFirstAdminViaUi(page);
  });

  test("BU + team + workspace created via UI persist on API and survive F5 in FR and EN", async ({
    page,
  }, testInfo) => {
    test.skip(testInfo.project.name !== "desktop-cockpit", "desktop input journey only");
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
});
