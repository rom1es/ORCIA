/** @uj UJ-13, UJ-20 | @cap CAP-060, CAP-061 */
import { expect, test } from "./support/e2eCaptureFixture";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import { createFirstAdminViaApi, E2E_ADMIN } from "./support/firstAdmin";
import { resetDay0 } from "./support/day0";
import {
  expectZeroVisibleErrorBanners,
  watchUnexpectedPageAndApiErrors,
} from "./support/apiErrors";
import {
  assertMaxOneDialogCloseOrCancelButton,
  assertNoDesktopVerticalPageOverflow,
  assertNoZoneHorizontalTruncation,
  assertSingleDesktopWorkspaceSelector,
  assertZeroBulletPlaceholders,
} from "./support/layoutGeometryAssertions";

const PUBLIC_DAY0_PLATFORM_SECTIONS = [
  "cockpit",
  "organization",
  "glossary",
  "finops",
  "help",
] as const;

test.describe("Shell 4 zones Direction C — structure et état Jour 0 (UX-DR1, UX-DR8)", () => {
  let trackedErrors: string[] = [];

  test.beforeEach(async ({ page }) => {
    trackedErrors = watchUnexpectedPageAndApiErrors(page);
    resetDay0();
    await page.goto("/");
    await expect(page.getByTestId("first-boot-admin-setup-modal")).toBeVisible({
      timeout: 30000,
    });
    await assertMaxOneDialogCloseOrCancelButton(page);
    await assertZeroBulletPlaceholders(page, "shell-day0-modal");
    await expectZeroVisibleErrorBanners(page);
  });

  test.afterEach(() => {
    expect(trackedErrors, trackedErrors.join("\n")).toEqual([]);
  });

  test("modale Jour 0 accessible, entrées grisées avant init, puis shell 4 zones, Admin 5 onglets et raccourci « [ » après création admin", async ({
    page,
  }, testInfo) => {
    const isMobile = testInfo.project.name === "mobile-companion";
    // Pre-admin Day-0 modal accessibility and shell blocking checks.
    const modal = page.getByTestId("first-boot-admin-setup-modal");
    await expect(modal).toHaveAttribute("role", "dialog");
    await expect(modal).toHaveAttribute("aria-modal", "true");
    await expect(page.getByTestId("first-boot-admin-mandatory-badge")).toBeVisible();
    await expect(modal.getByRole("button", { name: /fermer|close/i })).toHaveCount(0);
    await assertZeroBulletPlaceholders(page, "first-boot-admin-modal");
    const behindModalTargetId = isMobile ? "mobile-menu-drawer-toggle" : "sidebar-rail-toggle-btn";
    await expect(
      page.getByTestId(behindModalTargetId).click({ timeout: 2000 }),
    ).rejects.toThrow(/intercepts pointer events/);

    await expect(page.getByTestId("four-zone-direction-c-shell")).toBeVisible();
    await expect(page.getByTestId("four-zone-top-header-bar")).toBeVisible();
    await expect(page.getByTestId("four-zone-central-workspace")).toBeAttached();

    if (isMobile) {
      await expect(page.getByTestId("four-zone-sidebar")).toHaveCount(0);
      await expect(page.getByTestId("mobile-bottom-tab-bar")).toHaveCount(0);
      await expect(page.getByTestId("mobile-menu-drawer-toggle")).toBeVisible();
    } else {
      await expect(page.getByTestId("four-zone-sidebar")).toBeVisible();
    }

    // Without an active PLATFORM_ADMIN role, Administration stays absent and Day-0 entries remain disabled.
    await expect(page.getByTestId("platform-nav-item-admin")).toHaveCount(0);

    if (!isMobile) {
      await expect(page.locator('[data-testid^="platform-nav-item-"]')).toHaveCount(5);
      const disabledReasons: string[] = [];
      for (const key of PUBLIC_DAY0_PLATFORM_SECTIONS) {
        const entry = page.getByTestId(`platform-nav-item-${key}`);
        await expect(entry).toBeAttached();
        const text =
          (await entry.innerText()).trim() ||
          (await entry.getAttribute("aria-label"))?.trim() ||
          "";
        expect(text.length, `libellé vide pour ${key}`).toBeGreaterThan(0);
        expect(text, `préfixe numérique interdit pour ${key}`).not.toMatch(/^\d+[.)]?\s/);
        if ((await entry.getAttribute("aria-disabled")) === "true" || (await entry.isDisabled())) {
          const reason = await entry.getAttribute("data-disabled-reason");
          expect(reason, `raison de grisage manquante pour ${key}`).toBeTruthy();
          disabledReasons.push(key);
        }
      }
      expect(disabledReasons.length, "au moins une entrée grisée au Jour 0").toBeGreaterThan(0);
      await expect(page.getByTestId("sidebar-new-space-btn")).toBeDisabled();
      await expect(page.getByTestId("platform-nav-item-finops")).toBeDisabled();
    }
    const countRows = queryDbRows<{ count: number }>("SELECT COUNT(*)::int AS count FROM users");
    expect(countRows[0]?.count).toBe(0);

    // Create the first PLATFORM_ADMIN once and verify post-init 4-zone shell, shortcut, and 5 /admin tabs.
    await createFirstAdminViaApi(page);
    if (isMobile) {
      await page.getByTestId("mobile-menu-drawer-toggle").click();
      await expect(page.getByTestId("mobile-navigation-drawer")).toBeVisible();
      for (const key of PUBLIC_DAY0_PLATFORM_SECTIONS) {
        const entry = page.getByTestId(`platform-nav-item-${key}`);
        await expect(entry).toBeAttached();
        const text =
          (await entry.innerText()).trim() ||
          (await entry.getAttribute("aria-label"))?.trim() ||
          "";
        expect(text.length, `libellé vide pour ${key}`).toBeGreaterThan(0);
        expect(text, `préfixe numérique interdit pour ${key}`).not.toMatch(/^\d+[.)]?\s/);
      }
    }
    await expect(page.getByTestId("platform-nav-item-admin")).toBeVisible({ timeout: 20000 });
    if (isMobile) {
      await page.keyboard.press("Escape");
      await expect(page.getByTestId("mobile-navigation-drawer")).toBeHidden();
    }
    if (!isMobile) {
      await assertNoZoneHorizontalTruncation(page, "shell-post-first-admin");
      await assertNoDesktopVerticalPageOverflow(page, "shell-post-first-admin");
      await assertSingleDesktopWorkspaceSelector(page);
      await assertZeroBulletPlaceholders(page, "shell-post-first-admin");
    }
    expectDbRowExists(
      "SELECT id, email, platform_role FROM users WHERE email = :email AND platform_role = 'PLATFORM_ADMIN'",
      { email: E2E_ADMIN.email },
      "PLATFORM_ADMIN persisté dans users PG18",
    );
    const postAdminCountRows = queryDbRows<{ count: number }>("SELECT COUNT(*)::int AS count FROM users");
    expect(postAdminCountRows[0]?.count).toBe(1);

    if (!isMobile) {
      const sidebar = page.getByTestId("four-zone-sidebar");
      await expect(sidebar).toHaveAttribute("data-rail-collapsed", "false");
      await page.getByTestId("four-zone-central-workspace").click({ position: { x: 5, y: 5 } });
      await page.keyboard.press("[");
      await expect(sidebar).toHaveAttribute("data-rail-collapsed", "true");
      await page.keyboard.press("[");
      await expect(sidebar).toHaveAttribute("data-rail-collapsed", "false");

      await expect(page.getByTestId("sidebar-platform-mode")).toBeVisible();
      await expect(page.getByTestId("sidebar-new-space-btn")).toBeVisible();
      await expect(page.getByTestId("topbar-orcia-home-link")).toBeVisible();
      await expect(page.getByTestId("platform-nav-item-admin")).toContainText("Administration");
      await expect(page.locator('[data-testid^="platform-nav-item-"]')).toHaveCount(6);

      await page.getByTestId("platform-nav-item-admin").click();
      await expect(page.getByTestId("settings-hub-page")).toBeVisible({ timeout: 15000 });
      const tabsNav = page.getByTestId("settings-domain-tabs");
      await expect(tabsNav).toBeVisible({ timeout: 15000 });
      const tabs = tabsNav.locator("button");
      await expect(tabs).toHaveCount(5);
      const boxes = await Promise.all(
        [0, 1, 2, 3, 4].map((i) => tabs.nth(i).boundingBox()),
      );
      const yCoords = boxes.map((b) => b?.y ?? -1);
      expect(yCoords.every((y) => y > 0)).toBe(true);
      const minY = Math.min(...yCoords);
      const maxY = Math.max(...yCoords);
      expect(maxY - minY, `les 5 onglets /admin doivent tenir sur 1 ligne (${yCoords.join(",")})`).toBeLessThanOrEqual(2);

      // Clicking [O] ORCIA top-left returns to /cockpit.
      await page.getByTestId("topbar-orcia-home-link").click();
      await expect(page).toHaveURL(/\/cockpit$/);
      await assertNoDesktopVerticalPageOverflow(page, "shell-return-cockpit-via-orcia-logo");
    }
  });
});
