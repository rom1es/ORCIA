// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { OrciaToastProvider, useOrciaToast } from "../components/OrciaToastProvider";
import { ShellCentralWorkspaceBody } from "../components/ShellAuthFallbackView";
import { ShellContainer } from "../components/ShellContainer";
import { I18nProvider } from "../i18n";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";

function ToastTriggerHarness({ onClearRef }: { onClearRef?: React.MutableRefObject<(() => void) | null> }) {
  const { showToast, clearToasts } = useOrciaToast();
  if (onClearRef) onClearRef.current = clearToasts;
  return (
    <div>
      <button
        type="button"
        data-testid="enqueue-four-toasts-btn"
        onClick={() => {
          showToast("Toast 1", "info");
          showToast("Toast 2", "success");
          showToast("Toast 3", "warning");
          showToast("Toast 4", "error");
        }}
      >
        Enqueue 4
      </button>
      <button
        type="button"
        data-testid="enqueue-one-toast-btn"
        onClick={() => {
          showToast("Single toast", "success");
        }}
      >
        Enqueue 1
      </button>
    </div>
  );
}

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  resetAuthSessionStore();
  resetVitestApiBackend();
});

describe("S1.2 — OrciaToastProvider & ShellContainer integration", () => {
  it("E01-REQ-05c: enqueues 4 toasts FIFO, caps visible count at 3, uses aria-live=polite, and auto-dismisses", () => {
    vi.useFakeTimers();
    render(
      <I18nProvider initialLocale="en">
        <OrciaToastProvider autoDismissMs={3000}>
          <ToastTriggerHarness />
        </OrciaToastProvider>
      </I18nProvider>,
    );

    expect(screen.queryByTestId("orcia-toast-container")).toBeNull();
    fireEvent.click(screen.getByTestId("enqueue-four-toasts-btn"));

    const stack = screen.getByTestId("orcia-toast-container");
    expect(stack.getAttribute("aria-live")).toBe("polite");
    expect(stack.querySelectorAll(".orcia-ds-toast-item")).toHaveLength(3);
    expect(screen.getByText("Toast 1")).toBeTruthy();
    expect(screen.getByText("Toast 2")).toBeTruthy();
    expect(screen.getByText("Toast 3")).toBeTruthy();
    expect(screen.queryByText("Toast 4")).toBeNull();
    expect(screen.getAllByRole("button", { name: "Dismiss notification" })).toHaveLength(3);

    act(() => {
      vi.advanceTimersByTime(3000);
    });

    expect(screen.queryByText("Toast 1")).toBeNull();
    expect(screen.queryByText("Toast 2")).toBeNull();
    expect(screen.queryByText("Toast 3")).toBeNull();
    expect(screen.getByText("Toast 4")).toBeTruthy();

    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(screen.queryByTestId("orcia-toast-container")).toBeNull();
  });

  it("promotes queued toast #4 on manual dismiss and supports clearToasts with FR label", () => {
    const clearRef: React.MutableRefObject<(() => void) | null> = { current: null };
    render(
      <I18nProvider initialLocale="fr">
        <OrciaToastProvider autoDismissMs={0}>
          <ToastTriggerHarness onClearRef={clearRef} />
        </OrciaToastProvider>
      </I18nProvider>,
    );

    fireEvent.click(screen.getByTestId("enqueue-four-toasts-btn"));
    const dismissButtons = screen.getAllByRole("button", { name: "Fermer la notification" });
    expect(dismissButtons).toHaveLength(3);
    fireEvent.click(dismissButtons[0]!);

    expect(screen.queryByText("Toast 1")).toBeNull();
    expect(screen.getByText("Toast 4")).toBeTruthy();

    act(() => {
      clearRef.current?.();
    });
    expect(screen.queryByTestId("orcia-toast-container")).toBeNull();
  });

  it("preserves persistent RFC 9457 banner and applies inset spacing only in integratedLayout mode", () => {
    const first = render(
      <ShellCentralWorkspaceBody
        lastSyncError="RFC 9457: Service unavailable"
        mustChangePassword={false}
        isFr={false}
        onOpenAccountSecurity={vi.fn()}
      >
        <div data-testid="body-child">Child</div>
      </ShellCentralWorkspaceBody>,
    );

    const defaultBanner = screen.getByTestId("platform-sync-error-banner");
    expect(defaultBanner.textContent).toContain("RFC 9457: Service unavailable");
    expect(defaultBanner.parentElement?.className).toBe("pb-3");
    first.unmount();

    render(
      <ShellCentralWorkspaceBody
        lastSyncError="RFC 9457: Rate limited"
        mustChangePassword={true}
        isFr={false}
        onOpenAccountSecurity={vi.fn()}
        integratedLayout={true}
      >
        <div data-testid="integrated-body-child">Child</div>
      </ShellCentralWorkspaceBody>,
    );

    const integratedBanner = screen.getByTestId("platform-sync-error-banner");
    expect(integratedBanner.parentElement?.className).toBe("px-6 pt-3");
    expect(screen.getByTestId("integrated-body-child").parentElement?.className).toBe(
      "flex min-h-0 flex-1 flex-col",
    );
    expect(
      screen.getByTestId("integrated-body-child").parentElement?.parentElement?.className,
    ).toContain("min-h-0");
  });

  it("mounts OrciaToastProvider inside ShellContainer and forwards opt-in integratedLayout", async () => {
    seedVitestPlatformSetupState({}, { email: "admin@orcia.test", displayName: "Admin Test" });
    useAuthSessionStore.getState().loginWithSession({
      email: "admin@orcia.test",
      display_name: "Admin Test",
      roles: ["PLATFORM_ADMIN"],
      must_change_password: false,
    });

    const defaultRender = render(
      <I18nProvider initialLocale="en">
        <ShellContainer onNavigate={() => undefined}>
          <ToastTriggerHarness />
        </ShellContainer>
      </I18nProvider>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("four-zone-central-workspace")).toBeDefined();
    });
    expect(screen.getByTestId("four-zone-central-workspace").className).toContain("p-6");
    expect(screen.getByTestId("four-zone-central-workspace").className).toContain("overflow-y-auto");

    fireEvent.click(screen.getByTestId("enqueue-one-toast-btn"));
    expect(screen.getByTestId("orcia-toast-container").textContent).toContain("Single toast");
    defaultRender.unmount();

    render(
      <I18nProvider initialLocale="en">
        <ShellContainer integratedLayout={true} onNavigate={() => undefined}>
          <div data-testid="edge-to-edge-route">Full width</div>
        </ShellContainer>
      </I18nProvider>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("four-zone-central-workspace")).toBeDefined();
    });
    const main = screen.getByTestId("four-zone-central-workspace");
    expect(main.className).not.toContain("p-6");
    expect(main.className).toContain("overflow-hidden");
  });
});
