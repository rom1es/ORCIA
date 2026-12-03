// @vitest-environment jsdom
import { OrciaProblemError } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  isPackSlotUnboundError,
  PackSlotUnboundInlineAlert,
} from "../components/PackSlotUnboundInlineAlert";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const TEAM_WS_ID = "0195f332-0000-7000-8000-000000000101";
const PERSONAL_WS_ID = "0195f332-0000-7000-8000-000000000102";

function seedSpacePacksFixture(options: {
  readonly roles: readonly string[];
  readonly readOnlyObserver?: boolean;
  readonly accessMode?: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
  readonly withAiModels?: boolean;
}) {
  const email = "user332a@orcia.test";
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: "0195f332-0000-7000-8000-000000000010",
          name: "Core Engineering",
          slug: "core-eng",
          kind: "TEAM",
          level: "TEAM",
          parentId: null,
          billingEnabled: true,
        },
      ],
      ...(options.withAiModels
        ? {
            ai_model_mappings: [
              { id: "chat-332a", scope_level: "GLOBAL", scope_id: null, inference_tier: "medium", usage: "chat", is_active: true, supports_tools: true, provider: "openai", model_name: "gpt-4o-mini" },
              { id: "emb-332a", scope_level: "GLOBAL", scope_id: null, inference_tier: "simple", usage: "embedding", is_active: true, provider: "openai", model_name: "text-embedding-3-small" },
            ],
          }
        : {}),
      workspaces: [
        {
          workspaceId: TEAM_WS_ID,
          slug: "ws-team-332a",
          name: "Team Alpha",
          ownerOrgUnitId: "0195f332-0000-7000-8000-000000000010",
          ownerOrgUnitName: "Core Engineering",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: options.accessMode ?? "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: PERSONAL_WS_ID,
          slug: `personal-${PERSONAL_WS_ID}`,
          name: "My Personal Lab",
          ownerUserId: email,
          visibilityMode: "PRIVATE_USER",
          lifecyclePhase: "BUILD",
          accessMode: options.accessMode ?? "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
    },
    { email, displayName: "User 33.2a", roles: [...options.roles] },
  );
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-332a", // pragma: allowlist secret
    email,
    displayName: "User 33.2a",
    roles: [...options.roles],
    activeHat: options.roles[0] ?? "CONTRIBUTOR",
    readOnlyObserver: Boolean(options.readOnlyObserver),
  });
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

