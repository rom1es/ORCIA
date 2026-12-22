import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { writeAssistantPrefillPrompt, resetCachedAgentsAndSkillsForTest } from "../components/agentsAndSkillsBridgeStore";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import {
  clearAssistantFoldersAndPrefsStorage,
  readSavedActiveConversationId,
  readSavedActiveFolderId,
  writeSavedActiveConversationId,
  writeSavedActiveFolderId,
} from "../features/inbox/assistantFoldersAndPrefsStore";
import { clearSavedAssistantConversationsStorage } from "../features/inbox/savedConversationsStore";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ALPHA = "0195f000-0000-7000-8000-000000000401";
const WS_BETA = "0195f000-0000-7000-8000-000000000402";
const TEAM_ID = "0192c4e0-0000-7000-8000-000000000103";

function seedTwoSpaces(role: "PLATFORM_ADMIN" | "CONTRIBUTOR" = "PLATFORM_ADMIN") {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: TEAM_ID,
          name: "Équipe Produit",
          slug: "equipe-produit",
          kind: "TEAM",
          parent_id: null,
          billing_enabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: WS_ALPHA,
          name: "Espace Alpha",
          slug: "espace-alpha",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: WS_BETA,
          name: "Espace Beta",
          slug: "espace-beta",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      ai_model_mappings: [
        {
          id: "chat-1",
          scope_level: "GLOBAL",
          scope_id: null,
          inference_tier: "medium",
          usage: "chat",
          is_active: true,
          supports_tools: true,
          provider: "openai",
          model_name: "gpt-4o-mini",
        },
        {
          id: "emb-1",
          scope_level: "GLOBAL",
          scope_id: null,
          inference_tier: "simple",
          usage: "embedding",
          is_active: true,
          provider: "openai",
          model_name: "text-embedding-3-small",
        },
      ],
    },
    {
      email: role === "PLATFORM_ADMIN" ? "admin@orcia.test" : "contrib@orcia.test",
      displayName: role === "PLATFORM_ADMIN" ? "Admin" : "Contributor",
      roles: [role],
    },
  );
  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    isHydrating: false,
    email: role === "PLATFORM_ADMIN" ? "admin@orcia.test" : "contrib@orcia.test",
    displayName: role === "PLATFORM_ADMIN" ? "Admin" : "Contributor",
    roles: [role],
    activeHat: role,
  });
}

