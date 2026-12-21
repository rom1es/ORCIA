import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const EXPORTER = path.join(REPO_ROOT, "scripts", "export_aistudio_starter.mjs");
const DRIFT_CHECKER = path.join(REPO_ROOT, "scripts", "check_ds_drift.mjs");
const MANIFEST_REL = "src/design-system/.sync-manifest.json";
const RULES_REL = "AI_STUDIO_RULES.md";

function sha256(content) {
  return crypto.createHash("sha256").update(content).digest("hex");
}

function makeTempDir(t, prefix = "orcia-ds-drift-") {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function runNode(script, args) {
  return spawnSync(process.execPath, [script, ...args], {
    cwd: REPO_ROOT,
    encoding: "utf8",
  });
}

function exportCleanMirror(dir) {
  const result = runNode(EXPORTER, ["--ds-only", "--out", dir]);
  assert.equal(result.status, 0, `export failed:\n${result.stdout}\n${result.stderr}`);
}

function readManifest(dir) {
  return JSON.parse(fs.readFileSync(path.join(dir, MANIFEST_REL), "utf8"));
}

function writeManifest(dir, manifest) {
  fs.writeFileSync(path.join(dir, MANIFEST_REL), `${JSON.stringify(manifest, null, 2)}\n`, "utf8");
}

function checkDriftJson(dir, extraArgs = []) {
  const result = runNode(DRIFT_CHECKER, ["--ds-dir", dir, "--json", ...extraArgs]);
  assert.ok(result.stdout.trim().length > 0, `expected JSON stdout; stderr=${result.stderr}`);
  return { status: result.status, body: JSON.parse(result.stdout) };
}

test("dry-run writes nothing and lists rules plus manifest", (t) => {
  const dir = makeTempDir(t);
  const result = runNode(EXPORTER, ["--ds-only", "--dry-run", "--out", dir]);
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(fs.readdirSync(dir), []);
  assert.match(result.stdout, /AI_STUDIO_RULES\.md/);
  assert.match(result.stdout, /src\/design-system\/\.sync-manifest\.json/);
});

test("ds-only export writes deterministic manifest and English AI_STUDIO_RULES.md", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  const manifestPath = path.join(dir, MANIFEST_REL);
  const rulesPath = path.join(dir, RULES_REL);
  assert.ok(fs.existsSync(manifestPath));
  assert.ok(fs.existsSync(rulesPath));

  const firstManifestRaw = fs.readFileSync(manifestPath, "utf8");
  const manifest = JSON.parse(firstManifestRaw);
  const head = execFileSync("git", ["rev-parse", "HEAD"], { cwd: REPO_ROOT, encoding: "utf8" }).trim();

  assert.equal(manifest.schemaVersion, 1);
  assert.equal(manifest.orciaCommit, head);
  assert.equal(manifest.sourcePackage, "@orcia/ui");
  assert.equal(manifest.generatedBy, "scripts/export_aistudio_starter.mjs");
  assert.ok(!(MANIFEST_REL in manifest.files), "manifest must not hash itself");
  assert.ok(RULES_REL in manifest.files);
  assert.ok("DESIGN.md" in manifest.files);
  assert.ok("src/design-system/index.ts" in manifest.files);

  const keys = Object.keys(manifest.files);
  assert.deepEqual(keys, [...keys].sort((a, b) => a.localeCompare(b)));

  for (const [rel, expectedHash] of Object.entries(manifest.files)) {
    assert.equal(sha256(fs.readFileSync(path.join(dir, rel))), expectedHash, `hash mismatch for ${rel}`);
  }

  const rules = fs.readFileSync(rulesPath, "utf8");
  assert.match(rules, /src\/design-system\//);
  assert.match(rules, /src\/proposals\//);
  assert.match(rules, /check_ds_drift\.mjs/);
  assert.doesNotMatch(rules, /\b(les|des|avec|pour|dans|sans)\b/i);

  // Repeat export must be byte-identical (deterministic, no timestamps).
  exportCleanMirror(dir);
  assert.equal(fs.readFileSync(manifestPath, "utf8"), firstManifestRaw);
});

test("clean temp mirror exits 0 with CLEAN JSON report", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  const { status, body } = checkDriftJson(dir);
  assert.equal(status, 0);
  assert.equal(body.status, "CLEAN");
  assert.equal(body.manifestExists, true);
  assert.equal(body.manifestError, null);
  assert.deepEqual(body.tampered, []);
  assert.deepEqual(body.missing, []);
  assert.deepEqual(body.untracked, []);
  assert.deepEqual(body.stale, []);
  assert.deepEqual(body.pendingProposals, []);

  // Human-readable output also succeeds with CLEAN status.
  const human = runNode(DRIFT_CHECKER, ["--ds-dir", dir]);
  assert.equal(human.status, 0);
  assert.match(human.stdout, /CLEAN/);
});

test("tampered mirrored file exits 1 and reports tampered (not stale)", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  const targetRel = "src/design-system/primitives/StatusBadge.tsx";
  fs.appendFileSync(path.join(dir, targetRel), "\n// local edit in AI Studio\n", "utf8");

  const { status, body } = checkDriftJson(dir);
  assert.equal(status, 1);
  assert.equal(body.status, "DRIFT_DETECTED");
  assert.deepEqual(body.tampered, [targetRel]);
  assert.deepEqual(body.stale, []);
  assert.deepEqual(body.missing, []);
  assert.deepEqual(body.untracked, []);
});

