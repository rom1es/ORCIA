// @vitest-environment jsdom
import type { UiManagedAgentItem, UiManagedSkillItem, UiWorkspacePackItem } from "@orcia/ui";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { SpaceNoActivePacksEmptyState } from "../features/spaces/SpaceNoActivePacksEmptyState";
import { ProcessesValueStreamOverviewCard } from "../features/processes/ProcessesValueStreamOverviewCard";
import {
  buildProcessRouteWithWorkspace,
  filterAgentsByActiveSpacePacks,
  filterSkillsByActiveSpacePacks,
  filterVsmsByActiveSpacePacks,
  filterWorkflowsByActiveSpacePacks,
} from "../features/spaces/spacePackScopeHelpers";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { epic31MockStore } from "./setup/vitestEpic31MockState";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const TEAM_WS_ID = "0195f332-0000-7000-8000-000000000201";
const EMPTY_WS_ID = "0195f332-0000-7000-8000-000000000202";

function seedTwoSpaces(roles: readonly string[]) {
  const email = "scoped-user@orcia.test";
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0195f332-0000-7000-8000-000000000020",
          name: "Core Product",
          slug: "core-product",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: TEAM_WS_ID,
          slug: "ws-docs-only",
          name: "Docs Space",
          ownerOrgUnitId: "0195f332-0000-7000-8000-000000000020",
          ownerOrgUnitName: "Core Product",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: EMPTY_WS_ID,
          slug: "ws-zero-packs",
          name: "Empty Space",
          ownerOrgUnitId: "0195f332-0000-7000-8000-000000000020",
          ownerOrgUnitName: "Core Product",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email, displayName: "Scoped User", roles: [...roles] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-332b", // pragma: allowlist secret
    email,
    displayName: "Scoped User",
    roles: [...roles],
    activeHat: roles[0] ?? "CONTRIBUTOR",
    readOnlyObserver: false,
  });
  epic31MockStore.wsStateMap[TEAM_WS_ID] = {
    sdlc: { is_active: false, priority_order: null, slot_bindings: [] },
    "orcia-docs": { is_active: true, priority_order: 1, slot_bindings: [] },
  };
  epic31MockStore.wsStateMap[EMPTY_WS_ID] = {
    sdlc: { is_active: false, priority_order: null, slot_bindings: [] },
    "orcia-docs": { is_active: false, priority_order: null, slot_bindings: [] },
  };
}

async function mountPath(path: string, locale: "fr" | "en" = "fr") {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { router, view };
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
  resetBackgroundAssistantStreamForTests();
});

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
  resetAuthSessionStore();
});

