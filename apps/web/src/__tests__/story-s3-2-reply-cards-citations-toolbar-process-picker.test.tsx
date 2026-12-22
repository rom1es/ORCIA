import {
  AssistantActiveStreamContent,
  AssistantReplyBubble,
  createMcpAppMimePlugin,
  defaultMarkdownPluginRegistry,
} from "@orcia/ui";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { resetCachedAgentsAndSkillsForTest } from "../components/agentsAndSkillsBridgeStore";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { clearAssistantFoldersAndPrefsStorage } from "../features/inbox/assistantFoldersAndPrefsStore";
import { AssistantProcessHandoffModal } from "../features/inbox/AssistantProcessHandoffModal";
import { citationMapToRagItems } from "../features/inbox/inboxCitationHelpers";
import { ActiveConversationMessagesView } from "../features/inbox/SavedConversationsAndThreadView";
import {
  clearSavedAssistantConversationsStorage,
  type SavedAssistantConversation,
} from "../features/inbox/savedConversationsStore";
import { clearSpacePacksProbeCache, setSpacePacksProbeCache } from "../features/spaces/spacePacksProbeCache";
import { DICTIONARIES, I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { backendState } from "./setup/mockBackendState";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

const WS_ID = "0195f000-0000-7000-8000-000000000321";
const TEAM_ID = "0192c4e0-0000-7000-8000-000000000103";
const ACTIVE_SDLC_PACK = {
  packId: "orcia-pack-sdlc", slug: "sdlc", bundleId: "orcia-pack-sdlc", name: "SDLC",
  version: "1.0.0", bundleKind: "DECLARATIVE", scopeType: "GLOBAL", scopeId: "global",
  status: "ACTIVE", archiveSha256: "abc", description: "SDLC",
  isActive: true, readinessOk: true, priorityOrder: 1, declaredSlots: [],
  slotBindings: [], missingSlots: [], missingDatasourceSlots: [],
} as const;

const THREE_TURN_CONVERSATION: SavedAssistantConversation = {
  id: "conv-s32",
  workspaceId: WS_ID,
  title: "Analyse architecture SEPA",
  createdAtIso: "2026-12-22T10:00:00Z",
  updatedAtIso: "2026-12-22T10:10:00Z",
  modelTier: "medium",
  modelLabel: "qwen3:8b",
  thinkingEffort: "balanced",
  turns: [
    {
      turnId: "turn-1",
      userPrompt: "@architecte-solution Analyse le contrat SEPA.",
      assistantReply: "Première synthèse structurée du flux SEPA.",
      modelTier: "medium",
      modelLabel: "qwen3:8b",
      thinkingEffort: "balanced",
      effortLabel: "Standard",
      timestampIso: "2026-12-22T10:01:00Z",
      citationMap: {
        sources: [
          {
            tag: "S1",
            index: 1,
            uri: "orcia://kb/sepa-contract.md",
            title: "Contrat SEPA Reference",
            authority_tier: "REFERENCE",
            freshness: "FRESH",
            snippet: "Règlement J+1 garanti.",
            line_start: 1,
            line_end: 12,
            restricted_access: false,
          },
        ],
        glossary_items: [
          {
            tag: "G1",
            label: "SEPA SCT",
            ontology_level: "L4_GLOSSARY",
            definition: "Virement européen standardisé.",
          },
        ],
      },
    },
    {
      turnId: "turn-2",
      userPrompt: "Quels sont les risques principaux ?",
      assistantReply: "Deux risques d'intégration identifiés.",
      modelTier: "medium",
      modelLabel: "qwen3:8b",
      thinkingEffort: "balanced",
      effortLabel: "Standard",
      timestampIso: "2026-12-22T10:05:00Z",
    },
    {
      turnId: "turn-3",
      userPrompt: "@reviseur-conformite Valide la conformité DORA.",
      assistantReply: "Checklist DORA complète et prête pour revue.",
      modelTier: "medium",
      modelLabel: "qwen3:8b",
      thinkingEffort: "balanced",
      effortLabel: "Standard",
      timestampIso: "2026-12-22T10:09:00Z",
    },
  ],
};

function seedAssistantWorkspace(role: "PLATFORM_ADMIN" | "CONTRIBUTOR" = "PLATFORM_ADMIN"): void {
  seedVitestPlatformSetupState(
    {
      org_units: [{ id: TEAM_ID, name: "Équipe S3.2", slug: "equipe-s32", kind: "TEAM", parent_id: null, billing_enabled: true }],
      workspaces: [
        {
          workspaceId: WS_ID,
          name: "Espace S3.2",
          slug: "espace-s32",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Équipe S3.2",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      ai_model_mappings: [
        {
          id: "01930000-0000-7000-8000-000000000321",
          scope_level: "GLOBAL",
          scope_id: null,
          inference_tier: "medium",
          usage: "chat",
          is_active: true,
          draining: false,
          provider: "ollama",
          model_name: "qwen3:8b",
          supports_tools: true,
        },
      ],
      datasources: [
        { id: "ds-sepa-s32", alias: "Contrat SEPA Reference", uri: "orcia://kb/sepa-contract.md", authority_tier: "REFERENCE" },
      ],
    },
    { email: "user.s32@orcia.test", displayName: "User S3.2", roles: [role] },
  );
  useAuthSessionStore.getState().setAuthSession({
    isAuthenticated: true,
    isHydrating: false,
    email: "user.s32@orcia.test",
    displayName: "User S3.2",
    roles: [role],
    activeHat: role,
  });
}

async function mountAssistantAtSpace() {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [`/spaces/${WS_ID}/assistant`] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const rendered = render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { ...rendered, router };
}

beforeEach(() => {
  resetVitestApiBackend();
  clearPlatformSetupStorage();
  clearSavedActiveScopeId();
  clearSpacePacksProbeCache();
  resetCachedAgentsAndSkillsForTest();
  clearSavedAssistantConversationsStorage();
  clearAssistantFoldersAndPrefsStorage();
  resetBackgroundAssistantStreamForTests();
  resetAuthSessionStore();
});

afterEach(() => {
  cleanup();
});

describe("Story S3.2 — Elevated Reply Cards, In-Bubble Citations, All-Turn Toolbar & Process Picker", () => {
  it("E03-REQ-04: elevates reply bubbles to --color-surface-card, shows @agentSlug badge, and renders collapsible structured source/glossary cards inside the bubble footer wired to inspect", () => {
    const onInspectCitation = vi.fn();
    const structuredItems = citationMapToRagItems(THREE_TURN_CONVERSATION.turns[0]!.citationMap);
    expect(structuredItems.length).toBe(2);
    expect(structuredItems[0]?.kind).toBe("source");
    expect(structuredItems[1]?.kind).toBe("glossary");

    render(
      <I18nProvider initialLocale="fr">
        <ActiveConversationMessagesView
          conversation={THREE_TURN_CONVERSATION}
          isFr={true}
          traceLabels={DICTIONARIES.fr.executionTrace}
          onInspectLines={vi.fn()}
          onInspectCitation={onInspectCitation}
          onSynthesizeNow={vi.fn()}
          onApproveWrite={vi.fn()}
          onRejectWrite={vi.fn()}
        />
      </I18nProvider>,
    );

    const firstBubble = screen.getByTestId("assistant-reply-bubble-1");
    expect(firstBubble.style.backgroundColor).toBe("var(--color-surface-card)");

    expect(within(firstBubble).getByTestId("assistant-reply-agent-badge").textContent).toContain("@architecte-solution");
    expect(within(screen.getByTestId("assistant-reply-bubble-2")).queryByTestId("assistant-reply-agent-badge")).toBeNull();
    expect(within(screen.getByTestId("assistant-reply-bubble")).getByTestId("assistant-reply-agent-badge").textContent).toContain(
      "@reviseur-conformite",
    );

    const toggleBtn = within(firstBubble).getByTestId("assistant-citations-toggle-btn");
    expect(toggleBtn.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(toggleBtn);
    expect(toggleBtn.getAttribute("aria-expanded")).toBe("true");

    const citationsList = within(firstBubble).getByTestId("assistant-rag-citations-list");
    expect(citationsList.textContent).toContain("Contrat SEPA Reference");
    expect(citationsList.textContent).toContain("Règlement J+1 garanti.");
    expect(citationsList.textContent).toContain("SEPA SCT");
    expect(citationsList.textContent).toContain("Virement européen standardisé.");

    fireEvent.click(within(firstBubble).getByTestId("assistant-rag-citation-link-0"));
    expect(onInspectCitation).toHaveBeenCalledTimes(1);
    expect(onInspectCitation).toHaveBeenCalledWith(
      expect.objectContaining({ uri: "orcia://kb/sepa-contract.md", title: "Contrat SEPA Reference" }),
      0,
    );
  });

  it("E03-REQ-05: shows compact 28x28 action toolbar on all 3 turns and opens active process picker modal with context", async () => {
    const onContinueInProcess = vi.fn();
    render(
      <I18nProvider initialLocale="fr">
        <ActiveConversationMessagesView
          conversation={THREE_TURN_CONVERSATION}
          isFr={true}
          supportsTools={true}
          traceLabels={DICTIONARIES.fr.executionTrace}
          onInspectLines={vi.fn()}
          onInspectCitation={vi.fn()}
          onSynthesizeNow={vi.fn()}
          onApproveWrite={vi.fn()}
          onRejectWrite={vi.fn()}
          onRegenerateTurn={vi.fn()}
          onDeepenTurn={vi.fn()}
          onSaveDraft={vi.fn()}
          onContinueInProcess={onContinueInProcess}
          onFeedbackTurn={vi.fn()}
        />
      </I18nProvider>,
    );

    const toolbars = screen.getAllByTestId("assistant-response-actions-bar");
    expect(toolbars).toHaveLength(3);

    for (const bar of toolbars) {
      for (const id of [
        "assistant-action-like-btn",
        "assistant-action-dislike-btn",
        "assistant-action-copy-btn",
        "assistant-action-regenerate-btn",
        "assistant-action-save-draft-btn",
      ]) {
        expect(within(bar).getByTestId(id).className).toContain("h-7 w-7");
      }
      expect(within(bar).getByTestId("assistant-deepen-turn-btn")).toBeTruthy();
      expect(within(bar).getByTestId("assistant-action-continue-process-btn")).toBeTruthy();
    }

    fireEvent.click(within(toolbars[0]!).getByTestId("assistant-action-continue-process-btn"));
    expect(onContinueInProcess).toHaveBeenCalledWith("Première synthèse structurée du flux SEPA.");

    const onSelectProcess = vi.fn();
    setSpacePacksProbeCache(WS_ID, [ACTIVE_SDLC_PACK]);
    const { rerender } = render(
      <I18nProvider initialLocale="fr">
        <AssistantProcessHandoffModal
          open={true}
          onOpenChange={vi.fn()}
          workspaceId={WS_ID}
          contextText="Première synthèse structurée du flux SEPA."
          activePacksCount={1}
          canManagePacks={true}
          onSelectProcess={onSelectProcess}
          onNavigatePacks={vi.fn()}
        />
      </I18nProvider>,
    );

    const modal = await screen.findByTestId("assistant-process-handoff-modal");
    await waitFor(() => {
      expect(within(modal).queryByTestId("assistant-process-handoff-loading")).toBeNull();
    });
    const processRows = within(modal).getAllByTestId(/^assistant-process-handoff-item-/);
    expect(processRows.length).toBeGreaterThan(0);
    fireEvent.click(processRows[0]!);
    expect(onSelectProcess).toHaveBeenCalledTimes(1);

    rerender(
      <I18nProvider initialLocale="fr">
        <AssistantProcessHandoffModal
          open={true}
          onOpenChange={vi.fn()}
          workspaceId={WS_ID}
          contextText="Contexte"
          activePacksCount={0}
          canManagePacks={true}
          onSelectProcess={onSelectProcess}
          onNavigatePacks={vi.fn()}
        />
      </I18nProvider>,
    );
    expect(await screen.findByTestId("assistant-process-handoff-empty")).toBeTruthy();
    expect(screen.getByTestId("assistant-process-handoff-activate-packs-btn")).toBeTruthy();
  });

  it("E03-REQ-05 integration: clicking 'Poursuivre dans un Processus' in InboxFeaturePanel opens the picker modal instead of navigating blindly", async () => {
    seedAssistantWorkspace("PLATFORM_ADMIN");
    setSpacePacksProbeCache(WS_ID, [ACTIVE_SDLC_PACK]);
    const { router } = await mountAssistantAtSpace();

    const input = await screen.findByTestId("assistant-three-speed-input");
    fireEvent.change(input, { target: { value: "Prépare le dossier d'architecture" } });
    fireEvent.click(await screen.findByTestId("assistant-three-speed-send-btn"));

    const continueBtn = await screen.findByTestId("assistant-action-continue-process-btn");
    fireEvent.click(continueBtn);

    expect(await screen.findByTestId("assistant-process-handoff-modal")).toBeTruthy();
    expect(router.state.location.pathname).toBe(`/spaces/${WS_ID}/assistant`);
    expect(backendState.recordedCalls.some((c) => c.path.includes("workflows"))).toBe(true);
  });

  it("E03-REQ-06: preserves live SSE trace slot, stop badge, and MathML, Mermaid, and MCP App Webview markdown plugins inside AssistantReplyBubble", () => {
    const mcpPlugin = createMcpAppMimePlugin({
      pinnedAppsByUri: {
        "ui://acme/status-widget": { uiUri: "ui://acme/status-widget", assetSha256: "a".repeat(64), runtimeScript: "void 0;" },
      },
    });
    const registry = defaultMarkdownPluginRegistry.clone().register(mcpPlugin);
    const richMarkdown = [
      "Formule : $$E = mc^2$$",
      "",
      "```mermaid",
      "graph LR",
      "  A[Client] --> B[ORCIA]",
      "```",
      "",
      "```mcp-app",
      '{"ui_uri":"ui://acme/status-widget","payload":{"value":42}}',
      "```",
    ].join("\n");

    const { container } = render(
      <AssistantActiveStreamContent
        previousTurnsSlot={null}
        reflexiveTraceSlot={<div data-testid="live-reflexive-trace-probe">Trace active</div>}
        shownUserQuestion="@architecte-solution Visualise le flux"
        hideDuplicateCompletedStream={false}
        isGenerating={false}
        displayModelBadge="qwen3:8b"
        effortTitle="Standard"
        lastSubmittedFiles={[]}
        cleanStreamedText={richMarkdown}
        stepProgress={[]}
        initialElapsedSeconds={1}
        errorMessage={null}
        isStoppedVisible={true}
        mergedRagCitations={[]}
        currentTurnFeedback={null}
        labels={{
          stoppedByUserText: "Génération interrompue par l'utilisateur",
          reconnectFallbackCta: "Se reconnecter",
          searchingAndDraftingText: "Recherche et rédaction en cours",
          thinkingDotsAriaLabel: "Réflexion en cours",
          responseFooter: DICTIONARIES.fr.assistantSpeedStream.responseFooter,
        }}
        onRegenerate={vi.fn()}
        pluginRegistry={registry}
      />,
    );

    expect(screen.getByTestId("live-reflexive-trace-probe")).toBeTruthy();
    expect(screen.getByTestId("assistant-generation-stopped-badge")).toBeTruthy();
    expect(screen.getByTestId("assistant-reply-agent-badge").textContent).toContain("@architecte-solution");
    expect(container.querySelector("math")).not.toBeNull();
    expect(screen.getByTestId("markdown-mermaid-block")).toBeTruthy();
    expect(screen.getByTestId("mcp-app-webview-card").getAttribute("data-pinned")).toBe("true");
    expect(render(<AssistantReplyBubble>Test</AssistantReplyBubble>).container.firstChild).toBeTruthy();
  });
});
