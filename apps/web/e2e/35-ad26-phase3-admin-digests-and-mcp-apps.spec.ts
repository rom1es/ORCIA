/** @uj UJ-17, UJ-19 | @cap CAP-150, CAP-260 */
import { expect, test } from "@playwright/test";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { createFirstAdminViaApi, E2E_ADMIN } from "./support/firstAdmin";
import { apiDelete, apiGet, apiPatch, apiPost } from "./support/typedApiRequest";
import { resolveDefaultWorkspaceId } from "./support/workspaceAndCatalogHelpers";

const TEST_DIGEST = `sha256:${"b".repeat(64)}`;
const TEST_UI_URI = "ui://acme/e2e-dashboard";

test.describe("AD-26 Phase 3: Admin Digests, CAS-Pinned MCP Apps & Audit Separation", () => {
  test.beforeAll(async ({ request }) => {
    await resetDay0(request);
    await createFirstAdminViaApi(request);
  });

  test("keeps /admin tabs unchanged, approves/revokes digest with audit_ledger & suppresses benign UI noise", async ({
    page,
    request,
  }) => {
    const token = await getBearerTokenFromSession(request, E2E_ADMIN);
    const wsId = await resolveDefaultWorkspaceId(request, token);

    // 1. Verify existing /admin (settings) tabs stay strictly unchanged (zero new top-level tabs)
    await page.goto("/settings?tab=packs");
    const tabs = page.getByTestId("settings-domain-tabs").locator("button");
    const tabCount = await tabs.count();
    expect(tabCount).toBeLessThanOrEqual(5);

    // 2. Fetch allowlist ETag, approve digest via UI/API, and verify PG18 audit_ledger row
    const listRes = await apiGet<{ etag: string }>(request, "/api/v1/admin/mcp-apps", { token });
    expect(listRes.status()).toBe(200);
    const listBody = await listRes.json();

    const approveRes = await apiPatch(request, "/api/v1/settings/entries", {
      token,
      headers: { "If-Match": listBody.etag },
      data: {
        scope_level: "GLOBAL",
        scope_id: "global",
        category: "packs",
        key: "tier2_plugin_approved_digests",
        value_jsonb: { approved_digests: [TEST_DIGEST] },
      },
    });
    expect(approveRes.status()).toBe(200);
    const approvedEtag = approveRes.headers()["etag"] ?? approveRes.headers()["ETag"] ?? "";

    // 3. Pin an MCP App ui:// snapshot and verify resolve 200 vs unpinned 422
    const pinRes = await apiPost(request, "/api/v1/admin/mcp-apps/pin", {
      token,
      headers: { "If-Match": approvedEtag },
      data: {
        ui_uri: TEST_UI_URI,
        snapshot_content: "<div>E2E Pinned MCP App</div>",
        declared_tools: ["read_metrics"],
      },
    });
    expect(pinRes.status()).toBe(200);

    const resolveOk = await apiPost(request, `/api/v1/workspaces/${wsId}/mcp-apps/resolve`, {
      token,
      data: { ui_uri: TEST_UI_URI },
    });
    expect(resolveOk.status()).toBe(200);

    const resolveUnpinned = await apiPost(request, `/api/v1/workspaces/${wsId}/mcp-apps/resolve`, {
      token,
      data: { ui_uri: "ui://acme/unpinned-e2e" },
    });
    expect(resolveUnpinned.status()).toBe(422);

    // 4. Benign RENDER_ERROR emits only structlog/OTel -> 0 audit_ledger rows
    const benignRes = await apiPost<{ recorded_in_audit_ledger: boolean }>(
      request,
      `/api/v1/workspaces/${wsId}/plugin-security-events`,
      {
        token,
        data: {
          event_kind: "RENDER_ERROR",
          plugin_id: "orcia.builtin.mermaid",
          detail: "Syntax error in line 1",
        },
      },
    );
    expect(benignRes.status()).toBe(202);
    const benignJson = await benignRes.json();
    expect(benignJson.recorded_in_audit_ledger).toBe(false);

    // 5. Revoke pinned MCP App and verify PG18 persistence across audit_ledger & platform_settings
    const revokeRes = await apiDelete(
      request,
      `/api/v1/admin/mcp-apps/pin?ui_uri=${encodeURIComponent(TEST_UI_URI)}`,
      {
        token,
        headers: { "If-Match": pinRes.headers()["etag"] ?? "" },
      },
    );
    expect(revokeRes.status()).toBe(200);

    await expectDbRowExists(
      `SELECT id FROM audit_ledger WHERE event_type = 'PLUGIN_TIER2_APPROVED' LIMIT 1`,
      [],
    );
    await expectDbRowExists(
      `SELECT id FROM audit_ledger WHERE event_type = 'PLUGIN_TIER2_REVOKED' LIMIT 1`,
      [],
    );
    const benignRows = queryDbRows<{ count: string }>(
      `SELECT COUNT(*)::text AS count FROM audit_ledger WHERE event_type IN ('RENDER_ERROR', 'WEBVIEW_LOADED')`,
    );
    expect(Number(benignRows[0]?.count ?? 0)).toBe(0);
    await expectDbRowExists(
      `SELECT key FROM platform_settings WHERE key = 'tier2_plugin_approved_digests' LIMIT 1`,
      [],
    );
  });
});
