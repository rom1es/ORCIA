import React, { useState } from "react";
import { OrciaIcon } from "./icons";
import { parseMarkdownBlocks } from "./markdownBlockParser";
import {
  defaultMarkdownPluginRegistry,
  type InlineSyntaxMatch,
  type InlineSyntaxPlugin,
  isInlinePlainTextResult,
  type MarkdownPluginRegistry,
} from "./markdownPluginRegistry";

export { parseMarkdownBlocks };

export interface FormattedMarkdownContentProps {
  readonly content: string;
  readonly className?: string;
  readonly testId?: string;
  readonly copyLabel?: string;
  readonly copiedLabel?: string;
  readonly isStreaming?: boolean;
  readonly pluginRegistry?: MarkdownPluginRegistry;
}

export interface InlineMarkdownRenderOptions {
  readonly pluginRegistry?: MarkdownPluginRegistry;
  readonly isStreaming?: boolean;
}

const MAX_INLINE_DEPTH = 4;

function logPluginError(pluginId: string, err: unknown): void {
  if (typeof console !== "undefined") {
    console.debug("[orcia:markdown-plugin]", pluginId, err instanceof Error ? err.message : String(err));
  }
}

function matchInlinePluginAt(plugin: InlineSyntaxPlugin, text: string, index: number): InlineSyntaxMatch | null {
  if (plugin.triggerChars && plugin.triggerChars.length > 0 && !plugin.triggerChars.includes(text[index]!)) return null;
  try {
    const matched = plugin.match(text, index);
    return matched && matched.consumedLength > 0 ? matched : null;
  } catch (err: unknown) {
    logPluginError(plugin.id, err);
    return null;
  }
}

function findInlineEmphasisEnd(text: string, start: number, marker: "**" | "*", inlinePlugins: readonly InlineSyntaxPlugin[]): number {
  const len = marker.length;
  for (let j = start + len; j <= text.length - len; j += 1) {
    const ch = text[j]!;
    if (ch === "\n" && marker === "*") return -1;
    if (ch === "`") {
      const codeEnd = text.indexOf("`", j + 1);
      if (codeEnd > j + 1) {
        j = codeEnd;
        continue;
      }
    }
    let skippedByPlugin = false;
    for (const plugin of inlinePlugins) {
      const matched = matchInlinePluginAt(plugin, text, j);
      if (matched) {
        j += matched.consumedLength - 1;
        skippedByPlugin = true;
        break;
      }
    }
    if (skippedByPlugin) continue;
    if (marker === "**" && text.startsWith("**", j) && j > start + len) return j;
    if (marker === "*" && ch === "*" && !text.startsWith("**", j) && j > start + len) return j;
  }
  return -1;
}

