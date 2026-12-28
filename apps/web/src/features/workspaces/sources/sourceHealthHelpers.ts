import type {
  EnterpriseConnectorItemResponse,
  WorkspaceDatasourceItemResponse,
} from "@orcia/api-client";
import type { Epic18SourcesLabels } from "../../../i18n/locales/workspace_sources_labels";

export type UnifiedSourceHealth =
  | "HEALTHY"
  | "INDEXING"
  | "PENDING"
  | "STALE"
  | "PAUSED"
  | "ERROR";

export interface UnifiedSourceHealthView {
  readonly status: UnifiedSourceHealth;
  readonly label: string;
  readonly tone: "emerald" | "cobalt" | "amber" | "crimson" | "neutral";
  readonly isPaused: boolean;
  readonly isError: boolean;
}

/** Resolve single non-contradictory health status for a workspace source (`INV-4`). */
export function resolveUnifiedSourceHealth(
  ds: WorkspaceDatasourceItemResponse,
  copy: Epic18SourcesLabels,
): UnifiedSourceHealthView {
  const syncStatus = (ds.sync_status ?? "ACTIVE") as string;
  const freshness = ds.freshness_status ?? "PENDING_INITIAL_SYNC";
  const cgEnabled = Boolean(ds.codegraph_enabled);
  const cgStatus = ds.codegraph_status ?? "DISABLED";

  const isPaused =
    syncStatus === "PAUSED_REFERENT_RENEWAL_REQUIRED" ||
    syncStatus === "PAUSED" ||
    (cgEnabled && cgStatus === "PAUSED_REFERENT_RENEWAL_REQUIRED");
  if (isPaused) {
    return {
      status: "PAUSED",
      label: copy.freshnessStatuses.paused,
      tone: "amber",
      isPaused: true,
      isError: false,
    };
  }

  const isError = freshness === "SYNC_ERROR" || (cgEnabled && cgStatus === "ERROR");
  if (isError) {
    return {
      status: "ERROR",
      label: copy.freshnessStatuses.syncError,
      tone: "crimson",
      isPaused: false,
      isError: true,
    };
  }

  if (cgEnabled && cgStatus === "INDEXING") {
    return {
      status: "INDEXING",
      label: copy.freshnessStatuses.indexing,
      tone: "cobalt",
      isPaused: false,
      isError: false,
    };
  }

  if (freshness === "STALE") {
    return {
      status: "STALE",
      label: copy.freshnessStatuses.stale,
      tone: "amber",
      isPaused: false,
      isError: false,
    };
  }

  if (freshness === "PENDING_INITIAL_SYNC" || freshness === "AWAITING_EMBEDDING_MODEL") {
    return {
      status: "PENDING",
      label: copy.freshnessStatuses.pendingInitial,
      tone: "cobalt",
      isPaused: false,
      isError: false,
    };
  }

  return {
    status: "HEALTHY",
    label: copy.freshnessStatuses.synced,
    tone: "emerald",
    isPaused: false,
    isError: false,
  };
}

/** Map raw `source_nature` enum to localized label (never expose raw enums in UI). */
export function getLocalizedNatureLabel(
  nature: string | null | undefined,
  copy: Epic18SourcesLabels,
): string {
  switch (nature) {
    case "WORK_TRACKER":
      return copy.filters.tracker;
    case "SOURCE_CODE":
      return copy.filters.code;
    case "RELATIONAL_SCHEMA":
      return copy.filters.schema;
    case "DOCUMENT_KB":
    default:
      return copy.filters.docKb;
  }
}

const PROVIDER_ORDER = ["GitHub", "GitLab", "Jira", "Confluence"] as const;

/** Build provider-accurate delegation banner text from workspace datasources and connectors. */
export function formatProviderDelegationBanner(
  connectors: readonly EnterpriseConnectorItemResponse[],
  datasources: readonly WorkspaceDatasourceItemResponse[],
  labels: {
    readonly genericFallback: string;
    readonly withProvidersTemplate: string;
  },
): string {
  const detected = new Set<string>();

  for (const conn of connectors) {
    if (conn.connector_kind === "GITHUB") detected.add("GitHub");
    else if (conn.connector_kind === "GITLAB") detected.add("GitLab");
    else if (conn.connector_kind === "JIRA") detected.add("Jira");
    else if (conn.connector_kind === "CONFLUENCE") detected.add("Confluence");
  }

  for (const ds of datasources) {
    const scheme = (ds.scheme || "").toLowerCase();
    const uri = (ds.uri || "").toLowerCase();
    if (scheme === "github" || uri.includes("github")) detected.add("GitHub");
    else if (scheme === "gitlab" || (scheme === "git" && uri.includes("gitlab"))) detected.add("GitLab");
    else if (scheme === "jira") detected.add("Jira");
    else if (scheme === "confluence") detected.add("Confluence");
  }

  const ordered = PROVIDER_ORDER.filter((p) => detected.has(p));
  if (ordered.length === 0) return labels.genericFallback;
  return labels.withProvidersTemplate.replace("{providers}", ordered.join(" / "));
}
