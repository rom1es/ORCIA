/**
 * Mock Handlers for Enterprise Connectors, User Passthrough Tokens & Workspace Datasources.
 */
import {
  handleVitestUserSettingsRoute,
  resetVitestUserSettingsMockState,
} from "./vitestUserSettingsMockHandlers";

export interface MockEnterpriseConnectorItem {
  id: string;
  connector_kind:
    | "GITHUB"
    | "GITLAB"
    | "JIRA"
    | "CONFLUENCE"
    | "OIDC_SSO"
    | "S3_OBJECT_STORE"
    | "SMTP_MAIL";
  name: string;
  base_url: string;
  auth_mode:
    | "OAUTH2_PASSTHROUGH"
    | "PERSONAL_ACCESS_TOKEN"
    | "OIDC_FEDERATION"
    | "SERVICE_SECRET"
    | "SSH_DEPLOY_KEY";
  enabled: boolean;
  admin_secret_status: {
    configured: boolean;
    fingerprint: string | null;
    updated_at_iso: string | null;
  };
  ssh_public_key?: string | null;
  ssh_key_fingerprint?: string | null;
  created_at_iso: string;
  updated_at_iso: string;
}

export interface MockUserPassthroughTokenItem {
  connector_id: string;
  external_author_login: string | null;
  secret_fingerprint: string;
  status: "ACTIVE" | "REVOKED";
  updated_at_iso: string;
}

export interface MockWorkspaceDatasourceItem {
  id: string;
  workspace_id: string;
  alias: string;
  scheme: string;
  uri: string;
  connector_id: string | null;
  sync_identity_mode: "SERVICE_ACCOUNT" | "TEAM_REFERENT_USER";
  service_account_id: string | null;
  referent_user_id: string | null;
  source_nature?: "DOCUMENT_KB" | "WORK_TRACKER" | "SOURCE_CODE" | "RELATIONAL_SCHEMA";
  sync_mode?: "POLLING_24H" | "WEBHOOK_PUSH";
  target_scope?: string | null;
  target_ref?: string | null;
  codegraph_enabled?: boolean;
  codegraph_auth_mode?: "SERVICE_ACCOUNT" | "WORKSPACE_LEAD_TOKEN";
  codegraph_owner_user_id?: string | null;
  codegraph_status?: "DISABLED" | "INDEXING" | "READY" | "PAUSED_REFERENT_RENEWAL_REQUIRED" | "ERROR";
  freshness_status?: "SYNCED" | "STALE" | "SYNC_ERROR" | "PENDING_INITIAL_SYNC";
  last_sync_at_iso?: string | null;
  ssh_public_key?: string | null;
  ssh_key_fingerprint?: string | null;
  created_at_iso: string;
}

let connectors: MockEnterpriseConnectorItem[] = [];
let connectorSeq = 0;
let userTokens: MockUserPassthroughTokenItem[] = [];
let datasources: MockWorkspaceDatasourceItem[] = [];
let datasourceSeq = 0;

export function resetVitestConnectorsMockState(): void {
  connectors = [];
  connectorSeq = 0;
  userTokens = [];
  datasources = [];
  datasourceSeq = 0;
  resetVitestUserSettingsMockState();
}

export function seedVitestConnectorsInitialData(params?: {
  connectors?: MockEnterpriseConnectorItem[];
  datasources?: MockWorkspaceDatasourceItem[];
}): void {
  if (params?.connectors) connectors = [...params.connectors];
  if (params?.datasources) datasources = [...params.datasources];
}

export function getActiveVitestSmtpConnectorName(): string | null {
  const found = connectors.find((c) => c.connector_kind === "SMTP_MAIL" && c.enabled);
  return found ? found.name : null;
}

export function getVitestWorkspaceDatasourcesCount(workspaceId: string): number {
  const target = workspaceId.trim();
  if (!target) return 0;
  return datasources.filter((d) => d.workspace_id === target).length;
}

