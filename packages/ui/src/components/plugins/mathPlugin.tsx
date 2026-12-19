import React from "react";
import { renderLatexMath } from "../latexMathRenderer";
import type {
  FencedBlockPlugin,
  InlineSyntaxMatch,
  InlineSyntaxPlugin,
  MarkdownPluginBundle,
} from "../markdownPluginRegistry";

function findInlineMathEnd(text: string, start: number): number {
  if (start + 1 >= text.length) {
    return -1;
  }
  const first = text[start + 1]!;
  if (first === "$" || /\s/.test(first)) {
    return -1;
  }
  for (let j = start + 1; j < text.length; j += 1) {
    const ch = text[j]!;
    if (ch === "\n") {
      return -1;
    }
    if (ch === "\\" && j + 1 < text.length) {
      j += 1;
      continue;
    }
    if (ch === "$" && j > start + 1) {
      const prev = text[j - 1]!;
      const next = text[j + 1];
      if (!/\s/.test(prev) && (next === undefined || !/[0-9]/.test(next))) {
        return j;
      }
    }
  }
  return -1;
}

function matchInlineMath(text: string, i: number): InlineSyntaxMatch | null {
  const ch = text[i]!;

  if (ch === "\\" && text[i + 1] === "$") {
    return { consumedLength: 2, value: "$", variant: "escaped-dollar" };
  }

  if (ch === "$" && text.startsWith("$$", i)) {
    const end = text.indexOf("$$", i + 2);
    if (end >= i + 2) {
      const body = text.slice(i + 2, end).trim();
      if (body.length > 0) {
        return {
          consumedLength: end + 2 - i,
          value: body,
          variant: "display-dollar",
        };
      }
      return {
        consumedLength: end + 2 - i,
        value: text.slice(i, end + 2),
        variant: "empty-dollar",
      };
    }
  }

  if (ch === "\\" && text[i + 1] === "[") {
    const end = text.indexOf("\\]", i + 2);
    if (end >= i + 2) {
      const body = text.slice(i + 2, end).trim();
      if (body.length > 0) {
        return {
          consumedLength: end + 2 - i,
          value: body,
          variant: "display-bracket",
        };
      }
    }
  }

  if (ch === "\\" && text[i + 1] === "(") {
    const end = text.indexOf("\\)", i + 2);
    if (end >= i + 2) {
      const body = text.slice(i + 2, end).trim();
      if (body.length > 0) {
        return {
          consumedLength: end + 2 - i,
          value: body,
          variant: "inline-paren",
        };
      }
    }
  }

  if (ch === "$") {
    const end = findInlineMathEnd(text, i);
    if (end > i + 1) {
      return {
        consumedLength: end + 1 - i,
        value: text.slice(i + 1, end),
        variant: "inline-dollar",
      };
    }
  }

  return null;
}

export const mathFencedBlockPlugin: FencedBlockPlugin = {
  id: "orcia.builtin.math.block",
  kind: "fenced-block",
  tier: "tier1",
  priority: 50,
  languages: ["math", "latex"],
  render(context) {
    if (context.isStreaming && context.isIncomplete) {
      return context.renderRawFallback();
    }
    return (
      <div
        key={`math-${context.blockIndex}`}
        data-testid="markdown-math-block"
        className="my-1.5 overflow-x-auto py-1 text-center text-sm text-text-primary"
      >
        {renderLatexMath(context.code, true, `math-block-${context.blockIndex}`)}
      </div>
    );
  },
};

export const mathInlineSyntaxPlugin: InlineSyntaxPlugin = {
  id: "orcia.builtin.math.inline",
  kind: "inline-syntax",
  tier: "tier1",
  priority: 50,
  triggerChars: ["\\", "$"],
  match: matchInlineMath,
  render({ match, key }) {
    if (match.variant === "escaped-dollar" || match.variant === "empty-dollar") {
      return { plainText: match.value };
    }
    if (match.variant === "display-dollar" || match.variant === "display-bracket") {
      return renderLatexMath(match.value, true, key);
    }
    if (match.variant === "inline-paren" || match.variant === "inline-dollar") {
      return renderLatexMath(match.value, false, key);
    }
    return null;
  },
};

export const mathPlugin: MarkdownPluginBundle = {
  id: "orcia.builtin.math",
  tier: "tier1",
  plugins: [mathFencedBlockPlugin, mathInlineSyntaxPlugin],
};