describe("Story 33.2a — Soft Pack Activation, Role Gating & ERR_PACK_SLOT_UNBOUND Inline Alert", () => {
  it("soft-activates unbound sdlc pack via HTTP 200 with amber 'Sources à relier →' CTA and no 422 toast", async () => {
    seedSpacePacksFixture({ roles: ["TEAM_LEAD"] });
    const { router } = await mountPath(`/spaces/${TEAM_WS_ID}/packs`, "fr");

    const toggleBtn = (await screen.findByTestId("workspace-pack-toggle-sdlc")) as HTMLButtonElement;
    expect(toggleBtn.disabled).toBe(false);
    expect(screen.getByTestId("workspace-packs-active-counter").textContent).toContain("1 / 2");

    fireEvent.click(toggleBtn);

    const connectBadge = await screen.findByTestId("workspace-pack-connect-sources-sdlc");
    expect(connectBadge.textContent).toContain("Sources à relier →");
    expect(screen.getByTestId("workspace-packs-active-counter").textContent).toContain("2 / 2");
    expect(screen.queryByTestId("workspace-packs-error-alert")).toBeNull();
    expect(screen.queryByTestId("workspace-packs-slot-unbound-alert")).toBeNull();
    expect(screen.getByTestId("workspace-pack-slot-req-sdlc-git_repo").textContent).toContain(
      "(à relier)",
    );

    fireEvent.click(connectBadge);
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${TEAM_WS_ID}/sources`);
    });
    expect(await screen.findByTestId("space-sources-missing-pack-slots-banner")).toBeDefined();
  });

  it("gates Team Space packs as read-only for Contributor with functional 'Copier la demande', while allowing Personal Space management", async () => {
    const writeTextMock = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: writeTextMock },
      configurable: true,
    });

    seedSpacePacksFixture({ roles: ["CONTRIBUTOR"] });
    await mountPath(`/spaces/${TEAM_WS_ID}/packs`, "fr");

    const contributorNotice = await screen.findByTestId("workspace-packs-contributor-notice");
    expect(contributorNotice).toBeDefined();
    const contribToggle = (await screen.findByTestId(
      "workspace-pack-toggle-sdlc",
    )) as HTMLButtonElement;
    expect(contribToggle.disabled).toBe(true);

    fireEvent.click(screen.getByTestId("workspace-packs-copy-request-btn"));
    expect(writeTextMock).toHaveBeenCalledTimes(1);
    expect(writeTextMock.mock.calls[0]?.[0]).toContain("Team Alpha");
    expect(await screen.findByTestId("workspace-packs-copy-feedback")).toBeDefined();

    cleanup();
    await mountPath(`/spaces/${PERSONAL_WS_ID}/packs`, "en");
    const personalToggle = (await screen.findByTestId(
      "workspace-pack-toggle-sdlc",
    )) as HTMLButtonElement;
    expect(personalToggle.disabled).toBe(false);
    expect(screen.queryByTestId("workspace-packs-contributor-notice")).toBeNull();
  });

  it("matches structured ERR_PACK_SLOT_UNBOUND metadata without English regex and renders bilingual Sources CTA in Processes & Assistant", async () => {
    const problem = new OrciaProblemError({
      type: "https://orcia.io/problems/pack-slot-unbound",
      title: "Required slot unbound",
      status: 422,
      detail: "Unbound datasource slot",
      error_code: "ERR_PACK_SLOT_UNBOUND",
      trace_id: "0195f332000070008000000000000001",
      missing_slots: ["git_repo"],
      missing_datasource_slots: [
        { slot_id: "git_repo", connector_scheme: "git", required: true, label: "Dépôt Git principal" },
      ],
    } as never);

    expect(isPackSlotUnboundError(problem)).toBe(true);
    expect(isPackSlotUnboundError({ type: "https://orcia.io/problems/pack-slot-unbound" })).toBe(true);
    expect(isPackSlotUnboundError(new Error("Missing slot git_repo"))).toBe(false);

    const onNav = vi.fn();
    render(
      <I18nProvider initialLocale="en">
        <PackSlotUnboundInlineAlert
          error={problem}
          workspaceId={TEAM_WS_ID}
          onNavigateToSources={onNav}
        />
      </I18nProvider>,
    );
    const alertCta = screen.getByTestId("pack-slot-unbound-connect-sources-btn");
    expect(alertCta.textContent).toBe("Connect source in Sources →");
    fireEvent.click(alertCta);
    expect(onNav).toHaveBeenCalledWith(`/spaces/${TEAM_WS_ID}/sources`);
    cleanup();

    // Wire in ProcessesHubPage on 422 ERR_PACK_SLOT_UNBOUND workflow run launch
    seedSpacePacksFixture({ roles: ["TEAM_LEAD"] });
    const { epic31MockStore } = await import("./setup/vitestEpic31MockState");
    epic31MockStore.wsStateMap[TEAM_WS_ID] = {
      sdlc: { is_active: true, priority_order: 1, slot_bindings: [] },
      "orcia-docs": { is_active: true, priority_order: 2, slot_bindings: [] },
    };
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : (input as Request).url;
      if (url.includes("/api/v1/workflows/v2/") && url.endsWith("/runs") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            type: "https://orcia.io/problems/pack-slot-unbound",
            title: "Slot non relié",
            status: 422,
            detail: "Connecteur requis manquant",
            error_code: "ERR_PACK_SLOT_UNBOUND",
            missing_slots: ["git_repo"],
            missing_datasource_slots: [
              { slot_id: "git_repo", connector_scheme: "git", required: true, label: "Dépôt Git" },
            ],
          }),
          { status: 422, headers: { "Content-Type": "application/problem+json" } },
        );
      }
      return origFetch(input, init);
    });

    const { router } = await mountPath(`/spaces/${TEAM_WS_ID}/processes`, "fr");
    fireEvent.click(await screen.findByTestId("processes-tab-catalog"));
    const launchBtn = await screen.findByTestId("execute-workflow-btn-wf-01-qualification-prd");
    fireEvent.click(launchBtn);

    const hubAlert = await screen.findByTestId("processes-hub-pack-slot-unbound-alert");
    expect(hubAlert.textContent).toContain("Relier la source dans Sources →");
    expect(hubAlert.textContent).toContain("Dépôt Git");
    fireEvent.click(screen.getByTestId("pack-slot-unbound-connect-sources-btn"));
    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/spaces/${TEAM_WS_ID}/sources`);
    });
  });

  it("renders and clears ERR_PACK_SLOT_UNBOUND alert in InboxFeaturePanel across subsequent plain assistant turns", async () => {
    seedSpacePacksFixture({ roles: ["TEAM_LEAD"], withAiModels: true });
    let turnAttempt = 0;
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : (input as Request).url;
      if (url.endsWith("/api/v1/assistant/turns") && init?.method === "POST") {
        turnAttempt += 1;
        if (turnAttempt === 1) {
          return new Response(
            JSON.stringify({
              type: "https://orcia.io/problems/pack-slot-unbound",
              title: "Slot non relié",
              status: 422,
              detail: "Connecteur requis manquant",
              error_code: "ERR_PACK_SLOT_UNBOUND",
              missing_slots: ["git_repo"],
              missing_datasource_slots: [{ slot_id: "git_repo", connector_scheme: "git", required: true, label: "Dépôt Git" }],
            }),
            { status: 422, headers: { "Content-Type": "application/problem+json" } },
          );
        }
      }
      return origFetch(input, init);
    });

    await mountPath(`/spaces/${TEAM_WS_ID}/assistant`, "fr");
    await screen.findByTestId("assistant-model-and-effort-picker-trigger");
    const input = (await screen.findByTestId("assistant-three-speed-input")) as HTMLInputElement;
    fireEvent.change(input, { target: { value: "Lance une revue SDLC" } });
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));

    const unboundAlert = await screen.findByTestId("assistant-pack-slot-unbound-alert");
    expect(unboundAlert.textContent).toContain("Relier la source dans Sources →");
    expect(unboundAlert.textContent).toContain("Dépôt Git");

    fireEvent.change(screen.getByTestId("assistant-three-speed-input"), { target: { value: "Question simple sans pack" } });
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));

    await waitFor(() => {
      expect(turnAttempt).toBe(2);
      expect(screen.queryByTestId("assistant-pack-slot-unbound-alert")).toBeNull();
    });
  });
});
