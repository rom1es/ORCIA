#!/usr/bin/env node
/**
 * Deterministic SHA-256 drift checker between ORCIA (@orcia/ui) and ORCIA-DS.
 *
 * Usage:
 *   node scripts/check_ds_drift.mjs --ds-dir <dir> [--strict-proposals] [--check-promoted-proposals] [--warn-sibling] [--write-manifest] [--json]
 */

import fs from "node:fs";
import path from "node:path";
import {
  SYNC_MANIFEST_REL_PATH,
  buildSyncManifest,
  computeSha256,
  resolveOrciaCommit,
} from "./aistudio_starter_lib/aiStudioRules.mjs";
import { writeFileIfChanged } from "./aistudio_starter_lib/fsHelpers.mjs";
import { REPO_ROOT, collectDsExportEntries } from "./export_aistudio_starter.mjs";

const USAGE =
  "Usage: node scripts/check_ds_drift.mjs [--ds-dir <dir>] [--strict-proposals] [--check-promoted-proposals] [--warn-sibling] [--write-manifest] [--json] [--help]";

function fail(message) {
  console.error(`[check_ds_drift] ERROR: ${message}`);
  process.exit(1);
}

function parseArgs(argv) {
  let dsDir = path.resolve(REPO_ROOT, "..", "ORCIA-DS");
  let strictProposals = false;
  let checkPromotedProposals = false;
  let warnSibling = false;
  let writeManifest = false;
  let json = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--help" || arg === "-h") {
      console.log(USAGE);
      process.exit(0);
    } else if (arg === "--strict-proposals") {
      strictProposals = true;
    } else if (arg === "--check-promoted-proposals") {
      checkPromotedProposals = true;
    } else if (arg === "--warn-sibling") {
      warnSibling = true;
    } else if (arg === "--write-manifest") {
      writeManifest = true;
    } else if (arg === "--json") {
      json = true;
    } else if (arg === "--ds-dir") {
      const next = argv[i + 1];
      if (!next || next.startsWith("-")) throw new Error("Missing directory argument for --ds-dir");
      dsDir = path.resolve(process.cwd(), next);
      i += 1;
    } else if (arg.startsWith("--ds-dir=")) {
      const val = arg.slice("--ds-dir=".length);
      if (!val) throw new Error("Missing directory argument for --ds-dir=");
      dsDir = path.resolve(process.cwd(), val);
    } else {
      throw new Error(`Unknown CLI flag: ${arg}`);
    }
  }

  return { dsDir, strictProposals, checkPromotedProposals, warnSibling, writeManifest, json };
}

function listFilesRecursive(rootDir, baseDir = rootDir) {
  if (!fs.existsSync(baseDir) || !fs.statSync(baseDir).isDirectory()) return [];
  const results = [];
  for (const entry of fs.readdirSync(baseDir, { withFileTypes: true })) {
    const full = path.join(baseDir, entry.name);
    if (entry.isDirectory()) {
      results.push(...listFilesRecursive(rootDir, full));
    } else if (entry.isFile()) {
      results.push(path.relative(rootDir, full).split(path.sep).join("/"));
    }
  }
  return results.sort((a, b) => a.localeCompare(b));
}

function isSafeManifestKey(dsDir, key) {
  if (!key || key.startsWith("/") || key.includes("\\")) return false;
  if (key.split("/").includes("..")) return false;
  const resolved = path.resolve(dsDir, key);
  const rootPrefix = `${path.resolve(dsDir)}${path.sep}`;
  return resolved.startsWith(rootPrefix);
}

