import type {
  CreateWorkspaceDatasourceRequest,
  EnterpriseConnectorItemResponse,
  WorkspaceDatasourceItemResponse,
} from "@orcia/api-client";
import type { WorkspaceSourceNature } from "./WorkspaceSourceAttachBaseFields";

export interface WorkspaceSourceAttachFormState {
  readonly alias: string;
  readonly scheme: string;
  readonly uri: string;
  readonly nature: WorkspaceSourceNature;
  readonly connectorId: string;
  readonly targetScope: string;
  readonly targetRef: string;
  readonly syncMode: "POLLING_24H" | "WEBHOOK_PUSH";
  readonly syncIdentityMode: "SERVICE_ACCOUNT" | "TEAM_REFERENT_USER";
  readonly serviceAccountId: string;
  readonly referentUserId: string;
  readonly cgEnabled: boolean;
  readonly cgAuthMode: "SERVICE_ACCOUNT" | "WORKSPACE_LEAD_TOKEN";
  readonly cgOwnerUserId: string;
}

export const DEFAULT_ATTACH_FORM: WorkspaceSourceAttachFormState = {
  alias: "",
  scheme: "git",
  uri: "",
  nature: "DOCUMENT_KB",
  connectorId: "",
  targetScope: "",
  targetRef: "",
  syncMode: "POLLING_24H",
  syncIdentityMode: "SERVICE_ACCOUNT",
  serviceAccountId: "",
  referentUserId: "",
  cgEnabled: false,
  cgAuthMode: "SERVICE_ACCOUNT",
  cgOwnerUserId: "",
};

export function buildInitialAttachFormState(
  editingDatasource: WorkspaceDatasourceItemResponse | null,
  hasActiveEmbeddingModel: boolean,
): WorkspaceSourceAttachFormState {
  if (editingDatasource) {
    return {
      alias: editingDatasource.alias,
      scheme: editingDatasource.scheme,
      uri: editingDatasource.uri,
      nature: editingDatasource.source_nature || "DOCUMENT_KB",
      connectorId: editingDatasource.connector_id || "",
      targetScope: editingDatasource.target_scope || "",
      targetRef: editingDatasource.target_ref || "",
      syncMode: editingDatasource.sync_mode || "POLLING_24H",
      syncIdentityMode: editingDatasource.sync_identity_mode || "SERVICE_ACCOUNT",
      serviceAccountId: editingDatasource.service_account_id || "",
      referentUserId: editingDatasource.referent_user_id || "",
      cgEnabled: Boolean(editingDatasource.codegraph_enabled),
      cgAuthMode: editingDatasource.codegraph_auth_mode || "SERVICE_ACCOUNT",
      cgOwnerUserId: editingDatasource.codegraph_owner_user_id || "",
    };
  }
  if (!hasActiveEmbeddingModel) {
    return { ...DEFAULT_ATTACH_FORM, nature: "SOURCE_CODE", scheme: "git", cgEnabled: false };
  }
  return DEFAULT_ATTACH_FORM;
}

export function buildDatasourceAttachPayload(
  form: WorkspaceSourceAttachFormState,
  gitAccessMode: GitAccessMode,
  parsedScheme: "github" | "git" | null,
): CreateWorkspaceDatasourceRequest {
  const isGitSource = form.nature === "SOURCE_CODE";
  return {
    alias: form.alias.trim(),
    scheme: (isGitSource && parsedScheme ? parsedScheme : form.scheme).trim().toLowerCase(),
    uri: form.uri.trim(),
    source_nature: form.nature,
    connector_id:
      isGitSource && gitAccessMode !== "PLATFORM_CONNECTOR" ? null : form.connectorId.trim() || null,
    target_scope: form.targetScope.trim() || null,
    target_ref: form.targetRef.trim() || null,
    sync_mode: form.syncMode,
    sync_identity_mode: form.syncIdentityMode,
    service_account_id: form.serviceAccountId.trim() || null,
    referent_user_id: form.referentUserId.trim() || null,
    codegraph_enabled: isGitSource ? form.cgEnabled : false,
    codegraph_auth_mode: form.cgAuthMode,
    codegraph_owner_user_id: form.cgOwnerUserId.trim() || null,
  };
}

const DEFAULT_SCHEME_BY_NATURE: Record<string, string> = {
  SOURCE_CODE: "git",
  WORK_TRACKER: "jira",
  RELATIONAL_SCHEMA: "sql",
  DOCUMENT_KB: "confluence",
};

