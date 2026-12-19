let cachedMermaidRuntimePromise: Promise<string> | null = null;

export function loadMermaidRuntimeScript(): Promise<string> {
  if (!cachedMermaidRuntimePromise) {
    cachedMermaidRuntimePromise = import("mermaid/dist/mermaid.min.js?raw")
      .then((mod) => mod.default)
      .catch((err: unknown) => {
        cachedMermaidRuntimePromise = null;
        throw err;
      });
  }
  return cachedMermaidRuntimePromise;
}

export interface MermaidPluginLabels {
  readonly preview?: string;
  readonly source?: string;
  readonly zoomInAria?: string;
  readonly zoomOutAria?: string;
  readonly copy?: string;
  readonly copied?: string;
  readonly exportSvg?: string;
  readonly fullscreen?: string;
  readonly closeFullscreen?: string;
  readonly loading?: string;
  readonly previewUnavailable?: string;
  readonly fullscreenHint?: string;
}

export function resetMermaidRuntimeCacheForTests(): void {
  cachedMermaidRuntimePromise = null;
}

export function readDocumentTheme(): "light" | "dark" {
  if (typeof document === "undefined") {
    return "light";
  }
  return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

export function readOrciaThemeVariables(): Record<string, string> {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return {};
  }
  const styles = window.getComputedStyle(document.documentElement);
  const pick = (name: string) => styles.getPropertyValue(name).trim();
  const vars: Record<string, string> = {};
  const entries: readonly [string, string][] = [
    ["background", "--color-surface-card"],
    ["primaryColor", "--color-surface-secondary"],
    ["primaryTextColor", "--color-foreground"],
    ["primaryBorderColor", "--color-border"],
    ["lineColor", "--color-primary-cobalt"],
    ["secondaryColor", "--color-surface-muted"],
    ["tertiaryColor", "--color-surface-base"],
  ];
  for (const [key, cssVar] of entries) {
    const val = pick(cssVar);
    if (val) {
      vars[key] = val;
    }
  }
  return vars;
}

export function logMermaidDebug(detail: string): void {
  if (typeof console !== "undefined") {
    console.debug("[orcia:mermaid-plugin]", detail);
  }
}

export function triggerSvgDownload(svg: string, filename: string): void {
  if (typeof Blob === "undefined" || typeof URL === "undefined" || typeof document === "undefined") {
    return;
  }
  const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function buildMermaidBootstrapScript(): string {
  return `(function () {
  var currentPayload = "";
  var renderSeq = 0;

  function postRpc(method, params) {
    if (window.parent && window.parent !== window) {
      window.parent.postMessage({ jsonrpc: "2.0", method: method, params: params || {} }, "*");
    }
  }

  function buildThemeVars(theme, vars) {
    var src = vars && typeof vars === "object" ? vars : {};
    var isDark = theme === "dark";
    var out = {};
    if (src.background) out.background = src.background;
    if (src.primaryColor) out.primaryColor = src.primaryColor;
    if (src.primaryTextColor) out.primaryTextColor = src.primaryTextColor;
    if (src.primaryBorderColor) out.primaryBorderColor = src.primaryBorderColor;
    if (src.lineColor) out.lineColor = src.lineColor;
    if (src.secondaryColor) out.secondaryColor = src.secondaryColor;
    if (src.tertiaryColor) out.tertiaryColor = src.tertiaryColor;
    out.darkMode = isDark;
    return out;
  }

  function reportHeight(root) {
    var rect = root.getBoundingClientRect();
    var h = Math.ceil(Math.max(rect.height || 0, root.scrollHeight || 0));
    if (h > 0) {
      postRpc("orcia.resize", { height: h + 16 });
    }
    return h > 0 ? h + 16 : 180;
  }

  function renderDiagram(code, theme, themeVariables) {
    var root = document.getElementById("orcia-webview-root");
    var m = window.mermaid;
    if (!root) {
      postRpc("orcia.renderError", { message: "Missing #orcia-webview-root container." });
      return;
    }
    if (!m || typeof m.render !== "function" || typeof m.initialize !== "function") {
      postRpc("orcia.renderError", { message: "Mermaid runtime failed to initialize." });
      return;
    }
    renderSeq += 1;
    var seq = renderSeq;
    var diagramId = "orcia-mermaid-" + seq;
    try {
      m.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        suppressErrorRendering: true,
        theme: theme === "dark" ? "dark" : "default",
        themeVariables: buildThemeVars(theme, themeVariables),
      });
      Promise.resolve(m.render(diagramId, code)).then(
        function (result) {
          if (seq !== renderSeq) return;
          var svg = result && typeof result.svg === "string" ? result.svg : "";
          if (!svg || svg.indexOf("<svg") === -1) {
            postRpc("orcia.renderError", { message: "Mermaid produced empty SVG output." });
            return;
          }
          root.innerHTML = svg;
          var height = reportHeight(root);
          postRpc("orcia.rendered", { height: height, svg: svg });
        },
        function (err) {
          if (seq !== renderSeq) return;
          var msg = err && err.message ? String(err.message) : String(err || "Invalid Mermaid syntax");
          postRpc("orcia.renderError", { message: msg });
        },
      );
    } catch (err) {
      var syncMsg = err && err.message ? String(err.message) : String(err || "Invalid Mermaid syntax");
      postRpc("orcia.renderError", { message: syncMsg });
    }
  }

  window.addEventListener("message", function (event) {
    if (!event || event.source !== window.parent) return;
    var msg = event.data;
    if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") return;
    var params = msg.params && typeof msg.params === "object" ? msg.params : {};
    if (msg.method === "orcia.init") {
      currentPayload = typeof params.payload === "string" ? params.payload : "";
      renderDiagram(currentPayload, params.theme === "dark" ? "dark" : "light", params.themeVariables);
    } else if (msg.method === "orcia.themeChanged" && currentPayload) {
      renderDiagram(currentPayload, params.theme === "dark" ? "dark" : "light", params.themeVariables);
    }
  });

  postRpc("orcia.ready", {});
})();`;
}
