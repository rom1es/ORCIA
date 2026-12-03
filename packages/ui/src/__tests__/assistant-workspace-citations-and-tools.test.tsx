import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import {
  AssistantCitationPillsAndArtifactCard,
  type AssistantCitationPillsAndArtifactCardLabels,
  AssistantSpeedSelectorAndStreamView,
  type AssistantSpeedSelectorAndStreamViewLabels,
} from "../index";
import {
  TEST_ASSISTANT_AGENT_OPTIONS,
  TEST_ASSISTANT_CITATIONS_EXTRAS,
  TEST_ASSISTANT_ORCIA_DOCUMENTS,
  TEST_ASSISTANT_SKILL_OPTIONS,
  TEST_ASSISTANT_SPEED_DEFAULTS,
} from "./assistantLabelsFixture";

describe("Mon Assistant — 3-Speed Routing, Citations & Tools Autocomplete", () => {
  it("Story 10.2 — renders 3-Speed Conversational Selector (⚡ Rapide, @Agent / /Skill, 🧠 Approfondi), Redis cache badge, and real-time step progress", () => {
    const onSendTurn = vi.fn();
    const speedLabels: AssistantSpeedSelectorAndStreamViewLabels = {
      ...TEST_ASSISTANT_SPEED_DEFAULTS,
      headerTitle: "Routage Conversationnel à 3 Vitesses & Cache Redis 5 Couches",
      speed1PillLabel: "⚡ Vitesse 1 — Rapide (TTFT < 1,2 s)",
      speed2PillLabel: "🛠️ Vitesse 2 — @Agent / /Skill (TTFT < 2,5 s)",
      speed3DeepAuditPillLabel: "🧠 Approfondi (Audit multi-facettes AD-10)",
      cacheHitBadge: "⚡ Cache Redis HIT",
      cacheMissBadge: "🔄 Cache Redis MISS",
      nodesDeterministicLabel: "Nœuds 1–4 déterministes",
      ttftBadgePrefix: "TTFT",
      inputPlaceholder: "Posez votre question, mentionnez @Agent ou /Skill...",
      sendPromptCta: "Envoyer",
    };

    render(
      <AssistantSpeedSelectorAndStreamView
        workspaceId="ws-claims-alpha"
        userId="u-claire-01"
        hat="PM"
        cacheHit={true}
        cacheLookupMs={1.2}
        nodes1To4DeterministicMs={15.7}
        ttftMs={395.7}
        stepProgress={[
          {
            stepCode: "CONNECTOR_INTERROGATION",
            label: "🔍 Interrogation de Jira...",
            durationMs: 520,
            status: "COMPLETED",
            connectorOrLens: "@jira-triage",
          },
        ]}
        streamedText="Réponse vérifiée [S1]"
        labels={speedLabels}
        onSendTurn={onSendTurn}
      />,
    );

    expect(screen.getByTestId("assistant-prompt-cache-badge").textContent).toContain(
      "assistant:prompt:ws-claims-alpha:u-claire-01:PM",
    );
    expect(screen.getByTestId("assistant-step-progress-list").textContent).toContain(
      "🔍 Interrogation de Jira...",
    );

    // Clicking Send on an empty input populates a default test prompt and triggers onSendTurn immediately
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));
    expect(onSendTurn).toHaveBeenCalledWith(
      expect.objectContaining({
        requestedSpeed: "SPEED_1_FAST",
        deepAuditPillActive: false,
      }),
    );

    // Typing @jira-triage switches to SPEED_2_AGENT_TOOLS automatically
    fireEvent.change(screen.getByTestId("assistant-three-speed-input"), {
      target: { value: "Vérifie @jira-triage sur le backlog" },
    });
    fireEvent.keyDown(screen.getByTestId("assistant-three-speed-input"), {
      key: "Enter",
    });
    expect(onSendTurn).toHaveBeenCalledWith({
      userPrompt: "Vérifie @jira-triage sur le backlog",
      requestedSpeed: "SPEED_2_AGENT_TOOLS",
      deepAuditPillActive: false,
    });

    // Clicking 🧠 Approfondi toggles SPEED_3_DEEP_AUDIT
    fireEvent.click(screen.getByTestId("assistant-deep-audit-pill-toggle"));
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));
    expect(onSendTurn).toHaveBeenLastCalledWith({
      userPrompt: "Vérifie @jira-triage sur le backlog",
      requestedSpeed: "SPEED_3_DEEP_AUDIT",
      deepAuditPillActive: true,
    });
  });

  it("Story 10.3 — renders deterministic [S1]/[G1]/[O1] pills, filters restricted sources for shared readers without leaking snippets, highlights phantom citations, and enforces Verrou V5 on artifact cards", () => {
    const onInspectSource = vi.fn();
    const onRequestRestrictedAccess = vi.fn();
    const onSaveDraft = vi.fn();
    const onContinueInProcess = vi.fn();
    const citationLabels: AssistantCitationPillsAndArtifactCardLabels = {
      ...TEST_ASSISTANT_CITATIONS_EXTRAS,
      freshnessFreshBadge: "✅ À jour",
      freshnessStaleBadge: "⚠️ [STALE_WARNING]",
      restrictedSourcePillSuffix: "🔒 Source restreinte",
      requestAccessCta: "Demander l'accès",
      unverifiedCitationBadge: "⚠️ [Citation non vérifiée] neutralisée",
      artifactCardTitlePrefix: "📄 Carte d'Artefact Structuré",
      copyArtifactCta: "📋 Copier",
      exportArtifactCta: "⬇️ Exporter",
      saveDraftCta: "💾 Enregistrer le brouillon (@draft)",
      continueInProcessCta: "☍ Poursuivre dans un Processus →",
      v5LockNoticeText:
        "🔒 Verrou V5 (AD-15) : Aucune écriture directe vers Git/Confluence/Jira ni publication @v1 hors Gate humaine.",
    };

    render(
      <AssistantCitationPillsAndArtifactCard
        sanitizedResponseText="Conformément à l'ADR [S1] et à l'invariant [G1], bien que [Citation non vérifiée] ait été filtrée."
        strippedPhantomTags={["S99"]}
        sources={[
          {
            tag: "S1",
            index: 1,
            uri: "confluence://claims/ADR-012",
            title: "ADR-012 — Tarification Sinistres",
            authorityTier: "REFERENCE",
            freshness: "FRESH",
            snippet: "Le plafond d'indemnisation automatique est fixé à 5 000 €.",
            lineStart: 12,
            lineEnd: 28,
            restrictedAccess: false,
            displayPill: "[S1 · ADR-012 — Tarification Sinistres]",
          },
          {
            tag: "S2",
            index: 2,
            uri: "confluence://reinsurance/audit-2026",
            title: "Audit Confidentiel Réassurance",
            authorityTier: "ACTIVE",
            freshness: "FRESH",
            snippet: null,
            lineStart: 1,
            lineEnd: 15,
            restrictedAccess: true,
            displayPill: "[S2 · 🔒 Source restreinte — Demander l'accès]",
          },
        ]}
        glossaryItems={[
          {
            tag: "G1",
            label: "Plafond Sinistre Automatique",
            ontologyLevel: "N1_DIRECTIVE",
            definition: "Tout paiement > 5 000 € exige une Gate humaine.",
          },
        ]}
        toolOutputs={[
          {
            tag: "O1",
            toolName: "@jira-triage",
            connectorUri: "jira://CLAIMS-402",
            summary: "Ticket critique en attente d'arbitrage",
          },
        ]}
        footerSummaryLine="📚 2 sources (1 REFERENCE, 1 restreinte) · 1 terme N1 · 1 outil"
        artifactTitle="Spécification Technique — Routeur Sinistres"
        artifactContent={"# Spécification Technique\n- Plafond : 5 000 € [S1]"}
        labels={citationLabels}
        onInspectSource={onInspectSource}
        onRequestRestrictedAccess={onRequestRestrictedAccess}
        onSaveDraft={onSaveDraft}
        onContinueInProcess={onContinueInProcess}
      />,
    );

    expect(
      screen.getByTestId("assistant-phantom-citations-alert").textContent,
    ).toContain("S99");

    // Clicking accessible [S1] opens side inspector panel with snippet
    fireEvent.click(screen.getByTestId("citation-pill-S1"));
    expect(onInspectSource).toHaveBeenCalledWith(
      expect.objectContaining({ tag: "S1", authorityTier: "REFERENCE" }),
    );
    expect(
      screen.getByTestId("citation-side-inspector-panel").textContent,
    ).toContain("5 000 €");

    // Restricted [S2] never leaks snippet and triggers onRequestRestrictedAccess
    expect(
      screen.getByTestId("citation-pill-restricted-S2").textContent,
    ).toContain("🔒 Source restreinte");
    fireEvent.click(screen.getByTestId("citation-request-access-btn-S2"));
    expect(onRequestRestrictedAccess).toHaveBeenCalledWith(
      "confluence://reinsurance/audit-2026",
    );

    // Structured Artifact Card actions + Verrou V5 bridge
    fireEvent.click(screen.getByTestId("artifact-card-continue-process-btn"));
    expect(onContinueInProcess).toHaveBeenCalledWith(
      "Spécification Technique — Routeur Sinistres",
      "# Spécification Technique\n- Plafond : 5 000 € [S1]",
      ["S1", "S2"],
    );
  });

  it("Story 10.2d — renders right-aligned blue user question bubble, animated thinking slider, response actions bar (Like, Copy, Regenerate), @Agent and /Skill dynamic autocomplete, document attach, and clickable RAG source links", () => {
    const onSendTurn = vi.fn();
    const onRegenerate = vi.fn();
    const onOpenFolders = vi.fn();
    const speedLabels: AssistantSpeedSelectorAndStreamViewLabels = {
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

    const { rerender } = render(
      <AssistantSpeedSelectorAndStreamView
        workspaceId="ws-1"
        userId="admin@orcia.io"
        hat="PLATFORM_ADMIN"
        hideTechnicalCacheHeader={true}
        hideLegacySpeedPills={true}
        activeUserPrompt="Comment sécuriser les accès aux documents ?"
        isGenerating={true}
        stepProgress={[]}
        streamedText=""
        ragCitations={[
          {
            title: "Politique de Sécurité des Espaces",
            uri: "https://docs.orcia.local/securite/espaces",
          },
        ]}
        agentOptions={TEST_ASSISTANT_AGENT_OPTIONS}
        skillOptions={TEST_ASSISTANT_SKILL_OPTIONS}
        orciaDocuments={TEST_ASSISTANT_ORCIA_DOCUMENTS}
        labels={speedLabels}
        onOpenFoldersFromPlus={onOpenFolders}
        onRegenerateLastTurn={onRegenerate}
        onSendTurn={onSendTurn}
      />,
    );

    // 1. User question bubble is right-aligned on blue background while generating, and thinking slider indicator is shown
    const userBubble = screen.getByTestId("assistant-user-question-bubble");
    expect(userBubble.textContent).toBe("Comment sécuriser les accès aux documents ?");
    expect(userBubble.style.backgroundColor).toBe("var(--color-action-primary)");
    expect(userBubble.style.marginLeft).toBe("auto");
    const thinkingSlider = screen.getByTestId("assistant-thinking-slider-indicator");
    expect(thinkingSlider.textContent).toContain("Recherche et rédaction en cours");
    expect(thinkingSlider.textContent).not.toContain("en cours…");
    expect(thinkingSlider.textContent).not.toContain("en cours...");
    const pulsingDots = screen.getByTestId("assistant-thinking-pulsing-dots");
    expect(pulsingDots.querySelectorAll(".animate-bounce").length).toBe(3);

    // Legacy speed pills are omitted when hideLegacySpeedPills=true
    expect(
      screen.queryByTestId("assistant-legacy-speed-pills-row"),
    ).toBeNull();

    // 2. When response finishes streaming, response actions bar and clickable RAG citation links appear
    rerender(
      <AssistantSpeedSelectorAndStreamView
        workspaceId="ws-1"
        userId="admin@orcia.io"
        hat="PLATFORM_ADMIN"
        hideTechnicalCacheHeader={true}
        hideLegacySpeedPills={true}
        activeUserPrompt="Comment sécuriser les accès aux documents ?"
        isGenerating={false}
        stepProgress={[]}
        streamedText="Voici les recommandations de sécurité."
        ragCitations={[
          {
            title: "Politique de Sécurité des Espaces",
            uri: "https://docs.orcia.local/securite/espaces",
          },
        ]}
        agentOptions={TEST_ASSISTANT_AGENT_OPTIONS}
        skillOptions={TEST_ASSISTANT_SKILL_OPTIONS}
        orciaDocuments={TEST_ASSISTANT_ORCIA_DOCUMENTS}
        labels={speedLabels}
        onOpenFoldersFromPlus={onOpenFolders}
        onRegenerateLastTurn={onRegenerate}
        onSendTurn={onSendTurn}
      />,
    );

    expect(screen.queryByTestId("assistant-rag-citation-link-0")).toBeNull();
    const citationsToggle = screen.getByTestId("assistant-citations-toggle-btn");
    expect(citationsToggle.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(citationsToggle);
    expect(citationsToggle.getAttribute("aria-expanded")).toBe("true");
    const citationLink = screen.getByTestId(
      "assistant-rag-citation-link-0",
    ) as HTMLAnchorElement;
    expect(citationLink.getAttribute("href")).toBe(
      "https://docs.orcia.local/securite/espaces",
    );
    expect(citationLink.textContent).toContain("Politique de Sécurité des Espaces");

    const likeBtn = screen.getByTestId("assistant-action-like-btn");
    expect(likeBtn.querySelector('[data-orcia-icon="like"] svg')).not.toBeNull();
    fireEvent.click(likeBtn);
    expect(likeBtn.getAttribute("aria-pressed")).toBe("true");

    const copyBtn = screen.getByTestId("assistant-action-copy-btn");
    expect(copyBtn.querySelector('[data-orcia-icon="copy"] svg')).not.toBeNull();
    fireEvent.click(copyBtn);
    expect(copyBtn.querySelector('[data-orcia-icon="check"] svg')).not.toBeNull();
    expect(copyBtn.getAttribute("title")).toContain("Copié");

    const detailsBtn = screen.getByTestId("assistant-action-details-btn");
    fireEvent.click(detailsBtn);
    expect(
      screen.getByTestId("assistant-response-details-popover").textContent,
    ).toContain("Modèle :");

    fireEvent.click(screen.getByTestId("assistant-action-regenerate-btn"));
    expect(onRegenerate).toHaveBeenCalledTimes(1);

    // 3. Typing @ and letters filters agents autocomplete dropdown; Enter inserts @slug at head of prompt without sending
    const input = screen.getByTestId("assistant-three-speed-input") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "@arch" } });
    const dropdown = screen.getByTestId("assistant-autocomplete-dropdown");
    expect(dropdown.getAttribute("data-trigger-kind")).toBe("agent");
    expect(dropdown.textContent).toContain("@architecte-solution");

    fireEvent.keyDown(input, { key: "Enter" });
    expect(input.value).toBe("@architecte-solution ");
    expect(onSendTurn).not.toHaveBeenCalled();

    // Typing / filters skills and clicking an option inserts /slug at head of prompt
    fireEvent.change(input, { target: { value: "/risq" } });
    expect(
      screen.getByTestId("assistant-autocomplete-dropdown").getAttribute("data-trigger-kind"),
    ).toBe("skill");
    fireEvent.click(screen.getByTestId("assistant-autocomplete-option-analyse-risques"));
    expect(input.value).toBe("/analyse-risques ");

    // Opening + menu, attaching an ORCIA document places pill inside prompt box and clears it immediately on send
    fireEvent.click(screen.getByTestId("assistant-prompt-plus-btn"));
    expect(screen.getByTestId("assistant-prompt-plus-popover")).toBeDefined();
    fireEvent.click(screen.getByTestId("assistant-plus-attach-orcia-doc-btn"));
    fireEvent.click(screen.getByTestId("assistant-orcia-doc-option-orcia-doc-1"));
    expect(screen.getByTestId("assistant-attached-file-pill").textContent).toContain(
      "Référentiel Métier & Règles de l'Espace",
    );

    fireEvent.change(input, { target: { value: "Explique ce document" } });
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));
    expect(screen.queryByTestId("assistant-attached-files-bar")).toBeNull();
    expect(
      screen.getByTestId("assistant-user-question-attached-pill").textContent,
    ).toContain("Référentiel Métier & Règles de l'Espace");

    // Opening + menu and clicking '📁 Gérer les dossiers thématiques' closes menus and calls callback
    fireEvent.click(screen.getByTestId("assistant-prompt-plus-btn"));
    fireEvent.click(screen.getByTestId("assistant-plus-open-folders-btn"));
    expect(onOpenFolders).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId("assistant-prompt-plus-popover")).toBeNull();
  });
});