export function applyNatureChangeToForm(
  prev: WorkspaceSourceAttachFormState,
  newNature: WorkspaceSourceNature,
  isEditing: boolean,
  aliasManuallyEdited: boolean,
): { readonly nextForm: WorkspaceSourceAttachFormState; readonly parsed: ParsedGitRepositoryUrl | null } {
  const parsed = newNature === "SOURCE_CODE" ? parseGitRepositoryUrl(prev.uri) : null;
  if (isEditing) {
    return { nextForm: { ...prev, nature: newNature }, parsed };
  }
  return {
    parsed,
    nextForm: {
      ...prev,
      nature: newNature,
      scheme: parsed?.scheme ?? DEFAULT_SCHEME_BY_NATURE[newNature] ?? "git",
      alias:
        newNature === "SOURCE_CODE" && !aliasManuallyEdited && parsed?.alias
          ? parsed.alias
          : prev.alias,
      targetRef:
        newNature === "SOURCE_CODE" && parsed?.targetRef && !prev.targetRef.trim()
          ? parsed.targetRef
          : prev.targetRef,
      cgEnabled: newNature === "SOURCE_CODE",
    },
  };
}

export function applyUriChangeToForm(
  prev: WorkspaceSourceAttachFormState,
  val: string,
  aliasManuallyEdited: boolean,
): { readonly nextForm: WorkspaceSourceAttachFormState; readonly parsed: ParsedGitRepositoryUrl | null } {
  const isGit = prev.nature === "SOURCE_CODE";
  const parsed = isGit ? parseGitRepositoryUrl(val) : null;
  return {
    parsed,
    nextForm: {
      ...prev,
      uri: val,
      ...(isGit && parsed
        ? {
            scheme: parsed.scheme,
            alias: !aliasManuallyEdited && parsed.alias ? parsed.alias : prev.alias,
            targetRef: parsed.targetRef && !prev.targetRef.trim() ? parsed.targetRef : prev.targetRef,
          }
        : {}),
    },
  };
}

export type GitAccessMode = "PUBLIC" | "SSH_DEPLOY_KEY" | "PLATFORM_CONNECTOR";
export type DetectedGitProvider = "GITHUB" | "GITLAB" | "GENERIC_GIT";
export type GitUriGuardErrorCode =
  | "INVALID_SYNTAX"
  | "FLAG_INJECTION"
  | "FORBIDDEN_SCHEME"
  | "UNSAFE_HOST";

export interface ParsedGitRepositoryUrl {
  readonly provider: DetectedGitProvider;
  readonly scheme: "github" | "git";
  readonly alias: string;
  readonly targetRef: string | null;
  readonly isSshUri: boolean;
}

const SCP_GIT_URI_RE = /^([A-Za-z0-9._-]+)@([A-Za-z0-9.-]+):(.+)$/;
const SCHEME_PREFIX_RE = /^([a-zA-Z][a-zA-Z0-9+.-]*):/;
const ALLOWED_PROTOCOLS = new Set(["https:", "http:", "ssh:", "git:"]);
const FORBIDDEN_PREFIXES = [
  "file://",
  "ext::",
  "javascript:",
  "data:",
  "ftp://",
  "gopher://",
  "ldap://",
  "ldaps://",
];

function isUnsafeHostname(rawHost: string): boolean {
  const host = rawHost.trim().toLowerCase().replace(/^\[|\]$/g, "");
  if (!host) return true;
  if (
    host === "localhost" ||
    host.endsWith(".localhost") ||
    host === "0.0.0.0" ||
    host === "::1" ||
    host === "metadata.google.internal" ||
    host === "metadata.goog"
  ) {
    return true;
  }
  return /^127\./.test(host) || /^169\.254\./.test(host);
}

/** Client-side INV-2 syntax & anti-SSRF guard for Git repository URIs. */
export function validateGitRepositoryUriClient(rawUri: string): GitUriGuardErrorCode | null {
  const trimmed = rawUri.trim();
  if (!trimmed) return null;
  if (trimmed.startsWith("-")) return "FLAG_INJECTION";

  const lower = trimmed.toLowerCase();
  if (FORBIDDEN_PREFIXES.some((prefix) => lower.startsWith(prefix))) {
    return "FORBIDDEN_SCHEME";
  }

  if (/[\s\x00-\x1f\x7f]/.test(trimmed)) return "INVALID_SYNTAX";

  const scpMatch = SCP_GIT_URI_RE.exec(trimmed);
  if (scpMatch) {
    const host = scpMatch[2] ?? "";
    const repoPath = (scpMatch[3] ?? "").trim();
    if (!repoPath || repoPath.startsWith("-")) return "INVALID_SYNTAX";
    return isUnsafeHostname(host) ? "UNSAFE_HOST" : null;
  }

  const schemeMatch = SCHEME_PREFIX_RE.exec(trimmed);
  if (!schemeMatch) return "INVALID_SYNTAX";

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch (err: unknown) {
    void err;
    return "INVALID_SYNTAX";
  }
  if (!ALLOWED_PROTOCOLS.has(parsed.protocol.toLowerCase())) {
    return "FORBIDDEN_SCHEME";
  }
  return isUnsafeHostname(parsed.hostname) ? "UNSAFE_HOST" : null;
}

