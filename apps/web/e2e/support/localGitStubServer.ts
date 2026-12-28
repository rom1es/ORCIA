import http from "node:http";
import type { AddressInfo } from "node:net";
import { expect, type Page } from "@playwright/test";

const DEFAULT_HEAD_SHA = "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f80910"; // pragma: allowlist secret
const PRIVATE_KEY_MARKERS = ["PRIVATE KEY", "OPENSSH PRIVATE KEY", "private_key"] as const;

export function assertNoPrivateKeyLeak(serialized: string, contextLabel: string): void {
  for (const marker of PRIVATE_KEY_MARKERS) {
    expect(serialized, `${contextLabel} must not expose ${marker}`).not.toContain(marker);
  }
}

export async function registerGithubConnectorViaUi(
  page: Page,
  params: {
    readonly name: string;
    readonly baseUrl: string;
    readonly authMode: "PERSONAL_ACCESS_TOKEN" | "SSH_DEPLOY_KEY" | "OAUTH2_PASSTHROUGH";
    readonly adminSecret?: string;
  },
): Promise<{ readonly id: string; readonly rawText: string }> {
  await page.getByTestId("connector-kind-select").selectOption("GITHUB");
  await page.getByTestId("connector-name-input").fill(params.name);
  await page.getByTestId("connector-base-url-input").fill(params.baseUrl);
  await page.getByTestId("connector-auth-mode-select").selectOption(params.authMode);
  if (params.authMode === "SSH_DEPLOY_KEY") {
    await expect(page.getByTestId("connector-ssh-after-save-hint")).toBeVisible();
    await expect(page.getByTestId("connector-admin-secret-input")).toHaveCount(0);
  } else if (params.adminSecret !== undefined) {
    await page.getByTestId("connector-admin-secret-input").fill(params.adminSecret);
  }
  const [res] = await Promise.all([
    page.waitForResponse(
      (r) => r.url().includes("/api/v1/settings/connectors") && r.request().method() === "POST",
      { timeout: 15000 },
    ),
    page.getByTestId("register-connector-submit-btn").click(),
  ]);
  expect([200, 201]).toContain(res.status());
  const rawText = await res.text();
  assertNoPrivateKeyLeak(rawText, `POST /settings/connectors (${params.authMode})`);
  if (params.adminSecret) {
    expect(rawText).not.toContain(params.adminSecret);
  }
  const json = JSON.parse(rawText) as { id: string; connector_kind: string; auth_mode: string };
  expect(json.connector_kind).toBe("GITHUB");
  expect(json.auth_mode).toBe(params.authMode);
  expect(json.id).toBeTruthy();
  return { id: json.id, rawText };
}

function formatPktLine(payload: string): string {
  const byteLen = Buffer.byteLength(payload, "utf8") + 4;
  return `${byteLen.toString(16).padStart(4, "0")}${payload}`;
}

export interface LocalGitStubServer {
  readonly baseUrl: string;
  readonly headSha: string;
  readonly getObservedAuthHeaders: () => readonly string[];
  readonly close: () => Promise<void>;
}

/**
 * Deterministic `$0` local Git Smart HTTP v1 stub bound to `127.0.0.1:0`
 * for `git ls-remote --heads` reachability probes in Playwright E2E (`INV-1`).
 */
export function startLocalGitStubServer(
  headSha: string = DEFAULT_HEAD_SHA,
): Promise<LocalGitStubServer> {
  const observedAuthHeaders: string[] = [];

  const pktBody = [
    formatPktLine("# service=git-upload-pack\n"),
    "0000",
    formatPktLine(`${headSha} HEAD\0symref=HEAD:refs/heads/main agent=orcia-git-stub/1.0\n`),
    formatPktLine(`${headSha} refs/heads/main\n`),
    "0000",
  ].join("");

  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const authHeader = req.headers.authorization;
      if (typeof authHeader === "string" && authHeader.length > 0) {
        observedAuthHeaders.push(authHeader);
      }

      const parsedUrl = new URL(req.url ?? "/", "http://127.0.0.1");
      if (
        req.method === "GET" &&
        parsedUrl.pathname.endsWith("/info/refs") &&
        parsedUrl.searchParams.get("service") === "git-upload-pack"
      ) {
        res.statusCode = 200;
        res.setHeader("Content-Type", "application/x-git-upload-pack-advertisement");
        res.setHeader("Cache-Control", "no-cache");
        res.end(pktBody, "utf8");
        return;
      }

      res.statusCode = 404;
      res.setHeader("Content-Type", "text/plain");
      res.end("Not found");
    });

    server.listen(0, "127.0.0.1", () => {
      const addr = server.address() as AddressInfo;
      resolve({
        baseUrl: `http://127.0.0.1:${addr.port}`,
        headSha,
        getObservedAuthHeaders: () => [...observedAuthHeaders],
        close: () => new Promise<void>((done) => server.close(() => done())),
      });
    });
  });
}
