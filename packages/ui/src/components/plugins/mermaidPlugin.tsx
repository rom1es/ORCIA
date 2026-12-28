import React, { useEffect, useMemo, useRef, useState } from "react";
import { StatusBadge } from "../../primitives/StatusBadge";
import { OrciaIcon } from "../icons";
import type { FencedBlockPlugin, MarkdownPluginBundle } from "../markdownPluginRegistry";
import { PluginWebviewFrame } from "../PluginWebviewFrame";
import {
  PLUGIN_WEBVIEW_DEFAULT_TIMEOUT_MS,
  PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES,
  type PluginWebviewFallbackReason,
  type PluginWebviewManifest,
} from "../pluginWebviewProtocol";
import {
  buildMermaidBootstrapScript,
  loadMermaidRuntimeScript,
  logMermaidDebug,
  readDocumentTheme,
  readOrciaThemeVariables,
  triggerSvgDownload,
  type MermaidPluginLabels,
} from "./mermaidRuntimeLoader";

export type { MermaidPluginLabels };

export const MERMAID_PLUGIN_ID = "orcia.builtin.mermaid";
const MERMAID_MANIFEST: PluginWebviewManifest = {
  pluginId: MERMAID_PLUGIN_ID,
  declaredTools: [],
  allowWasm: false,
};

const ZOOM_STEPS = [0.5, 0.75, 1, 1.25, 1.5, 2] as const;
const INITIAL_ZOOM_INDEX = 2;

export interface MermaidPluginOptions {
  readonly runtimeLoader?: () => Promise<string>;
  readonly timeoutMs?: number;
  readonly maxPayloadBytes?: number;
  readonly onCopyText?: (text: string) => void | Promise<void>;
  readonly onExportSvg?: (svg: string, filename: string) => void;
  readonly labels?: MermaidPluginLabels;
}

interface MermaidDiagramBlockProps {
  readonly code: string;
  readonly blockIndex: number;
  readonly renderRawFallback: () => React.ReactNode;
  readonly options?: MermaidPluginOptions;
}

function useSyncedOrciaTheme(): "light" | "dark" {
  const [theme, setTheme] = useState<"light" | "dark">(readDocumentTheme);

  useEffect(() => {
    if (typeof document === "undefined" || typeof MutationObserver === "undefined") {
      return undefined;
    }
    const observer = new MutationObserver(() => {
      setTheme(readDocumentTheme());
    });
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    return () => observer.disconnect();
  }, []);

  return theme;
}

