import fs from "node:fs";
import path from "node:path";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PluginWebviewFrame } from "../components/PluginWebviewFrame";
import {
  buildZeroEgressSrcdoc,
  buildZeroEgressWebviewCsp,
  escapeInlineScriptContent,
  generateWebviewNonce,
  isValidSvgMarkup,
  measureUtf8Bytes,
  parseWebviewMessage,
  PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES,
  PLUGIN_WEBVIEW_PERMISSIONS_POLICY,
  PLUGIN_WEBVIEW_REFERRER_POLICY,
  PLUGIN_WEBVIEW_SANDBOX_ATTR,
  sanitizeSvgExportFilename,
} from "../components/pluginWebviewProtocol";

const BASE_MANIFEST = {
  pluginId: "test.plugin",
  declaredTools: ["mermaid.validate"],
};

function dispatchFromWindow(source: Window, data: unknown): void {
  const event = new MessageEvent("message", { data, source });
  window.dispatchEvent(event);
}

describe("PluginWebviewFrame — Zero-Egress Host & JSON-RPC Bridge (REQ-10)", () => {
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("builds a zero-egress CSP with nonce, without navigate-to 'none' or 'unsafe-eval'", () => {
    const nonce = generateWebviewNonce();
    expect(nonce).toMatch(/^[a-f0-9]{32}$/);

    const csp = buildZeroEgressWebviewCsp(nonce);
    expect(csp).toBe(
      `default-src 'none'; script-src 'nonce-${nonce}'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; child-src 'none'; worker-src 'none'; object-src 'none'; media-src 'none'; form-action 'none'; base-uri 'none'; sandbox allow-scripts;`,
    );
    expect(csp).not.toContain("navigate-to");
    expect(csp).not.toContain("'unsafe-eval'");
    expect(csp).not.toContain("allow-same-origin");

    const wasmCsp = buildZeroEgressWebviewCsp(nonce, { allowWasm: true });
    expect(wasmCsp).toContain(`script-src 'nonce-${nonce}' 'wasm-unsafe-eval'`);
    expect(wasmCsp).not.toContain("'unsafe-eval'");
    expect(() => buildZeroEgressWebviewCsp("bad nonce!")).toThrow(/Invalid Webview CSP nonce/);
  });

  it("escapes closing script tags and embeds CSP meta inside srcdoc", () => {
    const escaped = escapeInlineScriptContent("console.log('</SCRIPT>')");
    expect(escaped).toBe("console.log('<\\/script>')");
    const srcdoc = buildZeroEgressSrcdoc({
      nonce: "deadbeef01234567", // pragma: allowlist secret
      runtimeScript: "window.__ok = true;</script>",
      bootstrapScript: "console.log(1);",
      title: 'Frame "1" <x>',
    });
    expect(srcdoc).toContain('<meta http-equiv="Content-Security-Policy"');
    expect(srcdoc).toContain('<script nonce="deadbeef01234567">'); // pragma: allowlist secret
    expect(srcdoc).toContain("window.__ok = true;<\\/script>");
    expect(srcdoc).toContain('Frame "1" &lt;x&gt;');
  });

  it("renders opaque-origin sandboxed iframe with strict attributes and zero dangerouslySetInnerHTML", () => {
    render(
      <PluginWebviewFrame
        manifest={BASE_MANIFEST}
        payload={"flowchart LR\n  A --> B"}
        runtimeScript="/* test */"
        title="Test Webview"
      />,
    );
    const iframe = screen.getByTestId("plugin-webview-iframe") as HTMLIFrameElement;
    expect(iframe.getAttribute("sandbox")).toBe(PLUGIN_WEBVIEW_SANDBOX_ATTR);
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-same-origin");
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-popups");
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-forms");
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-top-navigation");
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-modals");
    expect(iframe.getAttribute("sandbox")).not.toContain("allow-downloads");
    expect(iframe.getAttribute("referrerpolicy")).toBe(PLUGIN_WEBVIEW_REFERRER_POLICY);
    expect(iframe.getAttribute("allow")).toBe(PLUGIN_WEBVIEW_PERMISSIONS_POLICY);
    expect(iframe.getAttribute("srcdoc")).toContain("connect-src 'none'");
    expect(iframe.getAttribute("srcdoc")).not.toContain("navigate-to");

    const hostSrc = fs.readFileSync(
      path.resolve(__dirname, "../components/PluginWebviewFrame.tsx"),
      "utf8",
    );
    const protocolSrc = fs.readFileSync(
      path.resolve(__dirname, "../components/pluginWebviewProtocol.ts"),
      "utf8",
    );
    expect(hostSrc).not.toContain("dangerouslySetInnerHTML");
    expect(protocolSrc).not.toContain("dangerouslySetInnerHTML");
  });

  it("blocks payloads larger than 256 KB before mounting an iframe", () => {
    const onRenderError = vi.fn();
    const oversized = "A".repeat(PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES + 1);
    expect(measureUtf8Bytes(oversized)).toBe(PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES + 1);

    render(
      <PluginWebviewFrame
        manifest={BASE_MANIFEST}
        payload={oversized}
        runtimeScript="/* test */"
        title="Oversized Webview"
        onRenderError={onRenderError}
        renderFallback={(reason) => <pre data-testid="raw-fallback">{reason}</pre>}
      />,
    );
    expect(screen.queryByTestId("plugin-webview-iframe")).toBeNull();
    const banner = screen.getByTestId("plugin-webview-fallback");
    expect(banner.getAttribute("data-fallback-reason")).toBe("payload_too_large");
    expect(screen.getByTestId("raw-fallback").textContent).toBe("payload_too_large");
    expect(onRenderError).toHaveBeenCalledWith(expect.stringContaining("exceeds"), "payload_too_large");
  });

  it("enforces the 5,000 ms render watchdog and unmounts the iframe on timeout", () => {
    vi.useFakeTimers();
    const onRenderError = vi.fn();

    render(
      <PluginWebviewFrame
        manifest={BASE_MANIFEST}
        payload={"flowchart LR\n  A --> B"}
        runtimeScript="/* hang */"
        title="Slow Webview"
        onRenderError={onRenderError}
        renderFallback={(reason) => <pre data-testid="timeout-raw">{reason}</pre>}
      />,
    );
    expect(screen.getByTestId("plugin-webview-iframe")).toBeTruthy();

    act(() => {
      vi.advanceTimersByTime(4999);
    });
    expect(screen.getByTestId("plugin-webview-iframe")).toBeTruthy();

    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(screen.queryByTestId("plugin-webview-iframe")).toBeNull();
    expect(screen.getByTestId("plugin-webview-fallback").getAttribute("data-fallback-reason")).toBe(
      "timeout",
    );
    expect(screen.getByTestId("timeout-raw").textContent).toBe("timeout");
    expect(onRenderError).toHaveBeenCalledWith(expect.stringContaining("5000 ms"), "timeout");
  });

  it("validates event.source, manifest.declaredTools, copy/export proxies, and theme sync", async () => {
    vi.useFakeTimers();
    const onRendered = vi.fn();
    const onCopyText = vi.fn();
    const onExportSvg = vi.fn();
    const onSecurityViolation = vi.fn();
    const onCallTool = vi.fn().mockResolvedValue({ ok: true, result: { valid: true } });

    const { rerender } = render(
      <PluginWebviewFrame
        manifest={BASE_MANIFEST}
        payload={"flowchart LR\n  A --> B"}
        runtimeScript="/* test */"
        title="Bridge Webview"
        theme="light"
        onRendered={onRendered}
        onCopyText={onCopyText}
        onExportSvg={onExportSvg}
        onCallTool={onCallTool}
        onSecurityViolation={onSecurityViolation}
      />,
    );
    const iframe = screen.getByTestId("plugin-webview-iframe") as HTMLIFrameElement;
    const iframeWin = iframe.contentWindow!;
    const postSpy = vi.spyOn(iframeWin, "postMessage");

    // Message from wrong source must be ignored
    dispatchFromWindow(window, {
      jsonrpc: "2.0",
      id: 1,
      method: "orcia.callTool",
      params: { tool_name: "mermaid.validate", arguments: { source: "flowchart LR\nA-->B" } },
    });
    expect(onCallTool).not.toHaveBeenCalled();

    // Ready triggers orcia.init
    act(() => {
      dispatchFromWindow(iframeWin, { jsonrpc: "2.0", method: "orcia.ready" });
    });
    expect(postSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        jsonrpc: "2.0",
        method: "orcia.init",
        params: expect.objectContaining({ payload: "flowchart LR\n  A --> B", theme: "light" }),
      }),
      "*",
    );

    // Undeclared tool blocked & reported
    act(() => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        id: "bad-1",
        method: "orcia.callTool",
        params: { tool_name: "secrets.dump", arguments: {} },
      });
    });
    expect(onCallTool).not.toHaveBeenCalled();
    expect(onSecurityViolation).toHaveBeenCalledWith(
      expect.stringContaining("secrets.dump"),
      "secrets.dump",
    );
    expect(postSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        jsonrpc: "2.0",
        id: "bad-1",
        error: expect.objectContaining({ code: -32601 }),
      }),
      "*",
    );

    // Declared tool forwarded
    await act(async () => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        id: "ok-1",
        method: "orcia.callTool",
        params: { tool_name: "mermaid.validate", arguments: { source: "flowchart LR\nA-->B" } },
      });
      await Promise.resolve();
    });
    expect(onCallTool).toHaveBeenCalledWith({
      id: "ok-1",
      toolName: "mermaid.validate",
      arguments: { source: "flowchart LR\nA-->B" },
    });
    expect(postSpy).toHaveBeenCalledWith(
      { jsonrpc: "2.0", id: "ok-1", result: { valid: true } },
      "*",
    );

    // Rendered clears timeout and updates height; copy/export proxy through host
    act(() => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        method: "orcia.rendered",
        params: { height: 260, svg: "<svg></svg>" },
      });
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        method: "orcia.copy",
        params: { text: "flowchart LR\nA-->B" },
      });
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        method: "orcia.exportSvg",
        params: { svg: "<svg></svg>", filename: "diag.svg" },
      });
    });
    expect(onRendered).toHaveBeenCalledWith({ height: 260, svg: "<svg></svg>" });
    expect(onCopyText).toHaveBeenCalledWith("flowchart LR\nA-->B");
    expect(onExportSvg).toHaveBeenCalledWith("<svg></svg>", "diag.svg");
    expect(iframe.style.height).toBe("260px");

    // Host proxy blocks invalid SVG markup and sanitizes path traversal filenames
    expect(isValidSvgMarkup("<svg><script>alert(1)</script></svg>")).toBe(false);
    expect(isValidSvgMarkup("<svg onclick='x()'></svg>")).toBe(false);
    expect(isValidSvgMarkup("<div>not svg</div>")).toBe(false);
    expect(sanitizeSvgExportFilename("../../evil.svg")).toBe("evil.svg");
    expect(sanitizeSvgExportFilename("bad name?.exe")).toBe("diagram.svg");
    act(() => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        method: "orcia.exportSvg",
        params: { svg: "<svg><script>alert(1)</script></svg>", filename: "../x.svg" },
      });
    });
    expect(onExportSvg).toHaveBeenCalledTimes(1);
    expect(onSecurityViolation).toHaveBeenCalledWith(expect.stringContaining("exportSvg"));

    // Resize height clamping
    act(() => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        method: "orcia.resize",
        params: { height: 9999 },
      });
    });
    expect(iframe.style.height).toBe("1600px");

    // onCallTool ok:false and rejected promise map to JSON-RPC errors
    onCallTool.mockResolvedValueOnce({ ok: false, errorCode: -32010, errorMessage: "Denied" });
    await act(async () => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        id: "deny-1",
        method: "orcia.callTool",
        params: { tool_name: "mermaid.validate", arguments: {} },
      });
      await Promise.resolve();
    });
    expect(postSpy).toHaveBeenCalledWith(
      { jsonrpc: "2.0", id: "deny-1", error: { code: -32010, message: "Denied" } },
      "*",
    );
    onCallTool.mockRejectedValueOnce(new Error("boom"));
    await act(async () => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        id: "err-1",
        method: "orcia.callTool",
        params: { tool_name: "mermaid.validate", arguments: {} },
      });
      await Promise.resolve();
    });
    expect(postSpy).toHaveBeenCalledWith(
      { jsonrpc: "2.0", id: "err-1", error: { code: -32000, message: "boom" } },
      "*",
    );

    // Theme change notifies iframe without unmounting
    rerender(
      <PluginWebviewFrame
        manifest={BASE_MANIFEST}
        payload={"flowchart LR\n  A --> B"}
        runtimeScript="/* test */"
        title="Bridge Webview"
        theme="dark"
        onRendered={onRendered}
        onCopyText={onCopyText}
        onExportSvg={onExportSvg}
        onCallTool={onCallTool}
        onSecurityViolation={onSecurityViolation}
      />,
    );
    expect(postSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        jsonrpc: "2.0",
        method: "orcia.themeChanged",
        params: expect.objectContaining({ theme: "dark" }),
      }),
      "*",
    );

    // Advancing past timeout does NOT unmount after rendered settled
    act(() => {
      vi.advanceTimersByTime(10000);
    });
    expect(screen.getByTestId("plugin-webview-iframe")).toBeTruthy();

    // Verify invalid messages parse to null
    expect(parseWebviewMessage(null)).toBeNull();
    expect(parseWebviewMessage({ jsonrpc: "1.0", method: "orcia.ready" })).toBeNull();
    expect(parseWebviewMessage({ jsonrpc: "2.0", method: "orcia.callTool" })).toBeNull();
    expect(parseWebviewMessage({ jsonrpc: "2.0", method: "orcia.resize", params: { height: -1 } })).toBeNull();
    expect(parseWebviewMessage({ jsonrpc: "2.0", method: "orcia.unknown" })).toBeNull();

    // Triggering renderError falls back cleanly
    act(() => {
      dispatchFromWindow(iframeWin, {
        jsonrpc: "2.0",
        method: "orcia.renderError",
        params: { message: "Syntax error near line 2" },
      });
    });
    fireEvent.click(screen.getByTestId("plugin-webview-fallback"));
    expect(screen.getByTestId("plugin-webview-fallback").getAttribute("data-fallback-reason")).toBe(
      "render_error",
    );
  });
});
