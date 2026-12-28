// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import {
  readCachedAgentsAndSkills,
  writeCachedAgentsAndSkills,
} from "../components/agentsAndSkillsBridgeStore";
import { clearPlatformSetupStorage } from "../components/platformSetupStore";
import { ShellContainer } from "../components/ShellContainer";
import { useSyncManagedAgentsCache } from "../components/useSyncManagedAgentsCache";
import { CatalogFeaturePanel } from "../features/catalog";
import { buildAssistantAutocompleteSuggestions } from "../features/inbox/assistantAutocompleteHelpers";
import { I18nProvider } from "../i18n";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

function SyncHarness({ workspaceId }: { readonly workspaceId?: string }) {
  const [tick, agents] = useSyncManagedAgentsCache("fr", "Markdown", workspaceId);
  return (
    <div data-testid="sync-harness" data-tick={String(tick)}>
      {agents.map((a) => a.handle).join(",")}
    </div>
  );
}

describe("Managed Agents Cache Isolation & Card Activation Error Feedback", () => {
  beforeEach(() => {
    resetVitestApiBackend();
    clearPlatformSetupStorage();
    seedVitestPlatformSetupState(
      {
        packs: [{ packKey: "orcia-pack-sdlc", status: "PUBLISHED" }],
        workspaces: [
          {
            workspaceId: "0192c4e0-0000-7000-8000-000000000201",
            name: "Workspace A",
            visibilityMode: "STANDARD",
            ownerOrgUnitName: "Équipe Plateforme",
            lifecyclePhase: "BUILD",
            suggestedWorkflows: [],
            accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
            finopsCostUsd: 0,
          },
        ],
      },
      {
        email: "marc.lead@orcia.test",
        displayName: "Marc Lead",
        roles: ["PLATFORM_ADMIN"],
      },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "marc.lead@orcia.test",
      displayName: "Marc Lead",
      roles: ["PLATFORM_ADMIN"],
      activeHat: "TEAM_LEAD",
      readOnlyObserver: false,
    });
  });

  afterEach(() => {
    cleanup();
  });

  it("never falls back to unscoped cache on wsA -> wsB switch or pre-hydration cold load", async () => {
    const wsA = "0192c4e0-0000-7000-8000-000000000201";
    const wsB = "0192c4e0-0000-7000-8000-000000000202";
    writeCachedAgentsAndSkills({
      skills: [],
      agents: [
        {
          agentId: "agent-stale-unscoped",
          slug: "stale-unscoped",
          handle: "@stale-unscoped",
          name: "Stale Unscoped",
          roleMission: "Leaked",
          instructions: "Leaked",
          thinkingLevel: "simple",
          skillIds: [],
          lastExecutionOutput: null,
          visibilityScope: "TEAM",
          enabledOnWorkspace: true,
          mcpExposed: false,
          lifecycleStatus: "ACTIVE",
          testBenchStatus: "PASSED",
          testBenchValidated: true,
        },
      ],
    });
    expect(readCachedAgentsAndSkills(wsB).agents).toEqual([]);

    const originalFetch = globalThis.fetch;
    const requestedUrls: string[] = [];
    globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/agents-and-skills")) {
        requestedUrls.push(url);
        const isWsA = url.includes(wsA);
        const agents = isWsA
          ? [
              {
                agent_id: "agent-poete-a",
                slug: "poete-a",
                handle: "@poete-a",
                name: "Poète A",
                role_mission: "WS A",
                instructions: "WS A",
                thinking_level: "simple",
                skill_ids: [],
                visibility_scope: "TEAM",
                enabled_in_workspace: true,
                mcp_exposed: false,
                lifecycle_status: "ACTIVE",
                test_bench_status: "PASSED",
                test_bench_validated: true,
              },
            ]
          : [];
        return new Response(
          JSON.stringify({ agents, skills: [], trace_id: "t-sync" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return originalFetch(input, init);
    }) as typeof fetch;

    try {
      const { rerender } = render(<SyncHarness workspaceId="" />);
      expect(screen.getByTestId("sync-harness").textContent).toBe("");
      expect(requestedUrls).toEqual([]);

      rerender(<SyncHarness workspaceId={wsA} />);
      await waitFor(() => {
        expect(screen.getByTestId("sync-harness").textContent).toContain("@poete-a");
      });
      expect(buildAssistantAutocompleteSuggestions([], true, wsA).map((s) => s.token)).toContain(
        "@poete-a",
      );

      rerender(<SyncHarness workspaceId={wsB} />);
      await waitFor(() => {
        expect(requestedUrls.some((u) => u.includes(wsB))).toBe(true);
        expect(screen.getByTestId("sync-harness").textContent).toBe("");
      });
      const wsBTokens = buildAssistantAutocompleteSuggestions([], true, wsB).map((s) => s.token);
      expect(wsBTokens).not.toContain("@poete-a");
      expect(wsBTokens).not.toContain("@stale-unscoped");
      expect(readCachedAgentsAndSkills().agents.map((a) => a.slug)).toEqual(["stale-unscoped"]);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("shows visible page [role='alert'] and rolls back badge when 1-click card activate fails with 422", async () => {
    const client = createOrciaApiClient({ baseUrl: "", locale: "fr" });
    await client.upsertAgent({
      agent_id: "agent-poete",
      name: "Poète",
      role_mission: "Répondre en poésie",
      instructions: "Répond toujours en vers.",
      thinking_level: "simple",
      skill_ids: [],
    });

    render(
      <I18nProvider initialLocale="fr">
        <ShellContainer>
          <CatalogFeaturePanel />
        </ShellContainer>
      </I18nProvider>,
    );

    const activateBtn = await screen.findByTestId("activate-agent-btn-agent-poete");
    const originalFetch = globalThis.fetch;
    globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/governance") && (init?.method ?? "GET").toUpperCase() === "PATCH") {
        return new Response(
          JSON.stringify({
            type: "https://orcia.io/problems/err-draft-agent-lifecycle-blocked",
            title: "Agent lifecycle blocked",
            status: 422,
            detail: "Banc de Test requis avant activation.",
            error_code: "ERR_DRAFT_AGENT_LIFECYCLE_BLOCKED",
          }),
          { status: 422, headers: { "Content-Type": "application/problem+json" } },
        );
      }
      return originalFetch(input, init);
    }) as typeof fetch;

    try {
      fireEvent.click(activateBtn);
      await waitFor(() => {
        const alert = screen.getByTestId("agents-lifecycle-inline-error");
        expect(alert.getAttribute("role")).toBe("alert");
        expect(alert.textContent).toContain("Banc de Test requis");
        expect(screen.getByTestId("agent-lifecycle-badge-agent-poete").textContent).toContain(
          "Brouillon",
        );
      });
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});