test("missing and untracked files in src/design-system/ exit 1", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  const missingRel = "src/design-system/primitives/OrciaSpinner.tsx";
  const untrackedRel = "src/design-system/primitives/LocalHack.tsx";
  fs.unlinkSync(path.join(dir, missingRel));
  fs.writeFileSync(path.join(dir, untrackedRel), "export const x = 1;\n", "utf8");

  const { status, body } = checkDriftJson(dir);
  assert.equal(status, 1);
  assert.equal(body.status, "DRIFT_DETECTED");
  assert.deepEqual(body.missing, [missingRel]);
  assert.deepEqual(body.untracked, [untrackedRel]);
});

test("stale manifest entries (changed, added, removed in ORCIA) report stale", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  const manifest = readManifest(dir);

  // 1. Simulate changed source: disk matches manifest, ORCIA expected hash differs.
  const changedRel = "src/design-system/primitives/StatusBadge.tsx";
  const oldContent = `${fs.readFileSync(path.join(dir, changedRel), "utf8")}\n// old snapshot\n`;
  fs.writeFileSync(path.join(dir, changedRel), oldContent, "utf8");
  manifest.files[changedRel] = sha256(oldContent);

  // 2. Simulate newly added source file not yet present in manifest or mirror.
  const addedRel = "src/design-system/primitives/OrciaSpinner.tsx";
  delete manifest.files[addedRel];
  fs.unlinkSync(path.join(dir, addedRel));

  // 3. Simulate removed source file still present in manifest and mirror.
  const removedRel = "src/design-system/primitives/DeprecatedStub.tsx";
  const removedContent = "export const deprecated = true;\n";
  fs.writeFileSync(path.join(dir, removedRel), removedContent, "utf8");
  manifest.files[removedRel] = sha256(removedContent);

  writeManifest(dir, manifest);

  const { status, body } = checkDriftJson(dir);
  assert.equal(status, 1);
  assert.equal(body.status, "DRIFT_DETECTED");
  assert.deepEqual(body.tampered, []);
  assert.deepEqual(body.missing, []);
  assert.deepEqual(body.untracked, []);
  assert.deepEqual(body.stale, [addedRel, removedRel, changedRel].sort((a, b) => a.localeCompare(b)));
});

test("--strict-proposals fails when src/proposals/ has files; non-strict stays CLEAN", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  const proposalRel = "src/proposals/primitives/DraftChip.tsx";
  const proposalPath = path.join(dir, proposalRel);
  fs.mkdirSync(path.dirname(proposalPath), { recursive: true });
  fs.writeFileSync(proposalPath, "export const DraftChip = () => null;\n", "utf8");

  const nonStrict = checkDriftJson(dir);
  assert.equal(nonStrict.status, 0);
  assert.equal(nonStrict.body.status, "CLEAN");
  assert.deepEqual(nonStrict.body.pendingProposals, [proposalRel]);

  const strict = checkDriftJson(dir, ["--strict-proposals"]);
  assert.equal(strict.status, 1);
  assert.equal(strict.body.status, "DRIFT_DETECTED");
  assert.equal(strict.body.strictProposals, true);
  assert.deepEqual(strict.body.pendingProposals, [proposalRel]);
});

test("missing manifest fails; --write-manifest rebuilds it without masking tamper", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);

  fs.unlinkSync(path.join(dir, MANIFEST_REL));
  const missing = checkDriftJson(dir);
  assert.equal(missing.status, 1);
  assert.equal(missing.body.status, "DRIFT_DETECTED");
  assert.equal(missing.body.manifestExists, false);

  const rebuilt = checkDriftJson(dir, ["--write-manifest"]);
  assert.equal(rebuilt.status, 0);
  assert.equal(rebuilt.body.status, "CLEAN");
  assert.equal(rebuilt.body.manifestExists, true);

  // Tamper a file, then run --write-manifest: must still report tampered.
  const targetRel = "src/design-system/primitives/StatusBadge.tsx";
  fs.appendFileSync(path.join(dir, targetRel), "\n// tamper\n", "utf8");
  const afterTamper = checkDriftJson(dir, ["--write-manifest"]);
  assert.equal(afterTamper.status, 1);
  assert.equal(afterTamper.body.status, "DRIFT_DETECTED");
  assert.deepEqual(afterTamper.body.tampered, [targetRel]);
});

test("non-existent --ds-dir exits 1 with clear error", (t) => {
  const result = runNode(DRIFT_CHECKER, ["--ds-dir", path.join(makeTempDir(t), "missing")]);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /does not exist|not found/i);
});

test("invalid manifest key with path traversal is rejected", (t) => {
  const dir = makeTempDir(t);
  exportCleanMirror(dir);
  const manifest = readManifest(dir);
  manifest.files["../../etc/hosts"] = "deadbeef";
  writeManifest(dir, manifest);
  const { status, body } = checkDriftJson(dir);
  assert.equal(status, 1);
  assert.equal(body.status, "DRIFT_DETECTED");
  assert.match(body.manifestError, /Invalid sync manifest entry/);
});
