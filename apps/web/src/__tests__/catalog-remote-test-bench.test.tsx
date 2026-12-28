import type { ControlCenterDatasourceItem } from "@orcia/ui";
import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useCatalogRemoteTestBench } from "../features/catalog/useCatalogRemoteTestBench";
import { DICTIONARIES, formatI18nTemplate } from "../i18n";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { getRecordedVitestApiCalls } from "./setup/mockBackendState";

const PRIMARY_DATASOURCE: ControlCenterDatasourceItem = {
  id: "ds-1",
  workspaceName: "ws-alpha",
  alias: "GitLab Interne",
  scheme: "https",
  uri: "https://gitlab.interne.local/api/v4",
  executionIdentity: "SERVICE_ACCOUNT",
  freshnessTtlDays: 7,
  tripartiteStatus: "ALIGNED",
};

const SAMPLE_DATASOURCES: readonly ControlCenterDatasourceItem[] = [
  PRIMARY_DATASOURCE,
];

describe("useCatalogRemoteTestBench", () => {
  it("skips initial MCP exposure fetch when unauthenticated and keeps initial canActivateConnector state", () => {
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: false,
      accessToken: null,
    });
    const setFeedback = vi.fn();

    const emptyHook = renderHook(() =>
      useCatalogRemoteTestBench({
        datasources: [],
        isFr: true,
        setFeedback,
      }),
    );
    expect(emptyHook.result.current.canActivateConnector).toBe(false);
    expect(emptyHook.result.current.mcpExposed).toBe(false);
    expect(getRecordedVitestApiCalls().some((c) => c.path === "/api/v1/mcp/exposure")).toBe(false);

    const seededHook = renderHook(() =>
      useCatalogRemoteTestBench({
        datasources: SAMPLE_DATASOURCES,
        workspaceSlug: "  ",
        isFr: true,
        setFeedback,
      }),
    );
    expect(seededHook.result.current.canActivateConnector).toBe(true);
    expect(setFeedback).not.toHaveBeenCalled();
  });

  it("hydrates MCP exposure state, runs remote test bench successfully, and activates/toggles MCP", async () => {
    const frCat = DICTIONARIES.fr.featureAdminCatalogSettings.catalog;
    const setFeedback = vi.fn();

    const { result } = renderHook(() =>
      useCatalogRemoteTestBench({
        datasources: SAMPLE_DATASOURCES,
        workspaceSlug: "ws-alpha",
        isFr: true,
        setFeedback,
      }),
    );

    await waitFor(() => {
      expect(result.current.exposedToolNames).toEqual([
        "assistant.ask",
        "agent.invoke",
        "agent.list_exposed",
      ]);
    });
    expect(result.current.mcpExposed).toBe(false);

    act(() => {
      result.current.handleRunRemoteTestBench();
    });

    await waitFor(() => {
      expect(result.current.isTesting).toBe(false);
      expect(result.current.testBenchSteps).toHaveLength(4);
    });
    expect(result.current.discoveredCapabilities).toEqual([
      {
        toolName: "search_documents",
        qualification: "READ_ONLY",
        badgeFr: "Lecture seule",
      },
      {
        toolName: "propose_draft_update",
        qualification: "WRITE_STAGED_REQUIRED",
        badgeFr: "Validation humaine requise",
      },
    ]);
    expect(result.current.canActivateConnector).toBe(true);
    expect(setFeedback).toHaveBeenCalledWith(
      formatI18nTemplate(frCat.testingConnectionTemplate, {
        url: PRIMARY_DATASOURCE.uri,
      }),
    );
    expect(setFeedback).toHaveBeenCalledWith({
      tone: "emerald",
      message: formatI18nTemplate(frCat.testBenchVerifiedTemplate, {
        url: PRIMARY_DATASOURCE.uri,
      }),
    });

    act(() => {
      result.current.handleActivateRemoteService();
    });
    await waitFor(() => {
      expect(result.current.mcpExposed).toBe(true);
      expect(result.current.isSavingMcp).toBe(false);
    });
    expect(result.current.exposedToolNames).toContain("agent.remote-connector-service");
    expect(setFeedback).toHaveBeenCalledWith(frCat.remoteActivatedBanner);

    act(() => {
      result.current.handleToggleMcp(false);
    });
    await waitFor(() => {
      expect(result.current.mcpExposed).toBe(false);
      expect(result.current.isSavingMcp).toBe(false);
    });
    expect(setFeedback).toHaveBeenCalledWith(frCat.mcpDisabledBanner);

    act(() => {
      result.current.handleToggleMcp(true);
    });
    await waitFor(() => {
      expect(result.current.mcpExposed).toBe(true);
      expect(result.current.isSavingMcp).toBe(false);
    });
    expect(result.current.exposedToolNames).toContain("agent.governed-mcp-connector");
    expect(setFeedback).toHaveBeenCalledWith(frCat.mcpEnabledBanner);
  });

  it("handles incomplete test bench, fallback names/URLs, and RFC 9457 errors across GET/POST/PUT", async () => {
    const enCat = DICTIONARIES.en.featureAdminCatalogSettings.catalog;
    const setFeedback = vi.fn();
    const originalFetch = globalThis.fetch;

    let failExposureGet = true;
    let testBenchMode: "incomplete" | "error" = "incomplete";
    let failExposurePut = true;

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
        const method = (init?.method ?? "GET").toUpperCase();

        if (url.includes("/api/v1/mcp/exposure") && method === "GET" && failExposureGet) {
          return new Response(
            JSON.stringify({
              type: "about:blank",
              title: "Exposure unavailable",
              status: 503,
              detail: "Exposure store unavailable",
              error_code: "ERR_MCP_EXPOSURE_UNAVAILABLE",
            }),
            { status: 503, headers: { "content-type": "application/problem+json" } },
          );
        }

        if (url.includes("/api/v1/settings/connectors/test-and-discover") && method === "POST") {
          if (testBenchMode === "incomplete") {
            return new Response(
              JSON.stringify({
                steps: null,
                discovered_capabilities: null,
                can_activate: false,
              }),
              { status: 200, headers: { "content-type": "application/json" } },
            );
          }
          return new Response(
            JSON.stringify({
              type: "about:blank",
              title: "Bad Gateway",
              status: 502,
              detail: "Remote MCP timeout",
              error_code: "ERR_REMOTE_TEST_BENCH_FAILED",
            }),
            { status: 502, headers: { "content-type": "application/problem+json" } },
          );
        }

        if (url.includes("/api/v1/mcp/exposure") && method === "PUT" && failExposurePut) {
          return new Response(
            JSON.stringify({
              type: "about:blank",
              title: "Validation failed",
              status: 422,
              detail: "Cannot expose remote service",
              error_code: "ERR_MCP_EXPOSURE_INVALID",
            }),
            { status: 422, headers: { "content-type": "application/problem+json" } },
          );
        }

        return originalFetch(input, init);
      });

    try {
      const { result } = renderHook(() =>
        useCatalogRemoteTestBench({
          datasources: [],
          isFr: false,
          setFeedback,
        }),
      );

      await waitFor(() => {
        expect(setFeedback).toHaveBeenCalledWith(
          expect.objectContaining({
            tone: "crimson",
            message: expect.stringContaining("Exposure store unavailable"),
          }),
        );
      });

      failExposureGet = false;
      testBenchMode = "incomplete";

      act(() => {
        result.current.handleRunRemoteTestBench();
      });
      await waitFor(() => {
        expect(result.current.isTesting).toBe(false);
        expect(setFeedback).toHaveBeenCalledWith({
          tone: "crimson",
          message: formatI18nTemplate(enCat.testBenchIncompleteTemplate, {
            url: "https://mcp.entreprise.interne/api",
          }),
        });
      });
      expect(result.current.testBenchSteps).toEqual([]);
      expect(result.current.discoveredCapabilities).toEqual([]);
      expect(result.current.canActivateConnector).toBe(false);

      testBenchMode = "error";
      act(() => {
        result.current.handleRunRemoteTestBench();
      });
      await waitFor(() => {
        expect(result.current.isTesting).toBe(false);
        expect(setFeedback).toHaveBeenCalledWith(
          expect.objectContaining({
            tone: "crimson",
            message: expect.stringContaining("Remote MCP timeout"),
          }),
        );
      });

      act(() => {
        result.current.handleToggleMcp(true);
      });
      await waitFor(() => {
        expect(result.current.isSavingMcp).toBe(false);
        expect(setFeedback).toHaveBeenCalledWith(
          expect.objectContaining({
            tone: "crimson",
            message: expect.stringContaining("Cannot expose remote service"),
          }),
        );
      });

      failExposurePut = false;
      act(() => {
        result.current.handleActivateRemoteService();
      });
      await waitFor(() => {
        expect(result.current.mcpExposed).toBe(true);
        expect(setFeedback).toHaveBeenCalledWith(enCat.remoteActivatedBanner);
      });
    } finally {
      fetchSpy.mockRestore();
    }
  });

  it("ignores delayed MCP exposure responses after unmount", async () => {
    const setFeedback = vi.fn();
    const originalFetch = globalThis.fetch;
    let resolvePending!: (resp: Response) => void;
    let rejectPending!: (err: unknown) => void;
    let callIdx = 0;

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation((input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
        if (url.includes("/api/v1/mcp/exposure")) {
          callIdx += 1;
          if (callIdx === 1) {
            return new Promise<Response>((resolve) => {
              resolvePending = resolve;
            });
          }
          return new Promise<Response>((_resolve, reject) => {
            rejectPending = reject;
          });
        }
        return originalFetch(input, init);
      });

    try {
      const firstMount = renderHook(() =>
        useCatalogRemoteTestBench({ datasources: [], isFr: true, setFeedback }),
      );
      firstMount.unmount();
      await act(async () => {
        resolvePending(
          new Response(
            JSON.stringify({ workspace_slug: "global", agents: [], exposed_tools: ["t1"], any_exposed: true }),
            { status: 200, headers: { "content-type": "application/json" } },
          ),
        );
      });

      const secondMount = renderHook(() =>
        useCatalogRemoteTestBench({ datasources: [], isFr: true, setFeedback }),
      );
      secondMount.unmount();
      await act(async () => {
        rejectPending(new Error("aborted"));
      });

      expect(setFeedback).not.toHaveBeenCalled();
    } finally {
      fetchSpy.mockRestore();
    }
  });
});
