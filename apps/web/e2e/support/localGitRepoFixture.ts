import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import type { AddressInfo } from "node:net";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";
import { expect, type Page } from "@playwright/test";
import { apiPost } from "./typedApiRequest";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "../../../..");
const pythonBin = path.join(repoRoot, ".venv/bin/python");
const indexerScript = path.join(repoRoot, "infra/scripts/e2e/run_codegraph_indexer.py");
const FIXTURE_REPO_PATH = "/acme/orcia-fixture.git";

function formatPktLine(payload: string): string {
  const byteLen = Buffer.byteLength(payload, "utf8") + 4;
  return `${byteLen.toString(16).padStart(4, "0")}${payload}`;
}

function runGit(cwd: string, args: string[]): string {
  return execFileSync("git", args, {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
}

function writeFixtureFiles(repoDir: string): void {
  fs.mkdirSync(path.join(repoDir, "docs"), { recursive: true });
  fs.mkdirSync(path.join(repoDir, "src"), { recursive: true });

  fs.writeFileSync(
    path.join(repoDir, "README.md"),
    [
      "# ORCIA Fixture Billing Repository",
      "",
      "This deterministic fixture repository documents billing invoice calculation.",
      "The primary entrypoint is `compute_invoice`, which delegates tax calculation to `apply_tax`.",
      "",
      "## Billing Invoice Flow",
      "",
      "Use `compute_invoice(amount)` for billing invoice totals and `InvoiceCalculator` for batched runs.",
      "",
    ].join("\n"),
    "utf8",
  );

  fs.writeFileSync(
    path.join(repoDir, "docs", "architecture.md"),
    [
      "# Billing Architecture",
      "",
      "## Components",
      "",
      "- `compute_invoice`: calculates gross billing invoice total with tax.",
      "- `apply_tax`: applies standard VAT rate (20%) to billing invoice amounts.",
      "- `InvoiceCalculator`: helper class for deterministic billing invoice previews.",
      "",
    ].join("\n"),
    "utf8",
  );

  fs.writeFileSync(
    path.join(repoDir, "src", "billing.py"),
    [
      '"""Deterministic billing invoice calculation module for E2E fixture."""',
      "",
      "",
      "def compute_invoice(amount: float) -> float:",
      '    """Compute billing invoice total including tax."""',
      "    return apply_tax(amount)",
      "",
      "",
      "def apply_tax(val: float) -> float:",
      '    """Apply standard 20% VAT rate."""',
      "    return round(val * 1.2, 2)",
      "",
      "",
      "class InvoiceCalculator:",
      '    """Helper class for billing invoice previews."""',
      "",
      "    def calc(self, x: float) -> float:",
      "        return compute_invoice(x)",
      "",
    ].join("\n"),
    "utf8",
  );
}

export interface LocalGitRepoFixture {
  readonly baseUrl: string;
  readonly repoUrl: string;
  readonly headSha: string;
  readonly close: () => Promise<void>;
}

/**
 * Deterministic `$0` local Git repository served over Smart HTTP v1 (`127.0.0.1:0`)
 * supporting `git ls-remote` and `git clone --depth=1` in Playwright E2E (`INV-1`).
 */
export function startLocalGitRepoFixture(): Promise<LocalGitRepoFixture> {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "orcia-e2e-git-fixture-"));
  const repoDir = path.join(tmpDir, "repo");
  fs.mkdirSync(repoDir, { recursive: true });

  writeFixtureFiles(repoDir);
  runGit(repoDir, ["init"]);
  runGit(repoDir, ["checkout", "-B", "main"]);
  runGit(repoDir, ["config", "user.email", "e2e@orcia.local"]);
  runGit(repoDir, ["config", "user.name", "ORCIA E2E Fixture"]);
  runGit(repoDir, ["add", "."]);
  runGit(repoDir, ["commit", "-m", "feat: seed deterministic billing fixture"]);
  const headSha = runGit(repoDir, ["rev-parse", "HEAD"]);

  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const parsedUrl = new URL(req.url ?? "/", "http://127.0.0.1");
      if (
        req.method === "GET" &&
        parsedUrl.pathname === `${FIXTURE_REPO_PATH}/info/refs` &&
        parsedUrl.searchParams.get("service") === "git-upload-pack"
      ) {
        const advertised = execFileSync(
          "git",
          ["upload-pack", "--stateless-rpc", "--advertise-refs", repoDir],
          { stdio: ["ignore", "pipe", "pipe"] },
        );
        const preamble = Buffer.from(
          `${formatPktLine("# service=git-upload-pack\n")}0000`,
          "utf8",
        );
        res.statusCode = 200;
        res.setHeader("Content-Type", "application/x-git-upload-pack-advertisement");
        res.setHeader("Cache-Control", "no-cache");
        res.end(Buffer.concat([preamble, advertised]));
        return;
      }

      if (
        req.method === "POST" &&
        parsedUrl.pathname === `${FIXTURE_REPO_PATH}/git-upload-pack`
      ) {
        res.statusCode = 200;
        res.setHeader("Content-Type", "application/x-git-upload-pack-result");
        res.setHeader("Cache-Control", "no-cache");
        const proc = spawn("git", ["upload-pack", "--stateless-rpc", repoDir], {
          stdio: ["pipe", "pipe", "pipe"],
        });
        const encoding = String(req.headers["content-encoding"] ?? "").toLowerCase();
        const inputStream = encoding === "gzip" ? req.pipe(zlib.createGunzip()) : req;
        inputStream.on("error", () => {
          proc.kill();
          if (!res.headersSent) res.statusCode = 400;
          res.end();
        });
        inputStream.pipe(proc.stdin);
        proc.stdout.pipe(res);
        proc.on("error", () => {
          if (!res.headersSent) res.statusCode = 500;
          res.end();
        });
        return;
      }

      res.statusCode = 404;
      res.setHeader("Content-Type", "text/plain");
      res.end("Not found");
    });

    server.on("error", (err) => {
      fs.rmSync(tmpDir, { recursive: true, force: true });
      reject(err);
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address() as AddressInfo;
      const baseUrl = `http://127.0.0.1:${addr.port}`;
      resolve({
        baseUrl,
        repoUrl: `${baseUrl}${FIXTURE_REPO_PATH}`,
        headSha,
        close: () =>
          new Promise<void>((done) => {
            server.close(() => {
              fs.rmSync(tmpDir, { recursive: true, force: true });
              done();
            });
          }),
      });
    });
  });
}

