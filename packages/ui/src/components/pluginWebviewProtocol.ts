export const PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES = 256 * 1024;
export const PLUGIN_WEBVIEW_DEFAULT_TIMEOUT_MS = 5000;
export const PLUGIN_WEBVIEW_SANDBOX_ATTR = "allow-scripts";
export const PLUGIN_WEBVIEW_REFERRER_POLICY = "no-referrer";
export const PLUGIN_WEBVIEW_PERMISSIONS_POLICY =
  "accelerometer 'none'; camera 'none'; geolocation 'none'; gyroscope 'none'; magnetometer 'none'; microphone 'none'; payment 'none'; usb 'none'; clipboard-read 'none'; clipboard-write 'none'";

export type PluginWebviewFallbackReason = "payload_too_large" | "timeout" | "render_error";

export interface PluginWebviewManifest {
  readonly pluginId: string;
  readonly packBundleId?: string;
  readonly assetSha256?: string;
  readonly declaredTools: readonly string[];
  readonly allowWasm?: boolean;
}

export interface PluginWebviewToolCallRequest {
  readonly id: string | number;
  readonly toolName: string;
  readonly arguments: Record<string, unknown>;
}

export interface PluginWebviewToolCallResult {
  readonly ok: boolean;
  readonly result?: unknown;
  readonly errorCode?: number;
  readonly errorMessage?: string;
}

export interface PluginWebviewCspOptions {
  readonly allowWasm?: boolean;
}

export interface BuildZeroEgressSrcdocOptions {
  readonly nonce: string;
  readonly runtimeScript: string;
  readonly bootstrapScript?: string;
  readonly allowWasm?: boolean;
  readonly title?: string;
  readonly initialStyles?: string;
}

export interface WebviewReadyMessage {
  readonly kind: "ready";
}

export interface WebviewRenderedMessage {
  readonly kind: "rendered";
  readonly height?: number;
  readonly svg?: string;
}

export interface WebviewRenderErrorMessage {
  readonly kind: "renderError";
  readonly message: string;
}

export interface WebviewResizeMessage {
  readonly kind: "resize";
  readonly height: number;
}

export interface WebviewCopyMessage {
  readonly kind: "copy";
  readonly text: string;
}

export interface WebviewExportSvgMessage {
  readonly kind: "exportSvg";
  readonly svg: string;
  readonly filename?: string;
}

export interface WebviewCallToolMessage {
  readonly kind: "callTool";
  readonly id: string | number;
  readonly toolName: string;
  readonly arguments: Record<string, unknown>;
}

export type ParsedWebviewMessage =
  | WebviewReadyMessage
  | WebviewRenderedMessage
  | WebviewRenderErrorMessage
  | WebviewResizeMessage
  | WebviewCopyMessage
  | WebviewExportSvgMessage
  | WebviewCallToolMessage;

export interface JsonRpcNotification {
  readonly jsonrpc: "2.0";
  readonly method: string;
  readonly params?: Record<string, unknown>;
}

export interface JsonRpcResponse {
  readonly jsonrpc: "2.0";
  readonly id: string | number;
  readonly result?: unknown;
  readonly error?: { readonly code: number; readonly message: string };
}

const NONCE_HEX_RE = /^[a-f0-9]{16,}$/i;
const SAFE_SVG_FILENAME_RE = /^[a-zA-Z0-9._-]+\.svg$/;
const UNSAFE_SVG_CONTENT_RE = /<\s*(?:script|foreignObject)\b|(?:javascript|vbscript)\s*:|\bon[a-z]+\s*=/i;
const UTF8_ENCODER = typeof TextEncoder !== "undefined" ? new TextEncoder() : null;

