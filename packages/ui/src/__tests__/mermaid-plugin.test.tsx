import fs from "node:fs";
import path from "node:path";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FormattedMarkdownContent } from "../components/FormattedMarkdownContent";
import {
  defaultMarkdownPluginRegistry,
  MarkdownPluginRegistry,
} from "../components/markdownPluginRegistry";
import {
  createMermaidPlugin,
  MERMAID_PLUGIN_ID,
  mermaidPlugin,
} from "../components/plugins/mermaidPlugin";

const SAMPLE_MERMAID = "```mermaid\nflowchart LR\n  Input --> Analysis --> Output\n```";

describe("Mermaid Lazy Tier 2 Plugin (REQ-11)", () => {
  afterEach(() => {
    document.documentElement.removeAttribute("data-theme");
    vi.restoreAllMocks();
  });

  it("is registered by default in MarkdownPluginRegistry with zero dangerouslySetInnerHTML", () => {
    expect(defaultMarkdownPluginRegistry.has(MERMAID_PLUGIN_ID)).toBe(true);
    expect(defaultMarkdownPluginRegistry.has(mermaidPlugin.id)).toBe(true);
    expect(defaultMarkdownPluginRegistry.findFencedBlockPlugin("mermaid")?.id).toBe(
      `${MERMAID_PLUGIN_ID}.block`,
    );

    const pluginSrc = fs.readFileSync(
      path.resolve(__dirname, "../components/plugins/mermaidPlugin.tsx"),
      "utf8",
    );
    expect(pluginSrc).not.toContain("dangerouslySetInnerHTML");
    expect(pluginSrc).not.toContain("navigate-to");
  });

  it("renders raw preview while streaming and mounts sandboxed iframe once completed", async () => {
    const runtimeLoader = vi.fn().mockResolvedValue("/* mock mermaid runtime */");
    const registry = new MarkdownPluginRegistry([createMermaidPlugin({ runtimeLoader })]);

    const { rerender } = render(
      <FormattedMarkdownContent
        content={"```mermaid\nflowchart LR\n  A -->"}
        isStreaming={true}
        pluginRegistry={registry}
      />,
    );
    expect(screen.getByTestId("markdown-code-block")).toBeTruthy();
    expect(screen.queryByTestId("markdown-mermaid-block")).toBeNull();
    expect(runtimeLoader).not.toHaveBeenCalled();

    rerender(
      <FormattedMarkdownContent
        content={SAMPLE_MERMAID}
        isStreaming={false}
        pluginRegistry={registry}
      />,
    );
    expect(screen.getByTestId("markdown-mermaid-block")).toBeTruthy();
    await waitFor(() => {
      expect(runtimeLoader).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId("mermaid-webview-iframe")).toBeTruthy();
    });

    const iframe = screen.getByTestId("mermaid-webview-iframe") as HTMLIFrameElement;
    expect(iframe.getAttribute("sandbox")).toBe("allow-scripts");
    expect(iframe.getAttribute("referrerpolicy")).toBe("no-referrer");
    expect(iframe.getAttribute("srcdoc")).toContain('securityLevel: "strict"');
  });

  it("supports Preview/Source toggle, Zoom, Fullscreen, Copy, Export SVG, and theme sync", async () => {
    const runtimeLoader = vi.fn().mockResolvedValue("/* mock mermaid runtime */");
    const onCopyText = vi.fn();
    const onExportSvg = vi.fn();
    const registry = new MarkdownPluginRegistry([
      createMermaidPlugin({ runtimeLoader, onCopyText, onExportSvg }),
    ]);

    render(<FormattedMarkdownContent content={SAMPLE_MERMAID} pluginRegistry={registry} />);
    const iframe = await waitFor(() => screen.getByTestId("mermaid-webview-iframe") as HTMLIFrameElement);
    const iframeWin = iframe.contentWindow!;
    const postSpy = vi.spyOn(iframeWin, "postMessage");

    // Simulate iframe ready + rendered SVG
    act(() => {
      window.dispatchEvent(
        new MessageEvent("message", { source: iframeWin, data: { jsonrpc: "2.0", method: "orcia.ready" } }),
      );
      window.dispatchEvent(
        new MessageEvent("message", {
          source: iframeWin,
          data: {
            jsonrpc: "2.0",
            method: "orcia.rendered",
            params: { height: 220, svg: '<svg xmlns="http://www.w3.org/2000/svg"></svg>' },
          },
        }),
      );
    });

    // Zoom in/out
    expect(screen.getByTestId("mermaid-zoom-label-0").textContent).toBe("100%");
    fireEvent.click(screen.getByTestId("mermaid-zoom-in-0"));
    expect(screen.getByTestId("mermaid-zoom-label-0").textContent).toBe("125%");
    fireEvent.click(screen.getByTestId("mermaid-zoom-out-0"));
    expect(screen.getByTestId("mermaid-zoom-label-0").textContent).toBe("100%");

    // Host-proxied copy and export SVG
    act(() => {
      fireEvent.click(screen.getByTestId("mermaid-copy-btn-0"));
    });
    expect(onCopyText).toHaveBeenCalledWith("flowchart LR\n  Input --> Analysis --> Output");
    const exportBtn = screen.getByTestId("mermaid-export-svg-btn-0") as HTMLButtonElement;
    await waitFor(() => {
      expect(exportBtn.disabled).toBe(false);
    });
    fireEvent.click(exportBtn);
    expect(onExportSvg).toHaveBeenCalledWith(
      '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
      "diagram-1.svg",
    );

    // Light/dark theme sync via MutationObserver on data-theme
    act(() => {
      document.documentElement.setAttribute("data-theme", "dark");
    });
    await waitFor(() => {
      expect(screen.getByTestId("markdown-mermaid-block").getAttribute("data-mermaid-theme")).toBe(
        "dark",
      );
      expect(postSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          jsonrpc: "2.0",
          method: "orcia.themeChanged",
          params: expect.objectContaining({ theme: "dark" }),
        }),
        "*",
      );
    });

    // Source / Preview toggle
    fireEvent.click(screen.getByTestId("mermaid-toggle-source-0"));
    expect(screen.getByTestId("markdown-code-block")).toBeTruthy();
    fireEvent.click(screen.getByTestId("mermaid-toggle-preview-0"));
    await waitFor(() => {
      expect(screen.getByTestId("mermaid-webview-iframe")).toBeTruthy();
    });

    // Fullscreen modal + Escape close
    fireEvent.click(screen.getByTestId("mermaid-fullscreen-btn-0"));
    expect(screen.getByTestId("mermaid-fullscreen-dialog-0")).toBeTruthy();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("mermaid-fullscreen-dialog-0")).toBeNull();
  });

  it("falls back gracefully to raw source on syntax error", async () => {
    const runtimeLoader = vi.fn().mockResolvedValue("/* mock mermaid runtime */");
    const registry = new MarkdownPluginRegistry([createMermaidPlugin({ runtimeLoader })]);

    render(
      <FormattedMarkdownContent
        content={"```mermaid\nnot a valid diagram\n```"}
        pluginRegistry={registry}
      />,
    );
    const iframe = await waitFor(() => screen.getByTestId("mermaid-webview-iframe") as HTMLIFrameElement);
    act(() => {
      window.dispatchEvent(
        new MessageEvent("message", {
          source: iframe.contentWindow,
          data: {
            jsonrpc: "2.0",
            method: "orcia.renderError",
            params: { message: "No diagram type detected" },
          },
        }),
      );
    });

    const fallback = await waitFor(() => screen.getByTestId("mermaid-fallback-banner"));
    expect(fallback.textContent).toContain("No diagram type detected");
    expect(screen.getByTestId("markdown-code-block")).toBeTruthy();
    expect(screen.getByTestId("mermaid-error-badge").textContent).toBe("render_error");
  });

  it("shows fallback banner when lazy runtime loader rejects", async () => {
    const runtimeLoader = vi.fn().mockRejectedValue(new Error("Chunk fetch failed"));
    const registry = new MarkdownPluginRegistry([createMermaidPlugin({ runtimeLoader })]);

    render(<FormattedMarkdownContent content={SAMPLE_MERMAID} pluginRegistry={registry} />);
    const fallback = await waitFor(() => screen.getByTestId("mermaid-fallback-banner"));
    expect(fallback.textContent).toContain("Chunk fetch failed");
    expect(screen.getByTestId("markdown-code-block")).toBeTruthy();
  });
});
