/**
 * Pure scaffold template builders for the ORCIA -> Google AI Studio private starter kit.
 */

export { buildAiStudioDesignMd } from "./designDoc.mjs";
export { buildDesignSystemBarrel, buildStarterAppTsx } from "./starterApp.mjs";

function requireDep(sources, name) {
  for (const src of sources) {
    if (src && typeof src[name] === "string" && src[name].length > 0) {
      return src[name];
    }
  }
  throw new Error(`Missing required dependency version in workspace package.json: ${name}`);
}

export function buildStarterPackageJson({ uiPkg, webPkg }) {
  const runtimeSources = [uiPkg.dependencies, webPkg.dependencies, uiPkg.devDependencies];
  const devSources = [webPkg.devDependencies, uiPkg.devDependencies];

  const pkg = {
    name: "aistudio-orcia-starter",
    version: "0.1.0",
    private: true,
    type: "module",
    scripts: {
      dev: "vite",
      build: "vite build",
      preview: "vite preview",
      typecheck: "tsc --noEmit",
    },
    dependencies: {
      "@radix-ui/react-dialog": requireDep(runtimeSources, "@radix-ui/react-dialog"),
      "@radix-ui/react-dropdown-menu": requireDep(runtimeSources, "@radix-ui/react-dropdown-menu"),
      "@radix-ui/react-select": requireDep(runtimeSources, "@radix-ui/react-select"),
      "@radix-ui/react-switch": requireDep(runtimeSources, "@radix-ui/react-switch"),
      "@radix-ui/react-tabs": requireDep(runtimeSources, "@radix-ui/react-tabs"),
      "@radix-ui/react-tooltip": requireDep(runtimeSources, "@radix-ui/react-tooltip"),
      react: requireDep(runtimeSources, "react"),
      "react-dom": requireDep(runtimeSources, "react-dom"),
    },
    devDependencies: {
      "@types/react": requireDep(devSources, "@types/react"),
      "@types/react-dom": requireDep(devSources, "@types/react-dom"),
      "@vitejs/plugin-react": requireDep(devSources, "@vitejs/plugin-react"),
      typescript: requireDep(devSources, "typescript"),
      vite: requireDep(devSources, "vite"),
    },
  };

  return `${JSON.stringify(pkg, null, 2)}\n`;
}

export function buildTsConfigJson() {
  const config = {
    compilerOptions: {
      target: "ES2022",
      lib: ["DOM", "DOM.Iterable", "ES2022"],
      module: "ESNext",
      moduleResolution: "Bundler",
      resolveJsonModule: true,
      allowJs: false,
      strict: true,
      noUncheckedIndexedAccess: true,
      noImplicitOverride: true,
      noEmit: true,
      esModuleInterop: true,
      isolatedModules: true,
      skipLibCheck: true,
      jsx: "react-jsx",
      forceConsistentCasingInFileNames: true,
    },
    include: ["src", "vite.config.ts"],
  };

  return `${JSON.stringify(config, null, 2)}\n`;
}

export function buildViteConfigTs() {
  return `import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
});
`;
}

export function buildStarterGitignore() {
  return `node_modules/
dist/
*.tsbuildinfo
.DS_Store
`;
}

export function buildIndexHtml(themeBootstrapScript) {
  const indentedScript = themeBootstrapScript
    .trim()
    .split("\n")
    .map((line) => `    ${line}`)
    .join("\n");

  return `<!doctype html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>ORCIA Design System — AI Studio Starter</title>
${indentedScript}
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
`;
}

export function buildMainTsx() {
  return `import React from "react";
import ReactDOM from "react-dom/client";
import "./design-system/styles/orcia-tokens.css";
import { App } from "./App";

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Root element #root not found");
}

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
`;
}
