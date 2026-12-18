import React, { useState } from "react";
import { OrciaIcon } from "./icons";
import { renderLatexMath } from "./latexMathRenderer";
import { parseMarkdownBlocks } from "./markdownBlockParser";

export { parseMarkdownBlocks };

export interface FormattedMarkdownContentProps {
  readonly content: string;
  readonly className?: string;
  readonly testId?: string;
  readonly copyLabel?: string;
  readonly copiedLabel?: string;
}

const MAX_INLINE_DEPTH = 4;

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

function findInlineEmphasisEnd(text: string, start: number, marker: "**" | "*"): number {
  const len = marker.length;
  for (let j = start + len; j <= text.length - len; j += 1) {
    const ch = text[j]!;
    if (ch === "\n" && marker === "*") {
      return -1;
    }
    if (ch === "`") {
      const codeEnd = text.indexOf("`", j + 1);
      if (codeEnd > j + 1) {
        j = codeEnd;
        continue;
      }
    }
    if (ch === "\\" && text[j + 1] === "(") {
      const parenEnd = text.indexOf("\\)", j + 2);
      if (parenEnd > j + 2) {
        j = parenEnd + 1;
        continue;
      }
    }
    if (ch === "$") {
      const mathEnd = findInlineMathEnd(text, j);
      if (mathEnd > j) {
        j = mathEnd;
        continue;
      }
    }
    if (marker === "**" && text.startsWith("**", j) && j > start + len) {
      return j;
    }
    if (marker === "*" && ch === "*" && !text.startsWith("**", j) && j > start + len) {
      return j;
    }
  }
  return -1;
}

export function renderInlineMarkdownNodes(text: string, depth = 0): React.ReactNode[] {
  if (!text) {
    return [];
  }
  const nodes: React.ReactNode[] = [];
  let buffer = "";
  let i = 0;

  const flushText = () => {
    if (buffer.length > 0) {
      nodes.push(<React.Fragment key={`txt-${nodes.length}`}>{buffer}</React.Fragment>);
      buffer = "";
    }
  };

  while (i < text.length) {
    const ch = text[i]!;

    if (ch === "`") {
      const end = text.indexOf("`", i + 1);
      if (end > i + 1) {
        flushText();
        nodes.push(
          <code
            key={`code-${nodes.length}`}
            className="rounded border border-border-subtle bg-surface-secondary px-1.5 py-0.5 font-mono text-[11px] text-text-primary"
          >
            {text.slice(i + 1, end)}
          </code>,
        );
        i = end + 1;
        continue;
      }
    }

    if (ch === "\\" && text[i + 1] === "$") {
      buffer += "$";
      i += 2;
      continue;
    }

    if (ch === "$" && text.startsWith("$$", i)) {
      const end = text.indexOf("$$", i + 2);
      if (end >= i + 2) {
        const body = text.slice(i + 2, end).trim();
        if (body.length > 0) {
          flushText();
          nodes.push(renderLatexMath(body, true, `math-d${depth}-${nodes.length}`));
          i = end + 2;
          continue;
        }
        buffer += text.slice(i, end + 2);
        i = end + 2;
        continue;
      }
    }

    if (ch === "\\" && text[i + 1] === "[") {
      const end = text.indexOf("\\]", i + 2);
      if (end >= i + 2) {
        const body = text.slice(i + 2, end).trim();
        if (body.length > 0) {
          flushText();
          nodes.push(renderLatexMath(body, true, `math-b${depth}-${nodes.length}`));
          i = end + 2;
          continue;
        }
      }
    }

    if (ch === "\\" && text[i + 1] === "(") {
      const end = text.indexOf("\\)", i + 2);
      if (end >= i + 2) {
        const body = text.slice(i + 2, end).trim();
        if (body.length > 0) {
          flushText();
          nodes.push(renderLatexMath(body, false, `math-p${depth}-${nodes.length}`));
          i = end + 2;
          continue;
        }
      }
    }

    if (ch === "$") {
      const end = findInlineMathEnd(text, i);
      if (end > i + 1) {
        const body = text.slice(i + 1, end);
        flushText();
        nodes.push(renderLatexMath(body, false, `math-i${depth}-${nodes.length}`));
        i = end + 1;
        continue;
      }
    }

    if (depth < MAX_INLINE_DEPTH && ch === "*" && text.startsWith("**", i)) {
      const end = findInlineEmphasisEnd(text, i, "**");
      if (end > i + 2) {
        flushText();
        nodes.push(
          <strong key={`strong-${nodes.length}`} className="font-semibold text-text-primary">
            {renderInlineMarkdownNodes(text.slice(i + 2, end), depth + 1)}
          </strong>,
        );
        i = end + 2;
        continue;
      }
    }

    if (depth < MAX_INLINE_DEPTH && ch === "*" && !text.startsWith("**", i)) {
      const end = findInlineEmphasisEnd(text, i, "*");
      if (end > i + 1) {
        flushText();
        nodes.push(
          <em key={`em-${nodes.length}`} className="italic">
            {renderInlineMarkdownNodes(text.slice(i + 1, end), depth + 1)}
          </em>,
        );
        i = end + 1;
        continue;
      }
    }

    buffer += ch;
    i += 1;
  }

  flushText();
  return nodes;
}

