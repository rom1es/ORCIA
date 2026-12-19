import React from "react";
import type { FencedBlockPlugin, MarkdownPluginBundle } from "../markdownPluginRegistry";
import { McpAppWebviewCard, type McpAppWebviewCardLabels } from "./McpAppWebviewCard";

export const MCP_APP_MIME_PLUGIN_ID = "orcia.builtin.mcp_app_mime";

export interface PinnedMcpAppDescriptor {
  readonly uiUri: string;
  readonly assetSha256: string;
  readonly sri?: string;
  readonly mimeType?: string;
  readonly allowWasm?: boolean;
  readonly declaredTools?: readonly string[];
  readonly runtimeScript: string;
}

export interface McpAppMimePluginOptions {
  readonly pinnedAppsByUri?: Readonly<Record<string, PinnedMcpAppDescriptor>>;
  readonly labels?: Partial<McpAppWebviewCardLabels>;
  readonly theme?: "light" | "dark";
}

function parseMcpAppBlock(rawCode: string): { uiUri: string; payload: string } {
  const trimmed = rawCode.trim();
  if (!trimmed) {
    return { uiUri: "", payload: "{}" };
  }
  try {
    const parsed = JSON.parse(trimmed) as Record<string, unknown>;
    if (typeof parsed.ui_uri === "string" || typeof parsed.uri === "string") {
      return {
        uiUri: String(parsed.ui_uri ?? parsed.uri ?? "").trim(),
        payload: JSON.stringify(parsed.payload ?? parsed),
      };
    }
  } catch (err: unknown) {
    if (trimmed.toLowerCase().startsWith("ui://")) {
      return { uiUri: trimmed.split(/\s+/)[0] || "", payload: "{}" };
    }
    return { uiUri: "", payload: err instanceof Error ? trimmed : trimmed };
  }
  return { uiUri: "", payload: trimmed };
}

export function createMcpAppMimePlugin(
  options: McpAppMimePluginOptions = {},
): FencedBlockPlugin {
  const pinnedMap = options.pinnedAppsByUri ?? {};

  return {
    id: MCP_APP_MIME_PLUGIN_ID,
    kind: "fenced-block",
    tier: "tier2",
    languages: ["mcp-app", "application/vnd.orcia.mcp-app+json"],
    render({ code, blockIndex }) {
      const { uiUri, payload } = parseMcpAppBlock(code);
      const snap = uiUri ? pinnedMap[uiUri] : undefined;
      return (
        <McpAppWebviewCard
          key={`mcp-app-${blockIndex}`}
          uiUri={uiUri || "ui://unpinned"}
          assetSha256={snap?.assetSha256 ?? null}
          sri={snap?.sri ?? null}
          mimeType={snap?.mimeType ?? "text/html; charset=utf-8"}
          allowWasm={snap?.allowWasm ?? false}
          declaredTools={snap?.declaredTools ?? []}
          payload={payload}
          runtimeScript={snap?.runtimeScript ?? null}
          theme={options.theme}
          labels={options.labels}
        />
      );
    },
  };
}

export function createMcpAppMimePluginBundle(
  options: McpAppMimePluginOptions = {},
): MarkdownPluginBundle {
  return {
    id: MCP_APP_MIME_PLUGIN_ID,
    tier: "tier2",
    plugins: [createMcpAppMimePlugin(options)],
  };
}
