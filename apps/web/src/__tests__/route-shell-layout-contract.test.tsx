// @vitest-environment jsdom
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { resetPersistedWorkflowsV2 } from "../features/processes/processStudioV2Storage";
import { isIntegratedLayoutRoute } from "../routes/__root";
import { resetAuthSessionStore } from "../stores/authSessionStore";
import {
  assertRouteLayoutContract,
  CONTRACT_WF_ID,
  CONTRACT_WS_ID,
  mountRouteThroughRealShell,
  PLATFORM_NAV_ITEMS,
  PLATFORM_ROUTES,
  PROCESS_ROUTES,
  seedRouteShellContractState,
  SPACE_NAV_ITEMS,
  SPACE_ROUTES,
} from "./route-shell-layout-contract.helpers";
import { resetVitestApiBackend } from "./vitest.setup";

describe("S6 — Route-Shell Layout Contract Suite", () => {
  beforeEach(() => {
    clearPlatformSetupStorage();
    clearSavedActiveScopeId();
    resetPersistedWorkflowsV2();
    resetAuthSessionStore();
    resetVitestApiBackend();
    seedRouteShellContractState();
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    clearPlatformSetupStorage();
    clearSavedActiveScopeId();
    resetPersistedWorkflowsV2();
    resetAuthSessionStore();
    resetVitestApiBackend();
  });

  describe("INV-LAYOUT-01: isIntegratedLayoutRoute default-on contract", () => {
    it.each([
      "/",
      "/cockpit",
      "/cockpit/",
      `/spaces/${CONTRACT_WS_ID}`,
      `/spaces/${CONTRACT_WS_ID}/assistant`,
      "/organization",
      "/glossary",
      "/finops",
      "/admin",
      "/help",
      "/profile",
      "/activity",
      `/processes/studio/${CONTRACT_WF_ID}`,
      "/processes/runs/run-123",
      "/processes/vsm/vsm-123",
      "/future-authenticated-route",
      "/login-history",
      "/bootstrap-check",
    ])("returns true for authenticated path %s", (pathname) => {
      expect(isIntegratedLayoutRoute(pathname)).toBe(true);
    });

    it.each([
      "/login",
      "/login/",
      "/login/sso",
      "/bootstrap",
      "/bootstrap/step-2",
      "/showcase",
      "/showcase/architecture",
      "/wizards",
      "/wizards/onboarding",
    ])("returns false only for legacy padded route %s", (pathname) => {
      expect(isIntegratedLayoutRoute(pathname)).toBe(false);
    });
  });

  describe("INV-CONTRACT-01: every authenticated route through real RootLayoutComponent -> ShellContainer -> Outlet", () => {
    it.each([...PLATFORM_ROUTES, ...SPACE_ROUTES, ...PROCESS_ROUTES])(
      "enforces integrated shell, single integrated header, and flex scroll chain on %s",
      async (route) => {
        await mountRouteThroughRealShell(route);
        const workspace = await screen.findByTestId(
          "four-zone-central-workspace",
          undefined,
          { timeout: 10000 },
        );
        await assertRouteLayoutContract(workspace, route);
      },
    );

    it("opens Process Studio in canvas mode by default with workflow-2d-canvas visible without clicking", async () => {
      await mountRouteThroughRealShell(`/processes/studio/${CONTRACT_WF_ID}`);
      const workspace = await screen.findByTestId(
        "four-zone-central-workspace",
        undefined,
        { timeout: 10000 },
      );
      await assertRouteLayoutContract(workspace, `/processes/studio/${CONTRACT_WF_ID}`);

      const canvasTab = await screen.findByTestId("studio-view-mode-canvas");
      expect(canvasTab.getAttribute("aria-selected")).toBe("true");
      expect(await screen.findByTestId("workflow-2d-canvas")).toBeTruthy();
    });

    it("navigates directly on every Platform sidebar click with zero ?tab= hops and matching breadcrumb", async () => {
      const { router } = await mountRouteThroughRealShell("/cockpit");
      await screen.findByTestId("platform-nav-item-cockpit");

      for (const item of PLATFORM_NAV_ITEMS) {
        const navBtn = await screen.findByTestId(`platform-nav-item-${item.key}`);
        fireEvent.click(navBtn);
        await waitFor(() => {
          expect(router.state.location.pathname).toBe(item.expectedPath);
          expect(router.state.location.searchStr).toBe("");
          const breadcrumb = screen.getByTestId("topbar-breadcrumb");
          expect(breadcrumb.textContent).toContain(item.expectedBreadcrumb);
          if (item.key !== "cockpit") {
            expect(breadcrumb.textContent).not.toContain("Cockpit");
          }
        });
      }
    });

    it("navigates directly on every Space sidebar click with zero ?tab= hops and non-fallback breadcrumb", async () => {
      const { router } = await mountRouteThroughRealShell(`/spaces/${CONTRACT_WS_ID}/assistant`);
      await screen.findByTestId("space-nav-item-assistant");

      for (const item of SPACE_NAV_ITEMS) {
        const navBtn = await screen.findByTestId(`space-nav-item-${item.key}`);
        fireEvent.click(navBtn);
        await waitFor(() => {
          expect(router.state.location.pathname).toBe(item.expectedPath);
          expect(router.state.location.searchStr).toBe("");
          const breadcrumb = screen.getByTestId("topbar-breadcrumb");
          expect(breadcrumb.textContent).toContain(item.expectedBreadcrumb);
          expect(breadcrumb.textContent).not.toContain(CONTRACT_WS_ID);
          expect(breadcrumb.textContent).not.toContain("Cockpit");
        });
      }
    });
  });
});
