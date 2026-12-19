import fs from "node:fs";
import path from "node:path";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FormattedMarkdownContent } from "../components/FormattedMarkdownContent";
import { parseMarkdownBlocks } from "../components/markdownBlockParser";
import {
  defaultMarkdownPluginRegistry,
  type FencedBlockPlugin,
  type InlineSyntaxPlugin,
  MarkdownPluginRegistry,
} from "../components/markdownPluginRegistry";
import { mathPlugin } from "../components/plugins/mathPlugin";
import { AssistantActiveStreamContent } from "../primitives/AssistantActiveStreamContent";
import { TEST_ASSISTANT_STREAM_LABELS } from "./assistantLabelsFixture";

afterEach(() => {
  cleanup();
});

function createDemoFencedPlugin(
  overrides: Partial<FencedBlockPlugin> = {},
): FencedBlockPlugin {
  return {
    id: "test.demo.fence",
    kind: "fenced-block",
    tier: "tier1",
    languages: ["demo"],
    render: ({ code, language, isStreaming, isIncomplete }) => (
      <div
        data-testid="custom-demo-plugin"
        data-lang={language}
        data-streaming={String(isStreaming)}
        data-incomplete={String(isIncomplete)}
      >
        {code}
      </div>
    ),
    ...overrides,
  };
}

describe("REQ-07 — MarkdownPluginRegistry contract, priority, and safe fallback", () => {
  it("invokes registered FencedBlockPlugin (case-insensitive) and falls back for unknown languages", () => {
    const registry = new MarkdownPluginRegistry([createDemoFencedPlugin()]);
    const content = [
      "```DEMO",
      "alpha-demo",
      "```",
      "",
      "```python",
      "print(1)",
      "```",
    ].join("\n");

    render(
      <FormattedMarkdownContent
        content={content}
        pluginRegistry={registry}
        testId="registry-demo"
      />,
    );

    const demoNode = screen.getByTestId("custom-demo-plugin");
    expect(demoNode.textContent).toBe("alpha-demo");
    expect(demoNode.getAttribute("data-streaming")).toBe("false");
    expect(demoNode.getAttribute("data-incomplete")).toBe("false");

    const fallbackCode = screen.getByTestId("markdown-code-block");
    expect(fallbackCode.textContent).toContain("python");
    expect(fallbackCode.textContent).toContain("print(1)");
  });

  it("enforces deterministic priority ordering, tie-breaking, idempotent replace, and unregister", () => {
    const lowPriority = createDemoFencedPlugin({
      id: "test.demo.low",
      priority: 200,
      render: ({ code }) => <div data-testid="winner-low">{code}</div>,
    });
    const highPriority = createDemoFencedPlugin({
      id: "test.demo.high",
      priority: 10,
      render: ({ code }) => <div data-testid="winner-high">{code}</div>,
    });
    const samePrioritySecond = createDemoFencedPlugin({
      id: "test.demo.second",
      priority: 10,
      render: ({ code }) => <div data-testid="winner-second">{code}</div>,
    });

    const registry = new MarkdownPluginRegistry([lowPriority, highPriority, samePrioritySecond]);
    expect(registry.listPluginIds()).toEqual([
      "test.demo.high",
      "test.demo.second",
      "test.demo.low",
    ]);

    const { rerender } = render(
      <FormattedMarkdownContent
        content={"```demo\nhello\n```"}
        pluginRegistry={registry}
      />,
    );
    expect(screen.getByTestId("winner-high").textContent).toBe("hello");

    // Idempotent re-register keeps original order slot for test.demo.high
    registry.register(
      createDemoFencedPlugin({
        id: "test.demo.high",
        priority: 10,
        render: ({ code }) => <div data-testid="winner-high-v2">{code}</div>,
      }),
    );
    expect(registry.listPluginIds()).toEqual([
      "test.demo.high",
      "test.demo.second",
      "test.demo.low",
    ]);
    rerender(
      <FormattedMarkdownContent
        content={"```demo\nhello\n```"}
        pluginRegistry={registry}
      />,
    );
    expect(screen.getByTestId("winner-high-v2").textContent).toBe("hello");

    // Unregistering winner promotes same-priority peer registered next
    expect(registry.unregister("test.demo.high")).toBe(true);
    expect(registry.unregister("missing.id")).toBe(false);
    rerender(
      <FormattedMarkdownContent
        content={"```demo\nhello\n```"}
        pluginRegistry={registry}
      />,
    );
    expect(screen.getByTestId("winner-second").textContent).toBe("hello");
  });

  it("supports InlineSyntaxPlugin without triggering inside inline code and coexists with emphasis", () => {
    const highlightPlugin: InlineSyntaxPlugin = {
      id: "test.inline.highlight",
      kind: "inline-syntax",
      tier: "tier1",
      priority: 40,
      triggerChars: ["="],
      match(text, startIndex) {
        if (!text.startsWith("==", startIndex)) return null;
        const end = text.indexOf("==", startIndex + 2);
        if (end <= startIndex + 2) return null;
        return {
          consumedLength: end + 2 - startIndex,
          value: text.slice(startIndex + 2, end),
        };
      },
      render: ({ match, key }) => (
        <mark key={key} data-testid="custom-inline-mark">
          {match.value}
        </mark>
      ),
    };

    const registry = defaultMarkdownPluginRegistry.clone().register(highlightPlugin);
    const content = "Use `==literal==` and **bold ==marked==** with *italic ==em==* and *calc $a * b$ end*.";

    render(<FormattedMarkdownContent content={content} pluginRegistry={registry} />);
    const marks = screen.getAllByTestId("custom-inline-mark");
    expect(marks.map((el) => el.textContent)).toEqual(["marked", "em"]);
    expect(screen.getByText("==literal==").tagName.toLowerCase()).toBe("code");
    expect(document.querySelector("strong mark")).not.toBeNull();
    expect(document.querySelector("em mark")).not.toBeNull();
    expect(document.querySelector("em math")).not.toBeNull();
  });

  it("falls back safely to raw code block and text when plugins return null or throw", () => {
    const debugSpy = vi.spyOn(console, "debug").mockImplementation(() => {});
    try {
      const throwingCanHandle = createDemoFencedPlugin({
        id: "test.throw.canHandle",
        priority: 1,
        canHandle: () => {
          throw new Error("boom-canHandle");
        },
      });
      const nullRenderer = createDemoFencedPlugin({
        id: "test.null.render",
        priority: 2,
        languages: ["nullish"],
        render: () => null,
      });
      const throwingRenderer = createDemoFencedPlugin({
        id: "test.throw.render",
        priority: 3,
        languages: ["crash"],
        render: () => {
          throw new Error("boom-render");
        },
      });
      const throwingInline: InlineSyntaxPlugin = {
        id: "test.throw.inline",
        kind: "inline-syntax",
        triggerChars: ["!"],
        match: () => {
          throw new Error("boom-inline");
        },
        render: () => null,
      };

      const registry = new MarkdownPluginRegistry([
        throwingCanHandle,
        nullRenderer,
        throwingRenderer,
        throwingInline,
      ]);
      const content = [
        "Safe !inline text",
        "",
        "```demo",
        "survives-canHandle",
        "```",
        "",
        "```nullish",
        "survives-null",
        "```",
        "",
        "```crash",
        "survives-throw",
        "```",
      ].join("\n");

      expect(() =>
        render(<FormattedMarkdownContent content={content} pluginRegistry={registry} />),
      ).not.toThrow();

      expect(screen.getByText("Safe !inline text")).toBeTruthy();
      const rawBlocks = screen.getAllByTestId("markdown-code-block");
      expect(rawBlocks).toHaveLength(3);
      expect(rawBlocks[0]!.textContent).toContain("survives-canHandle");
      expect(rawBlocks[1]!.textContent).toContain("survives-null");
      expect(rawBlocks[2]!.textContent).toContain("survives-throw");
      expect(debugSpy).toHaveBeenCalled();
    } finally {
      debugSpy.mockRestore();
    }
  });
});