describe("Story 33.2b — Strict Pack-Scoped Agents & Processus + Empty States", () => {
  it("filters agents, skills, workflows, and VSMs strictly by active Space packs + custom Space-local items", () => {
    const activePacks: UiWorkspacePackItem[] = [
      {
        bundleId: "b-docs",
        packId: "orcia-pack-docs",
        slug: "orcia-docs",
        name: "Docs Pack",
        version: "1.0.0",
        bundleKind: "SYSTEM",
        scopeType: "GLOBAL",
        scopeId: "global",
        status: "PUBLISHED",
        archiveSha256: "a".repeat(64),
        description: "",
        isActive: true,
        priorityOrder: 1,
        declaredSlots: [],
        slotBindings: [],
        missingSlots: [],
        missingDatasourceSlots: [],
        readinessOk: true,
      },
    ];
    const agents: Partial<UiManagedAgentItem>[] = [
      { agentId: "ag-sdlc", slug: "sdlc", visibilityScope: "PACK", sourcePackKey: "orcia-pack-sdlc" },
      { agentId: "ag-docs", slug: "docs", visibilityScope: "PACK", sourcePackKey: "orcia-pack-docs" },
      { agentId: "ag-custom", slug: "custom", visibilityScope: "TEAM", sourcePackKey: null },
    ];
    const skills: Partial<UiManagedSkillItem>[] = [
      { skillId: "sk-sdlc", slug: "sk-s", visibilityScope: "PACK", packSlug: "sdlc" },
      { skillId: "sk-docs", slug: "sk-d", visibilityScope: "PACK", packSlug: "orcia-docs" },
      { skillId: "sk-custom", slug: "sk-c", visibilityScope: "PRIVATE" },
    ];
    expect(
      filterAgentsByActiveSpacePacks(agents as UiManagedAgentItem[], activePacks).map((a) => a.agentId),
    ).toEqual(["ag-docs", "ag-custom"]);
    expect(
      filterSkillsByActiveSpacePacks(skills as UiManagedSkillItem[], activePacks).map((s) => s.skillId),
    ).toEqual(["sk-docs", "sk-custom"]);
    expect(
      filterWorkflowsByActiveSpacePacks(
        [
          { id: "wf-sdlc", pack_id: "orcia-pack-sdlc" },
          { id: "wf-docs", pack_id: "orcia-pack-docs" },
          { id: "wf-custom", pack_id: "orcia-pack-custom" },
        ],
        activePacks,
      ).map((w) => w.id),
    ).toEqual(["wf-docs", "wf-custom"]);
    expect(
      filterVsmsByActiveSpacePacks(
        [
          { id: "vsm-sdlc", pack_id: "orcia-pack-sdlc" },
          { id: "vsm-docs", pack_id: "orcia-pack-docs" },
        ],
        activePacks,
      ).map((v) => v.id),
    ).toEqual(["vsm-docs"]);
    expect(buildProcessRouteWithWorkspace("/processes/vsm/v1", TEAM_WS_ID)).toBe(
      `/processes/vsm/v1?workspaceId=${encodeURIComponent(TEAM_WS_ID)}`,
    );
  });

  it("renders manager CTA vs non-manager clipboard copy in SpaceNoActivePacksEmptyState", async () => {
    const onNav = vi.fn();
    const { unmount } = render(
      <I18nProvider initialLocale="fr">
        <SpaceNoActivePacksEmptyState
          domain="agents"
          workspaceId={EMPTY_WS_ID}
          workspaceName="Empty Space"
          canManagePacks={true}
          onNavigateToPacks={onNav}
        />
      </I18nProvider>,
    );
    const activateBtn = screen.getByTestId("space-empty-packs-activate-btn");
    expect(activateBtn.textContent).toContain("Activer des packs →");
    fireEvent.click(activateBtn);
    expect(onNav).toHaveBeenCalledWith(`/spaces/${encodeURIComponent(EMPTY_WS_ID)}/packs`);

    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });
    unmount();
    render(
      <I18nProvider initialLocale="en">
        <SpaceNoActivePacksEmptyState
          domain="processes"
          workspaceId={EMPTY_WS_ID}
          workspaceName="Empty Space"
          canManagePacks={false}
          onNavigateToPacks={onNav}
        />
      </I18nProvider>,
    );
    expect(screen.queryByTestId("space-empty-packs-activate-btn")).toBeNull();
    const copyBtn = screen.getByTestId("space-empty-packs-copy-request-btn");
    expect(copyBtn.textContent).toContain("Copy request");
    fireEvent.click(copyBtn);
    expect(writeText).toHaveBeenCalledTimes(1);
    expect(await screen.findByTestId("space-empty-packs-copied-feedback")).toBeDefined();
  });

  it("scopes Space Agents without Admin 4-step MCP bench and shows Space MCP exposure only for managers", async () => {
    seedTwoSpaces(["TEAM_LEAD"]);
    await mountPath(`/spaces/${EMPTY_WS_ID}/agents`, "fr");

    expect(await screen.findByTestId("agents-no-active-packs-empty-state")).toBeDefined();
    expect(screen.getByTestId("space-empty-packs-activate-btn").textContent).toContain(
      "Activer des packs →",
    );
    // Admin 4-Step MCP Test Bench is never rendered in Space Agents
    expect(screen.queryByTestId("outbound-mcp-server-card")).toBeNull();
    expect(screen.queryByTestId("open-mcp-test-bench-btn")).toBeNull();

    // Manager sees SpaceGovernedMcpExposureCard in Connections tab
    fireEvent.click(screen.getByTestId("agents-subview-tab-connections"));
    expect(await screen.findByTestId("governed-mcp-exposure-panel")).toBeDefined();
    expect(screen.queryByTestId("outbound-mcp-server-card")).toBeNull();
  });

  it("shows empty packs notice without SDLC VSM fallback when Space Processus has 0 active packs", async () => {
    seedTwoSpaces(["CONTRIBUTOR"]);
    await mountPath(`/spaces/${EMPTY_WS_ID}/processes`, "fr");

    expect(await screen.findByTestId("processes-no-active-packs-empty-state")).toBeDefined();
    fireEvent.click(screen.getByTestId("processes-tab-value-stream"));
    expect(await screen.findByTestId("processes-vsm-no-active-packs-empty-state")).toBeDefined();
    expect(screen.queryByTestId("processes-hub-vsm-hero-card")).toBeNull();
    expect(screen.getByTestId("space-empty-packs-copy-request-btn").textContent).toContain(
      "Copier la demande",
    );
  });

  it("gates Space Processus while hydrating and never renders SDLC VSM fallback when activeCount > 0 && !vsmSummary", async () => {
    seedTwoSpaces(["CONTRIBUTOR"]);
    let releaseVsm!: () => void;
    const vsmGate = new Promise<void>((resolve) => { releaseVsm = resolve; });
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
      const path = new URL(url, "http://localhost").pathname;
      if (path === "/api/v1/vsm") {
        await vsmGate;
        return new Response(JSON.stringify({ items: [] }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      return originalFetch(input, init);
    });
    await mountPath(`/spaces/${TEAM_WS_ID}/processes`, "fr");
    expect(await screen.findByTestId("processes-space-hydrating")).toBeDefined();
    expect(screen.queryByTestId("processes-no-active-packs-empty-state")).toBeNull();
    fireEvent.click(screen.getByTestId("processes-tab-value-stream"));
    expect(await screen.findByTestId("processes-space-hydrating")).toBeDefined();
    expect(screen.queryByTestId("processes-hub-vsm-hero-card")).toBeNull();
    releaseVsm();
    expect(await screen.findByTestId("processes-space-empty-vsm")).toBeDefined();
    expect(screen.queryByTestId("processes-hub-vsm-hero-card")).toBeNull();
    cleanup();
    render(
      <I18nProvider initialLocale="en">
        <ProcessesValueStreamOverviewCard isFr={false} workspaceId={TEAM_WS_ID} vsmSummary={null} onOpenInteractiveVsm={vi.fn()} />
      </I18nProvider>,
    );
    expect(screen.queryByTestId("processes-hub-vsm-hero-card")).toBeNull();
  });
});
