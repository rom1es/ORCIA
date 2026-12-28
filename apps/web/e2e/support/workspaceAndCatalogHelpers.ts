import { expect, type Page } from "@playwright/test";
import { getBearerTokenFromSession, openSettingsTabViaUi } from "./authAndOrgHelpers";
import { queryDbRows } from "./dbAssertions";
import { configureActiveEmbeddingModelViaApi } from "./embeddingModel";
import { createBuAndTeamViaUi, createWorkspaceViaUi } from "./orgAndWorkspace";
import { apiGet, apiPost } from "./typedApiRequest";

export interface WorkspaceSetupParams {
  readonly name: string;
  readonly slug: string;
  readonly skipOrgCreation?: boolean;
}

export interface CreatedWorkspaceRef {
  readonly uiWorkspaceId: string;
  readonly pgWorkspaceId: string;
  readonly name: string;
  readonly slug: string;
}

export type OntologyTabKey = "EXPLORER" | "PROPOSALS";
export type CatalogAgentsTabKey = "AGENTS" | "SKILLS" | "CONNECTIONS";

/**
 * Resolve the UI workspace ID (`GET /api/v1/workspaces`) and PostgreSQL 18 UUID for a workspace by name/slug.
 */
export async function resolveWorkspaceIds(
  page: Page,
  name: string,
  slug?: string,
): Promise<{ readonly uiWorkspaceId: string; readonly pgWorkspaceId: string }> {
  const token = await getBearerTokenFromSession(page);
  let uiWorkspaceId = "";
  await expect
    .poll(
      async () => {
        const res = await apiGet<{
          workspaces?: Array<{ id?: string; slug?: string; name?: string }>;
        }>(page, "/api/v1/workspaces", { token });
        if (!res.ok()) return "";
        const body = await res.json();
        const found = (body.workspaces ?? []).find(
          (w) => w.name === name || (slug !== undefined && w.slug === slug),
        );
        uiWorkspaceId = found?.id ?? "";
        return uiWorkspaceId;
      },
      { timeout: 20000 },
    )
    .toBeTruthy();

  const rows = queryDbRows<{ id: string }>(
    "SELECT id::text AS id FROM workspaces WHERE name = :name OR slug = :slug LIMIT 1",
    { name, slug: slug ?? name.toLowerCase().replace(/[^a-z0-9-]+/g, "-") },
  );
  const pgWorkspaceId = rows[0]?.id ?? "";
  expect(pgWorkspaceId, `UUID PG18 introuvable dans workspaces pour name=${name}`).toBeTruthy();
  return { uiWorkspaceId, pgWorkspaceId };
}

/**
 * Crée une Direction + Équipe (sauf `skipOrgCreation`) puis un Espace via l'UI et retourne ses IDs.
 */
export async function createOrgAndWorkspaceWithId(
  page: Page,
  params: WorkspaceSetupParams,
): Promise<CreatedWorkspaceRef> {
  if (!params.skipOrgCreation) {
    await createBuAndTeamViaUi(page);
  }
  await createWorkspaceViaUi(page, params.name, params.slug);
  const { uiWorkspaceId, pgWorkspaceId } = await resolveWorkspaceIds(
    page,
    params.name,
    params.slug,
  );
  return {
    uiWorkspaceId,
    pgWorkspaceId,
    name: params.name,
    slug: params.slug,
  };
}

