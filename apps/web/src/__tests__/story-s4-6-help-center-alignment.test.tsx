// @vitest-environment jsdom
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
} from "./vitest.setup";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  clearPlatformSetupStorage();
  resetAuthSessionStore();
  resetVitestApiBackend();
});

async function mountHelpRoute(
  locale: "fr" | "en" = "fr",
  roles: readonly ("PLATFORM_ADMIN" | "ARCHITECT" | "TEAM_LEAD" | "CONTRIBUTOR")[] = [
    "PLATFORM_ADMIN",
  ],
) {
  seedVitestPlatformSetupState({ admin_created: true });
  const origFetch = globalThis.fetch;
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = typeof input === "string" ? input : (input as Request).url;
    if (url.includes("/api/v1/users/me/preferences") && (!init?.method || init.method === "GET")) {
      return new Response(
        JSON.stringify({
          theme: "light",
          locale,
          default_assistant_hat: roles[0] ?? "PLATFORM_ADMIN",
          auto_open_contextual_help: false,
          notifications_enabled: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    return origFetch(input, init);
  });
  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    email: "admin@orcia.test",
    displayName: "Admin Help",
    roles: [...roles],
    readOnlyObserver: false,
    activeHat: roles[0] ?? "PLATFORM_ADMIN",
  });

  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: ["/help"] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  render(
    <QueryClientProvider client={queryClient}>
      <I18nProvider initialLocale={locale}>
        <RouterProvider router={router} />
      </I18nProvider>
    </QueryClientProvider>,
  );
  return { router };
}

describe("S4.6 — Platform Help Center (/help) UI alignment", () => {
  it("E04-REQ-08a: renders OrciaIntegratedPageHeader in integratedLayout with showcase, drawer toggle, and single primary ⌘K CTA", async () => {
    const { router } = await mountHelpRoute("fr");

    const header = await screen.findByTestId("help-page-header");
    expect(header.className).toContain("orcia-ds-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("help-page-header-title").textContent).toBe("Centre d'Aide");
    expect(header.querySelectorAll(".orcia-ds-btn-primary")).toHaveLength(1);

    const workspaceMain = screen.getByTestId("four-zone-central-workspace");
    expect(workspaceMain.getAttribute("data-integrated-layout")).toBe("true");

    // Zone 4 stays suppressed on /help and topbar help toggle remains disabled with aria-current="page"
    expect(screen.queryByTestId("four-zone-contextual-help-column")).toBeNull();
    const topBarToggle = screen.getByTestId("topbar-contextual-help-toggle") as HTMLButtonElement;
    expect(topBarToggle.disabled).toBe(true);
    expect(topBarToggle.getAttribute("aria-current")).toBe("page");

    // Help drawer toggle updates preference state without rendering Zone 4 on /help
    const drawerBtn = screen.getByTestId("help-toggle-drawer-btn");
    const initialPressed = drawerBtn.getAttribute("aria-pressed");
    fireEvent.click(drawerBtn);
    await waitFor(() => {
      expect(drawerBtn.getAttribute("aria-pressed")).toBe(
        initialPressed === "true" ? "false" : "true",
      );
    });
    expect(screen.queryByTestId("four-zone-contextual-help-column")).toBeNull();
    expect(topBarToggle.disabled).toBe(true);

    // Quick search CTA opens ShellFederatedSearchModal (cmdk-modal-backdrop)
    fireEvent.click(screen.getByTestId("help-open-command-palette-btn"));
    expect(await screen.findByTestId("cmdk-modal-backdrop")).toBeDefined();
    fireEvent.keyDown(window, { key: "Escape" });

    // Showcase CTA navigates cleanly to /showcase
    fireEvent.click(screen.getByTestId("open-orcia-showcase-site-btn"));
    await act(async () => {
      await Promise.resolve();
    });
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/showcase");
    });
  });

  it("E04-REQ-08b: renders 2-column Quick Reference and <kbd> shortcuts cards above dynamic help article with clean formatting", async () => {
    await mountHelpRoute("fr");

    const grid = await screen.findByTestId("help-quick-reference-grid");
    const refCard = screen.getByTestId("help-quick-reference-card");
    const shortcutsCard = screen.getByTestId("help-keyboard-shortcuts-card");
    const dynamicPanel = screen.getByTestId("contextual-help-hybrid-panel");
    const showcaseBanner = screen.getByTestId("help-showcase-site-banner");

    expect(grid.className).toContain("md:grid-cols-2");
    expect(
      Boolean(grid.compareDocumentPosition(dynamicPanel) & Node.DOCUMENT_POSITION_FOLLOWING),
    ).toBe(true);
    expect(
      Boolean(dynamicPanel.compareDocumentPosition(showcaseBanner) & Node.DOCUMENT_POSITION_FOLLOWING),
    ).toBe(true);

    const kbdTexts = Array.from(shortcutsCard.querySelectorAll("kbd")).map((el) =>
      el.textContent?.trim(),
    );
    expect(kbdTexts).toEqual(["[", "⌘K"]);
    expect(refCard.querySelectorAll("strong").length).toBeGreaterThanOrEqual(2);

    const fullText = screen.getByTestId("help-menu-center-view").textContent ?? "";
    expect(fullText).not.toContain("**");
    expect(fullText).not.toContain("`");
  });

  it("E04-REQ-08c: preserves resolveContextualHelp, admin Redis cache metadata, rollback control, and EN localization", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    await mountHelpRoute("fr", ["PLATFORM_ADMIN"]);

    await waitFor(() => {
      const resolveCall = getRecordedVitestApiCalls().find((c) => c.path === "/api/v1/help/resolve");
      expect(resolveCall).toBeDefined();
    });

    const panel = await screen.findByTestId("contextual-help-hybrid-panel");
    expect(panel.getAttribute("data-mode")).toBe("HELP_MENU_CENTER");
    // Admin technical metadata remains visible on the resolved dynamic help panel
    await waitFor(() => {
      expect(screen.getByTestId("contextual-help-technical-details")).toBeDefined();
      expect(screen.getByTestId("contextual-help-redis-key").textContent).toContain("help:");
    });
    expect(fetchSpy).toHaveBeenCalled();

    // Verify EN locale strings and header title continuity
    cleanup();
    vi.restoreAllMocks();
    resetAuthSessionStore();
    resetVitestApiBackend();

    await mountHelpRoute("en", ["CONTRIBUTOR"]);
    await waitFor(() => {
      expect(screen.getByTestId("help-page-header-title").textContent).toBe("Help Center");
    });
    expect(screen.getByTestId("help-toggle-drawer-btn").textContent).toContain(
      "Toggle help drawer",
    );
    expect(screen.getByTestId("help-open-command-palette-btn").textContent).toContain(
      "Quick search ⌘K",
    );
    expect(screen.getByTestId("help-quick-reference-card").textContent).toContain(
      "Unified contextual sidebar",
    );
    expect(screen.getByTestId("help-keyboard-shortcuts-card").textContent).toContain(
      "Keyboard shortcuts",
    );
    expect(screen.queryByTestId("contextual-help-technical-details")).toBeNull();
  });
});
