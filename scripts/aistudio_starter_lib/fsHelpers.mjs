/**
 * Filesystem, decoupling, and CSS flattening helpers for export_aistudio_starter.mjs.
 */

import fs from "node:fs";
import path from "node:path";

export function applyDecouplingTransform(relPath, content, fail) {
  if (relPath === "components/icons/iconRegistry.ts") {
    const headerAnchor =
      'import type { EightFixedMenuKey } from "../../primitives/FourZoneDirectionCShell";\n' +
      'import type { UiModuleKey, UiScopeLevel } from "../../shell/types";\n';
    if (!content.startsWith(headerAnchor)) {
      fail("Decoupling anchor mismatch at top of components/icons/iconRegistry.ts");
    }
    const tailAnchor = "\nexport const ORCIA_EIGHT_MENU_ICON_NAMES:";
    const tailIndex = content.indexOf(tailAnchor);
    if (tailIndex === -1) {
      fail("Decoupling anchor mismatch at ORCIA_EIGHT_MENU_ICON_NAMES in iconRegistry.ts");
    }
    return `${content.slice(headerAnchor.length, tailIndex).trimEnd()}\n`;
  }

  if (relPath === "components/icons/index.ts") {
    const linesToStrip = [
      "  ORCIA_EIGHT_MENU_ICON_NAMES,\n",
      "  ORCIA_MODULE_ICON_NAMES,\n",
      "  ORCIA_SCOPE_LEVEL_ICON_NAMES,\n",
    ];
    let updated = content;
    for (const line of linesToStrip) {
      if (!updated.includes(line)) {
        fail(`Decoupling anchor mismatch in components/icons/index.ts: missing ${line.trim()}`);
      }
      updated = updated.replace(line, "");
    }
    return updated;
  }

  if (relPath === "hooks/useResponsiveBreakpoint.ts") {
    const importAnchor =
      'import {\n' +
      '  resolveResponsiveBreakpoint,\n' +
      '  type ResponsiveBreakpointTier,\n' +
      '} from "../primitives/MobileCompanionView";\n';
    if (!content.includes(importAnchor)) {
      fail("Decoupling anchor mismatch in hooks/useResponsiveBreakpoint.ts");
    }
    const inlinedHelper =
      'export type ResponsiveBreakpointTier = "DESKTOP" | "LAPTOP" | "MOBILE";\n\n' +
      "export function resolveResponsiveBreakpoint(\n" +
      "  viewportWidthPx: number,\n" +
      "): ResponsiveBreakpointTier {\n" +
      '  if (viewportWidthPx >= 1280) return "DESKTOP";\n' +
      '  if (viewportWidthPx >= 768) return "LAPTOP";\n' +
      '  return "MOBILE";\n' +
      "}\n";
    return content.replace(importAnchor, inlinedHelper);
  }

  return content;
}

export function flattenCssEntry(entryAbsPath, stylesDir, expectedCount, fail) {
  const inlinedFiles = [];
  const stack = new Set();

  function inlineFile(absPath, isRoot) {
    const normalized = path.resolve(absPath);
    const normalizedStylesDir = `${stylesDir}${path.sep}`;
    if (!normalized.startsWith(normalizedStylesDir)) {
      fail(`CSS @import escapes packages/ui/src/styles/: ${absPath}`);
    }
    if (stack.has(normalized)) {
      fail(`Circular CSS @import detected at ${path.basename(normalized)}`);
    }
    if (!fs.existsSync(normalized)) {
      fail(`Missing CSS file: ${normalized}`);
    }

    stack.add(normalized);
    const fileName = path.basename(normalized);
    const content = fs.readFileSync(normalized, "utf8");
    const header = isRoot ? "" : `\n/* === ${fileName} === */\n`;

    const replaced = content.replace(/^\s*@import\s+["'](\.[^"']+)["'];\s*$/gm, (_m, relImport) => {
      const target = path.resolve(path.dirname(normalized), relImport);
      inlinedFiles.push(path.basename(target));
      return inlineFile(target, false);
    });

    stack.delete(normalized);
    return `${header}${replaced}`;
  }

  const flattened = `${inlineFile(entryAbsPath, true).trim()}\n`;

  if (/@import\b/.test(flattened)) {
    fail("Residual @import statement found in flattened orcia-tokens.css");
  }
  if (inlinedFiles.length < expectedCount) {
    fail(`Expected at least ${expectedCount} inlined CSS partials, got ${inlinedFiles.length}`);
  }

  return { css: flattened, inlinedFiles };
}

export function writeFileIfChanged(absPath, content) {
  fs.mkdirSync(path.dirname(absPath), { recursive: true });
  if (fs.existsSync(absPath) && fs.readFileSync(absPath, "utf8") === content) {
    return false;
  }
  fs.writeFileSync(absPath, content, "utf8");
  return true;
}

export function pruneStaleFiles(dirAbsPath, expectedAbsPaths) {
  if (!fs.existsSync(dirAbsPath)) return 0;
  let removed = 0;

  for (const entry of fs.readdirSync(dirAbsPath, { withFileTypes: true })) {
    const fullPath = path.join(dirAbsPath, entry.name);
    if (entry.isDirectory()) {
      removed += pruneStaleFiles(fullPath, expectedAbsPaths);
      if (fs.readdirSync(fullPath).length === 0) {
        fs.rmdirSync(fullPath);
      }
    } else if (entry.isFile() && !expectedAbsPaths.has(path.resolve(fullPath))) {
      fs.unlinkSync(fullPath);
      removed += 1;
    }
  }

  return removed;
}
