import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { checkUiDsInvariants } from "../check_ui_ds_invariants.mjs";

function makeTempRepo(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "orcia-ui-ds-inv-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  fs.mkdirSync(path.join(dir, "packages/ui/src/primitives"), { recursive: true });
  fs.mkdirSync(path.join(dir, "apps/web/src/routes"), { recursive: true });
  fs.mkdirSync(path.join(dir, "apps/web/src/components"), { recursive: true });
  fs.mkdirSync(path.join(dir, "scripts"), { recursive: true });

  fs.writeFileSync(
    path.join(dir, "scripts/ui_ds_ratchet.json"),
    JSON.stringify({
      schemaVersion: 1,
      ceilings: {
        textWhite: {},
        rgba: {},
        orciaPageHeader: {},
        orciaBentoCard: {},
        legacyRouteDetours: {},
      },
    }),
    "utf8",
  );
  return dir;
}

function writeMinimalRouting(dir, { allowlist = '["/login", "/bootstrap", "/showcase", "/wizards"]', includeGlossary = true, includeSpaceSection = true } = {}) {
  fs.writeFileSync(
    path.join(dir, "apps/web/src/routes/__root.tsx"),
    `export const LEGACY_PADDED_ROUTE_ALLOWLIST = ${allowlist} as const;\nexport function isIntegratedLayoutRoute(pathname: string) { return true; }\n`,
    "utf8",
  );
  fs.writeFileSync(
    path.join(dir, "apps/web/src/router.tsx"),
    `import { Route as indexRoute } from "./routes/index";\nimport { Route as glossaryRoute } from "./routes/glossary";\nexport const routeTree = [];\n`,
    "utf8",
  );
  fs.writeFileSync(path.join(dir, "apps/web/src/routes/index.tsx"), `path: "/"\n`, "utf8");
  fs.writeFileSync(path.join(dir, "apps/web/src/routes/glossary.tsx"), `path: "/glossary"\n`, "utf8");
  fs.writeFileSync(
    path.join(dir, "apps/web/src/routes/SpaceRoutesTree.tsx"),
    `path: "/spaces/$workspaceId"\npath: "/"\npath: "/assistant"\n`,
    "utf8",
  );
  fs.writeFileSync(
    path.join(dir, "apps/web/src/components/shellBreadcrumbBuilders.ts"),
    `if (pathname === "/") return [];\n${includeGlossary ? 'if (pathname.startsWith("/glossary")) return [];\n' : ""}`,
    "utf8",
  );
  fs.writeFileSync(
    path.join(dir, "apps/web/src/components/shellPresets.ts"),
    `export function resolveModuleFromPathname(pathname: string | null) {\n${includeSpaceSection ? '  case "assistant": return "inbox";\n' : ""}  if (pathname === "/") return "cockpit";\n${includeGlossary ? '  if (pathname.startsWith("/glossary")) return "ontology";\n' : ""}}\nexport function resolveEightMenuKeyFromModule() { return null; }\n`,
    "utf8",
  );
}

test("repository passes all UI/DS invariants and route parity", () => {
  const result = checkUiDsInvariants();
  assert.equal(result.passed, true, `Unexpected violations:\n${result.violations.join("\n")}`);
  assert.ok(result.filesScanned > 50);
});

test("rejects raw Tailwind palette, raw hex, and lucide-react imports", (t) => {
  const dir = makeTempRepo(t);
  fs.writeFileSync(
    path.join(dir, "packages/ui/src/primitives/Bad.tsx"),
    `import { Check } from "lucide-react";\nexport const Bad = () => <div className="bg-blue-500" style={{ color: "#ff0000" }}><Check /></div>;\n`,
    "utf8",
  );
  const res = checkUiDsInvariants({ repoRoot: dir, skipRouteParity: true });
  assert.equal(res.passed, false);
  assert.ok(res.violations.some((v) => v.includes("lucide-react")));
  assert.ok(res.violations.some((v) => v.includes("tailwind-palette")));
  assert.ok(res.violations.some((v) => v.includes("raw-hex")));
});