export function FormattedMarkdownContent({
  content,
  className = "",
  testId = "formatted-markdown-content",
  copyLabel,
  copiedLabel,
}: FormattedMarkdownContentProps): React.JSX.Element {
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const blocks = parseMarkdownBlocks(content);

  const handleCopyCode = (codeText: string, index: number) => {
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(codeText).catch((err: unknown) => {
        if (typeof console !== "undefined") {
          console.debug("[orcia:clipboard]", err instanceof Error ? err.message : String(err));
        }
      });
    }
    setCopiedIndex(index);
  };

  return (
    <div
      data-testid={testId}
      className={`space-y-2.5 text-xs leading-relaxed text-text-primary ${className}`.trim()}
    >
      {blocks.map((block, idx) => {
        if (block.kind === "heading") {
          if (block.level === 1 || block.level === 2) {
            return (
              <h2
                key={`h2-${idx}`}
                className="pt-1 text-sm font-semibold tracking-tight text-text-primary"
              >
                {renderInlineMarkdownNodes(block.text ?? "")}
              </h2>
            );
          }
          if (block.level === 3) {
            return (
              <h3
                key={`h3-${idx}`}
                className="pt-1 text-xs font-semibold text-text-primary"
              >
                {renderInlineMarkdownNodes(block.text ?? "")}
              </h3>
            );
          }
          return (
            <h4
              key={`h4-${idx}`}
              className="pt-0.5 text-xs font-semibold text-text-secondary"
            >
              {renderInlineMarkdownNodes(block.text ?? "")}
            </h4>
          );
        }

        if (block.kind === "code") {
          const langLabel = block.language || "code";
          const codeBody = block.text ?? "";
          return (
            <div
              key={`codeblock-${idx}`}
              data-testid="markdown-code-block"
              className="overflow-hidden rounded-lg border border-border-subtle bg-surface-elevated"
            >
              <div className="flex items-center justify-between border-b border-border-subtle bg-surface-secondary px-3 py-1 text-[11px] font-mono text-text-secondary">
                <span>{langLabel}</span>
                <button
                  type="button"
                  data-testid={`markdown-copy-code-btn-${idx}`}
                  onClick={() => handleCopyCode(codeBody, idx)}
                  className="rounded border border-border-subtle bg-surface-primary px-2 py-0.5 font-sans text-[10px] font-medium text-text-primary hover:bg-surface-elevated"
                >
                  {copiedIndex === idx ? (
                    <>
                      <OrciaIcon name="check" />
                      {copiedLabel ? ` ${copiedLabel}` : null}
                    </>
                  ) : (
                    <>
                      <OrciaIcon name="copy" />
                      {copyLabel ? ` ${copyLabel}` : null}
                    </>
                  )}
                </button>
              </div>
              <pre className="overflow-x-auto p-3 font-mono text-[11px] leading-relaxed text-text-primary">
                <code>{codeBody}</code>
              </pre>
            </div>
          );
        }

        if (block.kind === "math") {
          return (
            <div
              key={`math-${idx}`}
              data-testid="markdown-math-block"
              className="my-1.5 overflow-x-auto py-1 text-center text-sm text-text-primary"
            >
              {renderLatexMath(block.text ?? "", true, `math-block-${idx}`)}
            </div>
          );
        }

        if (block.kind === "ul") {
          return (
            <ul key={`ul-${idx}`} className="list-disc space-y-1 pl-5">
              {(block.items ?? []).map((item, itemIdx) => (
                <li key={`uli-${itemIdx}`}>{renderInlineMarkdownNodes(item)}</li>
              ))}
            </ul>
          );
        }

        if (block.kind === "ol") {
          return (
            <ol key={`ol-${idx}`} className="list-decimal space-y-1 pl-5">
              {(block.items ?? []).map((item, itemIdx) => (
                <li key={`oli-${itemIdx}`}>{renderInlineMarkdownNodes(item)}</li>
              ))}
            </ol>
          );
        }

        return (
          <p key={`p-${idx}`} className="leading-relaxed">
            {renderInlineMarkdownNodes(block.text ?? "")}
          </p>
        );
      })}
    </div>
  );
}