describe("REQ-08 — Streaming-aware render contract and incomplete SSE fences", () => {
  it("propagates isStreaming and isIncomplete from AssistantActiveStreamContent to plugins", () => {
    const received: Array<{ isStreaming: boolean; isIncomplete: boolean; language: string; code: string }> = [];
    const spyPlugin = createDemoFencedPlugin({
      render: ({ language, code, isStreaming, isIncomplete }) => {
        received.push({ language, code, isStreaming, isIncomplete });
        return (
          <div
            data-testid="stream-demo-plugin"
            data-streaming={String(isStreaming)}
            data-incomplete={String(isIncomplete)}
          >
            {code}
          </div>
        );
      },
    });
    const registry = new MarkdownPluginRegistry([spyPlugin]);

    const { rerender } = render(
      <AssistantActiveStreamContent
        previousTurnsSlot={null}
        shownUserQuestion="Show demo"
        hideDuplicateCompletedStream={false}
        isGenerating={true}
        displayModelBadge="Model"
        effortTitle="Balanced"
        lastSubmittedFiles={[]}
        cleanStreamedText={"Intro\n\n```demo\npartial line"}
        stepProgress={[]}
        initialElapsedSeconds={0}
        errorMessage={null}
        isStoppedVisible={false}
        mergedRagCitations={[]}
        currentTurnFeedback={null}
        labels={TEST_ASSISTANT_STREAM_LABELS}
        onRegenerate={vi.fn()}
        pluginRegistry={registry}
      />,
    );

    const streamingNode = screen.getByTestId("stream-demo-plugin");
    expect(streamingNode.getAttribute("data-streaming")).toBe("true");
    expect(streamingNode.getAttribute("data-incomplete")).toBe("true");
    expect(streamingNode.textContent).toBe("partial line");

    rerender(
      <AssistantActiveStreamContent
        previousTurnsSlot={null}
        shownUserQuestion="Show demo"
        hideDuplicateCompletedStream={false}
        isGenerating={false}
        displayModelBadge="Model"
        effortTitle="Balanced"
        lastSubmittedFiles={[]}
        cleanStreamedText={"```demo\ncomplete line\n```"}
        stepProgress={[]}
        initialElapsedSeconds={0}
        errorMessage={null}
        isStoppedVisible={false}
        mergedRagCitations={[]}
        currentTurnFeedback={null}
        labels={TEST_ASSISTANT_STREAM_LABELS}
        onRegenerate={vi.fn()}
        pluginRegistry={registry}
      />,
    );

    const completedNode = screen.getByTestId("stream-demo-plugin");
    expect(completedNode.getAttribute("data-streaming")).toBe("false");
    expect(completedNode.getAttribute("data-incomplete")).toBe("false");
    expect(completedNode.textContent).toBe("complete line");
    expect(received.length).toBeGreaterThanOrEqual(2);
  });

  it("renders incomplete streaming math fences as raw fallback without throwing", () => {
    const blocks = parseMarkdownBlocks("Before\n\n```math\n\\frac{1}{");
    expect(blocks).toHaveLength(2);
    expect(blocks[1]).toEqual({
      kind: "code",
      language: "math",
      text: "\\frac{1}{",
      isIncomplete: true,
    });

    const { rerender } = render(
      <FormattedMarkdownContent content={"```math\n\\frac{1}{"} isStreaming={true} />,
    );
    const rawBlock = screen.getByTestId("markdown-code-block");
    expect(rawBlock.getAttribute("data-streaming-incomplete")).toBe("true");
    expect(rawBlock.textContent).toContain("\\frac{1}{");

    rerender(<FormattedMarkdownContent content={"$$\n\\frac{1}{2}\n$$"} isStreaming={false} />);
    expect(screen.getByTestId("markdown-math-block").querySelector("math mfrac")).not.toBeNull();
  });
});