async function mountAppAt(initialPath: string) {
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

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  resetCachedAgentsAndSkillsForTest();
  clearSavedAssistantConversationsStorage();
  clearAssistantFoldersAndPrefsStorage();
  resetBackgroundAssistantStreamForTests();
  resetAuthSessionStore();
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("Mon Assistant — Full-Height Canvas, 240px History Drawer, Single Reply Bubble & UX Fixes", () => {
  it("renders full-height canvas with collapsible 240px Historique drawer, single reply bubble without unrequested draft card, and Continue in Process routing", async () => {
    seedTwoSpaces("PLATFORM_ADMIN");
    backendState.assistantThreads = [
      {
        thread_id: "thread-alpha-1",
        workspace_id: WS_ALPHA,
        folder_id: null,
        creator_user_id: "u1",
        last_author_user_id: "u1",
        title: "Analyse architecture Alpha",
        thread_summary: "Synthèse Alpha",
        turn_count: 1,
      },
    ];
    backendState.assistantThreadMessages = [
      {
        message_id: "m-u1",
        thread_id: "thread-alpha-1",
        workspace_id: WS_ALPHA,
        turn_id: "t-1",
        role: "user",
        content: "Résume l'architecture Alpha.",
        created_at: "2026-12-01T10:00:00Z",
      },
      {
        message_id: "m-a1",
        thread_id: "thread-alpha-1",
        workspace_id: WS_ALPHA,
        turn_id: "t-1",
        role: "assistant",
        content: "Voici la synthèse unique de l'architecture Alpha.",
        created_at: "2026-12-01T10:00:05Z",
      },
    ];

    const { router } = await mountAppAt(`/spaces/${WS_ALPHA}/assistant`);

    const drawer = await screen.findByTestId("assistant-history-drawer");
    expect(drawer.style.width).toBe("240px");
    // Story 12 (REQ-01..REQ-03): Desktop flex/height chain without overflow-hidden on space-route-shell
    const spaceShell = screen.getByTestId(`space-route-shell-${WS_ALPHA}`);
    expect(spaceShell.className).toContain("flex");
    expect(spaceShell.className).toContain("h-full");
    expect(spaceShell.className).toContain("min-h-0");
    expect(spaceShell.className).toContain("flex-1");
    expect(spaceShell.className).toContain("flex-col");
    expect(spaceShell.className).not.toContain("overflow-hidden");
    const moduleView = screen.getByTestId("module-view-inbox");
    expect(moduleView.className).toContain("flex-1");
    expect(moduleView.className).toContain("min-h-0");
    expect(screen.getByTestId("inbox-feature-panel").className).toContain("flex-1");
    expect(screen.getByTestId("assistant-full-canvas-layout").className).toContain("flex-1");
    const streamView = screen.getByTestId("assistant-speed-selector-and-stream");
    expect(streamView.style.height).toBe("100%");
    expect(streamView.style.flex).toContain("1 1 0%");
    expect(screen.getByTestId("assistant-sticky-prompt-footer")).toBeTruthy();
    await waitFor(() => {
      expect(drawer.textContent).toContain("Analyse architecture Alpha");
    });
    expect(screen.queryByTestId("assistant-header-tabs")).toBeNull();
    expect(screen.queryByTestId("assistant-folders-and-collaborative-thread-view")).toBeNull();

    // Collapse & re-open Historique drawer
    fireEvent.click(screen.getByTestId("assistant-history-drawer-toggle-btn"));
    expect(screen.queryByTestId("assistant-history-drawer")).toBeNull();
    fireEvent.click(screen.getByTestId("assistant-history-drawer-toggle-btn"));
    expect(screen.getByTestId("assistant-history-drawer")).toBeTruthy();

    // Reply rendered once inside bubble, zero citation card or unrequested Draft card, zero empty citations toggle
    const bubbles = await screen.findAllByTestId("assistant-reply-bubble");
    expect(bubbles).toHaveLength(1);
    expect(bubbles[0]?.textContent).toContain("Voici la synthèse unique de l'architecture Alpha.");
    expect(screen.queryByTestId("assistant-citations-card-wrapper")).toBeNull();
    expect(screen.queryByTestId("assistant-citations-toggle-btn")).toBeNull();
    expect(document.body.textContent ?? "").not.toContain("Brouillon de Document");

    // Capability pill reflects activeModelName, tools active, and embeddings ready
    const pill = screen.getByTestId("assistant-capability-pill");
    expect(pill.textContent).toContain("gpt-4o-mini");
    expect(pill.textContent).toContain("Outils actifs");
    expect(pill.textContent).toContain("Recherche prête");

    // Opt-in draft save triggers feedback banner
    fireEvent.click(screen.getByTestId("assistant-action-save-draft-btn"));
    expect(screen.getByTestId("assistant-governance-feedback-banner")).toBeTruthy();

    // Opt-in "Poursuivre dans un Processus →" opens the active process picker modal (S3.2)
    const continueBtn = screen.getByTestId("assistant-action-continue-process-btn");
    expect(continueBtn.textContent).toContain("Poursuivre dans un Processus →");
    fireEvent.click(continueBtn);
    const modal = await screen.findByTestId("assistant-process-handoff-modal");
    expect(modal).toBeTruthy();
    expect(router.state.location.pathname).toBe(`/spaces/${WS_ALPHA}/assistant`);
  });

  it("resets local/submitted/stopped state on + Nouvelle conversation even when activeConversationId === null (WIP-UX-08)", async () => {
    seedTwoSpaces("PLATFORM_ADMIN");
    await mountAppAt(`/spaces/${WS_ALPHA}/assistant`);

    const input = (await screen.findByTestId("assistant-three-speed-input")) as HTMLInputElement;
    fireEvent.change(input, { target: { value: "Question interrompue avant enregistrement" } });
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));

    // Stop generation immediately (or simulate stopped + typed draft while activeConversationId === null)
    const stopBtn = screen.queryByTestId("assistant-three-speed-send-btn");
    if (stopBtn) fireEvent.click(stopBtn);

    fireEvent.change(input, { target: { value: "Brouillon résiduel" } });
    fireEvent.click(screen.getByTestId("assistant-new-conversation-btn"));

    await waitFor(() => {
      expect((screen.getByTestId("assistant-three-speed-input") as HTMLInputElement).value).toBe("");
      expect(screen.queryByTestId("assistant-generation-stopped-badge")).toBeNull();
      expect(screen.queryByTestId("assistant-user-question-bubble")).toBeNull();
    });
  });

  it("clears stale storage keys and stream state on workspace switch (WIP-UX-05)", async () => {
    seedTwoSpaces("PLATFORM_ADMIN");
    backendState.assistantThreads = [
      {
        thread_id: "thread-alpha-only",
        workspace_id: WS_ALPHA,
        folder_id: null,
        creator_user_id: "u1",
        last_author_user_id: "u1",
        title: "Fil Alpha Exclusif",
        thread_summary: "Résumé Alpha",
        turn_count: 1,
      },
      {
        thread_id: "thread-beta-only",
        workspace_id: WS_BETA,
        folder_id: null,
        creator_user_id: "u1",
        last_author_user_id: "u1",
        title: "Fil Beta Exclusif",
        thread_summary: "Résumé Beta",
        turn_count: 1,
      },
    ];
    writeSavedActiveFolderId("stale-folder-id");
    writeSavedActiveConversationId("thread-alpha-only");

    const { router } = await mountAppAt(`/spaces/${WS_ALPHA}/assistant`);
    const drawer = await screen.findByTestId("assistant-history-drawer");
    await waitFor(() => {
      expect(drawer.textContent).toContain("Fil Alpha Exclusif");
    });
    expect(readSavedActiveFolderId()).toBe("");

    await router.navigate({ to: "/spaces/$workspaceId/assistant", params: { workspaceId: WS_BETA } });

    await waitFor(() => {
      const betaDrawer = screen.getByTestId("assistant-history-drawer");
      expect(betaDrawer.textContent).toContain("Fil Beta Exclusif");
      expect(betaDrawer.textContent).not.toContain("Fil Alpha Exclusif");
      expect(readSavedActiveConversationId()).toBeNull();
      expect(readSavedActiveFolderId()).toBe("");
    });
  });

  it("starts a fresh @slug thread from Use in My Assistant and preserves prompt text on backend error (WIP-UX-20)", async () => {
    seedTwoSpaces("PLATFORM_ADMIN");
    backendState.assistantThreads = [
      {
        thread_id: "existing-thread-1",
        workspace_id: WS_ALPHA,
        folder_id: null,
        creator_user_id: "u1",
        last_author_user_id: "u1",
        title: "Ancienne conversation",
        thread_summary: "Ancien résumé",
        turn_count: 1,
      },
    ];

    writeAssistantPrefillPrompt("@architecte-solution ");
    await mountAppAt(`/spaces/${WS_ALPHA}/assistant`);

    const input = (await screen.findByTestId("assistant-three-speed-input")) as HTMLInputElement;
    await waitFor(() => {
      expect(input.value).toBe("@architecte-solution ");
    });

    // Existing thread must NOT be auto-selected so prefill starts a fresh thread
    expect(screen.queryByTestId("assistant-conversation-turn-1")).toBeNull();

    // Simulate backend failure on thread creation / turn submission -> prompt must be preserved
    const origFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (req, init) => {
      const url = typeof req === "string" ? req : req instanceof URL ? req.toString() : req.url;
      if (url.includes("/api/v1/assistant/threads") && init?.method === "POST") {
        return new Response(JSON.stringify({ detail: "Backend indisponible" }), {
          status: 503,
          headers: { "Content-Type": "application/problem+json" },
        });
      }
      return origFetch(req, init);
    });

    fireEvent.change(input, { target: { value: "@architecte-solution Vérifie la topologie" } });
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("assistant-error-banner")).toBeTruthy();
      expect((screen.getByTestId("assistant-three-speed-input") as HTMLInputElement).value).toBe(
        "@architecte-solution Vérifie la topologie",
      );
    });
  });

  it("Story 12 — preserves non-assistant <main> scrolling, applies mobile canvas fallback, and resets pinned scroll on Historique switch (REQ-04, REQ-05, REQ-10)", async () => {
    seedTwoSpaces("PLATFORM_ADMIN");
    backendState.assistantThreads = [
      { thread_id: "thread-alpha-1", workspace_id: WS_ALPHA, folder_id: null, creator_user_id: "u1", last_author_user_id: "u1", title: "Fil #1", thread_summary: "R1", turn_count: 1 },
      { thread_id: "thread-alpha-2", workspace_id: WS_ALPHA, folder_id: null, creator_user_id: "u1", last_author_user_id: "u1", title: "Fil #2", thread_summary: "R2", turn_count: 1 },
    ];
    backendState.assistantThreadMessages = [
      { message_id: "m1", thread_id: "thread-alpha-1", workspace_id: WS_ALPHA, turn_id: "t1", role: "user", content: "Q1", created_at: "2026-12-01T10:00:00Z" },
      { message_id: "m2", thread_id: "thread-alpha-2", workspace_id: WS_ALPHA, turn_id: "t2", role: "user", content: "Q2", created_at: "2026-12-01T10:01:00Z" },
    ];

    // S2.2: /agents now uses integratedLayout with an internal scrollable body instead of <main> scrolling
    const agentsMount = await mountAppAt(`/spaces/${WS_ALPHA}/agents`);
    const agentsView = await screen.findByTestId("module-view-catalog");
    expect(agentsView.className).toContain("h-full");
    expect(screen.getByTestId("four-zone-central-workspace").getAttribute("data-integrated-layout")).toBe("true");
    agentsMount.unmount();

    // REQ-10 (web integration): Thread switch in Historique resets pinned state after manual scroll-up
    const desktopMount = await mountAppAt(`/spaces/${WS_ALPHA}/assistant`);
    const drawer = await screen.findByTestId("assistant-history-drawer");
    await waitFor(() => expect(drawer.textContent).toContain("Fil #2"));
    const streamEl = screen.getByTestId("assistant-central-scrollable-stream");
    Object.defineProperty(streamEl, "scrollHeight", { value: 1000, configurable: true });
    Object.defineProperty(streamEl, "clientHeight", { value: 300, configurable: true });
    streamEl.scrollTop = 100;
    fireEvent.scroll(streamEl);
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("false");
    fireEvent.click(screen.getByTestId("assistant-resume-conversation-thread-alpha-2"));
    await waitFor(() => expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("true"));
    desktopMount.unmount();

    // REQ-05: Mobile viewport passes fullHeightCanvas={false} -> maxHeight: calc(100dvh - 190px)
    const originalWidth = window.innerWidth;
    try {
      Object.defineProperty(window, "innerWidth", { value: 390, configurable: true });
      window.dispatchEvent(new Event("resize"));
      await mountAppAt(`/spaces/${WS_ALPHA}/assistant`);
      const mobileStream = await screen.findByTestId("assistant-speed-selector-and-stream");
      expect(mobileStream.style.maxHeight).toBe("calc(100dvh - 190px)");
    } finally {
      Object.defineProperty(window, "innerWidth", { value: originalWidth, configurable: true });
      window.dispatchEvent(new Event("resize"));
    }
  });
});
