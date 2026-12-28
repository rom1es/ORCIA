import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { OrciaIcon } from "./icons";
import {
  buildJsonRpcError,
  buildJsonRpcNotification,
  buildJsonRpcSuccess,
  buildZeroEgressSrcdoc,
  clampWebviewHeight,
  generateWebviewNonce,
  hasUserActivation,
  isValidSvgMarkup,
  logWebviewDebug,
  measureUtf8Bytes,
  parseWebviewMessage,
  PLUGIN_WEBVIEW_DEFAULT_TIMEOUT_MS,
  PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES,
  PLUGIN_WEBVIEW_PERMISSIONS_POLICY,
  PLUGIN_WEBVIEW_REFERRER_POLICY,
  PLUGIN_WEBVIEW_SANDBOX_ATTR,
  postToWebviewIframe,
  sanitizeSvgExportFilename,
  type PluginWebviewFallbackReason,
  type PluginWebviewManifest,
  type PluginWebviewToolCallRequest,
  type PluginWebviewToolCallResult,
} from "./pluginWebviewProtocol";

export interface PluginWebviewFrameProps {
  readonly manifest: PluginWebviewManifest;
  readonly payload: string;
  readonly runtimeScript: string;
  readonly bootstrapScript?: string;
  readonly title: string;
  readonly theme?: "light" | "dark";
  readonly themeVariables?: Record<string, string>;
  readonly maxPayloadBytes?: number;
  readonly timeoutMs?: number;
  readonly initialHeightPx?: number;
  readonly minHeightPx?: number;
  readonly maxHeightPx?: number;
  readonly initialStyles?: string;
  readonly className?: string;
  readonly iframeTestId?: string;
  readonly fallbackTestId?: string;
  readonly onRendered?: (meta: { readonly height?: number; readonly svg?: string }) => void;
  readonly onRenderError?: (message: string, reason: PluginWebviewFallbackReason) => void;
  readonly onCopyText?: (text: string) => void | Promise<void>;
  readonly onExportSvg?: (svg: string, filename?: string) => void;
  readonly onCallTool?: (
    request: PluginWebviewToolCallRequest,
  ) => Promise<PluginWebviewToolCallResult>;
  readonly onSecurityViolation?: (detail: string, toolName?: string) => void;
  readonly renderFallback?: (reason: PluginWebviewFallbackReason, message: string) => React.ReactNode;
}

const BASE_MIN_HEIGHT_PX = 80;
const BASE_MAX_HEIGHT_PX = 1600;
const BASE_INITIAL_HEIGHT_PX = 180;
const useIsomorphicLayoutEffect = typeof window !== "undefined" ? useLayoutEffect : useEffect;

