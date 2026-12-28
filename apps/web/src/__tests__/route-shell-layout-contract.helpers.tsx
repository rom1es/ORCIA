import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { render, waitFor } from "@testing-library/react";
import React from "react";
import { expect, vi } from "vitest";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { seedVitestPlatformSetupState } from "./vitest.setup";
import { seedVitestOntologyState } from "./vitestOntologyMockHandlers";

export const CONTRACT_BU_ID = "0195f600-0000-7000-8000-000000000001";
export const CONTRACT_TEAM_ID = "0195f600-0000-7000-8000-000000000002";
export const CONTRACT_WS_ID = "0195f600-0000-7000-8000-000000000003";
export const CONTRACT_WF_ID = "wf-01-qualification-prd";
export const CONTRACT_RUN_ID = "run-s6-contract";
export const CONTRACT_VSM_ID = "vsm-portal-core-idea-to-prod";

export const PLATFORM_ROUTES: readonly string[] = [
  "/cockpit",
  "/organization",
  "/glossary",
  "/finops",
  "/admin",
  "/help",
  "/profile",
  "/activity",
];

export const SPACE_ROUTES: readonly string[] = [
  `/spaces/${CONTRACT_WS_ID}/assistant`,
  `/spaces/${CONTRACT_WS_ID}/processes`,
  `/spaces/${CONTRACT_WS_ID}/process-studio`,
  `/spaces/${CONTRACT_WS_ID}/reviews`,
  `/spaces/${CONTRACT_WS_ID}/deliverables`,
  `/spaces/${CONTRACT_WS_ID}/sources`,
  `/spaces/${CONTRACT_WS_ID}/agents`,
  `/spaces/${CONTRACT_WS_ID}/glossary`,
  `/spaces/${CONTRACT_WS_ID}/packs`,
  `/spaces/${CONTRACT_WS_ID}/settings`,
];

export const PROCESS_ROUTES: readonly string[] = [
  `/processes/studio/${CONTRACT_WF_ID}`,
  `/processes/runs/${CONTRACT_RUN_ID}`,
  `/processes/vsm/${CONTRACT_VSM_ID}`,
];

export interface NavItemExpectation {
  readonly key: string;
  readonly expectedPath: string;
  readonly expectedBreadcrumb: string;
}

export const PLATFORM_NAV_ITEMS: readonly NavItemExpectation[] = [
  { key: "cockpit", expectedPath: "/cockpit", expectedBreadcrumb: "Cockpit" },
  { key: "organization", expectedPath: "/organization", expectedBreadcrumb: "Mon Organisation" },
  { key: "glossary", expectedPath: "/glossary", expectedBreadcrumb: "Mon Glossaire" },
  { key: "finops", expectedPath: "/finops", expectedBreadcrumb: "FinOps" },
  { key: "admin", expectedPath: "/admin", expectedBreadcrumb: "Administration" },
  { key: "help", expectedPath: "/help", expectedBreadcrumb: "Aide" },
];

export const SPACE_NAV_ITEMS: readonly NavItemExpectation[] = [
  { key: "assistant", expectedPath: `/spaces/${CONTRACT_WS_ID}/assistant`, expectedBreadcrumb: "Mon Assistant" },
  { key: "processes", expectedPath: `/spaces/${CONTRACT_WS_ID}/processes`, expectedBreadcrumb: "Mes Processus" },
  { key: "process-studio", expectedPath: `/spaces/${CONTRACT_WS_ID}/process-studio`, expectedBreadcrumb: "Processus" },
  { key: "reviews", expectedPath: `/spaces/${CONTRACT_WS_ID}/reviews`, expectedBreadcrumb: "Mes Revues" },
  { key: "deliverables", expectedPath: `/spaces/${CONTRACT_WS_ID}/deliverables`, expectedBreadcrumb: "Mes Livrables" },
  { key: "sources", expectedPath: `/spaces/${CONTRACT_WS_ID}/sources`, expectedBreadcrumb: "Mes Sources" },
  { key: "agents", expectedPath: `/spaces/${CONTRACT_WS_ID}/agents`, expectedBreadcrumb: "Agents" },
  { key: "glossary", expectedPath: `/spaces/${CONTRACT_WS_ID}/glossary`, expectedBreadcrumb: "Glossaire" },
  { key: "packs", expectedPath: `/spaces/${CONTRACT_WS_ID}/packs`, expectedBreadcrumb: "Packs" },
  { key: "settings", expectedPath: `/spaces/${CONTRACT_WS_ID}/settings`, expectedBreadcrumb: "Paramètres" },
];

