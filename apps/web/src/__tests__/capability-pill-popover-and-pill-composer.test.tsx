import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ShellContainer } from "../components/ShellContainer";
import { InboxFeaturePanel } from "../features/inbox";
import { InboxDisabledBanner } from "../features/inbox/InboxDisabledBanner";
import { I18nProvider, resolveDictionaryForFlag } from "../i18n";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { clearAssistantFoldersAndPrefsStorage } from "../features/inbox/assistantFoldersAndPrefsStore";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { clearSavedAssistantConversationsStorage } from "../features/inbox/savedConversationsStore";
import {
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
  setVitestMockReindexStatus,
} from "./vitest.setup";

const TEST_WORKSPACE = {
  workspaceId: "0195f000-0000-7000-8000-000000000333",
  slug: "ws-s33-assistant",
  name: "Espace S3.3",
  ownerOrgUnitId: "0192c4e0-0000-7000-8000-000000000101",
  ownerOrgUnitName: "Direction Produit",
  visibilityMode: "STANDARD" as const,
  lifecyclePhase: "BUILD" as const,
  accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
  finopsCostUsd: 0,
};

const ACTIVE_MODELS = [
  {
    id: "chat-s33-1",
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
    id: "emb-s33-1",
    scope_level: "GLOBAL",
    scope_id: null,
    inference_tier: "simple",
    usage: "embedding",
    is_active: true,
    provider: "openai",
    model_name: "text-embedding-3-small",
  },
];

beforeEach(() => {
  resetVitestApiBackend();
  setVitestMockReindexStatus({ status: "IDLE", progress_percentage: 0 });
});

afterEach(() => {
  cleanup();
  clearSavedAssistantConversationsStorage();
  clearAssistantFoldersAndPrefsStorage();
  resetBackgroundAssistantStreamForTests();
  resetAuthSessionStore();
  resetVitestApiBackend();
  vi.restoreAllMocks();
});

function renderBanner(
  overrides: Partial<React.ComponentProps<typeof InboxDisabledBanner>> = {},
) {
  const dict = resolveDictionaryForFlag(true);
  const onNavigateAiModels = vi.fn();
  const onRelaunchReindex = vi.fn();
  render(
    <I18nProvider initialLocale="fr">
      <InboxDisabledBanner
        hasActiveChatModel={true}
        hasActiveEmbeddingModel={true}
        supportsTools={true}
        activeModelName="gpt-4o-mini"
        isReindexing={false}
        isReindexFailed={false}
        progressPercentage={0}
        errorMessage={null}
        canConfigureAiModels={true}
        workspaceId={TEST_WORKSPACE.workspaceId}
        workspaceName={TEST_WORKSPACE.name}
        ragSourceCount={3}
        noChatLabels={dict.assistantNoChatModel}
        ragNoticeLabels={dict.assistantRagNotice}
        onRelaunchReindex={onRelaunchReindex}
        onNavigateAiModels={onNavigateAiModels}
        {...overrides}
      />
    </I18nProvider>,
  );
  return { onNavigateAiModels, onRelaunchReindex };
}