export interface CodegraphIndexerRunResult {
  readonly workspace_id: string;
  readonly datasource_id: string;
  readonly status: string;
  readonly freshness_status: string | null;
  readonly head_sha: string | null;
  readonly status_reason: string | null;
  readonly purged: boolean;
}

/** Execute `codegraph_indexer` asynchronously against the isolated `orcia_e2e` PG18 database (never blocks the HTTP fixture event loop). */
export function runCodegraphIndexerOnE2eStack(params: {
  readonly workspaceId: string;
  readonly datasourceId: string;
  readonly traceId?: string;
}): Promise<CodegraphIndexerRunResult> {
  const args = [
    indexerScript,
    "--workspace-id",
    params.workspaceId,
    "--datasource-id",
    params.datasourceId,
    "--trace-id",
    params.traceId ?? "e2e-codegraph-index",
  ];
  return new Promise((resolve, reject) => {
    const proc = spawn(pythonBin, args, {
      cwd: repoRoot,
      stdio: ["ignore", "pipe", "pipe"],
    });
    const outChunks: Buffer[] = [];
    const errChunks: Buffer[] = [];
    proc.stdout.on("data", (chunk: Buffer) => outChunks.push(chunk));
    proc.stderr.on("data", (chunk: Buffer) => errChunks.push(chunk));
    proc.on("error", reject);
    proc.on("close", (code) => {
      const stdout = Buffer.concat(outChunks).toString("utf8").trim();
      const stderr = Buffer.concat(errChunks).toString("utf8").trim();
      if (code !== 0) {
        reject(new Error(`run_codegraph_indexer.py exited ${code}: ${stderr || stdout}`));
        return;
      }
      try {
        const lastLine = stdout
          .split(/\r?\n/)
          .map((line) => line.trim())
          .filter(Boolean)
          .pop();
        resolve(JSON.parse(lastLine ?? stdout) as CodegraphIndexerRunResult);
      } catch (err) {
        reject(new Error(`Invalid JSON from run_codegraph_indexer.py: ${stdout} (${String(err)})`));
      }
    });
  });
}