export function PluginWebviewFrame({
  manifest,
  payload,
  runtimeScript,
  bootstrapScript,
  title,
  // i18n-non-user-facing
  theme = "light",
  themeVariables,
  // i18n-non-user-facing
  maxPayloadBytes = PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES,
  // i18n-non-user-facing
  timeoutMs = PLUGIN_WEBVIEW_DEFAULT_TIMEOUT_MS,
  initialHeightPx = BASE_INITIAL_HEIGHT_PX,
  minHeightPx = BASE_MIN_HEIGHT_PX,
  maxHeightPx = BASE_MAX_HEIGHT_PX,
  initialStyles,
  className = "",
  iframeTestId = "plugin-webview-iframe",
  fallbackTestId = "plugin-webview-fallback",
  onRendered,
  onRenderError,
  onCopyText,
  onExportSvg,
  onCallTool,
  onSecurityViolation,
  renderFallback,
}: PluginWebviewFrameProps): React.JSX.Element {
  const iframeRef = useRef<HTMLIFrameElement | null>(null);
  const readyRef = useRef(false);
  const settledRef = useRef(false);
  const [fallback, setFallback] = useState<{
    readonly reason: PluginWebviewFallbackReason;
    readonly message: string;
  } | null>(null);
  const [frameHeight, setFrameHeight] = useState<number>(() =>
    clampWebviewHeight(initialHeightPx, minHeightPx, maxHeightPx),
  );

  const payloadBytes = useMemo(() => measureUtf8Bytes(payload), [payload]);
  const isPayloadTooLarge = payloadBytes > maxPayloadBytes;

  const callbacksRef = useRef({
    onRendered,
    onRenderError,
    onCopyText,
    onExportSvg,
    onCallTool,
    onSecurityViolation,
  });
  callbacksRef.current = {
    onRendered,
    onRenderError,
    onCopyText,
    onExportSvg,
    onCallTool,
    onSecurityViolation,
  };

  const payloadRef = useRef(payload);
  payloadRef.current = payload;
  const themeRef = useRef(theme);
  themeRef.current = theme;
  const themeVarsRef = useRef(themeVariables);
  themeVarsRef.current = themeVariables;

  const nonce = useMemo(() => generateWebviewNonce(), [manifest.pluginId, payload, runtimeScript]);
  const srcdoc = useMemo(() => {
    if (isPayloadTooLarge) {
      return "";
    }
    return buildZeroEgressSrcdoc({
      nonce,
      runtimeScript,
      bootstrapScript,
      allowWasm: manifest.allowWasm,
      title,
      initialStyles,
    });
  }, [bootstrapScript, initialStyles, isPayloadTooLarge, manifest.allowWasm, nonce, runtimeScript, title]);

  const declaredToolsRef = useRef<Set<string>>(new Set());
  declaredToolsRef.current = new Set(
    manifest.declaredTools.map((name) => name.trim()).filter(Boolean),
  );

  const prevInputsRef = useRef<{
    readonly isPayloadTooLarge: boolean;
    readonly pluginId: string;
    readonly maxPayloadBytes: number;
    readonly payload: string;
    readonly runtimeScript: string;
  } | null>(null);

  useIsomorphicLayoutEffect(() => {
    const prev = prevInputsRef.current;
    const inputsChanged =
      prev !== null &&
      (prev.isPayloadTooLarge !== isPayloadTooLarge ||
        prev.pluginId !== manifest.pluginId ||
        prev.maxPayloadBytes !== maxPayloadBytes ||
        prev.payload !== payload ||
        prev.runtimeScript !== runtimeScript);
    prevInputsRef.current = {
      isPayloadTooLarge,
      pluginId: manifest.pluginId,
      maxPayloadBytes,
      payload,
      runtimeScript,
    };
    if (inputsChanged) {
      readyRef.current = false;
      settledRef.current = false;
      setFallback(null);
    }
    if (isPayloadTooLarge) {
      const msg = `Webview payload (${payloadBytes} B) exceeds limit (${maxPayloadBytes} B).`;
      logWebviewDebug(manifest.pluginId, msg);
      callbacksRef.current.onRenderError?.(msg, "payload_too_large");
    }
  }, [isPayloadTooLarge, manifest.pluginId, maxPayloadBytes, payload, payloadBytes, runtimeScript]);

  useIsomorphicLayoutEffect(() => {
    if (isPayloadTooLarge || fallback !== null) {
      return undefined;
    }

    let cancelled = false;
    const timeoutHandle = window.setTimeout(() => {
      if (cancelled || settledRef.current) {
        return;
      }
      settledRef.current = true;
      const msg = `Webview render timed out after ${timeoutMs} ms.`;
      logWebviewDebug(manifest.pluginId, msg);
      setFallback({ reason: "timeout", message: msg });
      callbacksRef.current.onRenderError?.(msg, "timeout");
    }, timeoutMs);

    const handleMessage = (event: MessageEvent<unknown>) => {
      const contentWindow = iframeRef.current?.contentWindow;
      if (!contentWindow || event.source !== contentWindow) {
        return;
      }
      const parsed = parseWebviewMessage(event.data);
      if (!parsed) {
        return;
      }
      switch (parsed.kind) {
        case "ready":
          readyRef.current = true;
          postToWebviewIframe(
            contentWindow,
            buildJsonRpcNotification("orcia.init", {
              payload: payloadRef.current,
              theme: themeRef.current,
              themeVariables: themeVarsRef.current ?? {},
            }),
          );
          break;
        case "rendered":
          settledRef.current = true;
          window.clearTimeout(timeoutHandle);
          if (parsed.height !== undefined) {
            setFrameHeight(clampWebviewHeight(parsed.height, minHeightPx, maxHeightPx));
          }
          callbacksRef.current.onRendered?.({ height: parsed.height, svg: parsed.svg });
          break;
        case "renderError":
          settledRef.current = true;
          window.clearTimeout(timeoutHandle);
          logWebviewDebug(manifest.pluginId, parsed.message);
          setFallback({ reason: "render_error", message: parsed.message });
          callbacksRef.current.onRenderError?.(parsed.message, "render_error");
          break;
        case "resize":
          setFrameHeight(clampWebviewHeight(parsed.height, minHeightPx, maxHeightPx));
          break;
        case "copy": {
          if (!hasUserActivation() || measureUtf8Bytes(parsed.text) > maxPayloadBytes) {
            const detail = `Blocked orcia.copy proxy for plugin '${manifest.pluginId}' (activation or size cap).`;
            logWebviewDebug(manifest.pluginId, detail);
            callbacksRef.current.onSecurityViolation?.(detail);
            return;
          }
          void Promise.resolve(callbacksRef.current.onCopyText?.(parsed.text)).catch((err: unknown) => {
            logWebviewDebug(manifest.pluginId, err instanceof Error ? err.message : String(err));
          });
          break;
        }
        case "exportSvg": {
          if (
            !hasUserActivation() ||
            measureUtf8Bytes(parsed.svg) > maxPayloadBytes ||
            !isValidSvgMarkup(parsed.svg)
          ) {
            const detail = `Blocked invalid/oversized orcia.exportSvg proxy for plugin '${manifest.pluginId}'.`;
            logWebviewDebug(manifest.pluginId, detail);
            callbacksRef.current.onSecurityViolation?.(detail);
            return;
          }
          callbacksRef.current.onExportSvg?.(parsed.svg, sanitizeSvgExportFilename(parsed.filename));
          break;
        }
        case "callTool": {
          if (!declaredToolsRef.current.has(parsed.toolName)) {
            const detail = `Undeclared tool '${parsed.toolName}' blocked for plugin '${manifest.pluginId}'.`;
            logWebviewDebug(manifest.pluginId, detail);
            callbacksRef.current.onSecurityViolation?.(detail, parsed.toolName);
            postToWebviewIframe(contentWindow, buildJsonRpcError(parsed.id, -32601, detail));
            return;
          }
          const handler = callbacksRef.current.onCallTool;
          if (!handler) {
            postToWebviewIframe(contentWindow, buildJsonRpcError(parsed.id, -32601, "Tool bridge is not configured."));
            return;
          }
          void handler({ id: parsed.id, toolName: parsed.toolName, arguments: parsed.arguments })
            .then((res) => {
              if (cancelled) return;
              const msg = res.ok
                ? buildJsonRpcSuccess(parsed.id, res.result ?? null)
                // i18n-non-user-facing
                : buildJsonRpcError(parsed.id, res.errorCode ?? -32000, res.errorMessage ?? "Tool call denied.");
              postToWebviewIframe(contentWindow, msg);
            })
            .catch((err: unknown) => {
              if (cancelled) return;
              const message = err instanceof Error ? err.message : "Tool call failed.";
              logWebviewDebug(manifest.pluginId, message);
              postToWebviewIframe(contentWindow, buildJsonRpcError(parsed.id, -32000, message));
            });
          break;
        }
      }
    };

    window.addEventListener("message", handleMessage);
    return () => {
      cancelled = true;
      window.clearTimeout(timeoutHandle);
      window.removeEventListener("message", handleMessage);
    };
  }, [
    fallback,
    isPayloadTooLarge,
    manifest.pluginId,
    maxHeightPx,
    maxPayloadBytes,
    minHeightPx,
    payload,
    runtimeScript,
    timeoutMs,
  ]);

  useEffect(() => {
    if (!readyRef.current || fallback !== null || isPayloadTooLarge) {
      return;
    }
    postToWebviewIframe(
      iframeRef.current?.contentWindow,
      buildJsonRpcNotification("orcia.themeChanged", {
        theme,
        themeVariables: themeVariables ?? {},
      }),
    );
  }, [fallback, isPayloadTooLarge, theme, themeVariables]);

  if (isPayloadTooLarge) {
    const msg = `Webview payload (${payloadBytes} B) exceeds the ${maxPayloadBytes} B limit.`;
    return (
      <div
        data-testid={fallbackTestId}
        data-fallback-reason="payload_too_large"
        className={`space-y-2 ${className}`.trim()}
      >
        <div role="alert" className="orcia-ds-alert orcia-ds-alert-warning flex items-center gap-2 text-xs">
          <OrciaIcon name="warning" />
          <span>{msg}</span>
        </div>
        {renderFallback ? renderFallback("payload_too_large", msg) : null}
      </div>
    );
  }

  if (fallback !== null) {
    return (
      <div
        data-testid={fallbackTestId}
        data-fallback-reason={fallback.reason}
        className={`space-y-2 ${className}`.trim()}
      >
        <div role="alert" className="orcia-ds-alert orcia-ds-alert-warning flex items-center gap-2 text-xs">
          <OrciaIcon name="warning" />
          <span>{fallback.message}</span>
        </div>
        {renderFallback ? renderFallback(fallback.reason, fallback.message) : null}
      </div>
    );
  }

  return (
    <div className={`w-full overflow-hidden ${className}`.trim()}>
      <iframe
        key={nonce}
        ref={iframeRef}
        title={title}
        data-testid={iframeTestId}
        data-plugin-id={manifest.pluginId}
        sandbox={PLUGIN_WEBVIEW_SANDBOX_ATTR}
        referrerPolicy={PLUGIN_WEBVIEW_REFERRER_POLICY}
        allow={PLUGIN_WEBVIEW_PERMISSIONS_POLICY}
        srcDoc={srcdoc}
        style={{ width: "100%", height: `${frameHeight}px`, border: "none", display: "block" }}
      />
    </div>
  );
}
