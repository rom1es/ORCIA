import type { createRequestJson } from "../helpers";

type RequestJsonFn = ReturnType<typeof createRequestJson>;

export interface PinnedMcpAppItem {
  readonly ui_uri: string;
  readonly asset_sha256: string;
  readonly cas_object_key: string;
  readonly mime_type: string;
  readonly sri: string;
  readonly allow_wasm: boolean;
  readonly declared_tools: readonly string[];
  readonly pinned_by: string;
  readonly pinned_at_iso: string;
  readonly etag?: string | null;
}

export interface AdminMcpAppListResult {
  readonly items: readonly PinnedMcpAppItem[];
  readonly approved_digests: readonly string[];
  readonly execute_approved_digests?: readonly string[];
  readonly etag?: string | null;
}

export interface PinMcpAppInput {
  readonly ui_uri: string;
  readonly snapshot_content: string;
  readonly mime_type?: string;
  readonly allow_wasm?: boolean;
  readonly declared_tools?: readonly string[];
  readonly actor_persona?: string | null;
}

export interface ResolveMcpAppInput {
  readonly ui_uri: string;
  readonly upstream_sha256?: string | null;
}

export interface ResolveMcpAppResult {
  readonly ui_uri: string;
  readonly asset_sha256: string;
  readonly cas_object_key: string;
  readonly mime_type: string;
  readonly sri: string;
  readonly allow_wasm: boolean;
  readonly declared_tools: readonly string[];
  readonly content: string;
  readonly csp_header: string;
}

export interface PluginSecurityEventInput {
  readonly event_kind: "WEBVIEW_LOADED" | "RENDER_ERROR" | "SECURITY_VIOLATION";
  readonly plugin_id: string;
  readonly bundle_id?: string | null;
  readonly asset_sha256?: string | null;
  readonly detail?: string;
  readonly tool_name?: string | null;
  readonly violation_code?: string | null;
}

export interface PluginSecurityEventResult {
  readonly accepted: boolean;
  readonly event_kind: string;
  readonly recorded_in_audit_ledger: boolean;
  readonly deduplicated: boolean;
  readonly error_fingerprint_sha256?: string | null;
}

export function buildWorkspacePackPluginAssetUrl(
  baseUrl: string,
  workspaceId: string,
  bundleId: string,
  assetSha256: string,
): string {
  const prefix = baseUrl.replace(/\/+$/, "");
  const cleanSha = encodeURIComponent(assetSha256.trim());
  return `${prefix}/api/v1/workspaces/${encodeURIComponent(workspaceId)}/packs/${encodeURIComponent(bundleId)}/plugin-assets/${cleanSha}`;
}

export function createPluginAssetsDomainClient(requestJson: RequestJsonFn, baseUrl: string) {
  return {
    listAdminMcpApps(): Promise<AdminMcpAppListResult> {
      return requestJson<AdminMcpAppListResult>("/api/v1/admin/mcp-apps");
    },
    pinAdminMcpApp(payload: PinMcpAppInput, ifMatch?: string): Promise<PinnedMcpAppItem> {
      return requestJson<PinnedMcpAppItem>(
        "/api/v1/admin/mcp-apps/pin",
        "POST",
        payload,
        ifMatch ? { "If-Match": ifMatch } : undefined,
      );
    },
    revokeAdminMcpApp(
      uiUri: string,
      ifMatch?: string,
    ): Promise<{ readonly ui_uri: string; readonly revoked: boolean; readonly etag?: string }> {
      return requestJson<{
        readonly ui_uri: string;
        readonly revoked: boolean;
        readonly etag?: string;
      }>(
        `/api/v1/admin/mcp-apps/pin?ui_uri=${encodeURIComponent(uiUri)}`,
        "DELETE",
        undefined,
        ifMatch ? { "If-Match": ifMatch } : undefined,
      );
    },
    resolveWorkspaceMcpApp(
      workspaceId: string,
      payload: ResolveMcpAppInput,
    ): Promise<ResolveMcpAppResult> {
      return requestJson<ResolveMcpAppResult>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/mcp-apps/resolve`,
        "POST",
        payload,
      );
    },
    reportPluginSecurityEvent(
      workspaceId: string,
      payload: PluginSecurityEventInput,
    ): Promise<PluginSecurityEventResult> {
      return requestJson<PluginSecurityEventResult>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/plugin-security-events`,
        "POST",
        payload,
      );
    },
    getWorkspacePackPluginAssetUrl(
      workspaceId: string,
      bundleId: string,
      assetSha256: string,
    ): string {
      return buildWorkspacePackPluginAssetUrl(baseUrl, workspaceId, bundleId, assetSha256);
    },
    patchTier2PluginAllowlist(
      approvedDigests: readonly string[],
      ifMatch: string,
      pinnedMcpApps?: Record<string, unknown>,
      executeApprovedDigests?: readonly string[],
    ): Promise<{ readonly etag: string; readonly value_jsonb: Record<string, unknown> }> {
      const valueJsonb: Record<string, unknown> = {
        approved_digests: [...approvedDigests],
      };
      if (executeApprovedDigests) {
        valueJsonb.execute_approved_digests = [...executeApprovedDigests];
      }
      if (pinnedMcpApps) {
        valueJsonb.pinned_mcp_apps = pinnedMcpApps;
      }
      return requestJson<{ readonly etag: string; readonly value_jsonb: Record<string, unknown> }>(
        "/api/v1/settings/entries",
        "PATCH",
        {
          scope_level: "GLOBAL",
          scope_id: "global",
          category: "packs",
          key: "tier2_plugin_approved_digests",
          value_jsonb: valueJsonb,
        },
        { "If-Match": ifMatch },
      );
    },
  };
}