/** Resolve the active space ID from the current URL or `GET /api/v1/workspaces`. */
export async function resolveDefaultWorkspaceId(
  page: Page,
  options: { readonly preferNonPersonal?: boolean } = {},
): Promise<string> {
  const urlMatch = page.url().match(/\/spaces\/([^/?#]+)/);
  if (urlMatch?.[1] && !options.preferNonPersonal) {
    return decodeURIComponent(urlMatch[1]);
  }
  const token = await getBearerTokenFromSession(page);
  let resolved = "";
  await expect
    .poll(
      async () => {
        const res = await apiGet<{
          workspaces?: Array<{ id?: string; is_personal?: boolean }>;
        }>(page, "/api/v1/workspaces", { token });
        if (!res.ok()) return "";
        const list = (await res.json()).workspaces ?? [];
        const preferred = options.preferNonPersonal
          ? list.find((w) => !w.is_personal && w.id) ?? list.find((w) => w.id)
          : list.find((w) => w.id);
        resolved = preferred?.id ?? "";
        return resolved;
      },
      { timeout: 20000 },
    )
    .toBeTruthy();
  return resolved;
}

/** Open `/spaces/$wsId/sources` and wait for the master sources table. */
export async function openWorkspaceSourcesPage(
  page: Page,
  workspaceId: string,
): Promise<void> {
  await page.goto(`/spaces/${encodeURIComponent(workspaceId)}/sources`);
  await expect(page.getByTestId("space-sources-route-view")).toBeVisible({
    timeout: 30000,
  });
  await expect(page.getByTestId("workspace-sources-master-table-root")).toBeVisible({
    timeout: 15000,
  });
}

/** Switch to the Glossary & Business Rules view at `/spaces/$wsId/glossary`. */
export async function openWorkspaceGlossaryTab(page: Page): Promise<void> {
  const wsId = await resolveDefaultWorkspaceId(page);
  await page.goto(`/spaces/${encodeURIComponent(wsId)}/glossary`);
  await expect(page.getByTestId("workspace-glossary-and-ontology-tab")).toBeVisible({
    timeout: 15000,
  });
}

/** Navigate to `/organization?tab=glossary` and optionally activate Explorer or Proposals. */
export async function openOntologyPage(
  page: Page,
  tab: OntologyTabKey = "EXPLORER",
): Promise<void> {
  await page.goto("/organization?tab=glossary");
  await expect(page.getByTestId("ontology-tab-explorer")).toBeVisible({ timeout: 30000 });
  if (tab === "PROPOSALS") {
    await page.getByTestId("ontology-tab-proposals").click();
    await expect(page.getByTestId("ontology-promotions-proposals-tab")).toBeVisible({
      timeout: 15000,
    });
  }
}

/** Navigate to `/admin?tab=packs` (catalog) or `/spaces/$wsId/agents` and select the requested tab. */
export async function openCatalogOrAgentsPage(
  page: Page,
  options: {
    readonly route?: "/catalog" | "/agents";
    readonly tab?: CatalogAgentsTabKey;
    readonly workspaceId?: string;
  } = {},
): Promise<void> {
  const route = options.route ?? "/catalog";
  if (route === "/catalog") {
    await openSettingsTabViaUi(page, "packs");
    await expect(page.getByTestId("catalog-explorer-panel")).toBeVisible({
      timeout: 30000,
    });
    return;
  }
  const wsId = options.workspaceId ?? (await resolveDefaultWorkspaceId(page));
  await page.goto(`/spaces/${encodeURIComponent(wsId)}/agents`);
  await expect(page.getByTestId("agents-and-skills-manager-view")).toBeVisible({
    timeout: 30000,
  });
  if (options.tab) {
    const tabTestId = `agents-subview-tab-${options.tab.toLowerCase()}`;
    await page.getByTestId(tabTestId).click();
  }
}

/** Navigate to `/admin?tab=packs` (declarative packs registry `packs/<domain>/`). */
export async function openPacksRegistryPage(page: Page): Promise<void> {
  await openSettingsTabViaUi(page, "packs");
  await expect(page.getByTestId("packs-registry-v2-page")).toBeVisible({ timeout: 30000 });
}

/** Navigue vers `/admin` puis active l'onglet `packs` (`SettingsPacksSection`). */
export async function openSettingsPacksTab(page: Page): Promise<void> {
  await openSettingsTabViaUi(page, "packs");
  await expect(page.getByTestId("settings-packs-section")).toBeVisible({ timeout: 15000 });
}

/** Navigue vers `/wizards` et attend le runner durable. */
export async function openWizardsPage(page: Page): Promise<void> {
  await page.goto("/wizards");
  await expect(page.getByTestId("wizards-route-page")).toBeVisible({ timeout: 30000 });
  await expect(page.getByTestId("durable-wizard-runner")).toBeVisible({ timeout: 15000 });
}

/**
 * Re-select a workspace via the Space-Centric sidebar or Space Switcher after a cold reload
 * and optionally wait for the Assistant workspace overview request to complete.
 */
export async function selectWorkspaceInSidebar(
  page: Page,
  workspaceIdentifier: { readonly workspaceId?: string; readonly workspaceName: string },
  options: { readonly waitForAssistantOverview?: boolean } = {},
): Promise<string> {
  let targetWsId = workspaceIdentifier.workspaceId ?? "";
  if (!targetWsId) {
    const resolved = await resolveWorkspaceIds(page, workspaceIdentifier.workspaceName);
    targetWsId = resolved.uiWorkspaceId;
  }
  expect(
    targetWsId,
    `Missing workspaceId for workspace ${workspaceIdentifier.workspaceName}`,
  ).toBeTruthy();

  const isMobile = (page.viewportSize()?.width ?? 1440) < 768;
  if (isMobile) {
    const toggle = page.getByTestId("mobile-menu-drawer-toggle");
    if ((await toggle.count()) > 0 && (await toggle.isVisible())) {
      await toggle.click();
    }
  }

  const triggerSelection = async (): Promise<void> => {
    const switcher = page.getByTestId("sidebar-space-switcher-trigger");
    if ((await switcher.count()) > 0 && (await switcher.isVisible())) {
      await switcher.click();
      const option = page.getByTestId(`space-switcher-option-${targetWsId}`);
      await expect(option).toBeVisible({ timeout: 15000 });
      await option.click();
      return;
    }
    const spaceBtn = page.getByTestId(`sidebar-space-item-${targetWsId}`);
    if ((await spaceBtn.count()) > 0 && (await spaceBtn.isVisible())) {
      await spaceBtn.click();
      return;
    }
    await page.goto(`/spaces/${encodeURIComponent(targetWsId)}/assistant`);
  };

  if (options.waitForAssistantOverview) {
    const [overviewRes] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes(`/api/v1/assistant/workspaces/${targetWsId}/overview`) &&
          r.request().method() === "GET",
        { timeout: 30000 },
      ),
      triggerSelection(),
    ]);
    expect(overviewRes.status()).toBeLessThan(400);
  } else {
    await triggerSelection();
  }
  await expect(page.getByTestId(`space-route-shell-${targetWsId}`)).toBeVisible({
    timeout: 20000,
  });
  return targetWsId;
}