export function generateWebviewNonce(): string {
  if (typeof globalThis.crypto?.getRandomValues !== "function") {
    throw new Error("Cryptographic RNG (crypto.getRandomValues) is required for Webview CSP nonces.");
  }
  const bytes = new Uint8Array(16);
  globalThis.crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export function sanitizeSvgExportFilename(filename?: string): string {
  const base = (filename ?? "").trim().replace(/^.*[\\/]/, "");
  if (base && !base.includes("..") && SAFE_SVG_FILENAME_RE.test(base)) {
    return base;
  }
  return "diagram.svg";
}

export function isValidSvgMarkup(svg: string): boolean {
  const trimmed = svg.trim();
  if (!trimmed || !trimmed.toLowerCase().startsWith("<svg")) {
    return false;
  }
  return !UNSAFE_SVG_CONTENT_RE.test(trimmed);
}

export function buildZeroEgressWebviewCsp(
  nonce: string,
  options?: PluginWebviewCspOptions,
): string {
  const cleanNonce = nonce.trim();
  if (!cleanNonce || !NONCE_HEX_RE.test(cleanNonce)) {
    throw new Error("Invalid Webview CSP nonce: expected non-empty hexadecimal string.");
  }
  const scriptSrc = options?.allowWasm
    ? `'nonce-${cleanNonce}' 'wasm-unsafe-eval'`
    : `'nonce-${cleanNonce}'`;
  // Note: browsers ignore `sandbox` in <meta> CSP per CSP3; <iframe sandbox="allow-scripts">
  // is the authoritative enforcement, while this string matches AD-26 Rule 3 verbatim.
  return (
    "default-src 'none'; " +
    `script-src ${scriptSrc}; ` +
    "style-src 'unsafe-inline'; " +
    "img-src data: blob:; " +
    "font-src data:; " +
    "connect-src 'none'; " +
    "frame-src 'none'; " +
    "child-src 'none'; " +
    "worker-src 'none'; " +
    "object-src 'none'; " +
    "media-src 'none'; " +
    "form-action 'none'; " +
    "base-uri 'none'; " +
    "sandbox allow-scripts;"
  );
}

export function measureUtf8Bytes(value: string): number {
  if (!value) {
    return 0;
  }
  if (UTF8_ENCODER) {
    return UTF8_ENCODER.encode(value).byteLength;
  }
  return unescape(encodeURIComponent(value)).length;
}

export function escapeInlineScriptContent(script: string): string {
  return script.replace(/<\/script/gi, "<\\/script");
}

function escapeHtmlAttr(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function escapeHtmlText(value: string): string {
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

export function buildZeroEgressSrcdoc(options: BuildZeroEgressSrcdocOptions): string {
  const csp = buildZeroEgressWebviewCsp(options.nonce, { allowWasm: options.allowWasm });
  const safeNonce = escapeHtmlAttr(options.nonce.trim());
  // i18n-non-user-facing
  const safeTitle = escapeHtmlText(options.title ?? "ORCIA Sandboxed Webview");
  const safeStyles = (options.initialStyles ?? "").replace(/<\/style/gi, "<\\/style");
  const safeRuntime = escapeInlineScriptContent(options.runtimeScript);
  const safeBootstrap = options.bootstrapScript
    ? escapeInlineScriptContent(options.bootstrapScript)
    : "";
  const bootstrapTag = safeBootstrap
    ? `<script nonce="${safeNonce}">${safeBootstrap}</script>`
    : "";
  return [
    "<!doctype html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="${escapeHtmlAttr(csp)}">`,
    `<title>${safeTitle}</title>`,
    "<style>",
    "html, body { margin: 0; padding: 0; background: transparent; overflow: hidden; font-family: system-ui, -apple-system, sans-serif; }",
    "#orcia-webview-root { width: 100%; display: flex; justify-content: center; align-items: flex-start; box-sizing: border-box; }",
    "#orcia-webview-root svg { max-width: 100%; height: auto; display: block; }",
    safeStyles,
    "</style>",
    "</head>",
    "<body>",
    '<div id="orcia-webview-root"></div>',
    `<script nonce="${safeNonce}">${safeRuntime}</script>`,
    bootstrapTag,
    "</body>",
    "</html>",
  ].join("");
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isValidRpcId(value: unknown): value is string | number {
  return typeof value === "string" || (typeof value === "number" && Number.isFinite(value));
}

export function parseWebviewMessage(raw: unknown): ParsedWebviewMessage | null {
  if (!isPlainRecord(raw) || raw.jsonrpc !== "2.0" || typeof raw.method !== "string") {
    return null;
  }
  const params = isPlainRecord(raw.params) ? raw.params : {};
  switch (raw.method) {
    case "orcia.ready":
      return { kind: "ready" };
    case "orcia.rendered": {
      const height =
        typeof params.height === "number" && Number.isFinite(params.height) && params.height > 0
          ? params.height
          : undefined;
      const svg = typeof params.svg === "string" ? params.svg : undefined;
      return { kind: "rendered", height, svg };
    }
    case "orcia.renderError": {
      const message =
        typeof params.message === "string" && params.message.trim().length > 0
          ? params.message.trim()
          : "Webview render error";
      return { kind: "renderError", message };
    }
    case "orcia.resize": {
      if (typeof params.height !== "number" || !Number.isFinite(params.height) || params.height <= 0) {
        return null;
      }
      return { kind: "resize", height: params.height };
    }
    case "orcia.copy": {
      if (typeof params.text !== "string") {
        return null;
      }
      return { kind: "copy", text: params.text };
    }
    case "orcia.exportSvg": {
      if (typeof params.svg !== "string") {
        return null;
      }
      const filename =
        typeof params.filename === "string" && params.filename.trim().length > 0
          ? params.filename.trim()
          : undefined;
      return { kind: "exportSvg", svg: params.svg, filename };
    }
    case "orcia.callTool": {
      if (!isValidRpcId(raw.id)) {
        return null;
      }
      const toolName = typeof params.tool_name === "string" ? params.tool_name.trim() : "";
      if (!toolName) {
        return null;
      }
      const args = isPlainRecord(params.arguments) ? params.arguments : {};
      return { kind: "callTool", id: raw.id, toolName, arguments: args };
    }
    default:
      return null;
  }
}

export function buildJsonRpcNotification(
  method: string,
  params?: Record<string, unknown>,
): JsonRpcNotification {
  return params ? { jsonrpc: "2.0", method, params } : { jsonrpc: "2.0", method };
}

export function buildJsonRpcSuccess(id: string | number, result: unknown): JsonRpcResponse {
  return { jsonrpc: "2.0", id, result };
}

export function buildJsonRpcError(
  id: string | number,
  code: number,
  message: string,
): JsonRpcResponse {
  return { jsonrpc: "2.0", id, error: { code, message } };
}

export function logWebviewDebug(pluginId: string, detail: string): void {
  if (typeof console !== "undefined") {
    console.debug("[orcia:plugin-webview]", pluginId, detail);
  }
}

export function clampWebviewHeight(height: number, minPx: number, maxPx: number): number {
  return Math.max(minPx, Math.min(maxPx, Math.ceil(height)));
}

export function hasUserActivation(): boolean {
  if (typeof navigator === "undefined") {
    return true;
  }
  const ua = (
    navigator as Navigator & { readonly userActivation?: { readonly isActive?: boolean } }
  ).userActivation;
  return ua === undefined ? true : Boolean(ua.isActive);
}

export function postToWebviewIframe(target: Window | null | undefined, message: unknown): void {
  if (target) {
    target.postMessage(message, "*");
  }
}