export function renderInlineMarkdownNodes(text: string, depth = 0, options?: InlineMarkdownRenderOptions): React.ReactNode[] {
  if (!text) return [];
  const registry = options?.pluginRegistry ?? defaultMarkdownPluginRegistry;
  const isStreaming = options?.isStreaming ?? false;
  const inlinePlugins = registry.getInlineSyntaxPlugins();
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
          <code key={`code-${nodes.length}`} className="rounded border border-border-subtle bg-surface-secondary px-1.5 py-0.5 font-mono text-[11px] text-text-primary">
            {text.slice(i + 1, end)}
          </code>,
        );
        i = end + 1;
        continue;
      }
    }
    let consumed = false;
    for (const plugin of inlinePlugins) {
      const match = matchInlinePluginAt(plugin, text, i);
      if (!match) continue;
      try {
        const inlineKey = `inline-${plugin.id}-d${depth}-${nodes.length}`;
        const rendered = plugin.render({ match, key: inlineKey, depth, isStreaming });
        if (isInlinePlainTextResult(rendered)) {
          buffer += rendered.plainText;
          i += match.consumedLength;
          consumed = true;
          break;
        }
        if (rendered !== null && rendered !== undefined) {
          flushText();
          nodes.push(
            React.isValidElement(rendered) && rendered.key == null ? (
              <React.Fragment key={inlineKey}>{rendered}</React.Fragment>
            ) : (
              rendered
            ),
          );
          i += match.consumedLength;
          consumed = true;
          break;
        }
      } catch (err: unknown) {
        logPluginError(plugin.id, err);
      }
    }
    if (consumed) continue;
    if (depth < MAX_INLINE_DEPTH && ch === "*") {
      const marker: "**" | "*" = text.startsWith("**", i) ? "**" : "*";
      const end = findInlineEmphasisEnd(text, i, marker, inlinePlugins);
      if (end > i + marker.length) {
        flushText();
        const inner = renderInlineMarkdownNodes(text.slice(i + marker.length, end), depth + 1, options);
        nodes.push(marker === "**" ? <strong key={`strong-${nodes.length}`} className="font-semibold text-text-primary">{inner}</strong> : <em key={`em-${nodes.length}`} className="italic">{inner}</em>);
        i = end + marker.length;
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
  isStreaming = false,
  pluginRegistry,
}: FormattedMarkdownContentProps): React.JSX.Element {
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const activeRegistry = pluginRegistry ?? defaultMarkdownPluginRegistry;
  const inlineOptions: InlineMarkdownRenderOptions = { pluginRegistry: activeRegistry, isStreaming };
  const blocks = parseMarkdownBlocks(content);

  const handleCopyCode = (codeText: string, index: number) => {
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(codeText).catch((err: unknown) => logPluginError("clipboard", err));
    }
    setCopiedIndex(index);
  };

  const renderRawCodeBlock = (langLabel: string, codeBody: string, idx: number, isIncomplete: boolean) => (
    <div
      key={`codeblock-${idx}`}
      data-testid="markdown-code-block"
      data-streaming-incomplete={isIncomplete ? "true" : undefined}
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
          <OrciaIcon name={copiedIndex === idx ? "check" : "copy"} />
          {copiedIndex === idx ? (copiedLabel ? ` ${copiedLabel}` : null) : (copyLabel ? ` ${copyLabel}` : null)}
        </button>
      </div>
      <pre className="overflow-x-auto p-3 font-mono text-[11px] leading-relaxed text-text-primary">
        <code>{codeBody}</code>
      </pre>
    </div>
  );

  const renderWithFencedPlugin = (language: string, codeBody: string, idx: number, isIncomplete: boolean) => {
    const renderRawFallback = () => renderRawCodeBlock(language || "code", codeBody, idx, isIncomplete);
    const plugin = activeRegistry.findFencedBlockPlugin(language, codeBody);
    if (!plugin) return renderRawFallback();
    try {
      const rendered = plugin.render({ language, code: codeBody, blockIndex: idx, isStreaming, isIncomplete, renderRawFallback });
      return rendered === null || rendered === undefined ? renderRawFallback() : <React.Fragment key={`plugin-${plugin.id}-${idx}`}>{rendered}</React.Fragment>;
    } catch (err: unknown) {
      logPluginError(plugin.id, err);
      return renderRawFallback();
    }
  };

  return (
    <div data-testid={testId} className={`space-y-2.5 text-xs leading-relaxed text-text-primary ${className}`.trim()}>
      {blocks.map((block, idx) => {
        if (block.kind === "heading") {
          const inner = renderInlineMarkdownNodes(block.text ?? "", 0, inlineOptions);
          if (block.level === 1 || block.level === 2) return <h2 key={`h2-${idx}`} className="pt-1 text-sm font-semibold tracking-tight text-text-primary">{inner}</h2>;
          if (block.level === 3) return <h3 key={`h3-${idx}`} className="pt-1 text-xs font-semibold text-text-primary">{inner}</h3>;
          return <h4 key={`h4-${idx}`} className="pt-0.5 text-xs font-semibold text-text-secondary">{inner}</h4>;
        }
        if (block.kind === "code") return renderWithFencedPlugin(block.language || "code", block.text ?? "", idx, Boolean(block.isIncomplete));
        if (block.kind === "math") return renderWithFencedPlugin("math", block.text ?? "", idx, false);
        if (block.kind === "ul") return <ul key={`ul-${idx}`} className="list-disc space-y-1 pl-5">{(block.items ?? []).map((item, i) => <li key={`uli-${i}`}>{renderInlineMarkdownNodes(item, 0, inlineOptions)}</li>)}</ul>;
        if (block.kind === "ol") return <ol key={`ol-${idx}`} className="list-decimal space-y-1 pl-5">{(block.items ?? []).map((item, i) => <li key={`oli-${i}`}>{renderInlineMarkdownNodes(item, 0, inlineOptions)}</li>)}</ol>;
        return <p key={`p-${idx}`} className="leading-relaxed">{renderInlineMarkdownNodes(block.text ?? "", 0, inlineOptions)}</p>;
      })}
    </div>
  );
}
