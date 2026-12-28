import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

afterEach(() => {
  cleanup();
  resetAuthSessionStore();
  resetVitestApiBackend();
  delete document.documentElement.dataset.theme;
  if (typeof window.localStorage?.removeItem === "function") {
    window.localStorage.removeItem("orcia_theme");
  }
  vi.restoreAllMocks();
});

async function renderAppAtRoute(initialPath: string) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialPath] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  return render(
    <QueryClientProvider client={queryClient}>
      <I18nProvider initialLocale="fr">
        <RouterProvider router={router} />
      </I18nProvider>
    </QueryClientProvider>,
  );
}

describe("S1.4 — TopBar Quick Theme Toggle persistence via useSidebarAccountSettings", () => {
  it("updates [data-theme] immediately and persists theme via PATCH /api/v1/users/me/preferences", async () => {
    seedVitestPlatformSetupState(
      {},
      { email: "alice.topbar@orcia.test", displayName: "Alice Topbar" },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "alice.topbar@orcia.test",
      displayName: "Alice Topbar",
      roles: ["BU_LEAD"],
      readOnlyObserver: false,
    });

    const originalFetch = globalThis.fetch;
    const patchBodies: Array<Record<string, unknown>> = [];
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes("/api/v1/users/me/preferences") && init?.method === "PATCH") {
        const parsed = JSON.parse(String(init.body ?? "{}")) as Record<string, unknown>;
        patchBodies.push(parsed);
      }
      return originalFetch(input, init);
    });

    await renderAppAtRoute("/");

    const themeBtn = await screen.findByTestId("topbar-theme-toggle");
    expect(themeBtn.getAttribute("aria-label")).toBe("Activer le thème sombre");

    fireEvent.click(themeBtn);
    expect(document.documentElement.dataset.theme).toBe("dark");

    await waitFor(() => {
      expect(patchBodies.some((body) => body.theme === "dark")).toBe(true);
    });
    expect(screen.getByTestId("topbar-theme-toggle").getAttribute("aria-label")).toBe(
      "Activer le thème clair",
    );

    fireEvent.click(screen.getByTestId("topbar-theme-toggle"));
    expect(document.documentElement.dataset.theme).toBe("light");

    await waitFor(() => {
      expect(patchBodies.some((body) => body.theme === "light")).toBe(true);
    });
    expect(fetchSpy).toHaveBeenCalled();
  });

  it("rolls back [data-theme] and toggle label when PATCH /api/v1/users/me/preferences fails", async () => {
    seedVitestPlatformSetupState(
      {},
      { email: "carol.topbar@orcia.test", displayName: "Carol Topbar" },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "carol.topbar@orcia.test",
      displayName: "Carol Topbar",
      roles: ["CONTRIBUTOR"],
      readOnlyObserver: false,
    });

    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes("/api/v1/users/me/preferences") && init?.method === "PATCH") {
        return new Response(
          JSON.stringify({ title: "Service Unavailable", detail: "Preferences write failed" }),
          { status: 503, headers: { "Content-Type": "application/problem+json" } },
        );
      }
      return originalFetch(input, init);
    });

    await renderAppAtRoute("/");

    const themeBtn = await screen.findByTestId("topbar-theme-toggle");
    expect(themeBtn.getAttribute("aria-label")).toBe("Activer le thème sombre");

    fireEvent.click(themeBtn);
    expect(document.documentElement.dataset.theme).toBe("dark");

    await waitFor(() => {
      expect(document.documentElement.dataset.theme).toBe("light");
    });
    expect(screen.getByTestId("topbar-theme-toggle").getAttribute("aria-label")).toBe(
      "Activer le thème sombre",
    );
  });

  it("renders deduplicated compact search trigger copy without duplicate (⌘K)", async () => {
    seedVitestPlatformSetupState(
      {},
      { email: "bob.topbar@orcia.test", displayName: "Bob Topbar" },
    );
    useAuthSessionStore.getState().setAuthSession({
      isAuthenticated: true,
      email: "bob.topbar@orcia.test",
      displayName: "Bob Topbar",
      roles: ["CONTRIBUTOR"],
      readOnlyObserver: false,
    });

    await renderAppAtRoute("/");

    const searchBtn = await screen.findByTestId("topbar-federated-search-trigger");
    expect(searchBtn.textContent).toContain("Rechercher…");
    expect(searchBtn.textContent).not.toContain("(⌘K)");
    expect(searchBtn.textContent?.match(/⌘K/g) ?? []).toHaveLength(1);
  });
});