test("ignores styles, generated, and __tests__ directories", (t) => {
  const dir = makeTempRepo(t);
  for (const sub of ["packages/ui/src/styles", "apps/web/src/generated", "apps/web/src/__tests__"]) {
    fs.mkdirSync(path.join(dir, sub), { recursive: true });
    fs.writeFileSync(
      path.join(dir, sub, "Fixture.tsx"),
      `const c = "#123456"; const cls = "bg-red-500 text-white"; const fn = "rgba(0,0,0,0.5)";\n`,
      "utf8",
    );
  }
  const res = checkUiDsInvariants({ repoRoot: dir, skipRouteParity: true });
  assert.equal(res.passed, true, res.violations.join("\n"));
});

test("enforces non-increasing per-file ratchet ceilings", (t) => {
  const dir = makeTempRepo(t);
  fs.writeFileSync(
    path.join(dir, "apps/web/src/components/Sample.tsx"),
    `export const S = () => <div className="orcia-bento-card text-white" style={{ background: "rgba(0,0,0,0.2)" }}><OrciaPageHeader /></div>;\n`,
    "utf8",
  );
  const res = checkUiDsInvariants({ repoRoot: dir, skipRouteParity: true });
  assert.equal(res.passed, false);
  assert.ok(res.violations.some((v) => v.includes("ratchet:textWhite")));
  assert.ok(res.violations.some((v) => v.includes("ratchet:rgba")));
  assert.ok(res.violations.some((v) => v.includes("ratchet:orciaPageHeader")));
  assert.ok(res.violations.some((v) => v.includes("ratchet:orciaBentoCard")));
});

test("forbids unannotated temporary route detours and bare TODO, allows TODO(<story-id>)", (t) => {
  const dir = makeTempRepo(t);
  fs.writeFileSync(
    path.join(dir, "apps/web/src/components/DetourBad.tsx"),
    `export const a = "/organization?tab=glossary";\nexport const b = section === "process-studio" ? "processes" : section;\n`,
    "utf8",
  );
  const bad = checkUiDsInvariants({ repoRoot: dir, skipRouteParity: true });
  assert.equal(bad.passed, false);
  assert.ok(bad.violations.some((v) => v.includes("ratchet:legacyRouteDetours")));

  fs.writeFileSync(
    path.join(dir, "apps/web/src/components/DetourBad.tsx"),
    `// TODO remove later\nexport const a = "/organization?tab=glossary";\n`,
    "utf8",
  );
  const bareTodo = checkUiDsInvariants({ repoRoot: dir, skipRouteParity: true });
  assert.equal(bareTodo.passed, false);
  assert.ok(bareTodo.violations.some((v) => v.includes("bare TODO")));

  fs.writeFileSync(
    path.join(dir, "apps/web/src/components/DetourBad.tsx"),
    `// TODO(S6) remove after migration\nexport const a = "/organization?tab=glossary";\n`,
    "utf8",
  );
  const annotated = checkUiDsInvariants({ repoRoot: dir, skipRouteParity: true });
  assert.equal(annotated.passed, true, annotated.violations.join("\n"));
});

test("enforces route parity and forbids allowlisting / or /spaces/$workspaceId", (t) => {
  const dir = makeTempRepo(t);
  writeMinimalRouting(dir);
  assert.equal(checkUiDsInvariants({ repoRoot: dir }).passed, true);

  writeMinimalRouting(dir, { allowlist: '["/login", "/"]' });
  const rootBlocked = checkUiDsInvariants({ repoRoot: dir });
  assert.equal(rootBlocked.passed, false);
  assert.ok(rootBlocked.violations.some((v) => v.includes("must not appear in LEGACY_PADDED_ROUTE_ALLOWLIST")));

  writeMinimalRouting(dir, { includeGlossary: false });
  const missingGlossary = checkUiDsInvariants({ repoRoot: dir });
  assert.equal(missingGlossary.passed, false);
  assert.ok(missingGlossary.violations.some((v) => v.includes("/glossary")));

  writeMinimalRouting(dir, { includeSpaceSection: false });
  const missingSection = checkUiDsInvariants({ repoRoot: dir });
  assert.equal(missingSection.passed, false);
  assert.ok(missingSection.violations.some((v) => v.includes("assistant")));
});
