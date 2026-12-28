#!/usr/bin/env node
/**
 * Deterministic UI & Design System invariant gate (AD-22 / INV-2 / REQ-05).
 *
 * Enforces:
 * 1. Zero raw Tailwind palette utilities, zero raw hex colors, zero lucide-react imports.
 * 2. Non-increasing per-file legacy ratchets (text-white, rgba(, <OrciaPageHeader, orcia-bento-card).
 * 3. Hardcoded temporary route detours forbidden unless annotated with TODO(<story-id>).
 * 4. Route parity across router.tsx, SpaceRoutesTree.tsx, __root.tsx, shellBreadcrumbBuilders.ts, shellPresets.ts.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_REPO_ROOT = path.resolve(SCRIPT_DIR, "..");
export const DEFAULT_RATCHET_REL = "scripts/ui_ds_ratchet.json";

const PRODUCTION_UI_ROOTS = ["packages/ui/src", "apps/web/src"];
const SKIP_DIR_NAMES = new Set(["__tests__", "styles", "generated", "dist", "node_modules"]);

const TAILWIND_PALETTE_RE =
  /\b(?:bg|text|border|ring|from|to|via|fill|stroke)-(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-(?:50|100|200|300|400|500|600|700|800|900|950)\b/g;
const RAW_HEX_RE = /#[0-9a-fA-F]{3,8}\b/g;
const LUCIDE_IMPORT_RE = /(?:from\s+["']lucide-react(?:\/[^"']*)?["']|require\(\s*["']lucide-react(?:\/[^"']*)?["']\s*\))/;
const TEXT_WHITE_RE = /\btext-white\b/g;
const RGBA_RE = /rgba\(/g;
const PAGE_HEADER_RE = /<OrciaPageHeader\b/g;
const BENTO_CARD_RE = /\borcia-bento-card\b/g;
const ROUTE_DETOUR_RE = /(?:\?tab=glossary|section\s*===\s*["']process-studio["']\s*\?)/g;
const VALID_TODO_TICKET_RE = /TODO\([A-Za-z0-9._-]+\)/;
const BARE_TODO_RE = /\bTODO\b/;

const EXCLUDED_ALLOWLIST_REQUIRED = ["/", "/spaces/$workspaceId"];
const PURE_REDIRECT_ROUTES = new Set(["/login"]);

function toPosix(p) {
  return p.split(path.sep).join("/");
}

function isCommentLine(line) {
  return /^\s*(?:\/\/|\*(?!\/))/.test(line) || /^\s*\/\*.*\*\/\s*$/.test(line);
}

function walkUiFiles(absDir, out = []) {
  if (!fs.existsSync(absDir) || !fs.statSync(absDir).isDirectory()) return out;
  for (const entry of fs.readdirSync(absDir, { withFileTypes: true })) {
    const full = path.join(absDir, entry.name);
    if (entry.isDirectory()) {
      if (SKIP_DIR_NAMES.has(entry.name)) continue;
      walkUiFiles(full, out);
    } else if (
      entry.isFile() &&
      /\.(ts|tsx)$/.test(entry.name) &&
      !/\.(test|spec)\.(ts|tsx)$/.test(entry.name)
    ) {
      out.push(full);
    }
  }
  return out;
}

function readRatchet(ratchetPath) {
  if (!fs.existsSync(ratchetPath)) {
    throw new Error(`Missing ratchet baseline file: ${ratchetPath}`);
  }
  const parsed = JSON.parse(fs.readFileSync(ratchetPath, "utf8"));
  if (!parsed || parsed.schemaVersion !== 1 || typeof parsed.ceilings !== "object") {
    throw new Error(`Invalid ratchet schema in ${ratchetPath}`);
  }
  return parsed.ceilings;
}

function countPattern(line, re) {
  const matches = line.match(re);
  return matches ? matches.length : 0;
}

function checkRatchetMetric(metric, countsByFile, ceilingsByFile, violations) {
  const ceilings = ceilingsByFile ?? {};
  for (const [rel, count] of Object.entries(countsByFile).sort(([a], [b]) => a.localeCompare(b))) {
    const maxAllowed = Object.prototype.hasOwnProperty.call(ceilings, rel) ? ceilings[rel] : 0;
    if (count > maxAllowed) {
      violations.push(
        `[ratchet:${metric}] ${rel} has ${count} occurrence(s) (ceiling: ${maxAllowed}). Remove new legacy usage.`,
      );
    }
  }
}

function parseRoutePathsFromFile(absPath) {
  if (!fs.existsSync(absPath)) return [];
  const src = fs.readFileSync(absPath, "utf8");
  return [...src.matchAll(/\bpath:\s*["']([^"']+)["']/g)].map((m) => m[1]);
}

function routePrefixForCheck(routePath) {
  if (routePath === "/") return "/";
  const idx = routePath.indexOf("/$");
  if (idx > 0) return routePath.slice(0, idx);
  return routePath;
}

function extractAllowlist(rootSrc) {
  const match = rootSrc.match(/export\s+const\s+LEGACY_PADDED_ROUTE_ALLOWLIST\s*=\s*\[([\s\S]*?)\]/);
  if (!match) return null;
  return [...match[1].matchAll(/["']([^"']+)["']/g)].map((m) => m[1]);
}

function checkRouteParity(repoRoot, violations) {
  const rootPath = path.join(repoRoot, "apps/web/src/routes/__root.tsx");
  const routerPath = path.join(repoRoot, "apps/web/src/router.tsx");
  const routesDir = path.join(repoRoot, "apps/web/src/routes");
  const spaceTreePath = path.join(repoRoot, "apps/web/src/routes/SpaceRoutesTree.tsx");
  const breadcrumbsPath = path.join(repoRoot, "apps/web/src/components/shellBreadcrumbBuilders.ts");
  const presetsPath = path.join(repoRoot, "apps/web/src/components/shellPresets.ts");

  const required = [rootPath, routerPath, spaceTreePath, breadcrumbsPath, presetsPath];
  for (const req of required) {
    if (!fs.existsSync(req)) {
      violations.push(`[route-parity] Missing required file: ${toPosix(path.relative(repoRoot, req))}`);
      return;
    }
  }

  const rootSrc = fs.readFileSync(rootPath, "utf8");
  const allowlist = extractAllowlist(rootSrc);
  if (!allowlist) {
    violations.push("[route-parity] __root.tsx must export LEGACY_PADDED_ROUTE_ALLOWLIST.");
  } else {
    for (const mustBeIntegrated of EXCLUDED_ALLOWLIST_REQUIRED) {
      if (allowlist.includes(mustBeIntegrated)) {
        violations.push(
          `[route-parity] ${mustBeIntegrated} must not appear in LEGACY_PADDED_ROUTE_ALLOWLIST.`,
        );
      }
    }
  }
  if (!/export\s+function\s+isIntegratedLayoutRoute\s*\(/.test(rootSrc)) {
    violations.push("[route-parity] __root.tsx must export isIntegratedLayoutRoute(pathname).");
  }

  const breadcrumbSrc = fs.readFileSync(breadcrumbsPath, "utf8");
  const presetsSrc = fs.readFileSync(presetsPath, "utf8");
  const routerSrc = fs.readFileSync(routerPath, "utf8");

  const topRoutes = new Set(parseRoutePathsFromFile(routerPath));
  const importedRouteFiles = [...routerSrc.matchAll(/from\s+["']\.\/routes\/([^"']+)["']/g)].map(
    (m) => m[1],
  );
  for (const name of importedRouteFiles) {
    if (name === "__root" || name === "SpaceRoutesTree" || name === "searchSchema" || name === "settings") {
      continue;
    }
    const candidate = path.join(routesDir, `${name}.tsx`);
    for (const route of parseRoutePathsFromFile(candidate)) {
      topRoutes.add(route);
    }
  }

  for (const route of [...topRoutes].sort((a, b) => a.localeCompare(b))) {
    if (PURE_REDIRECT_ROUTES.has(route)) continue;
    if (route === "/") {
      const mapsRoot =
        /pathname\s*===\s*["']\/["']/.test(breadcrumbSrc) &&
        /pathname\s*===\s*["']\/["']/.test(presetsSrc);
      if (!mapsRoot) {
        violations.push("[route-parity] Root route '/' must map explicitly to Cockpit in breadcrumbs and presets.");
      }
      continue;
    }
    const prefix = routePrefixForCheck(route);
    if (!breadcrumbSrc.includes(`"${prefix}"`) && !breadcrumbSrc.includes(`'${prefix}'`)) {
      violations.push(
        `[route-parity] Route '${route}' (prefix '${prefix}') missing from shellBreadcrumbBuilders.ts.`,
      );
    }
    const presetProbe = prefix.startsWith("/processes/") ? "/processes" : prefix;
    if (!presetsSrc.includes(`"${presetProbe}"`) && !presetsSrc.includes(`'${presetProbe}'`)) {
      violations.push(
        `[route-parity] Route '${route}' (prefix '${presetProbe}') missing from shellPresets.ts.`,
      );
    }
  }

  const spaceChildren = parseRoutePathsFromFile(spaceTreePath)
    .filter((p) => p !== "/" && !p.startsWith("/spaces/"))
    .map((p) => p.replace(/^\//, "").split("/$")[0]);
  const resolveModuleBlock = presetsSrc.split("export function resolveModuleFromPathname")[1] ?? "";
  const switchBlock = resolveModuleBlock.split("export function resolveEightMenuKeyFromModule")[0] ?? "";
  for (const section of spaceChildren) {
    if (!switchBlock.includes(`case "${section}":`) && !switchBlock.includes(`case '${section}':`)) {
      violations.push(
        `[route-parity] Space section '${section}' missing from resolveModuleFromPathname in shellPresets.ts.`,
      );
    }
  }
}

export function checkUiDsInvariants({
  repoRoot = DEFAULT_REPO_ROOT,
  ratchetPath = path.join(repoRoot, DEFAULT_RATCHET_REL),
  skipRouteParity = false,
} = {}) {
  const ceilings = readRatchet(ratchetPath);
  const violations = [];
  const counts = {
    textWhite: {},
    rgba: {},
    orciaPageHeader: {},
    orciaBentoCard: {},
    legacyRouteDetours: {},
  };

  const files = PRODUCTION_UI_ROOTS.flatMap((rel) => walkUiFiles(path.join(repoRoot, rel))).sort(
    (a, b) => a.localeCompare(b),
  );

  for (const absPath of files) {
    const rel = toPosix(path.relative(repoRoot, absPath));
    const lines = fs.readFileSync(absPath, "utf8").split(/\r?\n/);

    lines.forEach((line, idx) => {
      const lineNo = idx + 1;
      if (LUCIDE_IMPORT_RE.test(line)) {
        violations.push(`[zero-tolerance:lucide-react] ${rel}:${lineNo} imports lucide-react.`);
      }
      if (isCommentLine(line)) return;

      for (const m of line.matchAll(TAILWIND_PALETTE_RE)) {
        violations.push(`[zero-tolerance:tailwind-palette] ${rel}:${lineNo} uses '${m[0]}'.`);
      }
      for (const m of line.matchAll(RAW_HEX_RE)) {
        violations.push(`[zero-tolerance:raw-hex] ${rel}:${lineNo} uses raw hex '${m[0]}'.`);
      }

      const tw = countPattern(line, TEXT_WHITE_RE);
      if (tw > 0) counts.textWhite[rel] = (counts.textWhite[rel] ?? 0) + tw;
      const rg = countPattern(line, RGBA_RE);
      if (rg > 0) counts.rgba[rel] = (counts.rgba[rel] ?? 0) + rg;
      const ph = countPattern(line, PAGE_HEADER_RE);
      if (ph > 0) counts.orciaPageHeader[rel] = (counts.orciaPageHeader[rel] ?? 0) + ph;
      const bc = countPattern(line, BENTO_CARD_RE);
      if (bc > 0) counts.orciaBentoCard[rel] = (counts.orciaBentoCard[rel] ?? 0) + bc;

      const detourCount = countPattern(line, ROUTE_DETOUR_RE);
      if (detourCount > 0) {
        const prevLine = idx > 0 ? lines[idx - 1] : "";
        const context = `${prevLine}\n${line}`;
        if (VALID_TODO_TICKET_RE.test(context)) {
          return;
        }
        if (BARE_TODO_RE.test(context)) {
          violations.push(
            `[route-detour] ${rel}:${lineNo} has a bare TODO without ticket ID (expected TODO(<story-id>)).`,
          );
          return;
        }
        counts.legacyRouteDetours[rel] = (counts.legacyRouteDetours[rel] ?? 0) + detourCount;
      }
    });
  }

  checkRatchetMetric("textWhite", counts.textWhite, ceilings.textWhite, violations);
  checkRatchetMetric("rgba", counts.rgba, ceilings.rgba, violations);
  checkRatchetMetric("orciaPageHeader", counts.orciaPageHeader, ceilings.orciaPageHeader, violations);
  checkRatchetMetric("orciaBentoCard", counts.orciaBentoCard, ceilings.orciaBentoCard, violations);
  checkRatchetMetric(
    "legacyRouteDetours",
    counts.legacyRouteDetours,
    ceilings.legacyRouteDetours,
    violations,
  );

  if (!skipRouteParity) {
    checkRouteParity(repoRoot, violations);
  }

  return {
    passed: violations.length === 0,
    filesScanned: files.length,
    counts,
    violations,
  };
}

function isMain() {
  return process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
}

if (isMain()) {
  const result = checkUiDsInvariants();
  if (!result.passed) {
    console.error(`[check_ui_ds_invariants] FAIL (${result.violations.length} violation(s)):`);
    for (const v of result.violations) {
      console.error(`  - ${v}`);
    }
    process.exit(1);
  }
  console.log(`[check_ui_ds_invariants] OK (${result.filesScanned} production UI files checked).`);
}
