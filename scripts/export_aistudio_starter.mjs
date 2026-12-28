#!/usr/bin/env node
/**
 * Exports ORCIA's pure Design System primitives + flattened tokens.css + AI-ready DESIGN.md
 * as a standalone private GitHub starter template for Google AI Studio Build.
 *
 * Usage:
 *   node scripts/export_aistudio_starter.mjs [--out <dir>] [--ds-only] [--dry-run] [--help]
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  AI_STUDIO_RULES_REL_PATH,
  SYNC_MANIFEST_REL_PATH,
  buildAiStudioRulesMd,
  buildSyncManifest,
  resolveOrciaCommit,
} from "./aistudio_starter_lib/aiStudioRules.mjs";
import {
  applyDecouplingTransform,
  flattenCssEntry,
  pruneStaleFiles,
  writeFileIfChanged,
} from "./aistudio_starter_lib/fsHelpers.mjs";
import {
  buildAiStudioDesignMd,
  buildDesignSystemBarrel,
  buildIndexHtml,
  buildMainTsx,
  buildStarterAppTsx,
  buildStarterGitignore,
  buildStarterPackageJson,
  buildTsConfigJson,
  buildViteConfigTs,
} from "./aistudio_starter_lib/templates.mjs";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
export const REPO_ROOT = path.resolve(__dirname, "..");
const UI_PKG_ROOT = path.join(REPO_ROOT, "packages", "ui");
const UI_SRC_DIR = path.join(UI_PKG_ROOT, "src");
const UI_STYLES_DIR = path.join(UI_SRC_DIR, "styles");
const UI_STYLES_ENTRY = path.join(UI_STYLES_DIR, "tokens.css");
const WEB_INDEX_HTML = path.join(REPO_ROOT, "apps", "web", "index.html");
const DEFAULT_OUT_DIR = path.join(REPO_ROOT, "dist", "aistudio-orcia-starter");

export const SEED_FILES = [
  "primitives/DesignSystemControls.tsx",
  "primitives/RadixDesignSystemPrimitives.tsx",
  "primitives/OrciaDialog.tsx",
  "primitives/OrciaDrawer.tsx",
  "primitives/OrciaDataCard.tsx",
  "primitives/OrciaPageHeader.tsx",
  "primitives/OrciaIntegratedPageHeader.tsx",
  "primitives/OrciaToastContainer.tsx",
  "primitives/OrciaTabStrip.tsx",
  "primitives/OrciaAlertBanner.tsx",
  "primitives/OrciaSearchableSelect.tsx",
  "primitives/OrciaPasswordInput.tsx",
  "primitives/OrciaSpinner.tsx",
  "primitives/StatusBadge.tsx",
  "primitives/SecretField.tsx",
  "primitives/HumanLedAnchorCard.tsx",
  "primitives/AutonomousExecutionBadge.tsx",
  "primitives/WorkflowPortAnchor.tsx",
  "components/RgaaModalDialog.tsx",
  "components/ContextualInfoTriggerButton.tsx",
  "hooks/useResponsiveBreakpoint.ts",
];

const ALLOWED_RUNTIME_DEPS = new Set([
  "react",
  "react-dom",
  "@radix-ui/react-dialog",
  "@radix-ui/react-dropdown-menu",
  "@radix-ui/react-select",
  "@radix-ui/react-switch",
  "@radix-ui/react-tabs",
  "@radix-ui/react-tooltip",
]);

const FORBIDDEN_IMPORT_PATTERNS = [
  { label: "@tanstack/react-router", regex: /from\s+["']@tanstack\/react-router(\/|["'])/ },
  { label: "next/*", regex: /from\s+["']next(\/|["'])/ },
  { label: "zustand", regex: /from\s+["']zustand(\/|["'])/ },
  { label: "@orcia/api-client", regex: /from\s+["']@orcia\/api-client(\/|["'])/ },
];

const HEX_COLOR_REGEX = /#[0-9a-fA-F]{3,8}\b/;
const IMPORT_EXPORT_SPEC_REGEX = /(?:import|export)\s+(?:[^"'`]+?\s+from\s+)?["']([^"']+)["']/g;
const EXPECTED_CSS_PARTIAL_COUNT = 8;

function fail(message) {
  console.error(`[export_aistudio_starter] ERROR: ${message}`);
  process.exit(1);
}

function parseArgs(argv) {
  let outDir = DEFAULT_OUT_DIR;
  let dryRun = false;
  let dsOnly = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--help" || arg === "-h") {
      console.log("Usage: node scripts/export_aistudio_starter.mjs [--out <dir>] [--ds-only] [--dry-run] [--help]");
      process.exit(0);
    } else if (arg === "--dry-run") {
      dryRun = true;
    } else if (arg === "--ds-only") {
      dsOnly = true;
    } else if (arg === "--out") {
      const next = argv[i + 1];
      if (!next || next.startsWith("-")) throw new Error("Missing directory argument for --out");
      outDir = path.resolve(process.cwd(), next);
      i += 1;
    } else if (arg.startsWith("--out=")) {
      const val = arg.slice("--out=".length);
      if (!val) throw new Error("Missing directory argument for --out=");
      outDir = path.resolve(process.cwd(), val);
    } else {
      throw new Error(`Unknown CLI flag: ${arg}`);
    }
  }

  return { outDir, dryRun, dsOnly };
}

function toPackageName(specifier) {
  if (specifier.startsWith("@")) {
    const parts = specifier.split("/");
    return parts.length >= 2 ? `${parts[0]}/${parts[1]}` : specifier;
  }
  return specifier.split("/")[0];
}

function resolveRelativeImport(fromAbsPath, specifier) {
  const base = path.resolve(path.dirname(fromAbsPath), specifier);
  for (const suffix of ["", ".ts", ".tsx", "/index.ts", "/index.tsx"]) {
    const candidate = `${base}${suffix}`;
    if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
      if (!candidate.startsWith(`${UI_SRC_DIR}${path.sep}`)) {
        fail(`Relative import "${specifier}" in ${path.relative(UI_SRC_DIR, fromAbsPath)} escapes packages/ui/src/`);
      }
      return path.relative(UI_SRC_DIR, candidate).split(path.sep).join("/");
    }
  }
  fail(`Cannot resolve relative import "${specifier}" in ${path.relative(UI_SRC_DIR, fromAbsPath)}`);
}

function collectDesignSystemClosure() {
  const files = new Map();
  const discoveredExternals = new Set();

  function visit(relPath) {
    if (files.has(relPath)) return;
    const absPath = path.join(UI_SRC_DIR, relPath);
    if (!fs.existsSync(absPath) || !fs.statSync(absPath).isFile()) {
      fail(`Seed or imported file missing: packages/ui/src/${relPath}`);
    }

    const content = applyDecouplingTransform(relPath, fs.readFileSync(absPath, "utf8"), fail);
    for (const { label, regex } of FORBIDDEN_IMPORT_PATTERNS) {
      if (regex.test(content)) fail(`Forbidden import (${label}) detected in ${relPath}`);
    }
    if (HEX_COLOR_REGEX.test(content)) {
      fail(`Raw hex color detected outside styles/ in ${relPath}`);
    }
    if (relPath !== "primitives/HumanLedAnchorCard.tsx" && content.includes("--color-human-led-violet")) {
      fail(`--color-human-led-violet used outside HumanLedAnchorCard.tsx in ${relPath}`);
    }

    files.set(relPath, content);

    for (const match of content.matchAll(IMPORT_EXPORT_SPEC_REGEX)) {
      const specifier = match[1];
      if (specifier.startsWith(".")) {
        visit(resolveRelativeImport(absPath, specifier));
      } else {
        const pkgName = toPackageName(specifier);
        if (!ALLOWED_RUNTIME_DEPS.has(pkgName)) {
          fail(`Disallowed external package "${specifier}" (${pkgName}) imported by ${relPath}`);
        }
        discoveredExternals.add(pkgName);
      }
    }
  }

  for (const seed of SEED_FILES) visit(seed);
  return { files, discoveredExternals: [...discoveredExternals].sort() };
}

function extractThemeBootstrapScript() {
  const html = fs.readFileSync(WEB_INDEX_HTML, "utf8");
  const scripts = [...html.matchAll(/<script\b[^>]*>[\s\S]*?<\/script>/g)].map((m) => m[0]);
  const themeScript = scripts.find((block) => block.includes("document.documentElement.dataset.theme"));
  if (!themeScript) {
    fail("Could not locate data-theme bootstrap <script> block in apps/web/index.html");
  }
  return themeScript;
}

export function collectDsExportEntries() {
  const { files: dsFiles, discoveredExternals } = collectDesignSystemClosure();
  const { css: flattenedCss, inlinedFiles } = flattenCssEntry(
    UI_STYLES_ENTRY,
    UI_STYLES_DIR,
    EXPECTED_CSS_PARTIAL_COUNT,
    fail,
  );

  const outputEntries = new Map([
    [AI_STUDIO_RULES_REL_PATH, buildAiStudioRulesMd()],
    ["DESIGN.md", buildAiStudioDesignMd()],
    ["src/design-system/index.ts", buildDesignSystemBarrel()],
    ["src/design-system/styles/orcia-tokens.css", flattenedCss],
  ]);

  for (const [relPath, content] of [...dsFiles.entries()].sort(([a], [b]) => a.localeCompare(b))) {
    outputEntries.set(`src/design-system/${relPath}`, content);
  }

  return { outputEntries, dsFiles, inlinedFiles, discoveredExternals };
}

function main() {
  const { outDir, dryRun, dsOnly } = parseArgs(process.argv.slice(2));
  const modeLabel = dsOnly ? "ds-only (DESIGN.md + AI_STUDIO_RULES.md + src/design-system/)" : "full-starter";

  const { outputEntries: dsEntries, dsFiles, inlinedFiles, discoveredExternals } = collectDsExportEntries();
  const outputEntries = new Map(dsEntries);
  const manifestJson = buildSyncManifest(dsEntries, resolveOrciaCommit(REPO_ROOT));
  outputEntries.set(SYNC_MANIFEST_REL_PATH, manifestJson);

  if (!dsOnly) {
    const uiPkg = JSON.parse(fs.readFileSync(path.join(UI_PKG_ROOT, "package.json"), "utf8"));
    const webPkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, "apps", "web", "package.json"), "utf8"));
    const themeScript = extractThemeBootstrapScript();

    outputEntries.set(".gitignore", buildStarterGitignore());
    outputEntries.set("index.html", buildIndexHtml(themeScript));
    outputEntries.set("package.json", buildStarterPackageJson({ uiPkg, webPkg }));
    outputEntries.set("src/App.tsx", buildStarterAppTsx());
    outputEntries.set("src/main.tsx", buildMainTsx());
    outputEntries.set("tsconfig.json", buildTsConfigJson());
    outputEntries.set("vite.config.ts", buildViteConfigTs());
  }

  const sortedPaths = [...outputEntries.keys()].sort((a, b) => a.localeCompare(b));
  const totalBytes = sortedPaths.reduce(
    (sum, rel) => sum + Buffer.byteLength(outputEntries.get(rel), "utf8"),
    0,
  );

  if (dryRun) {
    console.log(`[dry-run] Mode: ${modeLabel}`);
    console.log(`[dry-run] Target: ${outDir}`);
    console.log(`[dry-run] Managed files: ${sortedPaths.length} (${totalBytes} bytes)`);
    console.log(`[dry-run] Core DS closure: ${dsFiles.size} files`);
    console.log(`[dry-run] Inlined CSS partials (${inlinedFiles.length}): ${inlinedFiles.join(", ")}`);
    console.log(`[dry-run] Verified external deps (${discoveredExternals.length}): ${discoveredExternals.join(", ")}`);
    for (const rel of sortedPaths) {
      console.log(`  ${rel} (${Buffer.byteLength(outputEntries.get(rel), "utf8")} B)`);
    }
    return;
  }

  const expectedDsAbsPaths = new Set(
    sortedPaths
      .filter((rel) => rel.startsWith("src/design-system/"))
      .map((rel) => path.resolve(outDir, rel)),
  );

  let writtenCount = 0;
  for (const rel of sortedPaths) {
    if (writeFileIfChanged(path.join(outDir, rel), outputEntries.get(rel))) writtenCount += 1;
  }

  const prunedCount = pruneStaleFiles(path.join(outDir, "src", "design-system"), expectedDsAbsPaths);

  console.log(`[export_aistudio_starter] Mode: ${modeLabel}`);
  console.log(`[export_aistudio_starter] Exported ${sortedPaths.length} files (${totalBytes} bytes) to ${outDir}`);
  console.log(`[export_aistudio_starter] Written/updated: ${writtenCount}, pruned stale in src/design-system/: ${prunedCount}`);
  console.log(`[export_aistudio_starter] Core DS closure: ${dsFiles.size} files | Inlined CSS partials: ${inlinedFiles.length}`);
  console.log(`[export_aistudio_starter] External runtime deps: ${discoveredExternals.join(", ")}`);
}

const isDirectRun =
  typeof process.argv[1] === "string" && path.resolve(process.argv[1]) === __filename;

if (isDirectRun) {
  try {
    main();
  } catch (err) {
    fail(err instanceof Error ? err.message : String(err));
  }
}
