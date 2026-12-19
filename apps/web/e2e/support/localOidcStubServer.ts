import crypto from "node:crypto";
import http from "node:http";
import type { AddressInfo } from "node:net";

export interface LocalOidcStubOptions {
  readonly clientId: string;
  readonly clientSecret: string;
  readonly subject: string;
  readonly email: string;
  readonly displayName?: string;
}

export interface LocalOidcStubStats {
  readonly discoveryHits: number;
  readonly authorizeHits: number;
  readonly tokenHits: number;
  readonly userinfoHits: number;
}

export interface LocalOidcStubServer {
  readonly issuerUrl: string;
  readonly clientId: string;
  readonly clientSecret: string;
  readonly subject: string;
  readonly getStats: () => LocalOidcStubStats;
  readonly close: () => Promise<void>;
}

function encodeBase64Url(obj: Record<string, unknown>): string {
  return Buffer.from(JSON.stringify(obj), "utf8").toString("base64url");
}

function buildStubIdToken(params: {
  readonly issuer: string;
  readonly subject: string;
  readonly email: string;
  readonly name: string;
}): string {
  const now = Math.floor(Date.now() / 1000);
  const header = encodeBase64Url({ alg: "HS256", typ: "JWT" });
  const payload = encodeBase64Url({
    iss: params.issuer,
    sub: params.subject,
    email: params.email,
    name: params.name,
    iat: now,
    exp: now + 3600,
  });
  return `${header}.${payload}.e2e-unsigned-stub`;
}

/**
 * Deterministic `$0` local loopback OIDC provider stub (`127.0.0.1:0`) for Playwright E2E (`INV-1`).
 * Supports `.well-known/openid-configuration`, `/authorize`, `/token`, and `/userinfo`.
 */
export function startLocalOidcStubServer(
  options: LocalOidcStubOptions,
): Promise<LocalOidcStubServer> {
  const issuedCodes = new Map<string, { readonly redirectUri: string }>();
  const issuedTokens = new Set<string>();
  const stats = {
    discoveryHits: 0,
    authorizeHits: 0,
    tokenHits: 0,
    userinfoHits: 0,
  };
  let issuerUrl = "";
  const userName = options.displayName ?? "E2E OIDC Admin";

  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const parsedUrl = new URL(req.url ?? "/", issuerUrl || "http://127.0.0.1");
      const pathname = parsedUrl.pathname;

      if (req.method === "GET" && pathname === "/.well-known/openid-configuration") {
        stats.discoveryHits += 1;
        res.statusCode = 200;
        res.setHeader("Content-Type", "application/json");
        res.end(
          JSON.stringify({
            issuer: issuerUrl,
            authorization_endpoint: `${issuerUrl}/authorize`,
            token_endpoint: `${issuerUrl}/token`,
            userinfo_endpoint: `${issuerUrl}/userinfo`,
            response_types_supported: ["code"],
            subject_types_supported: ["public"],
            id_token_signing_alg_values_supported: ["HS256"],
          }),
        );
        return;
      }

      if (req.method === "GET" && pathname === "/authorize") {
        stats.authorizeHits += 1;
        const clientId = parsedUrl.searchParams.get("client_id") ?? "";
        const redirectUri = parsedUrl.searchParams.get("redirect_uri") ?? "";
        const state = parsedUrl.searchParams.get("state") ?? "";
        if (clientId !== options.clientId || !redirectUri || !state) {
          res.statusCode = 400;
          res.setHeader("Content-Type", "application/json");
          res.end(JSON.stringify({ error: "invalid_request" }));
          return;
        }
        const code = crypto.randomBytes(12).toString("hex");
        issuedCodes.set(code, { redirectUri });
        const target = new URL(redirectUri);
        target.searchParams.set("code", code);
        target.searchParams.set("state", state);
        res.statusCode = 302;
        res.setHeader("Location", target.toString());
        res.end();
        return;
      }

      if (req.method === "POST" && pathname === "/token") {
        stats.tokenHits += 1;
        const chunks: Buffer[] = [];
        req.on("data", (chunk: Buffer) => chunks.push(chunk));
        req.on("end", () => {
          const form = new URLSearchParams(Buffer.concat(chunks).toString("utf8"));
          const grantType = form.get("grant_type") ?? "";
          const code = form.get("code") ?? "";
          const clientId = form.get("client_id") ?? "";
          const clientSecret = form.get("client_secret") ?? "";
          const redirectUri = form.get("redirect_uri") ?? "";
          const record = issuedCodes.get(code);
          issuedCodes.delete(code);
          if (
            grantType !== "authorization_code" ||
            !record ||
            (redirectUri && redirectUri !== record.redirectUri) ||
            clientId !== options.clientId ||
            clientSecret !== options.clientSecret
          ) {
            res.statusCode = 401;
            res.setHeader("Content-Type", "application/json");
            res.end(JSON.stringify({ error: "invalid_grant" }));
            return;
          }
          const accessToken = crypto.randomBytes(16).toString("hex");
          issuedTokens.add(accessToken);
          res.statusCode = 200;
          res.setHeader("Content-Type", "application/json");
          res.end(
            JSON.stringify({
              access_token: accessToken,
              token_type: "Bearer",
              expires_in: 3600,
              id_token: buildStubIdToken({
                issuer: issuerUrl,
                subject: options.subject,
                email: options.email,
                name: userName,
              }),
            }),
          );
        });
        return;
      }

      if (req.method === "GET" && pathname === "/userinfo") {
        stats.userinfoHits += 1;
        const authHeader = req.headers.authorization ?? "";
        const token = authHeader.startsWith("Bearer ") ? authHeader.slice(7).trim() : "";
        if (!token || !issuedTokens.has(token)) {
          res.statusCode = 401;
          res.setHeader("Content-Type", "application/json");
          res.end(JSON.stringify({ error: "invalid_token" }));
          return;
        }
        res.statusCode = 200;
        res.setHeader("Content-Type", "application/json");
        res.end(
          JSON.stringify({
            sub: options.subject,
            email: options.email,
            name: userName,
          }),
        );
        return;
      }

      res.statusCode = 404;
      res.setHeader("Content-Type", "text/plain");
      res.end("Not found");
    });

    server.listen(0, "127.0.0.1", () => {
      const addr = server.address() as AddressInfo;
      issuerUrl = `http://127.0.0.1:${addr.port}`;
      resolve({
        issuerUrl,
        clientId: options.clientId,
        clientSecret: options.clientSecret,
        subject: options.subject,
        getStats: () => ({ ...stats }),
        close: () => {
          server.closeAllConnections?.();
          return new Promise<void>((done) => server.close(() => done()));
        },
      });
    });
  });
}
