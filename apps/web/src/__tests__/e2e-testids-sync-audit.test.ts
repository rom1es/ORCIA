import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const REPO_ROOT = path.resolve(__dirname, "../../../..");
const E2E_DIR = path.join(REPO_ROOT, "apps/web/e2e");
const WEB_SRC_DIR = path.join(REPO_ROOT, "apps/web/src");
const UI_SRC_DIR = path.join(REPO_ROOT, "packages/ui/src");

function collectFiles(dir: string, extensions: readonly string[], skipDirs: ReadonlySet<string>): string[] {
  if (!fs.existsSync(dir)) return [];
  const results: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (skipDirs.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectFiles(full, extensions, skipDirs));
    } else if (
      entry.isFile() &&
      !entry.name.includes(".test.") &&
      extensions.some((ext) => entry.name.endsWith(ext))
    ) {
      results.push(full);
    }
  }
  return results;
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function collectStringUnionTypes(corpus: string): Map<string, string[]> {
  const unions = new Map<string, string[]>();
  const typeRegex = /\b(?:export\s+)?type\s+([A-Z][A-Za-z0-9_]*)\s*=\s*([^;]+);/g;
  let match: RegExpExecArray | null = typeRegex.exec(corpus);
  while (match !== null) {
    const name = match[1] ?? "";
    const rhs = match[2] ?? "";
    if (!rhs.includes('"') && !rhs.includes("'")) {
      match = typeRegex.exec(corpus);
      continue;
    }
    const literals: string[] = [];
    const litRegex = /["']([a-zA-Z0-9_-]+)["']/g;
    let litMatch: RegExpExecArray | null = litRegex.exec(rhs);
    while (litMatch !== null) {
      if (litMatch[1]) literals.push(litMatch[1]);
      litMatch = litRegex.exec(rhs);
    }
    if (literals.length > 0) {
      unions.set(name, literals);
    }
    match = typeRegex.exec(corpus);
  }
  return unions;
}

function extractJsxPropExpression(tagText: string, propName: string): string | null {
  const propRegex = new RegExp(`\\b${escapeRegExp(propName)}\\s*=\\s*\\{`);
  const match = propRegex.exec(tagText);
  if (!match) return null;
  let depth = 1;
  let i = match.index + match[0].length;
  const start = i;
  while (i < tagText.length && depth > 0) {
    const ch = tagText[i];
    if (ch === "{") depth += 1;
    else if (ch === "}") depth -= 1;
    i += 1;
  }
  return depth === 0 ? tagText.slice(start, i - 1) : null;
}

function extractLiteralTabKeys(snippet: string): string[] {
  const keys: string[] = [];
  const keyRegex = /\b(?:key|id)\s*:\s*["']([a-zA-Z0-9_-]+)["']/g;
  let match: RegExpExecArray | null = keyRegex.exec(snippet);
  while (match !== null) {
    if (match[1]) keys.push(match[1]);
    match = keyRegex.exec(snippet);
  }
  return keys;
}

function findIdentifierDeclarationSlice(ident: string, source: string): string {
  const declRegex = new RegExp(`\\b(?:const|let|function)\\s+${escapeRegExp(ident)}\\b`);
  const match = declRegex.exec(source);
  if (!match) return "";
  return source.slice(match.index, Math.min(source.length, match.index + 3000));
}

function resolveTabKeys(
  genericArg: string | undefined,
  tabsExpr: string | null,
  fileContent: string,
  fullCorpus: string,
  unionTypes: Map<string, string[]>,
): Set<string> {
  const keys = new Set<string>();

  if (genericArg) {
    const litRegex = /["']([a-zA-Z0-9_-]+)["']/g;
    let litMatch: RegExpExecArray | null = litRegex.exec(genericArg);
    while (litMatch !== null) {
      if (litMatch[1]) keys.add(litMatch[1]);
      litMatch = litRegex.exec(genericArg);
    }
    const typeIdentRegex = /\b([A-Z][A-Za-z0-9_]*)\b/g;
    let identMatch: RegExpExecArray | null = typeIdentRegex.exec(genericArg);
    while (identMatch !== null) {
      const unionLiterals = unionTypes.get(identMatch[1] ?? "");
      if (unionLiterals) {
        for (const lit of unionLiterals) keys.add(lit);
      }
      identMatch = typeIdentRegex.exec(genericArg);
    }
  }

  if (tabsExpr) {
    const trimmed = tabsExpr.trim();
    if (trimmed.startsWith("[")) {
      for (const k of extractLiteralTabKeys(trimmed)) keys.add(k);
    } else {
      const identMatch = /^([A-Za-z_][A-Za-z0-9_]*)/.exec(trimmed);
      if (identMatch?.[1]) {
        const ident = identMatch[1];
        const slice =
          findIdentifierDeclarationSlice(ident, fileContent) ||
          findIdentifierDeclarationSlice(ident, fullCorpus);
        if (slice) {
          for (const k of extractLiteralTabKeys(slice)) keys.add(k);
        }
      }
    }
  }

  return keys;
}

function addPrefixedTabTestIds(target: Set<string>, prefix: string, keys: Iterable<string>): void {
  for (const key of keys) {
    target.add(`${prefix}-${key}`);
    target.add(`${prefix}-badge-${key}`);
  }
}

function extractSynthesizedTestIds(fileContents: readonly string[], fullCorpus: string): Set<string> {
  const synthesized = new Set<string>();
  const unionTypes = collectStringUnionTypes(fullCorpus);

  const pageHeaderRegex = /<Orcia(?:Integrated)?PageHeader\b([\s\S]*?)\/>/g;
  const tabStripRegex = /<OrciaTabStrip(?:<([^>=]+)>)?([\s\S]*?)\/>/g;
  const anyTabPrefixTagRegex = /<[A-Z][A-Za-z0-9_]*(?:<[^>]+>)?([\s\S]*?\btabTestIdPrefix\s*=\s*["'][^"']+["'][\s\S]*?)(?:\/>|>)/g;

  for (const content of fileContents) {
    pageHeaderRegex.lastIndex = 0;
    let phMatch: RegExpExecArray | null = pageHeaderRegex.exec(content);
    while (phMatch !== null) {
      const attrs = phMatch[1] ?? "";
      const idMatch = /\btestId\s*=\s*["']([^"']+)["']/.exec(attrs);
      if (idMatch?.[1]) {
        const base = idMatch[1];
        synthesized.add(base);
        synthesized.add(`${base}-title`);
        synthesized.add(`${base}-subtitle`);
      }
      const prefixMatch = /\btabTestIdPrefix\s*=\s*["']([^"']+)["']/.exec(attrs);
      if (prefixMatch?.[1]) {
        const tabsExpr = extractJsxPropExpression(attrs, "tabs");
        const keys = resolveTabKeys(undefined, tabsExpr, content, fullCorpus, unionTypes);
        addPrefixedTabTestIds(synthesized, prefixMatch[1], keys);
      }
      phMatch = pageHeaderRegex.exec(content);
    }

    tabStripRegex.lastIndex = 0;
    let tsMatch: RegExpExecArray | null = tabStripRegex.exec(content);
    while (tsMatch !== null) {
      const genericArg = tsMatch[1];
      const attrs = tsMatch[2] ?? "";
      const idMatch = /\btestId\s*=\s*["']([^"']+)["']/.exec(attrs);
      if (idMatch?.[1]) {
        const base = idMatch[1];
        synthesized.add(base);
        synthesized.add(`${base}-row`);
        synthesized.add(`${base}-trailing`);
      }
      const prefixMatch = /\b(?:tabTestIdPrefix|testIdPrefix)\s*=\s*["']([^"']+)["']/.exec(attrs);
      const prefix = prefixMatch?.[1] ?? "orcia-tab-strip";
      const tabsExpr = extractJsxPropExpression(attrs, "tabs");
      const keys = resolveTabKeys(genericArg, tabsExpr, content, fullCorpus, unionTypes);
      addPrefixedTabTestIds(synthesized, prefix, keys);
      tsMatch = tabStripRegex.exec(content);
    }

    anyTabPrefixTagRegex.lastIndex = 0;
    let anyMatch: RegExpExecArray | null = anyTabPrefixTagRegex.exec(content);
    while (anyMatch !== null) {
      const attrs = anyMatch[1] ?? "";
      const prefixMatch = /\btabTestIdPrefix\s*=\s*["']([^"']+)["']/.exec(attrs);
      if (prefixMatch?.[1]) {
        const tabsExpr = extractJsxPropExpression(attrs, "tabs");
        const keys = resolveTabKeys(undefined, tabsExpr, content, fullCorpus, unionTypes);
        addPrefixedTabTestIds(synthesized, prefixMatch[1], keys);
      }
      anyMatch = anyTabPrefixTagRegex.exec(content);
    }
  }

  return synthesized;
}

function loadUiSources(): { fileContents: string[]; uiCorpus: string; synthesizedTestIds: Set<string> } {
  const uiFiles = [
    ...collectFiles(WEB_SRC_DIR, [".ts", ".tsx"], new Set(["node_modules", "__tests__", "generated", "dist"])),
    ...collectFiles(UI_SRC_DIR, [".ts", ".tsx"], new Set(["node_modules", "__tests__", "generated", "dist"])),
  ];
  const fileContents = uiFiles.map((f) => fs.readFileSync(f, "utf8"));
  const uiCorpus = fileContents.join("\n");
  const synthesizedTestIds = extractSynthesizedTestIds(fileContents, uiCorpus);
  return { fileContents, uiCorpus, synthesizedTestIds };
}

describe("Anti-False-Positive Lock 1 — 100% E2E data-testid Selectors Synced With UI Sources", () => {
  it("synthesizes literal OrciaTabStrip dynamic testids strictly without wildcard false positives", () => {
    const { synthesizedTestIds } = loadUiSources();

    expect(synthesizedTestIds.has("space-glossary-tab-l4")).toBe(true);
    expect(synthesizedTestIds.has("space-glossary-tab-cascade")).toBe(true);
    expect(synthesizedTestIds.has("space-glossary-tab-dna")).toBe(true);
    expect(synthesizedTestIds.has("space-reviews-tab-pending")).toBe(true);
    expect(synthesizedTestIds.has("workspace-packs-tab-active")).toBe(true);
    expect(synthesizedTestIds.has("space-glossary-tab-does-not-exist")).toBe(false);
  });

  it("verifies every getByTestId(...) and [data-testid=...] selector in apps/web/e2e/ resolves to UI source code", () => {
    const { uiCorpus, synthesizedTestIds } = loadUiSources();

    const dynamicMatchers: RegExp[] = [];
    const tplRegex = /(?:data-testid|testId|dataTestId|testIdPrefix)\s*[=:]\s*\{?`([^`]+)`\}?/g;
    let tplMatch: RegExpExecArray | null = tplRegex.exec(uiCorpus);
    while (tplMatch !== null) {
      const rawTpl = tplMatch[1] ?? "";
      const parts = rawTpl.split(/\$\{[^}]+\}/g).map(escapeRegExp);
      dynamicMatchers.push(new RegExp(`^${parts.join(".*")}$`));
      tplMatch = tplRegex.exec(uiCorpus);
    }

    const prefixTplRegex = /`([a-z0-9-]+-\$\{[^`]+)`/g;
    let prefixMatch: RegExpExecArray | null = prefixTplRegex.exec(uiCorpus);
    while (prefixMatch !== null) {
      const rawTpl = prefixMatch[1] ?? "";
      const parts = rawTpl.split(/\$\{[^}]+\}/g).map(escapeRegExp);
      dynamicMatchers.push(new RegExp(`^${parts.join(".*")}$`));
      prefixMatch = prefixTplRegex.exec(uiCorpus);
    }

    const suffixTplRegex = /`(\$\{[^}]+\}-[a-z0-9-]+)`/g;
    let suffixMatch: RegExpExecArray | null = suffixTplRegex.exec(uiCorpus);
    while (suffixMatch !== null) {
      const rawTpl = suffixMatch[1] ?? "";
      const parts = rawTpl.split(/\$\{[^}]+\}/g).map(escapeRegExp);
      dynamicMatchers.push(new RegExp(`^${parts.join(".*")}$`));
      suffixMatch = suffixTplRegex.exec(uiCorpus);
    }

    const e2eFiles = collectFiles(E2E_DIR, [".ts"], new Set(["node_modules"]));
    expect(e2eFiles.length).toBeGreaterThanOrEqual(24);

    const missingSelectors: string[] = [];
    const getByTestIdRegex = /getByTestId\(\s*["']([^"']+)["']\s*\)/g;
    const attrSelectorRegex = /\[data-testid=["']([^"']+)["']\]/g;

    for (const filePath of e2eFiles) {
      const content = fs.readFileSync(filePath, "utf8");
      const rel = path.relative(REPO_ROOT, filePath);

      for (const regex of [getByTestIdRegex, attrSelectorRegex]) {
        regex.lastIndex = 0;
        let match: RegExpExecArray | null = regex.exec(content);
        while (match !== null) {
          const testId = match[1] ?? "";
          const foundExact = uiCorpus.includes(testId) || synthesizedTestIds.has(testId);
          const foundDynamic = dynamicMatchers.some((rx) => rx.test(testId));
          if (!foundExact && !foundDynamic) {
            missingSelectors.push(`${rel} -> ${testId}`);
          }
          match = regex.exec(content);
        }
      }
    }

    expect(missingSelectors).toEqual([]);
  });
});
