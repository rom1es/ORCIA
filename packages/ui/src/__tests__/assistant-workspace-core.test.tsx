import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AssistantSpeedSelectorAndStreamView,
  type AssistantSpeedSelectorAndStreamViewLabels,
  type AssistantSpeedSelectorAndStreamViewProps,
} from "../index";
import { TEST_ASSISTANT_SPEED_DEFAULTS } from "./assistantLabelsFixture";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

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
  defaultGreetingPrompt: "Bonjour",
};

function buildStreamView(
  overrides: Partial<AssistantSpeedSelectorAndStreamViewProps> = {},
): React.JSX.Element {
  return (
    <AssistantSpeedSelectorAndStreamView
      workspaceId="ws-1"
      userId="admin@orcia.test"
      hat="PLATFORM_ADMIN"
      hideTechnicalCacheHeader={true}
      hideLegacySpeedPills={true}
      stepProgress={[]}
      labels={SPEED_LABELS}
      {...overrides}
    />
  );
}

describe("Mon Assistant — Core Rendering, Progressive Steps & Viewport Layout", () => {
  it("Story 10.2c — renders FormattedMarkdownContent (headings, fenced code blocks with python language header & Copy button, bold/inline code, lists), clears input on send, strips internal jargon in AssistantThinkingSubWindow, and shows a single clean duration in seconds", () => {
    const onSendTurn = vi.fn();

    const markdownResponse =
      "Voici deux façons de coder la fonction factorielle en Python. ### 1. Méthode Itérative ```python def factorielle_iterative(n): if n < 0: return \"Erreur\" resultat = 1 return resultat ``` ### 2. Résumé * **Complexité** : `O(n)` optimale * *Recommandation* : privilégier la boucle.";

    render(
      <AssistantSpeedSelectorAndStreamView
        workspaceId="ws-1"
        userId="admin@orcia.test"
        hat="PLATFORM_ADMIN"
        hideTechnicalCacheHeader={true}
        hideLegacySpeedPills={true}
        isGenerating={false}
        stepProgress={[
          {
            stepCode: "NODES_1_TO_4_DETERMINISTIC",
            label:
              "⚡ Nœuds 1–4 déterministes (Intention, RBAC, RAG SQL/pgvector & Cache 5 couches)",
            durationMs: 14.51,
            status: "COMPLETED",
            intermediateOutput:
              "Demande analysée pour l'espace « ws-1 » (rôle : PLATFORM_ADMIN) : « code la fonction factorielle en python ».",
          },
          {
            stepCode: "NODE_5_SINGLE_STREAM_LLM",
            label: "💬 Modèle IA gemma4:12b — réponse générée",
            durationMs: 33786.39,
            status: "COMPLETED",
            intermediateOutput: "Structuration de la réponse avec exemples Python.",
          },
        ]}
        streamedText={markdownResponse}
        labels={SPEED_LABELS}
        onSendTurn={onSendTurn}
      />,
    );

    // 1. Markdown headings, code block, bold, and lists are converted into structured HTML elements
    const responseBox = screen.getByTestId("assistant-streamed-response-box");
    const headings = responseBox.querySelectorAll("h3");
    expect(headings.length).toBe(2);
    expect(headings[0]?.textContent).toContain("1. Méthode Itérative");
    expect(headings[1]?.textContent).toContain("2. Résumé");

    const codeBlock = screen.getByTestId("markdown-code-block");
    expect(codeBlock.querySelector("pre code")?.textContent).toContain(
      "def factorielle_iterative(n):",
    );
    expect(codeBlock.textContent).toContain("python");
    expect(responseBox.querySelectorAll("strong").length).toBeGreaterThanOrEqual(1);
    expect(responseBox.querySelectorAll("ul li").length).toBe(2);

    // 2. Legacy speed pills row is omitted from DOM when hideLegacySpeedPills=true
    expect(
      screen.queryByTestId("assistant-legacy-speed-pills-row"),
    ).toBeNull();

    // 3. Thinking sub-window strips internal jargon (pgvector, RBAC, PLATFORM_ADMIN, ws-1) and shows single duration in seconds
    const stepListText =
      screen.getByTestId("assistant-step-progress-list").textContent ?? "";
    expect(stepListText).toContain(
      "Analyse de la question et préparation du contexte",
    );
    expect(stepListText).toContain(
      "Analyse de votre demande : « code la fonction factorielle en python ».",
    );
    expect(stepListText).not.toContain("pgvector");
    expect(stepListText).not.toContain("RBAC");
    expect(stepListText).not.toContain("PLATFORM_ADMIN");
    expect(stepListText).not.toContain("33786.39 ms");
    expect(
      screen.getByTestId("assistant-step-live-timer-NODES_1_TO_4_DETERMINISTIC")
        .textContent,
    ).toBe("< 1s");
    expect(
      screen.getByTestId("assistant-step-live-timer-NODE_5_SINGLE_STREAM_LLM")
        .textContent,
    ).toBe("34s");

    // 4. Typing a question and clicking Send clears the input field immediately
    const input = screen.getByTestId(
      "assistant-three-speed-input",
    ) as HTMLInputElement;
    fireEvent.change(input, {
      target: { value: "code la fonction factorielle en python" },
    });
    expect(input.value).toBe("code la fonction factorielle en python");
    fireEvent.click(screen.getByTestId("assistant-three-speed-send-btn"));
    expect(input.value).toBe("");
  });

  it("Story 10.2e — enforces progressive step thinking (collapse show on RUNNING step -> collapse hide on COMPLETED step, sticky manual user step toggle) and LIVE_MODEL_REASONING toggle", () => {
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

    // Rule B: Progressive steps in Approfondi mode -> Step 1 starts RUNNING (collapse show)
    const step1Running = {
      stepCode: "STEP_1_SPEC_EDGE_CASES",
      label: "Spécification et cas limites",
      durationMs: 0,
      status: "RUNNING" as const,
      intermediateOutput: "Cadrage des entrées/sorties et cas particuliers.",
    };
    const step1Done = { ...step1Running, durationMs: 1200, status: "COMPLETED" as const };
    const step2Running = {
      stepCode: "STEP_2_IMPLEMENTATION_DESIGN",
      label: "Conception de l'implémentation",
      durationMs: 0,
      status: "RUNNING" as const,
      intermediateOutput: "Structuration du code et choix techniques.",
    };
    const { rerender } = render(
      buildStreamView({ modelOptions: singleModelOptions, isGenerating: true, stepProgress: [step1Running], streamedText: "", onSendTurn }),
    );

    const step1Item = screen.getByTestId("assistant-step-item-STEP_1_SPEC_EDGE_CASES");
    expect(step1Item.getAttribute("data-step-expanded")).toBe("true");
    expect(
      screen.getByTestId("assistant-step-intermediate-output-STEP_1_SPEC_EDGE_CASES").style.display,
    ).not.toBe("none");

    // When Step 2 starts RUNNING, Step 1 transitions to COMPLETED and auto-collapses (collapse hide), while Step 2 opens (collapse show)
    rerender(
      buildStreamView({ modelOptions: singleModelOptions, isGenerating: true, stepProgress: [step1Done, step2Running], streamedText: "", onSendTurn }),
    );

    expect(
      screen.getByTestId("assistant-step-item-STEP_1_SPEC_EDGE_CASES").getAttribute("data-step-expanded"),
    ).toBe("false");
    expect(
      screen.getByTestId("assistant-step-intermediate-output-STEP_1_SPEC_EDGE_CASES").style.display,
    ).toBe("none");
    expect(
      screen.getByTestId("assistant-step-item-STEP_2_IMPLEMENTATION_DESIGN").getAttribute("data-step-expanded"),
    ).toBe("true");

    // User manually clicks Step 1 toggle to re-open it (collapse show) -> it stays open even when all steps complete!
    fireEvent.click(screen.getByTestId("assistant-step-toggle-STEP_1_SPEC_EDGE_CASES"));
    expect(
      screen.getByTestId("assistant-step-item-STEP_1_SPEC_EDGE_CASES").getAttribute("data-step-expanded"),
    ).toBe("true");

    rerender(
      buildStreamView({
        modelOptions: singleModelOptions,
        isGenerating: false,
        stepProgress: [step1Done, { ...step2Running, durationMs: 1400, status: "COMPLETED" }],
        streamedText: "Voici l'implémentation finale.",
        onSendTurn,
      }),
    );

    // Step 1 remains expanded (manually opened by user), while Step 2 auto-collapsed on completion
    expect(
      screen.getByTestId("assistant-step-item-STEP_1_SPEC_EDGE_CASES").getAttribute("data-step-expanded"),
    ).toBe("true");
    expect(
      screen.getByTestId("assistant-step-item-STEP_2_IMPLEMENTATION_DESIGN").getAttribute("data-step-expanded"),
    ).toBe("false");

    // LIVE_MODEL_REASONING (delta.reasoning) starts in collapse hide (data-expanded="false" and data-step-expanded="false") while timer ticks, and opens on click
    rerender(
      buildStreamView({
        modelOptions: singleModelOptions,
        isGenerating: true,
        initialElapsedSeconds: 14,
        stepProgress: [
          {
            stepCode: "LIVE_MODEL_REASONING",
            label: "Raisonnement du modèle en cours",
            durationMs: 14000,
            status: "RUNNING",
            intermediateOutput: "Analyse combinatoire du déplacement du cavalier sur un échiquier 8x8...",
          },
        ],
        streamedText: "",
        onSendTurn,
      }),
    );

    const reasoningSubWindow = screen.getByTestId("assistant-thinking-subwindow");
    expect(reasoningSubWindow.getAttribute("data-expanded")).toBe("false");
    expect(screen.getByTestId("assistant-thinking-subwindow-header-label").textContent).toContain(
      "Réflexion en cours · 14s",
    );
    expect(
      screen.getByTestId("assistant-step-item-LIVE_MODEL_REASONING").getAttribute("data-step-expanded"),
    ).toBe("false");

    // Clicking the header toggle opens both the subwindow and LIVE_MODEL_REASONING (collapse show)
    fireEvent.click(screen.getByTestId("assistant-thinking-subwindow-toggle"));
    expect(reasoningSubWindow.getAttribute("data-expanded")).toBe("true");
    expect(
      screen.getByTestId("assistant-step-item-LIVE_MODEL_REASONING").getAttribute("data-step-expanded"),
    ).toBe("true");
  });

  it("Story 10.2f — enforces Viewport-Locked Chat Layout with sticky prompt footer, renders previousTurnsSlot inside central stream, and applies Smart Sticky Scroll (auto-scroll when pinned, stops auto-scroll when user scrolls up, and resumes via ↓ Suivre la réponse en direct)", () => {
    const prevSlot = <div data-testid="mock-previous-turns-slot">Tour précédent #1</div>;
    const { rerender } = render(
      buildStreamView({ previousTurnsSlot: prevSlot, activeUserPrompt: "Écris une longue synthèse détaillée", isGenerating: true, streamedText: "Ligne 1\nLigne 2\n" }),
    );

    // 1. Sticky prompt footer is permanently anchored at bottom: 0
    const stickyFooter = screen.getByTestId("assistant-sticky-prompt-footer");
    expect(stickyFooter.style.position).toBe("sticky");
    expect(stickyFooter.style.bottom).toBe("0px");

    // 2. Previous turns slot is rendered inside the central scrollable stream
    const streamEl = screen.getByTestId("assistant-central-scrollable-stream");
    expect(streamEl.querySelector("[data-testid='mock-previous-turns-slot']")?.textContent).toBe(
      "Tour précédent #1",
    );
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("true");
    expect(screen.queryByTestId("assistant-resume-autoscroll-btn")).toBeNull();

    // Mock scroll geometry on the central scrollable stream container
    Object.defineProperty(streamEl, "scrollHeight", { value: 900, configurable: true });
    Object.defineProperty(streamEl, "clientHeight", { value: 300, configurable: true });
    streamEl.scrollTop = 600;

    // 3. When pinned to bottom (true), new streamed chunks auto-scroll scrollTop to scrollHeight
    Object.defineProperty(streamEl, "scrollHeight", { value: 1100, configurable: true });
    rerender(
      buildStreamView({ previousTurnsSlot: prevSlot, activeUserPrompt: "Écris une longue synthèse détaillée", isGenerating: true, streamedText: "Ligne 1\nLigne 2\nLigne 3\nLigne 4\n" }),
    );
    expect(streamEl.scrollTop).toBe(1100);

    // 4. User manually scrolls upward (distanceFromBottom = 1100 - 150 - 300 = 650 > 48) -> unpins auto-scroll
    streamEl.scrollTop = 150;
    fireEvent.scroll(streamEl);
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("false");
    const resumeBtn = screen.getByTestId("assistant-resume-autoscroll-btn");
    expect(resumeBtn.querySelector("svg")).not.toBeNull();
    expect(resumeBtn.textContent).toContain("Suivre la réponse en direct");

    // 5. Subsequent streaming chunks append at the bottom WITHOUT hijacking user's manual scrollTop (stays 150)
    Object.defineProperty(streamEl, "scrollHeight", { value: 1400, configurable: true });
    rerender(
      buildStreamView({ previousTurnsSlot: prevSlot, activeUserPrompt: "Écris une longue synthèse détaillée", isGenerating: true, streamedText: "Ligne 1\nLigne 2\nLigne 3\nLigne 4\nLigne 5\nLigne 6\n" }),
    );
    expect(streamEl.scrollTop).toBe(150);

    // 6. Clicking the resume autoscroll button re-pins to bottom and jumps to scrollHeight (1400)
    fireEvent.click(resumeBtn);
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("true");
    expect(streamEl.scrollTop).toBe(1400);
    expect(screen.queryByTestId("assistant-resume-autoscroll-btn")).toBeNull();
  });

  it("Story 12 — expands auto-scroll triggers + ResizeObserver, guards >48px chunk growth & rAF pin state, and resets pin on resetSignal or thread switch (REQ-06..REQ-10)", () => {
    let roCallback: ResizeObserverCallback | undefined;
    vi.stubGlobal("ResizeObserver", class {
      constructor(cb: ResizeObserverCallback) { roCallback = cb; }
      observe() {}
      disconnect() {}
    });
    const triggerRo = () => roCallback?.([], {} as ResizeObserver);
    const rafQueue: FrameRequestCallback[] = [];
    vi.spyOn(window, "requestAnimationFrame").mockImplementation((cb) => rafQueue.push(cb));
    vi.spyOn(window, "cancelAnimationFrame").mockImplementation(() => {});

    const { rerender } = render(buildStreamView({ activeConversationId: "t-1", resetSignal: 0 }));
    const streamEl = screen.getByTestId("assistant-central-scrollable-stream");
    Object.defineProperty(streamEl, "clientHeight", { value: 300, configurable: true });
    const setH = (h: number) => Object.defineProperty(streamEl, "scrollHeight", { value: h, configurable: true });
    const triggerChecks: Array<[number, Partial<AssistantSpeedSelectorAndStreamViewProps>]> = [
      [800, { activeUserPrompt: "Question 1" }],
      [950, { activeUserPrompt: "Question 1", reflexiveTraceSlot: <div>Trace</div> }],
      [1050, { activeUserPrompt: "Question 1", stepProgress: [{ stepCode: "S1", label: "S1", durationMs: 10, status: "COMPLETED" }, { stepCode: "S2", label: "S2", durationMs: 10, status: "RUNNING" }] }],
      [1150, { activeUserPrompt: "Question 1", errorMessage: "Erreur flux" }],
      [1220, { activeUserPrompt: "Question 1", errorSlot: <div>Erreur slot</div> }],
      [1300, { activeUserPrompt: "Question 1", generationStopped: true }],
    ];
    for (const [h, props] of triggerChecks) {
      setH(h);
      rerender(buildStreamView({ activeConversationId: "t-1", ...props }));
      expect(streamEl.scrollTop).toBe(h);
    }
    setH(1400);
    triggerRo();
    expect(streamEl.scrollTop).toBe(1400);

    // REQ-07: large >48px scrollHeight growth during programmatic scroll keeps pin true
    setH(1650);
    rerender(buildStreamView({ activeConversationId: "t-1", activeUserPrompt: "Question 1", streamedText: "Gros bloc\n".repeat(12) }));
    fireEvent.scroll(streamEl);
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("true");

    // REQ-08 & REQ-09: manual scroll up >48px unpins; queued rAF checks pin and does NOT overwrite manual scrollTop
    rafQueue.length = 0;
    setH(1800);
    rerender(buildStreamView({ activeConversationId: "t-1", activeUserPrompt: "Question 1", streamedText: "Encore plus de texte" }));
    expect(rafQueue.length).toBeGreaterThan(0);
    streamEl.scrollTop = 120;
    fireEvent.scroll(streamEl);
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("false");
    setH(1900);
    triggerRo();
    for (const cb of rafQueue) cb(16);
    expect(streamEl.scrollTop).toBe(120);

    // REQ-10: resetSignal increments -> re-pins and scrolls to bottom; thread switch resets pin too
    rerender(buildStreamView({ activeConversationId: "t-1", resetSignal: 1 }));
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("true");
    expect(streamEl.scrollTop).toBe(1900);
    streamEl.scrollTop = 100;
    fireEvent.scroll(streamEl);
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("false");
    setH(2000);
    rerender(buildStreamView({ activeConversationId: "t-2", resetSignal: 1 }));
    expect(streamEl.getAttribute("data-pinned-to-bottom")).toBe("true");
    expect(streamEl.scrollTop).toBe(2000);
  });
});
