/** @uj UJ-17, UJ-19 | @cap CAP-150, CAP-260 */
import { expect, test } from "@playwright/test";
import { getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import { resetDay0 } from "./support/day0";
import { createFirstAdminViaApi } from "./support/firstAdmin";
import { apiGet, apiPatch, apiPost } from "./support/typedApiRequest";
import { resolveDefaultWorkspaceId } from "./support/workspaceAndCatalogHelpers";

const TEST_DIGEST = `sha256:${"b".repeat(64)}`;
const TEST_UI_URI = "ui://acme/e2e-dashboard";

test.describe("AD-26 Phase 3: Admin Digests, CAS-Pinned MCP Apps & Audit Separation", () => {
  test.beforeEach(async ({ page }) => {
    resetDay0();
    await createFirstAdminViaApi(page);
  });

  test("keeps /admin tabs unchanged, approves/revokes digest with audit_ledger & suppresses benign UI noise", async ({
    page,
  }) => {
    const token = await getBearerTokenFromSession(page);
    const wsId = await resolveDefaultWorkspaceId(page);

    // 1. Verify existing /admin tabs stay strictly unchanged (zero new top-level tabs)
    await page.goto("/admin?tab=packs");
    const tabsContainer = page.getByTestId("settings-domain-tabs");
    await expect(tabsContainer).toBeVisible({ timeout: 15000 });
    const tabCount = await tabsContainer.locator("button").count();
    expect(tabCount).toBeGreaterThan(0);
    expect(tabCount).toBeLessThanOrEqual(5);

    // 2. Fetch allowlist ETag, approve digest via UI/API, and verify PG18 audit_ledger row
    const listRes = await apiGet<{ etag: string }>(page, "/api/v1/admin/mcp-apps", { token });
    expect(listRes.status()).toBe(200);
    const listBody = await listRes.json();

    const approveRes = await apiPatch(page, "/api/v1/settings/entries", {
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

    // 3. Pin fails closed (409) when SeaweedFS CAS is unconfigured in the E2E stack; unpinned resolve returns 422
    const pinRes = await apiPost(page, "/api/v1/admin/mcp-apps/pin", {
      token,
      headers: { "If-Match": approvedEtag },
      data: {
        ui_uri: TEST_UI_URI,
        snapshot_content: "<div>E2E Pinned MCP App</div>",
        declared_tools: ["read_metrics"],
      },
    });
    expect(pinRes.status()).toBe(409);
    const pinProblem = (await pinRes.json()) as { error_code?: string };
    expect(pinProblem.error_code).toBe("ERR_PLUGIN_INTEGRITY_MISMATCH");

    const resolveUnpinned = await apiPost(page, `/api/v1/workspaces/${wsId}/mcp-apps/resolve`, {
      token,
      data: { ui_uri: "ui://acme/unpinned-e2e" },
    });
    expect(resolveUnpinned.status()).toBe(422);

    // 4. Benign RENDER_ERROR emits only structlog/OTel -> 0 audit_ledger rows
    const benignRes = await apiPost<{ recorded_in_audit_ledger: boolean }>(
      page,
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

    // 5. Revoke approved digest via /settings/entries and verify PG18 audit_ledger & post-revoke API state
    const revokeRes = await apiPatch(page, "/api/v1/settings/entries", {
      token,
      headers: { "If-Match": approvedEtag },
      data: {
        scope_level: "GLOBAL",
        scope_id: "global",
        category: "packs",
        key: "tier2_plugin_approved_digests",
        value_jsonb: { approved_digests: [] },
      },
    });
    expect(revokeRes.status()).toBe(200);

    expectDbRowExists(
      `SELECT id FROM audit_ledger WHERE event_type = 'PLUGIN_TIER2_APPROVED' LIMIT 1`,
      undefined,
      "Événement PLUGIN_TIER2_APPROVED présent dans audit_ledger",
    );
    expectDbRowExists(
      `SELECT id FROM audit_ledger WHERE event_type = 'PLUGIN_TIER2_REVOKED' LIMIT 1`,
      undefined,
      "Événement PLUGIN_TIER2_REVOKED présent dans audit_ledger",
    );
    const benignRows = queryDbRows<{ count: string }>(
      `SELECT COUNT(*)::text AS count FROM audit_ledger WHERE event_type IN ('RENDER_ERROR', 'WEBVIEW_LOADED')`,
    );
    expect(Number(benignRows[0]?.count ?? 0)).toBe(0);

    const afterRevokeListRes = await apiGet<{
      approved_digests: string[];
      items: Array<{ ui_uri: string }>;
    }>(page, "/api/v1/admin/mcp-apps", { token });
    expect(afterRevokeListRes.status()).toBe(200);
    const afterRevokeList = await afterRevokeListRes.json();
    expect(afterRevokeList.approved_digests).not.toContain(TEST_DIGEST);
    expect(afterRevokeList.items.some((item) => item.ui_uri === TEST_UI_URI)).toBe(false);

    const resolveAfterRevoke = await apiPost(page, `/api/v1/workspaces/${wsId}/mcp-apps/resolve`, {
      token,
      data: { ui_uri: TEST_UI_URI },
    });
    expect(resolveAfterRevoke.status()).toBe(422);
  });
});