describe("REQ-09 — mathPlugin default extraction, <=250 line cap, and zero dangerouslySetInnerHTML", () => {
  it("registers mathPlugin by default and falls back cleanly when unregistered on a clone", () => {
    expect(defaultMarkdownPluginRegistry.has(mathPlugin.id)).toBe(true);
    expect(defaultMarkdownPluginRegistry.has("orcia.builtin.math.block")).toBe(true);
    expect(defaultMarkdownPluginRegistry.has("orcia.builtin.math.inline")).toBe(true);

    const { rerender } = render(
      <FormattedMarkdownContent content={"```math\nx^2 + y^2\n```"} />,
    );
    expect(screen.getByTestId("markdown-math-block").querySelector("math msup")).not.toBeNull();

    const withoutMath = defaultMarkdownPluginRegistry.clone();
    expect(withoutMath.unregister(mathPlugin.id)).toBe(true);
    expect(withoutMath.has(mathPlugin.id)).toBe(false);
    expect(defaultMarkdownPluginRegistry.has(mathPlugin.id)).toBe(true);

    rerender(
      <FormattedMarkdownContent
        content={"Inline $x^2$\n\n```math\nx^2 + y^2\n```"}
        pluginRegistry={withoutMath}
      />,
    );
    expect(screen.queryAllByTestId("markdown-math-block")).toHaveLength(0);
    expect(document.querySelectorAll("math")).toHaveLength(0);
    expect(screen.getByTestId("markdown-code-block").textContent).toContain("x^2 + y^2");
    expect(screen.getByText("Inline $x^2$")).toBeTruthy();
  });

  it("keeps FormattedMarkdownContent.tsx <= 250 lines and zero dangerouslySetInnerHTML across all markdown/plugin modules", () => {
    const componentsDir = path.resolve(__dirname, "../components");
    const formattedPath = path.join(componentsDir, "FormattedMarkdownContent.tsx");
    const formattedSrc = fs.readFileSync(formattedPath, "utf8");
    const lineCount = formattedSrc.split(/\r?\n/).filter((_, i, arr) => i < arr.length - 1 || arr[i] !== "").length;
    expect(lineCount).toBeLessThanOrEqual(250);

    const modulePaths = [
      "FormattedMarkdownContent.tsx",
      "latexMathRenderer.ts",
      "markdownBlockParser.ts",
      "markdownPluginRegistry.ts",
      "plugins/mathPlugin.tsx",
    ];
    for (const rel of modulePaths) {
      const src = fs.readFileSync(path.join(componentsDir, rel), "utf8");
      expect(src, `${rel} must not use dangerouslySetInnerHTML`).not.toContain("dangerouslySetInnerHTML");
    }
  });
});