interface HandleConnectorsRouteParams {
  method: string;
  path: string;
  parsedUrl: URL;
  body: Record<string, unknown>;
  reqHeaders: Headers;
  firstAdmin: { email: string; displayName: string } | null;
  orgUnits: Array<{ id: string; name: string; slug: string; kind: "BU" | "TEAM"; billing_enabled: boolean }>;
  hasActiveEmbeddingModel?: boolean;
  jsonResponse: (data: unknown, status?: number) => Response;
  problemResponse: (status: number, title: string, detail: string, errorCode: string) => Response;
}

export function handleVitestConnectorsRoute(params: HandleConnectorsRouteParams): Response | null {
  const {
    method,
    path,
    body,
    reqHeaders,
    firstAdmin,
    orgUnits,
    hasActiveEmbeddingModel = true,
    jsonResponse,
    problemResponse,
  } = params;

  const accessMode = reqHeaders.get("x-orcia-access-mode")?.toUpperCase();
  const isObserver = accessMode === "READ_ONLY_OBSERVER";

  const userSettingsResp = handleVitestUserSettingsRoute({
    path,
    method,
    body,
    isObserver,
    jsonResponse,
    problemResponse: (status, detail, title, errorCode) =>
      problemResponse(status, title, detail, errorCode),
  });
  if (userSettingsResp !== null) {
    return userSettingsResp;
  }

  // 1. /api/v1/settings/connectors
  if (path === "/api/v1/settings/connectors") {
    if (method === "GET") {
      return jsonResponse({
        items: connectors,
        trace_id: "0195f000-0000-7000-8000-000000000999",
      });
    }

    if (method === "POST") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      const connectorKind = (body.connector_kind as MockEnterpriseConnectorItem["connector_kind"]) ?? "JIRA";
      const rawInputUrl = String(body.base_url ?? "").trim();
      const rawBaseUrl = !rawInputUrl && connectorKind === "GITHUB" ? "https://github.com" : rawInputUrl;
      const requestedAuthMode = (body.auth_mode as MockEnterpriseConnectorItem["auth_mode"]) ?? "PERSONAL_ACCESS_TOKEN";
      if (
        connectorKind === "GITHUB" &&
        !["PERSONAL_ACCESS_TOKEN", "SSH_DEPLOY_KEY", "OAUTH2_PASSTHROUGH"].includes(requestedAuthMode)
      ) {
        return problemResponse(422, "Mode d'authentification invalide", "Mode non supporté pour GitHub", "ERR_VALIDATION_DOMAIN");
      }
      if (rawBaseUrl.includes("169.254.169.254")) {
        return problemResponse(422, "URL non sécurisée", "Metadata IP interdite", "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL");
      }
      connectorSeq += 1;
      const id = `conn-${connectorSeq}`;
      const now = new Date().toISOString();
      const hasSecret = Boolean(body.admin_secret_value);
      const newConn: MockEnterpriseConnectorItem = {
        id,
        connector_kind: connectorKind,
        name: String(body.name ?? `Connecteur ${connectorSeq}`),
        base_url: rawBaseUrl,
        auth_mode: requestedAuthMode,
        enabled: body.enabled !== false,
        admin_secret_status: {
          configured: hasSecret,
          fingerprint: hasSecret ? `sha256:conn${connectorSeq}` : null,
          updated_at_iso: hasSecret ? now : null,
        },
        ssh_public_key: null,
        ssh_key_fingerprint: null,
        created_at_iso: now,
        updated_at_iso: now,
      };
      connectors.push(newConn);
      return jsonResponse(newConn, 201);
    }
  }

  // 1a. /api/v1/settings/connectors/{id}/ssh-key and /probe
  const connSshMatch = /^\/api\/v1\/settings\/connectors\/([^/]+)\/ssh-key$/.exec(path);
  if (connSshMatch && method === "POST") {
    if (isObserver) {
      return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
    }
    const connId = decodeURIComponent(connSshMatch[1] ?? "");
    const existing = connectors.find((c) => c.id === connId);
    if (!existing) {
      return problemResponse(404, "Connecteur introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }
    const now = new Date().toISOString();
    existing.ssh_public_key = `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMockVitestDeployKey00000000000000000000 orcia-connector-${connId}`;
    existing.ssh_key_fingerprint = `SHA256:MockFp${connId}`;
    existing.updated_at_iso = now;
    return jsonResponse({
      target_id: connId,
      ssh_public_key: existing.ssh_public_key,
      ssh_key_fingerprint: existing.ssh_key_fingerprint,
      updated_at_iso: now,
      trace_id: "0195f000-0000-7000-8000-000000000999",
    });
  }

  const connProbeMatch = /^\/api\/v1\/settings\/connectors\/([^/]+)\/probe$/.exec(path);
  if (connProbeMatch && method === "POST") {
    if (isObserver) {
      return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
    }
    const connId = decodeURIComponent(connProbeMatch[1] ?? "");
    const existing = connectors.find((c) => c.id === connId);
    if (!existing) {
      return problemResponse(404, "Connecteur introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }
    const rawTarget = String(body.repository_uri ?? "").trim() || existing.base_url;
    if (
      rawTarget.startsWith("-") ||
      rawTarget.includes("169.254.169.254") ||
      rawTarget.startsWith("file://") ||
      rawTarget.startsWith("ext::")
    ) {
      return problemResponse(422, "URL non sécurisée", "URI Git bloquée par la politique anti-SSRF", "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL");
    }
    const scpMatch = /^([A-Za-z0-9._-]+)@([A-Za-z0-9.-]+):(.+)$/.exec(rawTarget);
    const normalizedUri = scpMatch
      ? `ssh://${scpMatch[1] ?? ""}@${scpMatch[2] ?? ""}/${(scpMatch[3] ?? "").replace(/^\/+/, "")}`
      : rawTarget.replace(/\/+$/, "");
    if (rawTarget.includes("unauthorized") || rawTarget.includes("401")) {
      return jsonResponse({
        reachable: false,
        status_code: "AUTH_FAILED",
        head_sha: null,
        latency_ms: 35,
        remediation: "Check PAT or register the Ed25519 deploy key on the repository.",
        normalized_uri: normalizedUri,
        trace_id: "0195f000-0000-7000-8000-000000000999",
      });
    }
    return jsonResponse({
      reachable: true,
      status_code: "OK",
      head_sha: "abcdef1234567890abcdef1234567890abcdef12",  // pragma: allowlist secret
      latency_ms: 21,
      remediation: null,
      normalized_uri: normalizedUri,
      trace_id: "0195f000-0000-7000-8000-000000000999",
    });
  }

  // 1b. /api/v1/settings/connectors/{id}
  if (
    path.startsWith("/api/v1/settings/connectors/") &&
    path !== "/api/v1/settings/connectors/test-and-discover"
  ) {
    const connId = path.slice("/api/v1/settings/connectors/".length);
    const existing = connectors.find((c) => c.id === connId);
    if (!existing) {
      return problemResponse(404, "Connecteur introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }

    if (method === "DELETE") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      connectors = connectors.filter((c) => c.id !== connId);
      userTokens = userTokens.filter((t) => t.connector_id !== connId);
      datasources = datasources.filter((d) => d.connector_id !== connId);
      return jsonResponse({ deleted: true, connector_id: connId, trace_id: "0195f000-0000-7000-8000-000000000999" });
    }

    if (method === "PATCH") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      if (body.name !== undefined) existing.name = String(body.name);
      if (body.base_url !== undefined) existing.base_url = String(body.base_url);
      if (body.auth_mode !== undefined) existing.auth_mode = body.auth_mode as MockEnterpriseConnectorItem["auth_mode"];
      if (body.enabled !== undefined) existing.enabled = Boolean(body.enabled);
      if (body.admin_secret_value) {
        existing.admin_secret_status = {
          configured: true,
          fingerprint: `sha256:${connId}-upd`,
          updated_at_iso: new Date().toISOString(),
        };
      } else if (body.clear_admin_secret) {
        existing.admin_secret_status = {
          configured: false,
          fingerprint: null,
          updated_at_iso: null,
        };
      }
      existing.updated_at_iso = new Date().toISOString();
      return jsonResponse(existing);
    }
  }

  // 2. /api/v1/users/me/account-profile
  if (path === "/api/v1/users/me/account-profile" && method === "GET") {
    const userEmail = firstAdmin?.email ?? "admin@orcia.test";
    const userName = firstAdmin?.displayName ?? "Alex Admin";
    return jsonResponse({
      principal_id: userEmail,
      display_name: userName,
      email: userEmail,
      roles: ["PLATFORM_ADMIN", "SECOPS"],
      teams: orgUnits
        .filter((ou) => ou.kind === "TEAM")
        .map((ou) => ({
          id: ou.id,
          slug: ou.slug,
          name: ou.name,
          unit_type: "TEAM",
          billing_enabled: ou.billing_enabled,
          is_lead: true,
        })),
      billing_org_units: orgUnits
        .filter((ou) => ou.billing_enabled)
        .map((ou) => ({
          id: ou.id,
          slug: ou.slug,
          name: ou.name,
          unit_type: ou.kind,
          billing_enabled: true,
          is_lead: false,
        })),
      trace_id: "0195f000-0000-7000-8000-000000000999",
    });
  }

  // 3. /api/v1/users/me/passthrough-tokens
  if (path === "/api/v1/users/me/passthrough-tokens" && method === "GET") {
    const items = connectors.map((conn) => {
      const tok = userTokens.find((t) => t.connector_id === conn.id && t.status === "ACTIVE");
      return {
        connector_id: conn.id,
        connector_name: conn.name,
        connector_kind: conn.connector_kind,
        base_url: conn.base_url,
        auth_mode: conn.auth_mode,
        connected: Boolean(tok),
        external_author_login: tok?.external_author_login ?? null,
        secret_status: {
          configured: Boolean(tok),
          fingerprint: tok?.secret_fingerprint ?? null,
          updated_at_iso: tok?.updated_at_iso ?? null,
        },
      };
    });
    return jsonResponse({ items, trace_id: "0195f000-0000-7000-8000-000000000999" });
  }

  // 3b. /api/v1/users/me/passthrough-tokens/{connector_id}
  if (path.startsWith("/api/v1/users/me/passthrough-tokens/")) {
    const connId = path.slice("/api/v1/users/me/passthrough-tokens/".length);
    const conn = connectors.find((c) => c.id === connId);
    if (!conn) {
      return problemResponse(404, "Connecteur introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }

    if (method === "PUT") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      const login = (body.external_author_login as string) || null;
      const now = new Date().toISOString();
      const existingIdx = userTokens.findIndex((t) => t.connector_id === connId);
      const tokenEntry: MockUserPassthroughTokenItem = {
        connector_id: connId,
        external_author_login: login,
        secret_fingerprint: `sha256:usr-${connId}`, // pragma: allowlist secret
        status: "ACTIVE",
        updated_at_iso: now,
      };
      if (existingIdx >= 0) {
        userTokens[existingIdx] = tokenEntry;
      } else {
        userTokens.push(tokenEntry);
      }
      return jsonResponse({
        connector_id: conn.id,
        connector_name: conn.name,
        connector_kind: conn.connector_kind,
        base_url: conn.base_url,
        auth_mode: conn.auth_mode,
        connected: true,
        external_author_login: login,
        secret_status: {
          configured: true,
          fingerprint: tokenEntry.secret_fingerprint,
          updated_at_iso: now,
        },
      });
    }

    if (method === "DELETE") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      userTokens = userTokens.filter((t) => t.connector_id !== connId);
      return jsonResponse({ revoked: true, connector_id: connId, trace_id: "0195f000-0000-7000-8000-000000000999" });
    }
  }

  // 4a. /api/v1/workspaces/{workspace_id}/datasources/{datasource_id}/sync
  const wsDsSyncMatch = /^\/api\/v1\/workspaces\/([^/]+)\/datasources\/([^/]+)\/sync$/.exec(path);
  if (wsDsSyncMatch && method === "POST") {
    if (isObserver) {
      return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
    }
    const syncWsId = wsDsSyncMatch[1];
    const syncDsId = wsDsSyncMatch[2];
    const existing = datasources.find((d) => d.id === syncDsId && d.workspace_id === syncWsId);
    if (!existing) {
      return problemResponse(404, "Datasource introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }
    existing.last_sync_at_iso = new Date().toISOString();
    existing.freshness_status = "SYNCED";
    return jsonResponse({
      datasource: existing,
      trace_id: "0195f000-0000-7000-8000-000000000999",
    });
  }

  // 4a-bis. /api/v1/workspaces/{workspace_id}/datasources/{datasource_id}/ssh-key and /probe
  const wsDsSshMatch = /^\/api\/v1\/workspaces\/([^/]+)\/datasources\/([^/]+)\/ssh-key$/.exec(path);
  if (wsDsSshMatch && method === "POST") {
    if (isObserver) {
      return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
    }
    const wsId = decodeURIComponent(wsDsSshMatch[1] ?? "");
    const dsId = decodeURIComponent(wsDsSshMatch[2] ?? "");
    const existing = datasources.find((d) => d.id === dsId && d.workspace_id === wsId);
    if (!existing) {
      return problemResponse(404, "Datasource introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }
    const now = new Date().toISOString();
    existing.ssh_public_key = `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMockVitestDsDeployKey0000000000000000 orcia-ds-${dsId}`;
    existing.ssh_key_fingerprint = `SHA256:MockDsFp${dsId}`;
    return jsonResponse({
      target_id: dsId,
      ssh_public_key: existing.ssh_public_key,
      ssh_key_fingerprint: existing.ssh_key_fingerprint,
      updated_at_iso: now,
      trace_id: "0195f000-0000-7000-8000-000000000999",
    });
  }

  const wsDsProbeMatch = /^\/api\/v1\/workspaces\/([^/]+)\/datasources\/([^/]+)\/probe$/.exec(path);
  if (wsDsProbeMatch && method === "POST") {
    if (isObserver) {
      return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
    }
    const wsId = decodeURIComponent(wsDsProbeMatch[1] ?? "");
    const dsId = decodeURIComponent(wsDsProbeMatch[2] ?? "");
    const existing = datasources.find((d) => d.id === dsId && d.workspace_id === wsId);
    if (!existing) {
      return problemResponse(404, "Datasource introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
    }
    const rawTarget = String(body.repository_uri ?? "").trim() || existing.uri;
    if (
      rawTarget.startsWith("-") ||
      rawTarget.includes("169.254.169.254") ||
      rawTarget.startsWith("file://") ||
      rawTarget.startsWith("ext::")
    ) {
      return problemResponse(422, "URL non sécurisée", "URI Git bloquée par la politique anti-SSRF", "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL");
    }
    const scpMatch = /^([A-Za-z0-9._-]+)@([A-Za-z0-9.-]+):(.+)$/.exec(rawTarget);
    const normalizedUri = scpMatch
      ? `ssh://${scpMatch[1] ?? ""}@${scpMatch[2] ?? ""}/${(scpMatch[3] ?? "").replace(/^\/+/, "")}`
      : rawTarget.replace(/\/+$/, "");
    if (rawTarget.includes("unauthorized") || rawTarget.includes("401")) {
      return jsonResponse({
        reachable: false,
        status_code: "AUTH_FAILED",
        head_sha: null,
        latency_ms: 28,
        remediation: "Check PAT or register the Ed25519 deploy key on the repository.",
        normalized_uri: normalizedUri,
        trace_id: "0195f000-0000-7000-8000-000000000999",
      });
    }
    return jsonResponse({
      reachable: true,
      status_code: "OK",
      head_sha: "fedcba9876543210fedcba9876543210fedcba98", // pragma: allowlist secret
      latency_ms: 19,
      remediation: null,
      normalized_uri: normalizedUri,
      trace_id: "0195f000-0000-7000-8000-000000000999",
    });
  }

  // 4b. /api/v1/workspaces/{workspace_id}/datasources
  const wsDsMatch = /^\/api\/v1\/workspaces\/([^/]+)\/datasources(?:\/([^/]+))?$/.exec(path);
  if (wsDsMatch) {
    const wsId = decodeURIComponent(wsDsMatch[1] ?? "");
    const dsId = wsDsMatch[2] ? decodeURIComponent(wsDsMatch[2]) : null;

    if (!dsId && method === "GET") {
      const items = datasources
        .filter((d) => d.workspace_id === wsId)
        .map((d) => {
          let sync_status: "ACTIVE" | "PAUSED_REFERENT_RENEWAL_REQUIRED" = "ACTIVE";
          let sync_status_reason: string | null = null;
          if (d.sync_identity_mode === "TEAM_REFERENT_USER") {
            const hasTok = userTokens.some((t) => t.connector_id === d.connector_id && t.status === "ACTIVE");
            if (!hasTok) {
              sync_status = "PAUSED_REFERENT_RENEWAL_REQUIRED";
              sync_status_reason = "REFERENT_TOKEN_MISSING";
            }
          }
          let codegraph_status = d.codegraph_status;
          if (d.codegraph_enabled) {
            if (sync_status === "PAUSED_REFERENT_RENEWAL_REQUIRED") {
              codegraph_status = "PAUSED_REFERENT_RENEWAL_REQUIRED";
            } else if (d.freshness_status === "SYNC_ERROR" && codegraph_status !== "ERROR") {
              codegraph_status = "ERROR";
            }
          }
          return {
            ...d,
            codegraph_status,
            sync_status,
            sync_status_reason,
          };
        });
      return jsonResponse({ items, trace_id: "0195f000-0000-7000-8000-000000000999" });
    }

    if (!dsId && method === "POST") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      const requestedNature = String(body.source_nature ?? "DOCUMENT_KB");
      if (requestedNature !== "SOURCE_CODE" && !hasActiveEmbeddingModel) {
        return problemResponse(
          422,
          "Modèle d'embedding requis",
          "Aucun modèle d'embedding actif configuré au niveau GLOBAL.",
          "ERR_NO_ACTIVE_EMBEDDING_MODEL",
        );
      }
      datasourceSeq += 1;
      const cgEnabled = Boolean(body.codegraph_enabled);
      const newDs: MockWorkspaceDatasourceItem = {
        id: `ds-${datasourceSeq}`,
        workspace_id: wsId,
        alias: String(body.alias ?? `ds-alias-${datasourceSeq}`),
        scheme: String(body.scheme ?? "jira"),
        uri: String(body.uri ?? "https://jira.corp.internal/corpus"),
        connector_id: (body.connector_id as string) || null,
        sync_identity_mode:
          (body.sync_identity_mode as MockWorkspaceDatasourceItem["sync_identity_mode"]) ??
          "SERVICE_ACCOUNT",
        service_account_id: (body.service_account_id as string) || null,
        referent_user_id: (body.referent_user_id as string) || null,
        source_nature:
          (body.source_nature as NonNullable<MockWorkspaceDatasourceItem["source_nature"]>) ??
          "DOCUMENT_KB",
        sync_mode:
          (body.sync_mode as NonNullable<MockWorkspaceDatasourceItem["sync_mode"]>) ??
          "POLLING_24H",
        target_scope: (body.target_scope as string) || null,
        target_ref: (body.target_ref as string) || null,
        codegraph_enabled: cgEnabled,
        codegraph_auth_mode:
          (body.codegraph_auth_mode as NonNullable<
            MockWorkspaceDatasourceItem["codegraph_auth_mode"]
          >) ?? "SERVICE_ACCOUNT",
        codegraph_owner_user_id: (body.codegraph_owner_user_id as string) || null,
        codegraph_status: cgEnabled ? "READY" : "DISABLED",
        freshness_status: "PENDING_INITIAL_SYNC",
        last_sync_at_iso: null,
        created_at_iso: new Date().toISOString(),
      };
      datasources.push(newDs);

      let sync_status: "ACTIVE" | "PAUSED_REFERENT_RENEWAL_REQUIRED" = "ACTIVE";
      let sync_status_reason: string | null = null;
      if (newDs.sync_identity_mode === "TEAM_REFERENT_USER") {
        const hasTok = userTokens.some((t) => t.connector_id === newDs.connector_id && t.status === "ACTIVE");
        if (!hasTok) {
          sync_status = "PAUSED_REFERENT_RENEWAL_REQUIRED";
          sync_status_reason = "REFERENT_TOKEN_MISSING";
        }
      }

      return jsonResponse(
        {
          ...newDs,
          sync_status,
          sync_status_reason,
        },
        201,
      );
    }

    if (dsId && method === "DELETE") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      datasources = datasources.filter((d) => d.id !== dsId || d.workspace_id !== wsId);
      return jsonResponse({ deleted: true, datasource_id: dsId, trace_id: "0195f000-0000-7000-8000-000000000999" });
    }

    if (dsId && method === "PATCH") {
      if (isObserver) {
        return problemResponse(403, "Mode observateur lecture seule", "Mutation interdite", "ERR_OBSERVER_MODE_READ_ONLY");
      }
      const existing = datasources.find((d) => d.id === dsId && d.workspace_id === wsId);
      if (!existing) {
        return problemResponse(404, "Datasource introuvable", "Introuvable", "ERR_RESOURCE_NOT_FOUND");
      }
      if (body.alias !== undefined) existing.alias = String(body.alias);
      if (body.uri !== undefined) existing.uri = String(body.uri);
      if (body.connector_id !== undefined) existing.connector_id = (body.connector_id as string) || null;
      if (body.sync_identity_mode !== undefined) {
        existing.sync_identity_mode =
          body.sync_identity_mode as MockWorkspaceDatasourceItem["sync_identity_mode"];
      }
      if (body.service_account_id !== undefined) existing.service_account_id = (body.service_account_id as string) || null;
      if (body.referent_user_id !== undefined) existing.referent_user_id = (body.referent_user_id as string) || null;
      if (body.source_nature !== undefined) {
        existing.source_nature = body.source_nature as NonNullable<
          MockWorkspaceDatasourceItem["source_nature"]
        >;
      }
      if (body.sync_mode !== undefined) {
        existing.sync_mode = body.sync_mode as NonNullable<
          MockWorkspaceDatasourceItem["sync_mode"]
        >;
      }
      if (body.target_scope !== undefined) existing.target_scope = (body.target_scope as string) || null;
      if (body.target_ref !== undefined) existing.target_ref = (body.target_ref as string) || null;
      if (body.codegraph_enabled !== undefined) {
        existing.codegraph_enabled = Boolean(body.codegraph_enabled);
        existing.codegraph_status = existing.codegraph_enabled ? "READY" : "DISABLED";
      }
      if (body.codegraph_auth_mode !== undefined) {
        existing.codegraph_auth_mode = body.codegraph_auth_mode as NonNullable<
          MockWorkspaceDatasourceItem["codegraph_auth_mode"]
        >;
      }
      if (body.codegraph_owner_user_id !== undefined) existing.codegraph_owner_user_id = (body.codegraph_owner_user_id as string) || null;

      let sync_status: "ACTIVE" | "PAUSED_REFERENT_RENEWAL_REQUIRED" = "ACTIVE";
      let sync_status_reason: string | null = null;
      if (existing.sync_identity_mode === "TEAM_REFERENT_USER") {
        const hasTok = userTokens.some((t) => t.connector_id === existing.connector_id && t.status === "ACTIVE");
        if (!hasTok) {
          sync_status = "PAUSED_REFERENT_RENEWAL_REQUIRED";
          sync_status_reason = "REFERENT_TOKEN_MISSING";
        }
      }

      return jsonResponse({
        ...existing,
        sync_status,
        sync_status_reason,
      });
    }
  }

  return null;
}
