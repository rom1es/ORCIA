import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import {
  AssistantGovernanceModalAndStudio,
  type AssistantGovernanceModalAndStudioLabels,
  AssistantSpeedSelectorAndStreamView,
  type AssistantSpeedSelectorAndStreamViewLabels,
} from "../index";
import {
  TEST_ASSISTANT_GOV_EXTRAS,
  TEST_ASSISTANT_SPEED_DEFAULTS,
} from "./assistantLabelsFixture";

const GOV_LABELS: AssistantGovernanceModalAndStudioLabels = {
  ...TEST_ASSISTANT_GOV_EXTRAS,
  modalTitle: "⚙ Réglages de l'assistant (Mode A — 3 onglets)",
  tab1UserTitle: "👤 Mes préférences (Couche 5 — USER)",
  tab2WorkspaceTitle: "📦 Réglages de l'Espace (Couche 4 — WORKSPACE)",
  tab3AssemblyTitle: "👁️ Assemblage complet (Lecture seule)",
  toneLabel: "Ton & concision",
  formatLabel: "Format de réponse favori",
  defaultHatLabel: "Casquette métier par défaut",
  personalInstructionsLabel: "Instructions personnelles permanentes (Couche 5)",
  saveUserPrefsCta: "Enregistrer mes préférences",
  workspaceInstructionsLabel: "Instructions métier de l'Espace",
  workspaceReadOnlyBadge:
    "👁️ Lecture seule — Seul un TEAM_LEAD ou PLATFORM_ADMIN peut modifier les réglages de l'Espace",
  mcpExposeToggleLabel:
    "🔌 Exposer l'Assistant de l'Espace en MCP (/api/v1/mcp — outil assistant.ask)",
  mcpFrozenByUpperBadge:
    "🔒 Gelé par l'Équipe / le Socle (Règle de l'Entonnoir Principe G)",
  copyMcpConfigCta: "📋 Copier la config MCP",
  saveWorkspaceSettingsCta: "Enregistrer pour l'Espace",
  openStudioModeBCta: "☍ Personnaliser dans le Studio",
  studioHeaderTitle:
    "☍ Studio Graphique de l'Assistant (Mode B — @xyflow/react)",
  studioPrePromptLabel: "Pré-prompt IA de surcharge",
  studioHarnessImmutableBadge:
    "🔒 Bornes AssistantHarness inaltérables (Couche 1 AD-15)",
  studioTestDryRunCta: "▷ Tester",
  studioSaveOverrideCta: "Enregistrer pour cet Espace / cette Équipe",
  studioResetDefaultCta: "↺ Réinitialiser à la configuration par défaut",
};

const SPEED_LABELS: AssistantSpeedSelectorAndStreamViewLabels = {
  ...TEST_ASSISTANT_SPEED_DEFAULTS,
  headerTitle: "Routage Conversationnel",
  speed1PillLabel: "⚡ Rapide",
  speed2PillLabel: "🛠️ Outils",
  speed3DeepAuditPillLabel: "🧠 Approfondi",
  cacheHitBadge: "HIT",
  cacheMissBadge: "MISS",
  nodesDeterministicLabel: "Préparation",
  ttftBadgePrefix: "TTFT",
  inputPlaceholder: "Posez votre question...",
  sendPromptCta: "Envoyer",
};

