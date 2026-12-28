import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { resetCachedAgentsAndSkillsForTest } from "../components/agentsAndSkillsBridgeStore";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import {
  AssistantEmptyStateCards,
  buildAssistantStarterCards,
} from "../features/inbox/AssistantEmptyStateCards";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { clearAssistantFoldersAndPrefsStorage } from "../features/inbox/assistantFoldersAndPrefsStore";
import { AssistantHistoryDrawer } from "../features/inbox/SavedConversationsAndThreadView";
import {
  clearSavedAssistantConversationsStorage,
  type SavedAssistantConversation,
} from "../features/inbox/savedConversationsStore";
import {
  clearSpacePacksProbeCache,
  setSpacePacksProbeCache,
} from "../features/spaces/spacePacksProbeCache";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f000-0000-7000-8000-000000000311";
const TEAM_ID = "0192c4e0-0000-7000-8000-000000000103";

const SAMPLE_CONVERSATIONS: readonly SavedAssistantConversation[] = [
  {
    id: "conv-1",
    workspaceId: WS_ID,
    title: "Revue architecture API",
    createdAtIso: "2026-12-22T10:00:00Z",
    updatedAtIso: "2026-12-22T10:05:00Z",
    modelTier: "medium",
    modelLabel: "gpt-4o-mini",
    thinkingEffort: "balanced",
    turns: [
      {
        turnId: "t-1",
        userPrompt: "Analyse l'architecture",
        assistantReply: "Voici l'analyse.",
        modelTier: "medium",
        modelLabel: "gpt-4o-mini",
        thinkingEffort: "balanced",
        effortLabel: "Standard",
        timestampIso: "2026-12-22T10:05:00Z",
      },
    ],
  },
  {
    id: "conv-2",
    workspaceId: WS_ID,
    title: "Audit sécurité SSO",
    createdAtIso: "2026-12-22T11:00:00Z",
    updatedAtIso: "2026-12-22T11:05:00Z",
    modelTier: "medium",
    modelLabel: "gpt-4o-mini",
    thinkingEffort: "balanced",
    turns: [],
  },
];

function seedAssistantWorkspace(role: "PLATFORM_ADMIN" | "CONTRIBUTOR" = "PLATFORM_ADMIN"): void {
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: TEAM_ID,
          name: "Équipe S3.1",
          slug: "equipe-s31",
          kind: "TEAM",
          parent_id: null,
          billing_enabled: true,
        },
      ],
      workspaces: [
        {
          workspaceId: WS_ID,
          name: "Équipe Assistant S3.1",
          slug: "team-assistant-s31",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe S3.1",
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
      displayName: role === "PLATFORM_ADMIN" ? "Admin S3.1" : "Contrib S3.1",
      roles: [role],
    },
  );
  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    isHydrating: false,
    email: role === "PLATFORM_ADMIN" ? "admin@orcia.test" : "contrib@orcia.test",
    displayName: role === "PLATFORM_ADMIN" ? "Admin S3.1" : "Contrib S3.1",
    roles: [role],
    activeHat: role,
  });
}

async function mountAssistantRoute(initialPath = `/spaces/${WS_ID}/assistant`) {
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
  clearSpacePacksProbeCache();
  clearSavedActiveScopeId();
  resetAuthSessionStore();
});

afterEach(() => {
  cleanup();
  clearSpacePacksProbeCache();
  vi.restoreAllMocks();
});