function readManifest(manifestPath, dsDir) {
  if (!fs.existsSync(manifestPath)) {
    return { exists: false, data: null, error: `Missing sync manifest: ${manifestPath}` };
  }
  try {
    const parsed = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
    if (
      !parsed ||
      typeof parsed !== "object" ||
      parsed.schemaVersion !== 1 ||
      !parsed.files ||
      typeof parsed.files !== "object" ||
      Array.isArray(parsed.files)
    ) {
      return { exists: true, data: null, error: "Invalid sync manifest schema (expected schemaVersion 1 and files map)" };
    }
    for (const [key, val] of Object.entries(parsed.files)) {
      if (typeof val !== "string" || !isSafeManifestKey(dsDir, key)) {
        return { exists: true, data: null, error: `Invalid sync manifest entry: ${key}` };
      }
    }
    return { exists: true, data: parsed, error: null };
  } catch (err) {
    return { exists: true, data: null, error: `Failed to parse sync manifest: ${err instanceof Error ? err.message : String(err)}` };
  }
}

function findPromotedProposals(pendingProposals, expectedEntries) {
  const promoted = [];
  const expectedBasenames = new Map();
  for (const rel of expectedEntries.keys()) {
    if (!rel.startsWith("src/design-system/")) continue;
    const base = path.posix.basename(rel);
    if (!expectedBasenames.has(base)) expectedBasenames.set(base, []);
    expectedBasenames.get(base).push(rel);
  }
  for (const proposalRel of pendingProposals) {
    const mirrorRel = proposalRel.replace(/^src\/proposals\//, "src/design-system/");
    if (expectedEntries.has(mirrorRel)) {
      promoted.push({ proposal: proposalRel, mirror: mirrorRel });
      continue;
    }
    const base = path.posix.basename(proposalRel);
    const matches = expectedBasenames.get(base);
    if (
      matches &&
      matches.length > 0 &&
      !new Set(["index.ts", "index.tsx", "types.ts", "README.md"]).has(base)
    ) {
      promoted.push({ proposal: proposalRel, mirror: matches[0] });
    }
  }
  return promoted;
}

function evaluateDrift({ dsDir, strictProposals, checkPromotedProposals, warnSibling, writeManifest }) {
  if (!fs.existsSync(dsDir) || !fs.statSync(dsDir).isDirectory()) {
    if (warnSibling) {
      return {
        status: "SKIPPED",
        dsDir,
        dsDirExists: false,
        manifestPath: path.join(dsDir, SYNC_MANIFEST_REL_PATH),
        manifestExists: false,
        manifestCommit: null,
        orciaCommit: resolveOrciaCommit(REPO_ROOT),
        strictProposals,
        checkPromotedProposals,
        warnSibling,
        tampered: [],
        missing: [],
        untracked: [],
        stale: [],
        pendingProposals: [],
        promotedProposals: [],
        manifestError: null,
      };
    }
    fail(`Target --ds-dir does not exist or is not a directory: ${dsDir}`);
  }

  const { outputEntries: expectedEntries } = collectDsExportEntries();
  const orciaCommit = resolveOrciaCommit(REPO_ROOT);
  const manifestPath = path.join(dsDir, SYNC_MANIFEST_REL_PATH);

  if (writeManifest && !warnSibling) {
    writeFileIfChanged(manifestPath, buildSyncManifest(expectedEntries, orciaCommit));
  }

  const manifestState = readManifest(manifestPath, dsDir);
  const manifestFiles = manifestState.data ? manifestState.data.files : null;
  const tampered = [];
  const missing = [];
  const untracked = [];
  const stale = [];

  const allKeys = new Set(expectedEntries.keys());
  if (manifestFiles) {
    for (const rel of Object.keys(manifestFiles)) allKeys.add(rel);
  }

  for (const rel of [...allKeys].sort((a, b) => a.localeCompare(b))) {
    const diskPath = path.join(dsDir, rel);
    const onDisk = fs.existsSync(diskPath) && fs.statSync(diskPath).isFile();
    const diskHash = onDisk ? computeSha256(fs.readFileSync(diskPath)) : null;
    const inExpected = expectedEntries.has(rel);
    const expectedHash = inExpected ? computeSha256(expectedEntries.get(rel)) : null;

    if (manifestFiles) {
      const inManifest = Object.prototype.hasOwnProperty.call(manifestFiles, rel);
      const manifestHash = inManifest ? manifestFiles[rel] : null;

      if (inManifest) {
        if (!onDisk) {
          missing.push(rel);
        } else if (diskHash !== manifestHash) {
          tampered.push(rel);
        }
      }

      if (inExpected && (!inManifest || expectedHash !== manifestHash)) {
        stale.push(rel);
      } else if (!inExpected && inManifest) {
        stale.push(rel);
      }
    } else if (!onDisk) {
      missing.push(rel);
    } else if (inExpected && diskHash !== expectedHash) {
      tampered.push(rel);
    }
  }

  const mirrorFiles = listFilesRecursive(dsDir, path.join(dsDir, "src", "design-system"));
  for (const rel of mirrorFiles) {
    if (rel === SYNC_MANIFEST_REL_PATH) continue;
    const tracked = manifestFiles
      ? Object.prototype.hasOwnProperty.call(manifestFiles, rel)
      : expectedEntries.has(rel);
    if (!tracked) untracked.push(rel);
  }

  const pendingProposals = listFilesRecursive(dsDir, path.join(dsDir, "src", "proposals"));
  const promotedProposals = findPromotedProposals(pendingProposals, expectedEntries);
  const effectiveStrictProposals = strictProposals || warnSibling;
  const effectiveCheckPromoted = checkPromotedProposals || warnSibling;
  const hasDrift =
    Boolean(manifestState.error) ||
    tampered.length > 0 ||
    missing.length > 0 ||
    untracked.length > 0 ||
    stale.length > 0 ||
    (effectiveStrictProposals && pendingProposals.length > 0) ||
    (effectiveCheckPromoted && promotedProposals.length > 0);

  return {
    status: hasDrift ? "DRIFT_DETECTED" : "CLEAN",
    dsDir,
    dsDirExists: true,
    manifestPath,
    manifestExists: manifestState.exists,
    manifestCommit: manifestState.data?.orciaCommit ?? null,
    orciaCommit,
    strictProposals: effectiveStrictProposals,
    checkPromotedProposals: effectiveCheckPromoted,
    warnSibling,
    tampered,
    missing,
    untracked,
    stale,
    pendingProposals,
    promotedProposals,
    manifestError: manifestState.error,
  };
}

function formatHumanReport(report) {
  const lines = [
    `Status: ${report.status}`,
    `Target: ${report.dsDir}`,
    `ORCIA HEAD: ${report.orciaCommit}`,
    `Manifest commit: ${report.manifestCommit ?? "missing"}`,
  ];

  const sections = [
    ["Manifest error", report.manifestError ? [report.manifestError] : []],
    ["Tampered files", report.tampered],
    ["Missing files", report.missing],
    ["Untracked files", report.untracked],
    ["Stale vs ORCIA", report.stale],
    ["Pending proposals", report.pendingProposals],
    [
      "Promoted proposals",
      (report.promotedProposals ?? []).map((p) => `${p.proposal} -> ${p.mirror}`),
    ],
  ];

  for (const [label, items] of sections) {
    if (items.length === 0) continue;
    lines.push(`${label} (${items.length}):`);
    for (const item of items) lines.push(`  - ${item}`);
  }

  if (report.status === "SKIPPED") {
    lines.push("Sibling ORCIA-DS checkout absent; skipping read-only drift warning.");
  } else if (report.status === "DRIFT_DETECTED") {
    lines.push(`Remediation: node scripts/export_aistudio_starter.mjs --ds-only --out ${report.dsDir}`);
  }
  return `${lines.join("\n")}\n`;
}

function main() {
  const options = parseArgs(process.argv.slice(2));
  const report = evaluateDrift(options);
  if (options.json) {
    process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
  } else {
    process.stdout.write(formatHumanReport(report));
  }
  if (options.warnSibling) {
    process.exit(0);
  }
  process.exit(report.status === "CLEAN" ? 0 : 1);
}

try {
  main();
} catch (err) {
  fail(err instanceof Error ? err.message : String(err));
}
