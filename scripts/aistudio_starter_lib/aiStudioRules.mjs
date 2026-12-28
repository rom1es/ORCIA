/**
 * AI Studio rules contract and deterministic SHA-256 sync manifest builders.
 */

import { execFileSync } from "node:child_process";
import crypto from "node:crypto";

export const SYNC_MANIFEST_REL_PATH = "src/design-system/.sync-manifest.json";
export const AI_STUDIO_RULES_REL_PATH = "AI_STUDIO_RULES.md";
export const SYNC_MANIFEST_SCHEMA_VERSION = 1;

export function computeSha256(content) {
  return crypto.createHash("sha256").update(content).digest("hex");
}

export function resolveOrciaCommit(repoRoot) {
  try {
    return execFileSync("git", ["rev-parse", "HEAD"], {
      cwd: repoRoot,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch {
    return "unknown";
  }
}

export function buildSyncManifest(outputEntries, orciaCommit) {
  const files = {};
  const sortedKeys = [...outputEntries.keys()]
    .filter((rel) => rel !== SYNC_MANIFEST_REL_PATH)
    .sort((a, b) => a.localeCompare(b));

  for (const rel of sortedKeys) {
    files[rel] = computeSha256(outputEntries.get(rel));
  }

  const manifest = {
    schemaVersion: SYNC_MANIFEST_SCHEMA_VERSION,
    orciaCommit,
    sourcePackage: "@orcia/ui",
    generatedBy: "scripts/export_aistudio_starter.mjs",
    files,
  };

  return `${JSON.stringify(manifest, null, 2)}\n`;
}

export function buildAiStudioRulesMd() {
  return `# ORCIA Design System Rules for Google AI Studio

This repository mirrors ORCIA's production design system from \`packages/ui\` as the single source of truth. Follow these rules on every prompt and edit.

## 1. Read-Only Synced Artifacts

Do **not** edit, rename, delete, or add files inside these synced paths:

- \`src/design-system/\` (all primitives, icons, hooks, styles, and \`.sync-manifest.json\`)
- \`DESIGN.md\`
- \`AI_STUDIO_RULES.md\`

Any change inside \`src/design-system/\` will be flagged by \`scripts/check_ds_drift.mjs\` and overwritten on the next \`--ds-only\` sync from ORCIA.

## 2. Where to Put New Proposals

When prototyping a new component, missing icon, or layout experiment that does not exist in \`./design-system\`:

- Place experimental primitives in \`src/proposals/primitives/\`.
- Place experimental icons in \`src/proposals/icons/\`.
- Keep prototypes clearly named and self-contained so engineers can review and promote them into \`packages/ui/src/\` inside ORCIA.
- After promotion and merge into ORCIA \`main\`, remove the promoted file from \`src/proposals/\` during the next sync.

## 3. Non-Negotiable Visual & Accessibility Rules

1. **Reuse \`./design-system\` first.** Import buttons, headers, tabs, dialogs, drawers, inputs, badges, banners, and toasts from \`./design-system\`. Never import \`@radix-ui/*\` directly in prototype screens.
2. **Zero raw hex colors outside \`orcia-tokens.css\`.** Use semantic tokens (\`var(--color-*)\`, \`var(--radius-*)\`, \`var(--shadow-*)\`, \`var(--font-*)\`) and \`.orcia-ds-*\` utility classes everywhere else.
3. **Preserve light and dark themes.** Support \`data-theme="light"\` and \`data-theme="dark"\` without hardcoded light-only backgrounds.
4. **Reserve \`--color-human-led-violet\` exclusively for \`HumanLedAnchorCard\`.** Do not apply violet to autonomous badges, buttons, headers, or charts.
5. **Zero raw Unicode emojis.** Use monochrome wireframe SVG glyphs through \`<OrciaIcon name="..." size={16} />\`.
6. **Respect RGAA 4.1 basics.** Keep semantic headings, labeled controls, keyboard focus states, Escape/unsaved-change modal handling (\`RgaaModalDialog\`), and anti-password-manager defaults outside login forms.
7. **Zero backend dependencies in UI primitives.** Do not introduce routers, state stores, API clients, or unapproved icon libraries inside \`src/design-system/\` or \`src/proposals/\`.

## 4. Drift Verification (Run from the ORCIA Repository)

Verify this mirror stays clean against ORCIA:

\`\`\`bash
node scripts/check_ds_drift.mjs --ds-dir ../ORCIA-DS
node scripts/check_ds_drift.mjs --ds-dir ../ORCIA-DS --strict-proposals
\`\`\`

If drift is reported, do not patch \`src/design-system/\` manually. Re-sync from ORCIA:

\`\`\`bash
node scripts/export_aistudio_starter.mjs --ds-only --out ../ORCIA-DS
\`\`\`
`;
}