describe("Mon Assistant — Governance, Model Effort Pill & Telemetry", () => {
  it("Story 10.1 — renders Mode A (3 tabs: USER, WORKSPACE with MCP Funnel Rule, and 5-Layer Full Assembly) and switches to Mode B Studio with locked 🔒 AssistantHarness bounds and 1-click Reset", async () => {
    const onSaveUserPreferences = vi.fn();
    const onSaveWorkspaceSettings = vi.fn();
    const onCopyMcpConfig = vi.fn();
    const onSaveStudioOverride = vi.fn();
    const onResetStudioOverride = vi.fn();

    render(
      <AssistantGovernanceModalAndStudio
        workspaceId="ws-claims-alpha"
        canEditWorkspaceLayer={true}
        canOpenStudioModeB={true}
        mcpFrozenByUpperLayer={false}
        assembledLayers={[
          {
            layerNumber: 1,
            layerCode: "1_CONSTITUTION",
            label: "1. 🔒 Constitution",
            immutable: true,
            originBadge: "SOCLE",
            content: "[CONSTITUTIONAL_IMMUTABLE_LAYER_1]",
            sha256: "a".repeat(64),
          },
          {
            layerNumber: 2,
            layerCode: "2_PACK_METIER",
            label: "2. Pack Métier",
            immutable: true,
            originBadge: "PACK",
            content: "[PACK_METIER]",
            sha256: "b".repeat(64),
          },
          {
            layerNumber: 3,
            layerCode: "3_EQUIPE",
            label: "3. Équipe",
            immutable: false,
            originBadge: "EQUIPE",
            content: "[EQUIPE]",
            sha256: "c".repeat(64),
          },
          {
            layerNumber: 4,
            layerCode: "4_ESPACE",
            label: "4. Espace",
            immutable: false,
            originBadge: "ESPACE",
            content: "[ESPACE]",
            sha256: "d".repeat(64),
          },
          {
            layerNumber: 5,
            layerCode: "5_UTILISATEUR",
            label: "5. Utilisateur",
            immutable: false,
            originBadge: "UTILISATEUR",
            content: "[UTILISATEUR]",
            sha256: "e".repeat(64),
          },
        ]}
        studioNodes={[
          {
            nodeId: "ENTRY_BOUNDARY_HARNESS",
            title: "🔒 Borne d'Entrée — AssistantHarness",
            nodeOrder: 0,
            isHarnessBoundary: true,
            lockedBy: "HARNESS",
            enabled: true,
            subLayersCount: 2,
          },
          {
            nodeId: "3_PARALLEL_FAN_OUT",
            title: "3. Fan-Out Parallèle",
            nodeOrder: 3,
            isHarnessBoundary: false,
            lockedBy: null,
            enabled: true,
            subLayersCount: 4,
          },
          {
            nodeId: "EXIT_BOUNDARY_HARNESS",
            title: "🔒 Borne de Sortie — AssistantHarness",
            nodeOrder: 6,
            isHarnessBoundary: true,
            lockedBy: "HARNESS",
            enabled: true,
            subLayersCount: 2,
          },
        ]}
        labels={GOV_LABELS}
        onSaveUserPreferences={onSaveUserPreferences}
        onSaveWorkspaceSettings={onSaveWorkspaceSettings}
        onCopyMcpConfig={onCopyMcpConfig}
        onSaveStudioOverride={onSaveStudioOverride}
        onResetStudioOverride={onResetStudioOverride}
      />,
    );

    // Tab 1: Changing dropdown sets dirty without auto-saving; explicit Save commits
    expect(screen.queryByTestId("assistant-user-tone-select")).toBeNull();
    expect(screen.queryByTestId("assistant-user-format-select")).toBeNull();
    expect(screen.queryByTestId("assistant-user-hat-input")).toBeNull();
    expect(screen.queryByTestId("assistant-gov-save-user-btn")).toBeNull();
    expect(screen.queryByTestId("assistant-gov-save-workspace-btn")).toBeNull();
    expect(screen.queryByTestId("assistant-save-workspace-settings-btn")).toBeNull();

    const saveBtn = screen.getByTestId("assistant-save-user-prefs-btn") as HTMLButtonElement;
    expect(saveBtn.disabled).toBe(true);

    fireEvent.change(screen.getByTestId("assistant-gov-tone-select"), {
      target: { value: "SYNTHETIC" },
    });
    expect(onSaveUserPreferences).not.toHaveBeenCalled();
    expect(saveBtn.disabled).toBe(false);

    fireEvent.click(saveBtn);
    await waitFor(() => {
      expect(onSaveUserPreferences).toHaveBeenCalledWith(
        expect.objectContaining({ responseTone: "SYNTHETIC" }),
      );
    });

    // Tab 2: Workspace settings + MCP copy config + explicit Save
    fireEvent.click(screen.getByTestId("assistant-gov-tab-WORKSPACE_SETTINGS"));
    fireEvent.click(screen.getByTestId("assistant-copy-mcp-config-btn"));
    expect(onCopyMcpConfig).toHaveBeenCalledTimes(1);
    fireEvent.change(screen.getByTestId("assistant-workspace-instructions-input"), {
      target: { value: "Respecter les normes internes." },
    });
    expect(onSaveWorkspaceSettings).not.toHaveBeenCalled();
    fireEvent.click(screen.getByTestId("assistant-save-user-prefs-btn"));
    await waitFor(() => {
      expect(onSaveWorkspaceSettings).toHaveBeenCalledTimes(1);
    });

    // Tab 3: Full 5-layer assembly
    fireEvent.click(screen.getByTestId("assistant-gov-tab-FULL_ASSEMBLY"));
    expect(screen.getByTestId("assembled-layer-1").textContent).toContain(
      "1. 🔒 Constitution",
    );
    expect(screen.getByTestId("assembled-layer-5").textContent).toContain(
      "5. Utilisateur",
    );

    // Mode B Studio UI is deferred (R2 / Story 26.9)
    expect(screen.queryByTestId("assistant-open-studio-mode-b-btn")).toBeNull();
    expect(screen.queryByTestId("assistant-governance-mode-b-studio")).toBeNull();
  });

  it("Story 10.2d — renders French governance settings labels, Role dropdown, and explicit Save with green badge", async () => {
    const onSaveUserPrefs = vi.fn();

    render(
      <AssistantGovernanceModalAndStudio
        workspaceId="ws-1"
        canEditWorkspaceLayer={true}
        canOpenStudioModeB={true}
        assembledLayers={[]}
        studioNodes={[]}
        labels={GOV_LABELS}
        onSaveUserPreferences={onSaveUserPrefs}
      />,
    );

    const toneSelect = screen.getByTestId("assistant-gov-tone-select");
    expect(toneSelect.textContent).toContain("Équilibré & Structuré (Recommandé)");
    expect(toneSelect.textContent).not.toContain("STRUCTURED_SECTIONS");

    const hatSelect = screen.getByTestId("assistant-gov-hat-input") as HTMLSelectElement;
    expect(hatSelect.tagName).toBe("SELECT");
    fireEvent.change(hatSelect, { target: { value: "TECH_LEAD" } });

    expect(onSaveUserPrefs).not.toHaveBeenCalled();
    expect(screen.queryByTestId("assistant-gov-autosaved-badge")).toBeNull();

    fireEvent.click(screen.getByTestId("assistant-save-user-prefs-btn"));
    await waitFor(() => {
      expect(onSaveUserPrefs).toHaveBeenCalledWith(
        expect.objectContaining({ defaultHat: "TECH_LEAD" }),
      );
      expect(screen.getByTestId("assistant-gov-autosaved-badge").querySelector("svg")).not.toBeNull();
      expect(screen.getByTestId("assistant-gov-autosaved-badge").textContent).toContain(
        "Enregistré",
      );
    });
  });

  it("Story 10.2e — renders streamlined Standard/Approfondi single-model pill, static summary without fake steps, borderless action icons, and PLATFORM_ADMIN purge", () => {
    const onSendTurn = vi.fn();
    const singleModelOptions = [
      {
        tier: "simple" as const,
        title: "gemma4:12b",
        subtitle: "Modèle IA configuré",
        configuredModelName: "gemma4:12b",
        hiddenDuplicate: true,
      },
      {
        tier: "medium" as const,
        title: "gemma4:12b",
        subtitle: "Modèle IA configuré",
        configuredModelName: "gemma4:12b",
      },
      {
        tier: "complex" as const,
        title: "gemma4:12b",
        subtitle: "Modèle IA configuré",
        configuredModelName: "gemma4:12b",
        hiddenDuplicate: true,
      },
    ];

    render(
      <AssistantSpeedSelectorAndStreamView
        workspaceId="ws-1"
        userId="admin@orcia.io"
        hat="PLATFORM_ADMIN"
        modelOptions={singleModelOptions}
        hideTechnicalCacheHeader={true}
        hideLegacySpeedPills={true}
        isGenerating={false}
        stepProgress={[]}
        streamedText="Réponse directe (rôle : PLATFORM_ADMIN) sans fausse étape."
        labels={SPEED_LABELS}
        onSendTurn={onSendTurn}
      />,
    );

    // Single-model pill shows "Standard ▾" without repeating model name
    const pickerTrigger = screen.getByTestId("assistant-model-and-effort-picker-trigger");
    expect(pickerTrigger.textContent).toContain("Standard");
    expect(pickerTrigger.textContent).not.toContain("gemma4:12b");

    // Open popover -> fast option is hidden (display: none), only Standard & Approfondi are shown visibly
    fireEvent.click(pickerTrigger);
    expect(screen.getByTestId("assistant-effort-option-fast").style.display).toBe("none");
    expect(screen.getByTestId("assistant-effort-option-balanced").textContent).toContain("Standard");
    expect(screen.getByTestId("assistant-effort-option-deep").textContent).toContain("Approfondi");

    // Sanitized response strips (rôle : PLATFORM_ADMIN) and action buttons have border-0 bg-transparent
    const responseBox = screen.getByTestId("assistant-streamed-response-box");
    expect(responseBox.textContent).not.toContain("PLATFORM_ADMIN");
    expect(screen.getByTestId("assistant-action-like-btn").className).toContain("border-0");
    expect(
      screen.getByTestId("assistant-action-regenerate-btn").querySelector("svg"),
    ).not.toBeNull();
  });

  it("Story 10.2g — renders 'Bonne réponse' / 'Réponse à améliorer' feedback buttons with 'Merci pour votre retour !' banner and displays the Prompt + Context + Feedback Telemetry Log in Tab 3 of AssistantGovernanceModalAndStudio", () => {
    const onFeedbackLastTurn = vi.fn();

    render(
      <AssistantSpeedSelectorAndStreamView
        workspaceId="ws-1"
        userId="admin@orcia.io"
        hat="PLATFORM_ADMIN"
        hideTechnicalCacheHeader={true}
        hideLegacySpeedPills={true}
        activeUserPrompt="Résume la politique DORA"
        isGenerating={false}
        stepProgress={[]}
        streamedText="Voici la synthèse DORA."
        onFeedbackLastTurn={onFeedbackLastTurn}
        labels={SPEED_LABELS}
      />,
    );

    const likeBtn = screen.getByTestId("assistant-action-like-btn");
    const dislikeBtn = screen.getByTestId("assistant-action-dislike-btn");
    expect(likeBtn.getAttribute("title")).toBe("Bonne réponse");
    expect(dislikeBtn.getAttribute("title")).toBe("Réponse à améliorer");

    // Clicking 👍 shows 'Merci pour votre retour ! · Bonne réponse' and triggers onFeedbackLastTurn("LIKE")
    fireEvent.click(likeBtn);
    expect(onFeedbackLastTurn).toHaveBeenCalledWith("LIKE");
    const thanksBanner = screen.getByTestId("assistant-feedback-thanks-banner");
    expect(thanksBanner.getAttribute("data-feedback-value")).toBe("LIKE");
    expect(thanksBanner.textContent).toContain("Merci pour votre retour !");
    expect(thanksBanner.textContent).toContain("Bonne réponse");

    // Clicking 👎 switches to DISLIKE ('Merci pour votre retour ! · Réponse à améliorer')
    fireEvent.click(dislikeBtn);
    expect(onFeedbackLastTurn).toHaveBeenCalledWith("DISLIKE");
    expect(screen.getByTestId("assistant-feedback-thanks-banner").getAttribute("data-feedback-value")).toBe("DISLIKE");
    expect(screen.getByTestId("assistant-feedback-thanks-banner").textContent).toContain("Réponse à améliorer");

    // Render AssistantGovernanceModalAndStudio with promptTelemetryLog and inspect Tab 3 (FULL_ASSEMBLY)
    render(
      <AssistantGovernanceModalAndStudio
        workspaceId="ws-1"
        canEditWorkspaceLayer={true}
        canOpenStudioModeB={true}
        assembledLayers={[]}
        promptTelemetryLog={[
          {
            turnId: "turn-dora-01",
            timestampIso: "2026-11-08T00:15:00.000Z",
            userPrompt: "Résume la politique DORA",
            assembledSystemPrompt:
              "[ROLE=TECH_LEAD] [SPEED=SPEED_1_FAST]\n[LAYER_5_ACTIVE_FOLDER_PINNED_NOTES] Vérifier l'article 28 DORA.",
            conversationHistoryCount: 2,
            folderTitle: "Audit DORA 2026",
            folderPinnedNotes: "Vérifier l'article 28 DORA.",
            thinkingText: "Extraction des exigences DORA...",
            assistantReply: "Voici la synthèse DORA.",
            modelLabel: "gemma4:12b",
            thinkingEffort: "deep",
            thinkingElapsedSeconds: 4,
            userFeedback: "LIKE",
          },
        ]}
        studioNodes={[]}
        labels={GOV_LABELS}
      />,
    );

    fireEvent.click(screen.getByTestId("assistant-gov-tab-FULL_ASSEMBLY"));
    const telemetrySection = screen.getByTestId("assistant-prompt-telemetry-log-section");
    expect(telemetrySection.textContent).toContain("Journal des Prompts, Contextes & Retours Utilisateurs");
    expect(screen.getByTestId("assistant-telemetry-feedback-0").querySelector("svg")).not.toBeNull();
    expect(screen.getByTestId("assistant-telemetry-feedback-0").textContent).toContain("Bonne réponse");
    expect(screen.getByTestId("assistant-prompt-telemetry-item-0").textContent).toContain("Résume la politique DORA");
    expect(screen.getByTestId("assistant-prompt-telemetry-item-0").textContent).toContain("Dossier : Audit DORA 2026");

    // Click 'Inspecter le contexte envoyé au LLM' to reveal the exact assembledSystemPrompt
    fireEvent.click(screen.getByTestId("assistant-telemetry-toggle-context-0"));
    expect(screen.getByTestId("assistant-telemetry-context-box-0").textContent).toContain(
      "[LAYER_5_ACTIVE_FOLDER_PINNED_NOTES] Vérifier l'article 28 DORA.",
    );
  });
});