function MermaidDiagramBlock({
  code,
  blockIndex,
  renderRawFallback,
  options,
}: MermaidDiagramBlockProps): React.JSX.Element {
  const [viewMode, setViewMode] = useState<"preview" | "source">("preview");
  const [zoomIndex, setZoomIndex] = useState<number>(INITIAL_ZOOM_INDEX);
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [copied, setCopied] = useState<boolean>(false);
  const [runtimeScript, setRuntimeScript] = useState<string | null>(null);
  const [runtimeLoadError, setRuntimeLoadError] = useState<string | null>(null);
  const copyTimerRef = useRef<number | null>(null);
  const [renderedSvg, setRenderedSvg] = useState<string | null>(null);
  const [renderFallback, setRenderFallback] = useState<{
    readonly reason: PluginWebviewFallbackReason;
    readonly message: string;
  } | null>(null);

  const theme = useSyncedOrciaTheme();
  const themeVariables = useMemo(() => readOrciaThemeVariables(), [theme]);
  const bootstrapScript = useMemo(() => buildMermaidBootstrapScript(), []);
  const runtimeLoader = options?.runtimeLoader ?? loadMermaidRuntimeScript;
  const zoom = ZOOM_STEPS[zoomIndex] ?? 1;
  const exportFilename = `diagram-${blockIndex + 1}.svg`;

  useEffect(() => {
    setRenderFallback(null);
    setRenderedSvg(null);
  }, [code]);
  useEffect(() => {
    if (viewMode !== "preview" || runtimeScript !== null || runtimeLoadError !== null) return undefined;
    let cancelled = false;
    void runtimeLoader()
      .then((script) => { if (!cancelled) setRuntimeScript(script); })
      .catch((err: unknown) => {
        if (!cancelled) {
          const msg = err instanceof Error ? err.message : String(err);
          logMermaidDebug(`Failed to load Mermaid runtime: ${msg}`);
          setRuntimeLoadError(msg);
        }
      });
    return () => { cancelled = true; };
  }, [runtimeLoadError, runtimeLoader, runtimeScript, viewMode]);
  useEffect(() => {
    if (!isFullscreen || typeof window === "undefined") return undefined;
    const handleKeyDown = (event: KeyboardEvent) => { if (event.key === "Escape") setIsFullscreen(false); };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isFullscreen]);

  useEffect(() => {
    return () => {
      if (copyTimerRef.current !== null && typeof window !== "undefined") {
        window.clearTimeout(copyTimerRef.current);
      }
    };
  }, []);

  const handleCopy = (textToCopy = code) => {
    if (options?.onCopyText) {
      void Promise.resolve(options.onCopyText(textToCopy)).catch((err: unknown) => {
        logMermaidDebug(err instanceof Error ? err.message : String(err));
      });
    } else if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(textToCopy).catch((err: unknown) => {
        logMermaidDebug(err instanceof Error ? err.message : String(err));
      });
    }
    setCopied(true);
    if (typeof window !== "undefined") {
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
      copyTimerRef.current = window.setTimeout(() => {
        copyTimerRef.current = null;
        setCopied(false);
      }, 1500);
    }
  };

  const handleExportSvg = (svgData?: string, filename?: string) => {
    const targetSvg = svgData ?? renderedSvg;
    if (!targetSvg) {
      return;
    }
    const targetName = filename ?? exportFilename;
    if (options?.onExportSvg) {
      options.onExportSvg(targetSvg, targetName);
      return;
    }
    triggerSvgDownload(targetSvg, targetName);
  };

  const labels = options?.labels;

  const renderWebviewStage = (testIdSuffix = "") => {
    if (runtimeLoadError !== null) {
      return (
        <div data-testid={`mermaid-fallback-banner${testIdSuffix}`} className="space-y-2 p-2">
          <div role="alert" className="orcia-ds-alert orcia-ds-alert-warning flex items-center gap-2 text-xs">
            <OrciaIcon name="warning" />
            <span>
              {labels?.previewUnavailable ? `${labels.previewUnavailable}: ` : null}
              {runtimeLoadError}
            </span>
          </div>
          {renderRawFallback()}
        </div>
      );
    }
    if (runtimeScript === null) {
      return (
        <div
          data-testid={`mermaid-loading${testIdSuffix}`}
          className="px-3 py-6 text-center text-xs text-text-secondary"
        >
          {labels?.loading ?? "…"}
        </div>
      );
    }
    return (
      <div
        className="overflow-auto p-2"
        data-testid={`mermaid-zoom-stage${testIdSuffix}`}
        data-zoom-percent={String(Math.round(zoom * 100))}
      >
        <div
          style={{
            transform: zoom === 1 ? undefined : `scale(${zoom})`,
            transformOrigin: "top left",
            width: zoom > 1 ? `${(100 / zoom).toFixed(2)}%` : "100%",
          }}
        >
          <PluginWebviewFrame
            manifest={MERMAID_MANIFEST}
            payload={code}
            runtimeScript={runtimeScript}
            bootstrapScript={bootstrapScript}
            // i18n-non-user-facing
            title={`mermaid-${blockIndex + 1}`}
            theme={theme}
            themeVariables={themeVariables}
            timeoutMs={options?.timeoutMs ?? PLUGIN_WEBVIEW_DEFAULT_TIMEOUT_MS}
            maxPayloadBytes={options?.maxPayloadBytes ?? PLUGIN_WEBVIEW_MAX_PAYLOAD_BYTES}
            iframeTestId={`mermaid-webview-iframe${testIdSuffix}`}
            fallbackTestId={`mermaid-fallback-banner${testIdSuffix}`}
            onRendered={(meta) => {
              if (meta.svg) {
                setRenderedSvg(meta.svg);
              }
              setRenderFallback(null);
            }}
            onRenderError={(message, reason) => {
              setRenderedSvg(null);
              setRenderFallback({ reason, message });
            }}
            renderFallback={(_reason, _message) => renderRawFallback()}
          />
        </div>
      </div>
    );
  };

  const toolbarControls = (inFullscreen: boolean) => (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle bg-surface-secondary px-3 py-1.5 text-[11px] text-text-secondary">
      <div className="flex items-center gap-2 font-mono">
        {/* i18n-non-user-facing */}
        <span>mermaid</span>
        {renderFallback ? (
          <StatusBadge tone="amber" label={renderFallback.reason} testId="mermaid-error-badge" />
        ) : null}
      </div>
      <div className="flex flex-wrap items-center gap-1">
        <button
          type="button"
          data-testid={`mermaid-toggle-preview-${blockIndex}`}
          onClick={() => setViewMode("preview")}
          aria-pressed={viewMode === "preview"}
          className="orcia-ds-btn orcia-ds-btn-ghost px-2 py-0.5 text-[10px]"
        >
          <OrciaIcon name="eye" />
          {labels?.preview ? <span>{labels.preview}</span> : null}
        </button>
        <button
          type="button"
          data-testid={`mermaid-toggle-source-${blockIndex}`}
          onClick={() => setViewMode("source")}
          aria-pressed={viewMode === "source"}
          className="orcia-ds-btn orcia-ds-btn-ghost px-2 py-0.5 text-[10px]"
        >
          <OrciaIcon name="document" />
          {labels?.source ? <span>{labels.source}</span> : null}
        </button>
        <button
          type="button"
          data-testid={`mermaid-zoom-out-${blockIndex}`}
          onClick={() => setZoomIndex((idx) => Math.max(0, idx - 1))}
          disabled={viewMode === "source" || zoomIndex <= 0}
          aria-label={labels?.zoomOutAria ?? "-"}
          className="orcia-ds-btn orcia-ds-btn-ghost px-1.5 py-0.5 text-[10px]"
        >
          <OrciaIcon name="minus" />
        </button>
        <span className="min-w-[34px] text-center font-mono text-[10px]" data-testid={`mermaid-zoom-label-${blockIndex}`}>
          {Math.round(zoom * 100)}%
        </span>
        <button
          type="button"
          data-testid={`mermaid-zoom-in-${blockIndex}`}
          onClick={() => setZoomIndex((idx) => Math.min(ZOOM_STEPS.length - 1, idx + 1))}
          disabled={viewMode === "source" || zoomIndex >= ZOOM_STEPS.length - 1}
          aria-label={labels?.zoomInAria ?? "+"}
          className="orcia-ds-btn orcia-ds-btn-ghost px-1.5 py-0.5 text-[10px]"
        >
          <OrciaIcon name="plus" />
        </button>
        <button
          type="button"
          data-testid={`mermaid-copy-btn-${blockIndex}`}
          onClick={() => handleCopy(code)}
          className="orcia-ds-btn orcia-ds-btn-ghost px-2 py-0.5 text-[10px]"
        >
          <OrciaIcon name={copied ? "check" : "copy"} />
          {(copied ? labels?.copied : labels?.copy) ? (
            <span>{copied ? labels?.copied : labels?.copy}</span>
          ) : null}
        </button>
        <button
          type="button"
          data-testid={`mermaid-export-svg-btn-${blockIndex}`}
          onClick={() => handleExportSvg()}
          disabled={!renderedSvg}
          className="orcia-ds-btn orcia-ds-btn-ghost px-2 py-0.5 text-[10px]"
        >
          <OrciaIcon name="externalLink" />
          {labels?.exportSvg ? <span>{labels.exportSvg}</span> : null}
        </button>
        <button
          type="button"
          data-testid={inFullscreen ? `mermaid-close-fullscreen-btn-${blockIndex}` : `mermaid-fullscreen-btn-${blockIndex}`}
          onClick={() => setIsFullscreen((prev) => !prev)}
          aria-label={inFullscreen ? labels?.closeFullscreen : labels?.fullscreen}
          className="orcia-ds-btn orcia-ds-btn-ghost px-2 py-0.5 text-[10px]"
        >
          <OrciaIcon name={inFullscreen ? "close" : "nav.expand"} />
          {(inFullscreen ? labels?.closeFullscreen : labels?.fullscreen) ? (
            <span>{inFullscreen ? labels?.closeFullscreen : labels?.fullscreen}</span>
          ) : null}
        </button>
      </div>
    </div>
  );

  return (
    <div
      data-testid="markdown-mermaid-block"
      data-mermaid-theme={theme}
      className="overflow-hidden rounded-lg border border-border-subtle bg-surface-elevated"
    >
      {toolbarControls(false)}
      {viewMode === "source" ? (
        <div className="p-2">{renderRawFallback()}</div>
      ) : isFullscreen ? (
        <div className="px-3 py-4 text-center text-xs text-text-secondary">
          {labels?.fullscreenHint ?? "⤢"}
        </div>
      ) : (
        renderWebviewStage("")
      )}
      {isFullscreen ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={labels?.fullscreen ? `${labels.fullscreen} #${blockIndex + 1}` : `mermaid-${blockIndex + 1}`}
          data-testid={`mermaid-fullscreen-dialog-${blockIndex}`}
          className="fixed inset-0 z-50 flex flex-col bg-surface-primary p-4"
        >
          <div className="flex flex-1 flex-col overflow-hidden rounded-lg border border-border-subtle bg-surface-elevated">
            {toolbarControls(true)}
            <div className="flex-1 overflow-auto p-3">
              {viewMode === "source" ? renderRawFallback() : renderWebviewStage("-fullscreen")}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export function createMermaidPlugin(options?: MermaidPluginOptions): FencedBlockPlugin {
  return {
    id: `${MERMAID_PLUGIN_ID}.block`,
    kind: "fenced-block",
    tier: "tier2",
    priority: 50,
    languages: ["mermaid"],
    render(context) {
      if (context.isStreaming) {
        return context.renderRawFallback();
      }
      return (
        <MermaidDiagramBlock
          key={`mermaid-${context.blockIndex}`}
          code={context.code}
          blockIndex={context.blockIndex}
          renderRawFallback={context.renderRawFallback}
          options={options}
        />
      );
    },
  };
}

export const mermaidFencedBlockPlugin: FencedBlockPlugin = createMermaidPlugin();

export const mermaidPlugin: MarkdownPluginBundle = {
  id: MERMAID_PLUGIN_ID,
  tier: "tier2",
  plugins: [mermaidFencedBlockPlugin],
};