export function seedRouteShellContractState(): void {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: CONTRACT_BU_ID,
          name: "BU Contract",
          slug: "bu-contract",
          kind: "BU",
          level: "BU",
          parentId: null,
          billingEnabled: true,
        },
        {
          id: CONTRACT_TEAM_ID,
          name: "Team Shell",
          slug: "team-shell",
          kind: "TEAM",
          level: "TEAM",
          parentId: CONTRACT_BU_ID,
          billingEnabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: CONTRACT_WS_ID,
          slug: "space-shell-contract",
          name: "Espace Contract Shell",
          ownerOrgUnitId: CONTRACT_TEAM_ID,
          ownerOrgUnitName: "Team Shell",
          visibilityMode: "STANDARD",
          lifecyclePhase: "RUN",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      llm_tiers: [
        {
          id: "llm-s6-contract",
          provider: "openai",
          model_id: "gpt-4o-mini",
          tier: "standard",
          enabled: true,
        },
      ],
      packs: [{ packKey: "orcia-pack-sdlc", status: "PUBLISHED" }],
    },
    { email: "admin-s6@orcia.test", displayName: "Admin S6", roles: ["PLATFORM_ADMIN"] },
  );

  seedVitestOntologyState([], []);

  backendState.workflowV2Runs.set(CONTRACT_RUN_ID, {
    run_id: CONTRACT_RUN_ID,
    workspace_id: CONTRACT_WS_ID,
    workflow_id: CONTRACT_WF_ID,
    workflow_slug: CONTRACT_WF_ID,
    workflow_version: "2.3.0",
    orchestration_type: "deterministic_dbos",
    execution_mode: "native_orcia",
    status: "WAITING_SUBSTEP_HITL",
    iteration: 1,
    reentry_mode: "initial",
    current_sub_step_index: 1,
    inputs: {},
    launch_metadata: {
      instance_title: "Contract Run S6",
      context: "Layout invariant verification",
      target_end_date: "2026-12-30",
      step_milestones: [],
    },
    mcp_context_bundle: null,
    sub_step_records: [
      { sub_step_id: "s1", sub_step_name: "Cadrage", status: "COMPLETED", iteration: 1 },
      { sub_step_id: "s2", sub_step_name: "Validation", status: "WAITING_CHECKPOINT", iteration: 1 },
    ],
    gate_report: null,
    final_artifact_pointer: null,
    reflexive_execution_id: null,
    trace_events: [],
    return_loop_target_step_num: null,
    return_loop_remarks: null,
    audit_trail: [{ event: "RUN_STARTED", actor_id: "u-admin-s6", at_iso: "2026-12-27T10:00:00Z" }],
  } as never);

  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-s6", // pragma: allowlist secret
    email: "admin-s6@orcia.test",
    displayName: "Admin S6",
    roles: ["PLATFORM_ADMIN"],
    activeHat: "ARCHITECT",
    readOnlyObserver: false,
    mustChangePassword: false,
  });

  const origFetch = globalThis.fetch;
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = typeof input === "string" ? input : (input as Request).url;
    if (url.includes("/api/v1/users/me/preferences") && (!init?.method || init.method === "GET")) {
      return new Response(
        JSON.stringify({
          theme: "light",
          locale: "fr",
          default_assistant_hat: "ARCHITECT",
          auto_open_contextual_help: false,
          notifications_enabled: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    return origFetch(input, init);
  });
}

export async function mountRouteThroughRealShell(initialPath: string) {
  Object.defineProperty(window, "innerWidth", {
    configurable: true,
    writable: true,
    value: 1440,
  });
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { ...view, router };
}

export function findValidFlexScrollNode(workspace: HTMLElement): HTMLElement | null {
  const candidates = Array.from(
    workspace.querySelectorAll<HTMLElement>("[class*='overflow-y-auto']"),
  );
  for (const node of candidates) {
    let cursor: HTMLElement | null = node;
    let hasMinH0FlexAncestor = false;
    while (cursor && cursor !== workspace.parentElement) {
      const cls = typeof cursor.className === "string" ? cursor.className : "";
      if (cls.includes("min-h-0") && (cls.includes("flex") || cls.includes("grid"))) {
        hasMinH0FlexAncestor = true;
        break;
      }
      cursor = cursor.parentElement;
    }
    if (hasMinH0FlexAncestor) {
      return node;
    }
  }
  return null;
}

export async function assertRouteLayoutContract(
  workspace: HTMLElement,
  route: string,
): Promise<void> {
  expect(
    workspace.getAttribute("data-integrated-layout"),
    `${route}: expected data-integrated-layout="true"`,
  ).toBe("true");
  expect(
    workspace.style.overflowY,
    `${route}: expected main overflowY="hidden"`,
  ).toBe("hidden");

  await waitFor(
    () => {
      const integratedHeaders = workspace.querySelectorAll(
        "header.orcia-ds-integrated-page-header",
      );
      expect(
        integratedHeaders,
        `${route}: expected exactly 1 header.orcia-ds-integrated-page-header`,
      ).toHaveLength(1);
    },
    { timeout: 10000 },
  );

  expect(
    workspace.querySelectorAll(
      "header.orcia-ds-page-header:not(.orcia-ds-integrated-page-header)",
    ),
    `${route}: legacy OrciaPageHeader is forbidden inside integrated workspace`,
  ).toHaveLength(0);

  expect(
    workspace.querySelectorAll("header.orcia-bento-card, header .orcia-bento-card"),
    `${route}: legacy .orcia-bento-card header chrome is forbidden`,
  ).toHaveLength(0);

  expect(
    findValidFlexScrollNode(workspace),
    `${route}: expected an overflow-y-auto descendant inside a min-h-0 flex ancestor`,
  ).not.toBeNull();
}