function detectProviderFromHost(host: string): {
  provider: DetectedGitProvider;
  scheme: "github" | "git";
} {
  const norm = host.trim().toLowerCase();
  if (norm === "github.com" || norm.endsWith(".github.com") || norm.includes("github")) {
    return { provider: "GITHUB", scheme: "github" };
  }
  // Persist FK-safe "git" scheme for GitLab & generic Git hosts (PG18 connector_schemes FK).
  if (norm === "gitlab.com" || norm.endsWith(".gitlab.com") || norm.includes("gitlab")) {
    return { provider: "GITLAB", scheme: "git" };
  }
  return { provider: "GENERIC_GIT", scheme: "git" };
}

/** Parse HTTPS/SSH/`git@` URL into provider, FK-safe scheme, inferred alias, and optional branch. */
export function parseGitRepositoryUrl(rawUri: string): ParsedGitRepositoryUrl | null {
  const trimmed = rawUri.trim();
  if (!trimmed || validateGitRepositoryUriClient(trimmed) !== null) return null;

  let host = "";
  let pathStr = "";
  let isSshUri = false;

  const scpMatch = SCP_GIT_URI_RE.exec(trimmed);
  if (scpMatch) {
    host = scpMatch[2] ?? "";
    pathStr = scpMatch[3] ?? "";
    isSshUri = true;
  } else {
    try {
      const parsed = new URL(trimmed);
      host = parsed.hostname;
      pathStr = parsed.pathname;
      isSshUri = parsed.protocol.toLowerCase() === "ssh:";
    } catch (err: unknown) {
      void err;
      return null;
    }
  }

  let targetRef: string | null = null;
  const treeMatch = /(?:\/-\/tree|\/tree)\/(.+)$/.exec(pathStr);
  if (treeMatch && treeMatch[1]) {
    targetRef = decodeURIComponent(treeMatch[1].replace(/\/+$/, "")) || null;
    pathStr = pathStr.slice(0, treeMatch.index);
  }

  const segments = pathStr
    .split("/")
    .map((s) => s.trim())
    .filter(Boolean);
  const rawLast = segments.at(-1) ?? "";
  const alias = rawLast.replace(/\.git$/i, "");
  const { provider, scheme } = detectProviderFromHost(host);

  return { provider, scheme, alias, targetRef, isSshUri };
}

/** Filter enterprise connectors to Git-compatible kinds (`GITHUB`, `GITLAB`), matching provider first. */
export function filterCompatibleGitConnectors(
  connectors: readonly EnterpriseConnectorItemResponse[],
  detectedProvider: DetectedGitProvider | null,
): readonly EnterpriseConnectorItemResponse[] {
  const gitConnectors = connectors.filter(
    (c) => c.connector_kind === "GITHUB" || c.connector_kind === "GITLAB",
  );
  if (!detectedProvider || detectedProvider === "GENERIC_GIT") {
    return gitConnectors;
  }
  return [...gitConnectors].sort((a, b) => {
    const aMatch = a.connector_kind === detectedProvider ? 0 : 1;
    const bMatch = b.connector_kind === detectedProvider ? 0 : 1;
    return aMatch - bMatch;
  });
}

/** Infer initial Git access selector mode when editing an existing `SOURCE_CODE` datasource. */
export function inferInitialGitAccessMode(
  ds: WorkspaceDatasourceItemResponse | null,
): GitAccessMode {
  if (!ds) return "PUBLIC";
  if (ds.connector_id) return "PLATFORM_CONNECTOR";
  if (ds.ssh_public_key || ds.ssh_key_fingerprint) return "SSH_DEPLOY_KEY";
  const trimmed = ds.uri.trim().toLowerCase();
  if (trimmed.startsWith("ssh://") || SCP_GIT_URI_RE.test(ds.uri.trim())) {
    return "SSH_DEPLOY_KEY";
  }
  return "PUBLIC";
}
