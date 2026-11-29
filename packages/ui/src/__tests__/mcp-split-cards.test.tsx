// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AdminMcpTestBenchCard,
  RemoteServiceTestBenchAndMcpExposureView,
  SpaceGovernedMcpExposureCard,
  type RemoteServiceTestBenchLabels,
} from "../index";

const LABELS_EN: RemoteServiceTestBenchLabels = {
  heading: "MCP Remote Test Bench",
  testAndDiscoverCta: "Test & Discover",
  testingInProgressCta: "Testing…",
  testingInProgressNotice: "Running 4-step verification…",
  activateConnectorCta: "Activate service",
  activateDisabledReason: "Run step 1-4 verification first.",
  testWithPersonalTokenCta: "Test with personal token",
  mcpExposureHeading: "Governed MCP Exposure",
  exposeMcpToggleLabel: "Expose governed tools to IDE",
  mcpIdeBadge: "IDE MCP",
  ipProtectionNotice: "IP protection active: prompts remain inside ORCIA.",
  stepLabels: {
    "1_NETWORK_TLS_ANTI_SSRF": "Network TLS & Anti-SSRF",
    "2_AUTHENTICATION": "Authentication",
    "3_CONTRACT_DISCOVERY": "Contract Discovery",
    "4_HOT_DRY_RUN": "Hot Dry Run",
  },
  statusLabels: {
    PASS: "PASS",
    FAIL: "FAIL",
    WAITING_USER_PASSTHROUGH_TOKEN: "TOKEN REQUIRED",
    SKIPPED: "SKIPPED",
  },
};

afterEach(() => {
  cleanup();
});

describe("Story 33.2b — AdminMcpTestBenchCard & SpaceGovernedMcpExposureCard split", () => {
  it("renders AdminMcpTestBenchCard independently with 4-step bench and discovered tools", () => {
    const onRun = vi.fn();
    render(
      <AdminMcpTestBenchCard
        endpointUrl="https://mcp.internal.test/sse"
        steps={[
          {
            stepNumber: 1,
            stepCode: "1_NETWORK_TLS_ANTI_SSRF",
            status: "PASS",
            detailFr: "TLS OK",
          },
        ]}
        discoveredCapabilities={[
          {
            toolName: "search_documents",
            qualification: "READ_ONLY",
            badgeFr: "Read-only",
          },
        ]}
        canActivate={true}
        labels={LABELS_EN}
        onRunTestBench={onRun}
      />,
    );

    expect(screen.getByTestId("outbound-mcp-server-card")).toBeDefined();
    expect(screen.queryByTestId("governed-mcp-exposure-panel")).toBeNull();
    expect(screen.getByTestId("test-bench-step-1")).toBeDefined();
    expect(screen.getByTestId("discovered-tool-search_documents")).toBeDefined();

    fireEvent.click(screen.getByTestId("run-test-bench-btn"));
    expect(onRun).toHaveBeenCalledTimes(1);
  });

  it("renders SpaceGovernedMcpExposureCard independently without Admin test bench", () => {
    const onToggle = vi.fn();
    render(
      <SpaceGovernedMcpExposureCard
        mcpExposed={false}
        exposedToolNames={["agent.qualif"]}
        labels={LABELS_EN}
        onToggleMcpExposure={onToggle}
      />,
    );

    expect(screen.getByTestId("governed-mcp-exposure-panel")).toBeDefined();
    expect(screen.queryByTestId("outbound-mcp-server-card")).toBeNull();
    expect(screen.getByTestId("exposed-mcp-tool-agent.qualif")).toBeDefined();

    fireEvent.click(screen.getByTestId("toggle-mcp-exposure-checkbox"));
    expect(onToggle).toHaveBeenCalledWith(true);
  });

  it("keeps RemoteServiceTestBenchAndMcpExposureView backward-compatible", () => {
    render(
      <RemoteServiceTestBenchAndMcpExposureView
        endpointUrl="https://mcp.internal.test/sse"
        steps={[]}
        discoveredCapabilities={[]}
        canActivate={false}
        mcpExposed={true}
        exposedToolNames={["search_docs"]}
        labels={LABELS_EN}
        onRunTestBench={vi.fn()}
      />,
    );
    expect(screen.getByTestId("outbound-mcp-server-card")).toBeDefined();
    expect(screen.getByTestId("governed-mcp-exposure-panel")).toBeDefined();
  });
});