/**
 * Attach any missing jira/confluence/git datasources and activate `sdlc` with bound slots on `workspacePgId`.
 */
export async function activateSdlcPackWithBoundSlots(
  page: Page,
  options: {
    readonly token: string;
    readonly workspacePgId: string;
    readonly suffix: string;
    readonly existingGitDsId?: string;
  },
): Promise<void> {
  const { token, workspacePgId, suffix } = options;
  await configureActiveEmbeddingModelViaApi(page);
  const attachDatasource = async (payload: Record<string, unknown>): Promise<string> => {
    const res = await apiPost<{ id?: string }>(
      page,
      `/api/v1/workspaces/${encodeURIComponent(workspacePgId)}/datasources`,
      { token, data: payload },
    );
    expect([200, 201]).toContain(res.status());
    const id = (await res.json()).id ?? "";
    expect(id).toBeTruthy();
    return id;
  };

  const jiraDsId = await attachDatasource({
    alias: `jira-${suffix}`,
    scheme: "jira",
    uri: `https://jira.internal.orcia/projects/${suffix.toUpperCase()}`,
    source_nature: "WORK_TRACKER",
    target_scope: suffix.toUpperCase(),
    target_ref: suffix.toUpperCase(),
    sync_mode: "WEBHOOK_PUSH",
  });
  const confDsId = await attachDatasource({
    alias: `conf-${suffix}`,
    scheme: "confluence",
    uri: `https://confluence.internal.orcia/spaces/${suffix.toUpperCase()}`,
    source_nature: "DOCUMENT_KB",
    target_scope: suffix.toUpperCase(),
    target_ref: suffix.toUpperCase(),
    sync_mode: "WEBHOOK_PUSH",
  });
  const gitDsId =
    options.existingGitDsId ||
    (await attachDatasource({
      alias: `git-${suffix}`,
      scheme: "git",
      uri: `https://git.internal.orcia/${suffix}/repo.git`,
      source_nature: "SOURCE_CODE",
      target_scope: "main",
      target_ref: "refs/heads/main",
    }));

  const actRes = await apiPost(
    page,
    `/api/v1/workspaces/${encodeURIComponent(workspacePgId)}/packs/sdlc/activate`,
    {
      token,
      data: {
        allow_unbound: false,
        slot_bindings: [
          {
            slot_key: "jira-tracker",
            target_kind: "WORKSPACE_DATASOURCE",
            target_id: jiraDsId,
            connector_scheme: "jira",
          },
          {
            slot_key: "confluence-kb",
            target_kind: "WORKSPACE_DATASOURCE",
            target_id: confDsId,
            connector_scheme: "confluence",
          },
          {
            slot_key: "git-repo",
            target_kind: "WORKSPACE_DATASOURCE",
            target_id: gitDsId,
            connector_scheme: "git",
          },
        ],
      },
    },
  );
  expect(actRes.status()).toBe(200);
}
