import { render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it } from "vitest";
import {
  createMcpAppMimePlugin,
  McpAppWebviewCard,
} from "../index";

const VALID_SHA = `sha256:${"a".repeat(64)}`;

describe("McpAppWebviewCard (AD-26 Phase 3, REQ-15)", () => {
  it("renders pinned MCP App inside sandboxed opaque-origin iframe without dangerouslySetInnerHTML", () => {
    const { container } = render(
      <McpAppWebviewCard
        uiUri="ui://acme/kpi-card"
        title="KPI Card"
        assetSha256={VALID_SHA}
        sri="sha256-abcdef1234567890"
        declaredTools={["read_kpi"]}
        labels={{
          pinnedBadge: "CAS",
          runtimeTierLabel: "MCP App",
          unpinnedFallbackTitle: "Unpinned",
          unpinnedFallbackDetail: "Blocked",
          digestLabel: "SHA-256",
          renderErrorLabel: "Fallback",
        }}
        runtimeScript="window.parent.postMessage({jsonrpc:'2.0',method:'ui/initialize'},'*');"
      />,
    );

    const card = screen.getByTestId("mcp-app-webview-card");
    expect(card.getAttribute("data-pinned")).toBe("true");
    expect(screen.getByTestId("mcp-app-tier-badge").textContent).toContain("MCP App");
    expect(screen.getByTestId("mcp-app-pinned-badge").textContent).toContain("CAS");

    const iframe = screen.getByTestId("mcp-app-webview-iframe") as HTMLIFrameElement;
    expect(iframe.getAttribute("sandbox")).toBe("allow-scripts");
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-same-origin");
    expect(iframe.getAttribute("srcdoc") ?? "").toContain("connect-src 'none'");
    expect(iframe.getAttribute("srcdoc") ?? "").not.toContain("navigate-to");
    expect(container.innerHTML).not.toContain("dangerouslySetInnerHTML");
  });

  it("fails closed to unpinned fallback when SHA-256 digest or runtimeScript is missing", () => {
    render(<McpAppWebviewCard uiUri="ui://acme/unpinned" />);

    const card = screen.getByTestId("mcp-app-webview-card");
    expect(card.getAttribute("data-pinned")).toBe("false");
    expect(screen.getByTestId("mcp-app-unpinned-fallback")).toBeTruthy();
    expect(screen.queryByTestId("mcp-app-webview-iframe")).toBeNull();
  });

  it("resolves pinned vs unpinned fenced mcp-app blocks via MarkdownPluginRegistry plugin", () => {
    const plugin = createMcpAppMimePlugin({
      pinnedAppsByUri: {
        "ui://acme/ok": {
          uiUri: "ui://acme/ok",
          assetSha256: VALID_SHA,
          runtimeScript: "void 0;",
        },
      },
    });

    const okNode = plugin.render({
      code: JSON.stringify({ ui_uri: "ui://acme/ok", payload: { value: 42 } }),
      language: "mcp-app",
      blockIndex: 0,
      isStreaming: false,
      isIncomplete: false,
      renderRawFallback: () => null,
    });
    const { unmount } = render(<>{okNode}</>);
    expect(screen.getByTestId("mcp-app-webview-card").getAttribute("data-pinned")).toBe("true");
    unmount();

    const blockedNode = plugin.render({
      code: JSON.stringify({ ui_uri: "ui://acme/missing" }),
      language: "mcp-app",
      blockIndex: 1,
      isStreaming: false,
      isIncomplete: false,
      renderRawFallback: () => null,
    });
    render(<>{blockedNode}</>);
    expect(screen.getByTestId("mcp-app-unpinned-fallback")).toBeTruthy();
  });
});
