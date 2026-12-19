import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminMcpAppPinningPanel } from "../features/admin/connectors/AdminMcpAppPinningPanel";
import { Tier2PluginGovernancePanel } from "../features/settings/packs/Tier2PluginGovernancePanel";
import { PluginRuntimeTierBadges } from "../features/spaces/PluginRuntimeTierBadges";
import { VALID_SETTINGS_TABS } from "../routes/settings";
import { useAuthSessionStore } from "../stores/authSessionStore";

const DIGEST_A = `sha256:${"a".repeat(64)}`;

describe("AD-26 Phase 3 Admin & Space plugin governance UI (REQ-15, REQ-16)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthSessionStore.setState({
      roles: ["PLATFORM_ADMIN"],
      readOnlyObserver: false,
    });
  });

  it("keeps top-level /admin settings tabs strictly unchanged (zero new tabs)", () => {
    expect(VALID_SETTINGS_TABS).toEqual([
      "iam",
      "authentication",
      "models",
      "packs",
      "connectors",
    ]);
  });

  it("renders Runtime Tier badges, SHA-256 digest, and declared scopes in Space views", () => {
    render(
      <PluginRuntimeTierBadges
        isFr={false}
        plugins={[
          {
            pluginId: "acme.chart",
            runtimeTier: "TIER_2_WEBVIEW",
            pinnedSha256: DIGEST_A,
            declaredScopes: ["read"],
          },
        ]}
      />,
    );

    const badge = screen.getByTestId("plugin-tier-badge-acme.chart");
    expect(badge.textContent).toContain("TIER_2_WEBVIEW");
    expect(badge.textContent).toContain("aaaaaaaaaa");
    expect(badge.textContent).toContain("read");
  });

  it("approves and revokes Tier 2 digest with If-Match in Tier2PluginGovernancePanel", async () => {
    const fetchCalls: Array<{ url: string; method: string; ifMatch: string | null }> = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        const method = init?.method ?? "GET";
        const headers = new Headers(init?.headers);
        fetchCalls.push({ url, method, ifMatch: headers.get("If-Match") });

        if (url.includes("/api/v1/admin/mcp-apps") && method === "GET") {
          return new Response(
            JSON.stringify({ items: [], approved_digests: [], etag: 'W/"v1"' }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        if (url.includes("/api/v1/settings/entries") && method === "PATCH") {
          const body = JSON.parse(String(init?.body ?? "{}")) as {
            value_jsonb: { approved_digests: string[] };
          };
          return new Response(
            JSON.stringify({
              etag: 'W/"v2"',
              value_jsonb: body.value_jsonb,
            }),
            { status: 200, headers: { "Content-Type": "application/json" } },
          );
        }
        return new Response(JSON.stringify({}), { status: 404 });
      }),
    );

    render(<Tier2PluginGovernancePanel isFr={false} />);

    await waitFor(() => {
      expect(
        (screen.getByTestId("tier2-approve-digest-btn") as HTMLButtonElement).disabled ||
          screen.getByTestId("tier2-digest-input"),
      ).toBeTruthy();
    });

    fireEvent.change(screen.getByTestId("tier2-digest-input"), { target: { value: DIGEST_A } });
    fireEvent.click(screen.getByTestId("tier2-approve-digest-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("tier2-approved-digests-list").textContent).toContain(DIGEST_A);
    });
    const patchCall = fetchCalls.find((c) => c.method === "PATCH");
    expect(patchCall?.ifMatch).toBe('W/"v1"');

    fireEvent.click(screen.getByTestId(`tier2-revoke-digest-btn-${"a".repeat(8)}`));
    await waitFor(() => {
      expect(screen.queryByTestId("tier2-approved-digests-list")).toBeNull();
    });
  });

  it("hides mutation controls in read-only observer mode", () => {
    useAuthSessionStore.setState({ roles: ["WORKSPACE_MEMBER"], readOnlyObserver: true });
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ items: [], approved_digests: [], etag: 'W/"v1"' }), { status: 200 })),
    );
    render(<Tier2PluginGovernancePanel isFr={false} />);
    expect(screen.getByTestId("tier2-governance-readonly-notice")).toBeTruthy();
    expect(screen.queryByTestId("tier2-approve-digest-btn")).toBeNull();

    render(<AdminMcpAppPinningPanel isFr={false} canMutate={false} />);
    expect(screen.queryByTestId("admin-mcp-pin-submit-btn")).toBeNull();
  });
});