describe("Story S3.1 — Mon Assistant full-height split, compact header, History Drawer & 2x2 empty state", () => {
  it("E03-REQ-01: renders flush full-height split with integratedLayout and compact header without nested card border", async () => {
    seedAssistantWorkspace("PLATFORM_ADMIN");
    await mountAssistantRoute();

    const header = await screen.findByTestId("assistant-page-header");
    expect(header.className).toContain("orcia-ds-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header--compact");

    const layout = screen.getByTestId("assistant-full-canvas-layout");
    expect(layout.className).not.toContain("rounded-xl");
    expect(layout.className).not.toContain("border ");

    const main = document.querySelector("main[data-integrated-layout]");
    expect(main?.getAttribute("data-integrated-layout")).toBe("true");

    // Drawer opens by default on desktop and can be collapsed/reopened via header toggle
    expect(screen.getByTestId("assistant-history-drawer")).toBeTruthy();
    const toggleBtn = screen.getByTestId("assistant-history-drawer-toggle-btn");
    expect(toggleBtn.getAttribute("aria-expanded")).toBe("true");
    expect(toggleBtn.getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(toggleBtn);
    expect(screen.queryByTestId("assistant-history-drawer")).toBeNull();
    expect(toggleBtn.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(toggleBtn);
    expect(screen.getByTestId("assistant-history-drawer")).toBeTruthy();

    // Feed content is centered to max-w-3xl mx-auto
    const stream = screen.getByTestId("assistant-central-scrollable-stream");
    expect(stream.innerHTML).toContain("max-w-3xl");
    expect(stream.innerHTML).toContain("mx-auto");
  });

  it("E03-REQ-02: renders Cobalt active styling, collapse icon button, and tooltip trash delete icon in AssistantHistoryDrawer", () => {
    const onClose = vi.fn();
    const onResume = vi.fn();
    const onDelete = vi.fn();

    render(
      <I18nProvider initialLocale="fr">
        <AssistantHistoryDrawer
          open={true}
          isMobile={false}
          conversations={SAMPLE_CONVERSATIONS}
          activeConversationId="conv-1"
          onClose={onClose}
          onResumeConversation={onResume}
          onDeleteConversation={onDelete}
        />
      </I18nProvider>,
    );

    const activeItem = screen.getByTestId("assistant-saved-conversation-item-conv-1");
    expect(activeItem.className).toContain("--color-badge-cobalt-bg");
    expect(activeItem.className).toContain("--color-badge-cobalt-border");
    expect(screen.getByTestId("assistant-resume-conversation-conv-1").getAttribute("aria-current")).toBe("true");
    expect(screen.getByTestId("assistant-resume-conversation-conv-2").getAttribute("aria-current")).toBeNull();

    const closeBtn = screen.getByTestId("assistant-history-drawer-close-btn");
    fireEvent.click(closeBtn);
    expect(onClose).toHaveBeenCalledTimes(1);

    const deleteBtn = screen.getByTestId("assistant-delete-conversation-conv-1");
    expect(deleteBtn.getAttribute("aria-label")).toContain("Supprimer");
    expect(deleteBtn.getAttribute("aria-label")).toContain("Revue architecture API");
    expect(deleteBtn.className).toContain("group-hover:opacity-100");
    fireEvent.click(deleteBtn);
    expect(onDelete).toHaveBeenCalledWith("conv-1");
    expect(onResume).not.toHaveBeenCalled();
  });

  it("E03-REQ-03: renders 2x2 @agent starter cards and prefills composer on click when active packs are present", async () => {
    seedAssistantWorkspace("PLATFORM_ADMIN");
    setSpacePacksProbeCache(WS_ID, [
      {
        bundleId: "b-1",
        packId: "p-1",
        slug: "sdlc",
        name: "Pack SDLC",
        version: "1.0.0",
        bundleKind: "DECLARATIVE",
        scopeType: "GLOBAL",
        scopeId: "global",
        status: "ACTIVE",
        archiveSha256: "abc",
        description: "SDLC",
        isActive: true,
        readinessOk: true,
        priorityOrder: 1,
        declaredSlots: [],
        slotBindings: [],
        missingSlots: [],
        missingDatasourceSlots: [],
      },
    ]);

    await mountAssistantRoute();

    const grid = await screen.findByTestId("assistant-empty-state-grid");
    const cards = grid.querySelectorAll("button[data-testid^='assistant-starter-card-']");
    expect(cards.length).toBe(4);

    fireEvent.click(cards[0]!);
    await waitFor(() => {
      const input = screen.getByTestId("assistant-three-speed-input") as HTMLInputElement;
      expect(input.value.startsWith("@")).toBe(true);
    });
  });

  it("E03-REQ-03: renders role-aware 0-pack onboarding banner for managers and contributors in FR & EN", () => {
    const onNavigatePacks = vi.fn();
    const onCopyPackRequest = vi.fn();
    const onSelectStarter = vi.fn();

    const { unmount } = render(
      <I18nProvider initialLocale="fr">
        <AssistantEmptyStateCards
          welcomeTitle="Par quoi voulez-vous commencer ?"
          subtitle="Posez une question ou mentionnez un agent."
          activePacksCount={0}
          canManagePacks={true}
          workspaceName="Équipe Alpha"
          agentOptions={[]}
          autocompleteSuggestions={[]}
          onSelectStarter={onSelectStarter}
          onNavigatePacks={onNavigatePacks}
          onCopyPackRequest={onCopyPackRequest}
        />
      </I18nProvider>,
    );

    expect(screen.getByTestId("assistant-zero-packs-banner")).toBeTruthy();
    const activateBtn = screen.getByTestId("assistant-zero-packs-activate-btn");
    expect(activateBtn.textContent).toContain("Activer des packs");
    fireEvent.click(activateBtn);
    expect(onNavigatePacks).toHaveBeenCalledTimes(1);

    unmount();
    render(
      <I18nProvider initialLocale="en">
        <AssistantEmptyStateCards
          welcomeTitle="Where would you like to start?"
          subtitle="Ask a question or mention an agent."
          activePacksCount={0}
          canManagePacks={false}
          workspaceName="Alpha Team"
          agentOptions={[]}
          autocompleteSuggestions={[]}
          onSelectStarter={onSelectStarter}
          onNavigatePacks={onNavigatePacks}
          onCopyPackRequest={onCopyPackRequest}
        />
      </I18nProvider>,
    );

    const copyBtn = screen.getByTestId("assistant-zero-packs-copy-btn");
    expect(copyBtn.textContent).toContain("Copy request");
    fireEvent.click(copyBtn);
    expect(onCopyPackRequest).toHaveBeenCalledTimes(1);
    expect(onCopyPackRequest.mock.calls[0]?.[0]).toContain("Alpha Team");
  });

  it("buildAssistantStarterCards prioritizes live workspace @agent suggestions up to 4 cards", () => {
    const cards = buildAssistantStarterCards(
      [
        { slug: "fallback-1", label: "Fallback 1", description: "Desc 1", kind: "agent" },
        { slug: "fallback-2", label: "Fallback 2", description: "Desc 2", kind: "agent" },
        { slug: "fallback-3", label: "Fallback 3", description: "Desc 3", kind: "agent" },
        { slug: "fallback-4", label: "Fallback 4", description: "Desc 4", kind: "agent" },
        { slug: "fallback-5", label: "Fallback 5", description: "Desc 5", kind: "agent" },
      ],
      [
        {
          id: "live-1",
          kind: "agent",
          token: "@arch-team",
          name: "Architect",
          description: "Analyze service boundaries",
          badge: "Team",
        },
        {
          id: "skill-1",
          kind: "skill",
          token: "/summary",
          name: "Summary",
          description: "Should be ignored",
          badge: "Team",
        },
      ],
    );

    expect(cards).toHaveLength(4);
    expect(cards[0]?.slug).toBe("arch-team");
    expect(cards[0]?.prompt).toBe("@arch-team Analyze service boundaries");
    expect(cards.some((c) => c.slug === "summary")).toBe(false);
  });
});
