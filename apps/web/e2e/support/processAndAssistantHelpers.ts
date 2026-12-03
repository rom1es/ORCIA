import { expect, type Page } from "@playwright/test";
import { reloadColdFromPg } from "./typedApiRequest";
import {
  openCatalogOrAgentsPage,
  resolveDefaultWorkspaceId,
  type CatalogAgentsTabKey,
} from "./workspaceAndCatalogHelpers";

export type FinopsTabSlug =
  | "processes"
  | "tiers"
  | "external-services"
  | "cognitive-governance";

export type StudioViewModeSlug = "design" | "whatif" | "yaml";
export type ShowcaseTabSlug = "macro" | "features" | "architecture" | "changelog";

/** Évince les caches RAM API, vide `localStorage`/`sessionStorage`, puis recharge la page (`F5` à froid PG18). */
export async function reloadClearingStorage(page: Page): Promise<void> {
  await reloadColdFromPg(page);
}

/** Navigue vers `/cockpit` et attend l'affichage du Cockpit ou de l'état d'accostage. */
export async function openCockpitPage(page: Page): Promise<void> {
  await page.goto("/cockpit");
  await expect(page.getByTestId("cockpit-block-decisions")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("four-zone-central-workspace")).not.toContainText("Contexte actif :");
}

/** Navigue vers `/spaces/$wsId/reviews` et attend la section de revue humaine adaptative. */
export async function openGatesPage(page: Page, workspaceId?: string): Promise<void> {
  const wsId = workspaceId ?? (await resolveDefaultWorkspaceId(page));
  await page.goto(`/spaces/${encodeURIComponent(wsId)}/reviews`);
  await expect(page.getByTestId("gates-active-scope-badge")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
    timeout: 15000,
  });
}

/** Navigate to `/spaces/$wsId/processes` and wait for the tabbed Process Studio v2 hub. */
export async function openProcessesHubPage(page: Page, workspaceId?: string): Promise<void> {
  const wsId = workspaceId ?? (await resolveDefaultWorkspaceId(page));
  await page.goto(`/spaces/${encodeURIComponent(wsId)}/processes`);
  await expect(page.getByTestId("processes-hub-v2-page")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("processes-hub-tabs")).toBeVisible({ timeout: 15000 });
}

/** Navigate to `/processes/vsm/$vsmId` and wait for the interactive value stream view. */
export async function openVsmPage(
  page: Page,
  vsmId: string,
  workspaceId?: string,
): Promise<void> {
  const qs = workspaceId ? `?workspaceId=${encodeURIComponent(workspaceId)}` : "";
  await page.goto(`/processes/vsm/${vsmId}${qs}`);
  await expect(page.getByTestId("vsm-interactive-view")).toBeVisible({ timeout: 30000 });
}

/** Navigate to `/processes/studio/$workflowId` and optionally select a view mode. */
export async function openWorkflowStudioPage(
  page: Page,
  workflowId: string,
  mode?: StudioViewModeSlug,
  workspaceId?: string,
): Promise<void> {
  const qs = workspaceId ? `?workspaceId=${encodeURIComponent(workspaceId)}` : "";
  await page.goto(`/processes/studio/${workflowId}${qs}`);
  await expect(page.getByTestId("workflow-five-blocks-studio-page")).toBeVisible({
    timeout: 30000,
  });
  if (mode) {
    await page.getByTestId(`studio-view-mode-${mode}`).click();
  }
}

/** Navigue vers `/finops` et active éventuellement un des 4 onglets FinOps. */
export async function openFinopsPage(page: Page, tab?: FinopsTabSlug): Promise<void> {
  await page.goto("/finops");
  await expect(page.getByTestId("finops-feature-panel")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("finops-governance-dashboard")).toBeVisible({ timeout: 15000 });
  if (tab) {
    await page.getByTestId(`finops-tab-${tab}`).click();
  }
}

/** Délègue l'ouverture de `/agents` à `openCatalogOrAgentsPage` (`workspaceAndCatalogHelpers.ts`). */
export async function openAgentsPage(
  page: Page,
  tab?: CatalogAgentsTabKey,
): Promise<void> {
  await openCatalogOrAgentsPage(page, { route: "/agents", tab });
}

/** Navigue vers `/spaces/$wsId/assistant` et ouvre optionnellement le panneau Historique ou Gouvernance. */
export async function openAssistantPage(
  page: Page,
  options: {
    readonly workspaceId?: string;
    readonly openFolders?: boolean;
    readonly openGovernance?: boolean;
  } = {},
): Promise<void> {
  const wsId = options.workspaceId ?? (await resolveDefaultWorkspaceId(page));
  await page.goto(`/spaces/${encodeURIComponent(wsId)}/assistant`);
  await expect(page.getByTestId("inbox-feature-panel")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("assistant-speed-selector-and-stream")).toBeVisible({
    timeout: 15000,
  });
  if (options.openFolders) {
    const historyBtn = page.getByTestId("assistant-history-drawer-toggle-btn");
    if ((await historyBtn.count()) > 0 && (await historyBtn.isVisible())) {
      await historyBtn.click();
    }
  }
  if (options.openGovernance) {
    await page.getByTestId("assistant-open-governance-btn").click();
  }
}

/** Navigue vers `/help` et attend le Centre d'Aide et la bannière Vitrine. */
export async function openHelpCenterPage(page: Page): Promise<void> {
  await page.goto("/help");
  await expect(page.getByTestId("help-menu-center-view")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("contextual-help-hybrid-panel")).toBeVisible({ timeout: 15000 });
}

/** Navigue vers `/showcase` et active optionnellement un onglet (`macro` | `features` | `architecture` | `changelog`). */
export async function openShowcasePage(page: Page, tab?: ShowcaseTabSlug): Promise<void> {
  await page.goto("/showcase");
  await expect(page.getByTestId("orcia-product-showcase-site-view")).toBeVisible({
    timeout: 30000,
  });
  if (tab) {
    await page.getByTestId(`showcase-tab-${tab}`).click();
    await expect(page.getByTestId(`showcase-pillar-${tab}`)).toBeVisible({ timeout: 10000 });
  }
}