describe("S3.3 — Capability Pill Popover, Auto-Growing Pill Textarea Composer & Mode A Governance", () => {
  it("opens upward capability popover on pill click with model, tools, and RAG source count, and closes on Escape / close button (E03-REQ-07)", () => {
    renderBanner();

    const pill = screen.getByTestId("assistant-capability-pill");
    expect(pill.tagName).toBe("BUTTON");
    expect(pill.getAttribute("aria-expanded")).toBe("false");
    expect(pill.getAttribute("title")).toBe("Capacités IA actives sur cet espace");
    expect(pill.querySelector('[role="status"], [role="alert"]')).toBeNull();
    expect(screen.queryByTestId("assistant-capability-popover")).toBeNull();

    fireEvent.click(pill);
    expect(pill.getAttribute("aria-expanded")).toBe("true");
    expect(pill.getAttribute("aria-controls")).toBe("assistant-capability-popover");
    const popover = screen.getByTestId("assistant-capability-popover");
    expect(popover.getAttribute("role")).toBe("dialog");
    expect(popover.textContent).toContain("gpt-4o-mini");
    expect(popover.textContent).toContain("Activé");
    expect(popover.textContent).toContain("3");

    const closeBtn = screen.getByTestId("assistant-capability-popover-close-btn");
    closeBtn.focus();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByTestId("assistant-capability-popover")).toBeNull();
    expect(pill.getAttribute("aria-expanded")).toBe("false");
    expect(document.activeElement).toBe(pill);

    fireEvent.click(pill);
    expect(screen.getByTestId("assistant-capability-popover")).toBeTruthy();
    fireEvent.click(screen.getByTestId("assistant-capability-popover-close-btn"));
    expect(screen.queryByTestId("assistant-capability-popover")).toBeNull();
    expect(document.activeElement).toBe(pill);
  });

  it("shows role-appropriate Admin CTA and reindex relaunch inside popover when degraded, and Copy Request CTA for non-admins (E03-REQ-07)", () => {
    const { onNavigateAiModels, onRelaunchReindex } = renderBanner({
      hasActiveEmbeddingModel: false,
      supportsTools: false,
      isReindexFailed: true,
      errorMessage: "Timeout indexation",
      canConfigureAiModels: true,
    });

    fireEvent.click(screen.getByTestId("assistant-capability-pill"));
    const popover = screen.getByTestId("assistant-capability-popover");
    expect(popover.textContent).toContain("Désactivé");
    expect(popover.textContent).toContain("Timeout indexation");

    fireEvent.click(screen.getByTestId("assistant-capability-popover-relaunch-btn"));
    expect(onRelaunchReindex).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByTestId("assistant-capability-popover-configure-btn"));
    expect(onNavigateAiModels).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId("assistant-capability-popover")).toBeNull();

    cleanup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    renderBanner({
      hasActiveEmbeddingModel: false,
      supportsTools: false,
      canConfigureAiModels: false,
    });

    fireEvent.click(screen.getByTestId("assistant-capability-pill"));
    expect(screen.queryByTestId("assistant-capability-popover-configure-btn")).toBeNull();
    fireEvent.click(screen.getByTestId("assistant-capability-popover-copy-btn"));
    expect(writeText).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("assistant-capability-popover-copied-feedback")).toBeTruthy();

    fireEvent.click(screen.getByTestId("assistant-capability-popover-close-btn"));
    fireEvent.click(screen.getByTestId("assistant-capability-pill"));
    expect(screen.queryByTestId("assistant-capability-popover-copied-feedback")).toBeNull();
  });

  it("renders rounded-full auto-growing textarea composer where Shift+Enter does not submit and Enter submits (E03-REQ-08)", async () => {
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      isHydrating: false,
      email: "admin@orcia.test",
      displayName: "Admin S3.3",
      roles: ["PLATFORM_ADMIN"],
      accessToken: "test-token",
    });
    seedVitestPlatformSetupState(
      {
        workspaces: [TEST_WORKSPACE],
        ai_model_mappings: ACTIVE_MODELS,
      },
      { email: "admin@orcia.test", displayName: "Admin S3.3", roles: ["PLATFORM_ADMIN"] },
    );

    const turnPayloads: Array<Record<string, unknown>> = [];
    const origFetch = globalThis.fetch;
    globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes("/api/v1/assistant/turns") && init?.method === "POST" && typeof init.body === "string") {
        turnPayloads.push(JSON.parse(init.body) as Record<string, unknown>);
      }
      return origFetch(input, init);
    };

    try {
      render(
        <I18nProvider initialLocale="fr">
          <ShellContainer onNavigate={vi.fn()}>
            <InboxFeaturePanel />
          </ShellContainer>
        </I18nProvider>,
      );

      const input = (await screen.findByTestId("assistant-three-speed-input")) as HTMLTextAreaElement;
      expect(input.tagName).toBe("TEXTAREA");
      expect(input.getAttribute("rows")).toBe("1");

      const composerPill = screen.getByTestId("assistant-composer-pill");
      expect(composerPill.className).toContain("rounded-full");

      const sendBtn = screen.getByTestId("assistant-three-speed-send-btn");
      expect(sendBtn.className).not.toContain("text-white");

      fireEvent.change(input, { target: { value: "Ligne 1" } });
      fireEvent.keyDown(input, { key: "Enter", shiftKey: true });
      expect(turnPayloads).toHaveLength(0);

      fireEvent.change(input, { target: { value: "Ligne 1\nLigne 2" } });
      fireEvent.keyDown(input, { key: "Enter", shiftKey: false });
      await waitFor(() => {
        expect(turnPayloads.length).toBeGreaterThanOrEqual(1);
      });
      expect(turnPayloads[0]?.user_prompt).toContain("Ligne 1\nLigne 2");

      // Preserve attachments bar + @agent autocomplete + model/effort popover
      fireEvent.click(screen.getByTestId("assistant-model-and-effort-picker-trigger"));
      expect(screen.getByTestId("assistant-model-picker-popover")).toBeTruthy();

      fireEvent.click(screen.getByTestId("assistant-prompt-plus-btn"));
      expect(screen.getByTestId("assistant-prompt-plus-popover")).toBeTruthy();
      expect(screen.getByTestId("assistant-plus-upload-local-file-btn")).toBeTruthy();
      expect(screen.getByTestId("assistant-plus-attach-orcia-doc-btn")).toBeTruthy();
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  it("keeps full Mode A AssistantGovernanceModalAndStudio intact when opening Assistant Settings (E03-REQ-09)", async () => {
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      isHydrating: false,
      email: "admin@orcia.test",
      displayName: "Admin S3.3",
      roles: ["PLATFORM_ADMIN"],
      accessToken: "test-token",
    });
    seedVitestPlatformSetupState(
      {
        workspaces: [TEST_WORKSPACE],
        ai_model_mappings: ACTIVE_MODELS,
      },
      { email: "admin@orcia.test", displayName: "Admin S3.3", roles: ["PLATFORM_ADMIN"] },
    );

    render(
      <I18nProvider initialLocale="fr">
        <ShellContainer onNavigate={vi.fn()}>
          <InboxFeaturePanel />
        </ShellContainer>
      </I18nProvider>,
    );

    fireEvent.click(await screen.findByTestId("assistant-open-governance-btn"));
    const modal = await screen.findByTestId("assistant-governance-container");
    expect(modal.getAttribute("data-active-mode")).toBe("MODE_A");
    expect(screen.getByTestId("assistant-gov-tab-USER_PREFS")).toBeTruthy();
    expect(screen.getByTestId("assistant-gov-tab-WORKSPACE_SETTINGS")).toBeTruthy();
    expect(screen.getByTestId("assistant-gov-tab-FULL_ASSEMBLY")).toBeTruthy();
  });
});