async function loginIsolatedApiToken(
  baseUrl: string,
  email: string,
  password: string,
): Promise<string> {
  const res = await fetch(`${baseUrl}/api/v1/auth/login/local`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  expect(res.status).toBe(200);
  const body = (await res.json()) as { access_token?: string };
  expect(body.access_token).toBeTruthy();
  return body.access_token ?? "";
}

/** Provision isolated Team B / Workspace B, non-admin contributor token, fixture embedding model & wsA glossary concept. */
export async function seedIsolatedRagE2eContext(
  page: Page,
  params: {
    readonly baseUrl: string;
    readonly adminToken: string;
    readonly wsAPgWorkspaceId: string;
    readonly embeddingBaseUrl: string;
  },
): Promise<{ readonly wsBId: string; readonly wsBToken: string }> {
  const { baseUrl, adminToken, wsAPgWorkspaceId, embeddingBaseUrl } = params;
  const embRes = await apiPost(page, "/api/v1/settings/ai-models/mappings", {
    token: adminToken,
    data: {
      scope_level: "GLOBAL",
      scope_id: "0195f000-0000-7000-8000-000000000301",
      display_name: "Embedding E2E Fixture",
      inference_tier: "simple",
      effort: "default",
      provider_slug: "ollama",
      model_family: "ollama",
      model_name: "bge-m3:latest",
      endpoint_uri: embeddingBaseUrl,
      auth_mode: "none_local",
      protocol_mode: "openai_compatible",
      usage: "embedding",
    },
  });
  expect([200, 201]).toContain(embRes.status());

  const buBRes = await apiPost<{ id?: string }>(page, "/api/v1/org-units", {
    token: adminToken,
    data: { name: "Direction Beta E2E", slug: "bu-beta-e2e", kind: "BU" },
  });
  expect([200, 201]).toContain(buBRes.status());
  const buBId = (await buBRes.json()).id ?? "";
  expect(buBId).toBeTruthy();

  const teamBRes = await apiPost<{ id?: string }>(page, "/api/v1/org-units", {
    token: adminToken,
    data: { name: "Team Beta E2E", slug: "team-beta-e2e", kind: "TEAM", parent_id: buBId },
  });
  expect([200, 201]).toContain(teamBRes.status());
  const teamBId = (await teamBRes.json()).id ?? "";
  expect(teamBId).toBeTruthy();

  const wsBRes = await apiPost<{ id?: string }>(page, "/api/v1/workspaces", {
    token: adminToken,
    data: {
      name: "Workspace Beta Isolated",
      slug: "ws-beta-isolated-e2e",
      owner_org_unit_id: teamBId,
      visibility_mode: "STANDARD",
    },
  });
  expect([200, 201]).toContain(wsBRes.status());
  const wsBId = (await wsBRes.json()).id ?? "";
  expect(wsBId).toBeTruthy();

  const userBEmail = "contributor.beta.e2e@orcia.test";
  const userBRes = await apiPost<{ temporary_password?: string | null }>(
    page,
    "/api/v1/settings/iam/accounts",
    {
      token: adminToken,
      data: {
        account_kind: "HUMAN",
        display_name: "Beta Contributor E2E",
        email: userBEmail,
        principal_id: userBEmail,
        roles: ["CONTRIBUTOR"],
        team_ids: [teamBId],
        status: "ACTIVE",
      },
    },
  );
  expect([200, 201]).toContain(userBRes.status());
  const userBPass = (await userBRes.json()).temporary_password ?? "";
  expect(userBPass).toBeTruthy();
  const wsBToken = await loginIsolatedApiToken(baseUrl, userBEmail, userBPass);

  const conceptRes = await apiPost(page, "/api/v1/ontology-rag/ontology/concepts", {
    token: adminToken,
    data: {
      concept_key: "billing_invoice_e2e",
      canonical_term: "Billing Invoice",
      level: "4_WORKSPACE",
      scope_id: wsAPgWorkspaceId,
      definition_text: "Deterministic billing invoice computed by compute_invoice and apply_tax.",
      synonyms: ["billing invoice", "compute_invoice"],
    },
  });
  expect([200, 201]).toContain(conceptRes.status());

  return { wsBId, wsBToken };
}
