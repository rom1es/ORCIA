import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import {
  AssistantFoldersAndCollaborativeThreadView,
  type AssistantFoldersAndCollaborativeThreadViewLabels,
  AssistantSpeedSelectorAndStreamView,
  type AssistantSpeedSelectorAndStreamViewLabels,
} from "../index";
import {
  TEST_ASSISTANT_FOLDER_EXTRAS,
  TEST_ASSISTANT_SPEED_DEFAULTS,
} from "./assistantLabelsFixture";

describe("Mon Assistant — History, Folders & Streaming Controls", () => {
  it("Story 10.2b — toggles Play (▶) and Stop (■) button, displays collapsible AssistantThinkingSubWindow with live second counter and intermediate outputs, auto-collapses when response streams, and preserves partial output on Stop", () => {
    vi.useFakeTimers();
    try {
      const onSendTurn = vi.fn();
      const onStopGeneration = vi.fn();
      const speedLabels: AssistantSpeedSelectorAndStreamViewLabels = {
        ...TEST_ASSISTANT_SPEED_DEFAULTS,
        headerTitle: "Routage Conversationnel à 3 Vitesses",
        speed1PillLabel: "⚡ Rapide",
        speed2PillLabel: "🛠️ Outils",
        speed3DeepAuditPillLabel: "🧠 Approfondi",
        cacheHitBadge: "HIT",
        cacheMissBadge: "MISS",
        nodesDeterministicLabel: "Nœuds 1–4",
        ttftBadgePrefix: "TTFT",
        inputPlaceholder: "Posez votre question...",
        sendPromptCta: "Envoyer",
      };

      const { rerender } = render(
        <AssistantSpeedSelectorAndStreamView
          workspaceId="ws-claims-alpha"
          userId="u-claire-01"
          hat="PM"
          isGenerating={false}
          stepProgress={[]}
          streamedText=""
          labels={speedLabels}
          onSendTurn={onSendTurn}
          onStopGeneration={onStopGeneration}
        />,
      );

      // 1. When idle (!isGenerating), send button displays triangle play wireframe SVG icon
      expect(screen.getByTestId("assistant-send-play-icon").querySelector("svg")).not.toBeNull();
      expect(screen.queryByTestId("assistant-stop-square-icon")).toBeNull();

      // 2. When generating starts (isGenerating=true), button is NOT disabled and shows square stop SVG icon
      rerender(
        <AssistantSpeedSelectorAndStreamView
          workspaceId="ws-claims-alpha"
          userId="u-claire-01"
          hat="PM"
          isGenerating={true}
          stepProgress={[
            {
              stepCode: "NODES_1_TO_4_DETERMINISTIC",
              label: "Analyse de la question & cadrage",
              durationMs: 18,
              status: "COMPLETED",
              intermediateOutput: "Demande cadrée : synthèse des risques.",
            },
            {
              stepCode: "NODE_5_SINGLE_STREAM_LLM",
              label: "Réflexion intermédiaire du modèle",
              durationMs: 1200,
              status: "RUNNING",
              intermediateOutput: "Vérification des règles de gestion...",
            },
          ]}
          streamedText=""
          labels={speedLabels}
          onSendTurn={onSendTurn}
          onStopGeneration={onStopGeneration}
        />,
      );

      const actionBtn = screen.getByTestId("assistant-three-speed-send-btn") as HTMLButtonElement;
      expect(actionBtn.disabled).toBe(false);
      expect(screen.getByTestId("assistant-stop-square-icon").querySelector("svg")).not.toBeNull();

      // Thinking sub-window is open by default while thinking (data-expanded="true")
      const subWindow = screen.getByTestId("assistant-thinking-subwindow");
      expect(subWindow.getAttribute("data-expanded")).toBe("true");
      expect(
        screen.getByTestId("assistant-step-intermediate-output-NODES_1_TO_4_DETERMINISTIC")
          .textContent,
      ).toContain("Demande cadrée : synthèse des risques.");
      expect(
        screen.getByTestId("assistant-step-intermediate-output-NODE_5_SINGLE_STREAM_LLM")
          .textContent,
      ).toContain("Vérification des règles de gestion...");

      // 3. Live timer increments every second while isGenerating === true
      expect(screen.getByTestId("assistant-thinking-subwindow-header-label").textContent).toContain(
        "0s",
      );
      vi.advanceTimersByTime(2000);
      rerender(
        <AssistantSpeedSelectorAndStreamView
          workspaceId="ws-claims-alpha"
          userId="u-claire-01"
          hat="PM"
          isGenerating={true}
          stepProgress={[
            {
              stepCode: "NODES_1_TO_4_DETERMINISTIC",
              label: "Analyse de la question & cadrage",
              durationMs: 18,
              status: "COMPLETED",
              intermediateOutput: "Demande cadrée : synthèse des risques.",
            },
            {
              stepCode: "NODE_5_SINGLE_STREAM_LLM",
              label: "Réflexion intermédiaire du modèle",
              durationMs: 2000,
              status: "RUNNING",
              intermediateOutput: "Vérification des règles de gestion...",
            },
          ]}
          streamedText=""
          labels={speedLabels}
          onSendTurn={onSendTurn}
          onStopGeneration={onStopGeneration}
        />,
      );
      expect(
        screen.getByTestId("assistant-step-live-timer-NODE_5_SINGLE_STREAM_LLM").textContent,
      ).toContain("s");

      // 4. When streamedText starts arriving in the main box, sub-window auto-collapses (data-expanded="false")
      rerender(
        <AssistantSpeedSelectorAndStreamView
          workspaceId="ws-claims-alpha"
          userId="u-claire-01"
          hat="PM"
          isGenerating={true}
          stepProgress={[
            {
              stepCode: "NODES_1_TO_4_DETERMINISTIC",
              label: "Analyse de la question & cadrage",
              durationMs: 18,
              status: "COMPLETED",
              intermediateOutput: "Demande cadrée : synthèse des risques.",
            },
            {
              stepCode: "NODE_5_SINGLE_STREAM_LLM",
              label: "Réflexion intermédiaire du modèle",
              durationMs: 2400,
              status: "COMPLETED",
              intermediateOutput: "Vérification terminée.",
            },
          ]}
          streamedText="Voici le début de la réponse générée progressivement..."
          labels={speedLabels}
          onSendTurn={onSendTurn}
          onStopGeneration={onStopGeneration}
        />,
      );
      expect(screen.getByTestId("assistant-thinking-subwindow").getAttribute("data-expanded")).toBe(
        "false",
      );
      expect(screen.getByTestId("assistant-streamed-response-box").textContent).toContain(
        "Voici le début de la réponse générée progressivement...",
      );

      // Clicking the sub-window toggle re-expands it so the user can inspect intermediate outputs
      fireEvent.click(screen.getByTestId("assistant-thinking-subwindow-toggle"));
      expect(screen.getByTestId("assistant-thinking-subwindow").getAttribute("data-expanded")).toBe(
        "true",
      );

      // 5. Clicking the Stop square button (■) calls onStopGeneration, preserves text, and shows stopped badge
      fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));
      expect(onStopGeneration).toHaveBeenCalledTimes(1);

      rerender(
        <AssistantSpeedSelectorAndStreamView
          workspaceId="ws-claims-alpha"
          userId="u-claire-01"
          hat="PM"
          isGenerating={false}
          generationStopped={true}
          stepProgress={[
            {
              stepCode: "NODES_1_TO_4_DETERMINISTIC",
              label: "Analyse de la question & cadrage",
              durationMs: 18,
              status: "COMPLETED",
              intermediateOutput: "Demande cadrée : synthèse des risques.",
            },
          ]}
          streamedText="Voici le début de la réponse générée progressivement..."
          labels={speedLabels}
          onSendTurn={onSendTurn}
          onStopGeneration={onStopGeneration}
        />,
      );

      expect(screen.getByTestId("assistant-send-play-icon").querySelector("svg")).not.toBeNull();
      expect(screen.getByTestId("assistant-generation-stopped-badge").querySelector("svg")).not.toBeNull();
      expect(screen.getByTestId("assistant-generation-stopped-badge").textContent).toContain(
        "Génération interrompue par l'utilisateur",
      );
      expect(screen.getByTestId("assistant-streamed-response-box").textContent).toContain(
        "Voici le début de la réponse générée progressivement...",
      );
    } finally {
      vi.useRealTimers();
    }
  });

  it("Story 10.4 — renders 3-tab Mon Assistant header (💬 Discussion active, 📁 Dossiers, 🕘 Historique), Layer 5 folder notes continuity, 1-click Process Bridge, 3-level sharing with restricted sources warning, and Redis turn lock banner", () => {
    const onSelectFolder = vi.fn();
    const onUpdatePinnedNotes = vi.fn();
    const onLaunchProcessFromFolder = vi.fn();
    const onChangeVisibility = vi.fn();
    const onSendCollaborativeMessage = vi.fn();

    const folderLabels: AssistantFoldersAndCollaborativeThreadViewLabels = {
      ...TEST_ASSISTANT_FOLDER_EXTRAS,
      tab1ActiveDiscussionTitle: "💬 Discussion active",
      tab2FoldersTitlePrefix: "📁 Dossiers",
      tab3HistorySearchTitle: "🕘 Historique & Recherche",
      activeFolderPillPrefix: "📁 Dossier",
      pinnedNotesButtonLabel: "📌 Notes du dossier",
      launchProcessFromFolderCta: "☍ Lancer un Processus à partir de ce dossier →",
      shareButtonLabel: "👥 Partager",
      visibilityPrivateLabel: "🔒 Privé",
      visibilitySharedSelectedLabel: "👥 Partagé avec des collègues choisis",
      visibilityWorkspaceOpenLabel: "📦 Ouvert à tout l'Espace",
      restrictedSourcesWarningText:
        "⚠️ Ce dossier cite des sources restreintes : leurs extraits seront masqués (🔒 Source restreinte) pour les collègues non habilités.",
      searchPlaceholder: "Rechercher dans les discussions, dossiers et artefacts...",
    };

    render(
      <AssistantFoldersAndCollaborativeThreadView
        workspaceId="ws-claims-alpha"
        activeFolderId="folder-checkout-01"
        folders={[
          {
            folderId: "folder-checkout-01",
            title: "Refonte Tunnel Checkout",
            pinnedNotesMarkdown: "Décision #1 : conserver le PSP Stripe en secours.",
            consolidatedSummary: "Synthèse de 3 discussions sur le parcours paiement.",
            visibilityMode: "SHARED_SELECTED",
            hasRestrictedSources: true,
            assembledLayer5PromptBlock:
              "[LAYER_5_FOLDER_CONTINUITY folder=Refonte Tunnel Checkout] 📌 Notes : PSP Stripe",
          },
        ]}
        historyHits={[
          {
            itemId: "hit-thread-01",
            itemKind: "THREAD",
            title: "Arbitrage PSP Checkout",
            snippet: "Comparaison des latences 3DS2",
          },
        ]}
        activeTurnLockBanner="✍️ Yanis interroge l'assistant..."
        currentAuthorPassthroughIdentity="passthrough:oidc:u-yanis-01:yanis@orcia.io"
        labels={folderLabels}
        onSelectFolder={onSelectFolder}
        onUpdatePinnedNotes={onUpdatePinnedNotes}
        onLaunchProcessFromFolder={onLaunchProcessFromFolder}
        onChangeVisibility={onChangeVisibility}
        onSendCollaborativeMessage={onSendCollaborativeMessage}
      />,
    );

    // Redis turn lock banner & personal Passthrough identity
    expect(
      screen.getByTestId("assistant-redis-turn-lock-banner").textContent,
    ).toContain("✍️ Yanis interroge l'assistant...");
    expect(
      screen.getByTestId("assistant-author-passthrough-badge").textContent,
    ).toContain("passthrough:oidc:u-yanis-01:yanis@orcia.io");

    // Open 📌 Notes du dossier (Layer 5 Continuity) and update notes
    fireEvent.click(screen.getByTestId("assistant-folder-notes-toggle-btn"));
    expect(
      screen.getByTestId("assistant-layer5-injected-preview").textContent,
    ).toContain("LAYER_5_FOLDER_CONTINUITY");
    fireEvent.click(screen.getByTestId("assistant-save-pinned-notes-btn"));
    expect(onUpdatePinnedNotes).toHaveBeenCalledWith(
      "folder-checkout-01",
      "Décision #1 : conserver le PSP Stripe en secours.",
    );

    // Open 👥 Partager modal, check preventive restricted sources warning & change visibility
    fireEvent.click(screen.getByTestId("assistant-folder-share-modal-btn"));
    expect(
      screen.getByTestId("assistant-share-restricted-sources-warning").textContent,
    ).toContain("🔒 Source restreinte");
    fireEvent.click(screen.getByTestId("folder-visibility-btn-WORKSPACE_OPEN"));
    expect(onChangeVisibility).toHaveBeenCalledWith(
      "folder-checkout-01",
      "WORKSPACE_OPEN",
    );

    // 1-click Process Bridge (`☍ Lancer un Processus à partir de ce dossier →`)
    fireEvent.click(
      screen.getByTestId("assistant-launch-process-from-folder-btn"),
    );
    expect(onLaunchProcessFromFolder).toHaveBeenCalledWith(
      "folder-checkout-01",
      "orcia://pack-sdlc/workflows/ticket-to-tech-spec",
    );

    // Switch to Tab 2 (`📁 Dossiers (1)`) and Tab 3 (`🕘 Historique & Recherche`)
    fireEvent.click(screen.getByTestId("assistant-main-tab-FOLDERS"));
    fireEvent.click(
      screen.getByTestId("assistant-select-folder-btn-folder-checkout-01"),
    );
    expect(onSelectFolder).toHaveBeenCalledWith("folder-checkout-01");

    fireEvent.click(screen.getByTestId("assistant-main-tab-HISTORY_SEARCH"));
    expect(
      screen.getByTestId("assistant-history-hit-hit-thread-01").textContent,
    ).toContain("Arbitrage PSP Checkout");
  });
});
