import { expect, type Page } from "@playwright/test";

async function createOrgUnit(page: Page, level: "BU" | "TEAM", name: string, slug: string) {
  await page.getByTestId("open-create-org-unit-modal-btn").click();
  await expect(page.getByTestId("create-org-unit-form")).toBeVisible({ timeout: 15000 });
  await page.getByTestId("org-unit-level-select").selectOption(level);
  await page.getByTestId("org-unit-name-input").fill(name);
  await page.getByTestId("org-unit-slug-input").fill(slug);
  const [createRes] = await Promise.all([
    page.waitForResponse(
      (res) => res.url().includes("/api/v1/org-units") && res.request().method() === "POST",
      { timeout: 15000 },
    ),
    page.getByTestId("create-org-unit-btn").click(),
  ]);
  expect(createRes.ok()).toBe(true);
  await expect(page.getByTestId("create-org-unit-form")).toBeHidden({ timeout: 15000 });
}

/** Create a Business Unit (BU) then an attached Team via `/organization` (real UI flow). */
export async function createBuAndTeamViaUi(page: Page): Promise<void> {
  await page.goto("/organization");
  await expect(page.getByTestId("settings-organization-section")).toBeVisible({ timeout: 30000 });
  await createOrgUnit(page, "BU", "Direction E2E", "bu-e2e");
  await expect(page.getByTestId("iam-org-units-empty-state")).toBeHidden({ timeout: 15000 });
  await createOrgUnit(page, "TEAM", "Equipe E2E", "team-e2e");
}

/** Create a Workspace attached to the team via the Space-Centric CreateWorkspaceModal (`POST /api/v1/workspaces`). */
export async function createWorkspaceViaUi(
  page: Page,
  name: string,
  slug: string,
): Promise<{ readonly id: string; readonly slug: string; readonly name: string }> {
  const isMobile = (page.viewportSize()?.width ?? 1440) < 768;
  if (!(await page.getByTestId("four-zone-direction-c-shell").isVisible())) {
    await page.goto("/cockpit");
    await expect(page.getByTestId("four-zone-direction-c-shell")).toBeVisible({ timeout: 30000 });
  }
  if (isMobile) {
    const mobileToggle = page.getByTestId("mobile-menu-drawer-toggle");
    if (await mobileToggle.isVisible()) {
      await mobileToggle.click();
    }
  }
  const directBtn = page.getByTestId("sidebar-new-space-btn");
  if ((await directBtn.count()) > 0 && (await directBtn.isVisible())) {
    await directBtn.click();
  } else {
    await page.getByTestId("sidebar-space-switcher-trigger").click();
    await page.getByTestId("sidebar-space-switcher-new-space-btn").click();
  }
  const modal = page.getByTestId("create-workspace-modal");
  await expect(modal).toBeVisible({ timeout: 15000 });
  await page.getByTestId("create-space-name-input").fill(name);
  const [createRes] = await Promise.all([
    page.waitForResponse(
      (res) => res.url().includes("/api/v1/workspaces") && res.request().method() === "POST",
      { timeout: 15000 },
    ),
    page.getByTestId("create-space-submit-btn").click(),
  ]);
  expect([200, 201]).toContain(createRes.status());
  const created = (await createRes.json()) as { id?: string; slug?: string; name?: string };
  expect(created.id).toBeTruthy();
  await expect(modal).toBeHidden({ timeout: 15000 });
  await expect(page.getByTestId(`space-route-shell-${created.id}`)).toBeVisible({
    timeout: 20000,
  });
  return {
    id: created.id ?? "",
    slug: created.slug ?? slug,
    name: created.name ?? name,
  };
}
