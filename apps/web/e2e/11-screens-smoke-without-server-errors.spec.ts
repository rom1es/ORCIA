/** @uj UJ-13, UJ-14, UJ-18, UJ-20 | @cap CAP-001, CAP-010, CAP-060 */
import { captureMilestoneScreenshot, expect, test } from "./support/e2eCaptureFixture";
import { expectDbRowCount, expectDbRowExists } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { createFirstAdminViaApi, E2E_ADMIN } from "./support/firstAdmin";
import {
  expectZeroVisibleErrorBanners,
  watchUnexpectedPageAndApiErrors,
} from "./support/apiErrors";
import {
  assertCockpitSobrietyMaxThreeBlocks,
  assertMaxOneDialogCloseOrCancelButton,
  assertNoHorizontalOverflow,
  assertNoZoneHorizontalTruncation,
  assertSingleDesktopWorkspaceSelector,
  assertZeroBulletPlaceholders,
  assertZone4ContextualHelpRoutesFidelity,
} from "./support/layoutGeometryAssertions";

import { resolveDefaultWorkspaceId } from "./support/workspaceAndCatalogHelpers";

const PLATFORM_SCREENS: ReadonlyArray<{ route: string; testId: string }> = [
  { route: "/cockpit", testId: "four-zone-central-workspace" },
  { route: "/organization", testId: "settings-organization-section" },
  { route: "/organization?tab=glossary", testId: "organization-glossary-tab-panel" },
  { route: "/admin", testId: "settings-iam-section" },
  { route: "/admin?tab=packs", testId: "catalog-explorer-panel" },
  { route: "/activity", testId: "four-zone-central-workspace" },
  { route: "/finops", testId: "four-zone-central-workspace" },
  { route: "/help", testId: "four-zone-central-workspace" },
  { route: "/profile", testId: "user-profile-overview-page" },
];

test.describe("TEST-06 · 11 — Écrans Administration, Organisation, Glossaire, Activité, Coûts & /login : zéro 4xx/5xx", () => {
  test("chaque écran authentifié et la mire /login se chargent au Jour 0 sans erreur HTTP 4xx/5xx ni bannière d'erreur", async ({
    browser,
    page,
  }, testInfo) => {
    const errors = watchUnexpectedPageAndApiErrors(page);
    resetDay0();
    await createFirstAdminViaApi(page);
    const wsId = await resolveDefaultWorkspaceId(page);
    const screens = [
      ...PLATFORM_SCREENS,
      { route: `/spaces/${encodeURIComponent(wsId)}/assistant`, testId: "four-zone-central-workspace" },
      { route: `/spaces/${encodeURIComponent(wsId)}/processes`, testId: "four-zone-central-workspace" },
      { route: `/spaces/${encodeURIComponent(wsId)}/deliverables`, testId: "space-deliverables-route-view" },
    ];
    for (const { route, testId } of screens) {
      await page.goto(route);
      await expect(page.getByTestId(testId).first(), `écran ${route}`).toBeAttached({
        timeout: 30000,
      });
      await page.waitForLoadState("load");
      await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
      await expectZeroVisibleErrorBanners(page);
      await assertNoHorizontalOverflow(page, route);
      await assertNoZoneHorizontalTruncation(page, route);
      await assertSingleDesktopWorkspaceSelector(page);
      await assertZeroBulletPlaceholders(page, route);
      await assertMaxOneDialogCloseOrCancelButton(page);
      if (route === "/cockpit") {
        await assertCockpitSobrietyMaxThreeBlocks(page);
      }
    }
    await assertZone4ContextualHelpRoutesFidelity(page, wsId);
    expect(errors, errors.join("\n")).toEqual([]);
    expectDbRowExists(
      "SELECT id, email, platform_role FROM users WHERE email = :email AND platform_role = 'PLATFORM_ADMIN'",
      { email: E2E_ADMIN.email },
      "admin Jour 0 présent dans users PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM declarative_pack_bundles",
      undefined,
      1,
      "packs déclaratifs synchronisés en base PG18",
    );

    // Reuse the already-bootstrapped admin to verify /login in an anonymous context without repeating Day-0 setup.
    const anonContext = await browser.newContext();
    const anonPage = await anonContext.newPage();
    const anonErrors = watchUnexpectedPageAndApiErrors(anonPage);
    try {
      await anonPage.goto("/login");
      await expect(anonPage.getByTestId("bi-mode-login-view")).toBeVisible({ timeout: 30000 });
      await expect(anonPage.getByTestId("login-brand-header")).toBeVisible();
      await expect(anonPage.getByTestId("login-local-email")).toBeVisible();
      const pwdInput = anonPage.getByTestId("login-local-password");
      await expect(pwdInput).toBeVisible();
      await expect(pwdInput).toHaveAttribute("type", "password");
      const eyeBtn = anonPage.getByTestId("login-local-password-toggle-visibility");
      await expect(eyeBtn).toBeVisible();
      await eyeBtn.click();
      await expect(pwdInput).toHaveAttribute("type", "text");
      await eyeBtn.click();
      await expect(pwdInput).toHaveAttribute("type", "password");
      await anonPage.waitForLoadState("load");
      await anonPage.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
      await expectZeroVisibleErrorBanners(anonPage);
      await assertNoHorizontalOverflow(anonPage, "/login");
      await assertZeroBulletPlaceholders(anonPage, "/login");
      expect(anonErrors, anonErrors.join("\n")).toEqual([]);
      await captureMilestoneScreenshot(anonPage, testInfo, "login-screen-and-password-eye");

      await anonPage.getByTestId("login-local-email").fill(E2E_ADMIN.email);
      await anonPage.getByTestId("login-local-password").fill(E2E_ADMIN.password);
      await anonPage.getByTestId("login-local-submit").click();
      await expect(anonPage.getByTestId("four-zone-direction-c-shell")).toBeVisible({
        timeout: 30000,
      });
      expect(anonErrors, anonErrors.join("\n")).toEqual([]);
      expectDbRowExists(
        "SELECT id, email, platform_role FROM users WHERE email = :email AND is_active = TRUE",
        { email: E2E_ADMIN.email },
        "compte administrateur authentifié dans users PG18",
      );
    } finally {
      await anonContext.close();
    }
  });
});
