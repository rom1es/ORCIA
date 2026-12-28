import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import fs from "node:fs";
import path from "node:path";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ORCIA_ICON_SVG_PATHS,
  ORCIA_ICONS,
  OrciaAlertBanner,
  OrciaButton,
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  OrciaToastContainer,
  StatusBadge,
  type OrciaIconName,
  type OrciaToastItem,
} from "../index";

describe("S1.1 — OrciaIntegratedPageHeader, OrciaToastContainer, Dark Tokens & Icons", () => {
  afterEach(() => {
    cleanup();
    vi.useRealTimers();
  });

  it("renders OrciaIntegratedPageHeader flush with h1, bottom hairline tabs, scopeBar, alertSlot, and testIds", () => {
    render(
      <OrciaIntegratedPageHeader
        testId="int-hdr"
        titleTestId="custom-title-id"
        subtitleTestId="custom-subtitle-id"
        icon="spaces"
        title="Spaces"
        subtitle="Manage team workspaces and knowledge."
        contextBadge={<StatusBadge testId="int-badge" label="Active" tone="cobalt" />}
        secondaryActions={
          <OrciaButton testId="int-secondary" variant="secondary">
            Export
          </OrciaButton>
        }
        primaryAction={
          <OrciaButton testId="int-primary" variant="primary">
            New Space
          </OrciaButton>
        }
        tabs={
          <OrciaTabStrip
            testId="int-tabs"
            ariaLabel="Space tabs"
            activeTabId="overview"
            onSelectTab={vi.fn()}
            tabs={[
              { key: "overview", label: "Overview" },
              { key: "members", label: "Members" },
            ]}
          />
        }
        scopeBar={<span data-testid="int-scope">Team Scope</span>}
        alertSlot={
          <OrciaAlertBanner testId="int-alert" tone="amber">
            Draft mode active.
          </OrciaAlertBanner>
        }
      />,
    );

    const region = screen.getByTestId("int-hdr-region");
    const header = screen.getByTestId("int-hdr");
    expect(region.contains(header)).toBe(true);
    expect(header.tagName).toBe("HEADER");
    expect(header.className).toContain("orcia-ds-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header--with-tabs");
    expect(header.className).not.toContain("orcia-bento-card");

    const heading = screen.getByRole("heading", { level: 1, name: "Spaces" });
    expect(heading.getAttribute("data-testid")).toBe("custom-title-id");
    expect(screen.getByTestId("custom-subtitle-id").textContent).toBe(
      "Manage team workspaces and knowledge.",
    );
    expect(screen.getByTestId("int-badge").textContent).toBe("Active");
    expect(header.querySelector('[data-orcia-icon="spaces"]')).not.toBeNull();
    expect(screen.getByTestId("int-hdr-actions")).toBeTruthy();
    expect(screen.getByTestId("int-hdr-tier2")).toBeTruthy();
    expect(screen.getByTestId("int-scope").textContent).toBe("Team Scope");

    const alertSlot = screen.getByTestId("int-hdr-alert-slot");
    expect(alertSlot.contains(screen.getByTestId("int-alert"))).toBe(true);
    expect(header.contains(alertSlot)).toBe(false);
    expect(header.nextElementSibling).toBe(alertSlot);
  });

  it("supports compact mode and default testId suffixes on OrciaIntegratedPageHeader", () => {
    render(
      <OrciaIntegratedPageHeader
        testId="compact-hdr"
        title="Assistant"
        subtitle="Compact workspace header."
        compact
        scopeBar={<span data-testid="compact-scope">Default</span>}
      />,
    );

    const header = screen.getByTestId("compact-hdr");
    expect(header.className).toContain("orcia-ds-integrated-page-header--compact");
    expect(header.className).not.toContain("orcia-ds-integrated-page-header--with-tabs");
    expect(screen.getByTestId("compact-hdr-title").textContent).toBe("Assistant");
    expect(screen.getByTestId("compact-hdr-subtitle").textContent).toBe(
      "Compact workspace header.",
    );
    expect(screen.getByTestId("compact-hdr-tier2")).toBeTruthy();
    expect(screen.queryByTestId("compact-hdr-actions")).toBeNull();
    expect(screen.queryByTestId("compact-hdr-alert-slot")).toBeNull();
  });

  it("caps OrciaToastContainer at 3 visible items inside aria-live=polite and supports dismiss", () => {
    const onDismiss = vi.fn();
    const toasts: OrciaToastItem[] = [
      { id: "t1", message: "Toast 1", tone: "success" },
      { id: "t2", message: "Toast 2", tone: "warning" },
      { id: "t3", message: "Toast 3", tone: "error" },
      { id: "t4", message: "Toast 4", tone: "info" },
      { id: "t5", message: "Toast 5", tone: "info" },
    ];

    render(
      <OrciaToastContainer
        toasts={toasts}
        onDismiss={onDismiss}
        dismissLabel="Dismiss notification"
        autoDismissMs={0}
        testId="toast-stack"
      />,
    );

    const stack = screen.getByTestId("toast-stack");
    expect(stack.getAttribute("aria-live")).toBe("polite");
    expect(screen.getByText("Toast 1")).toBeTruthy();
    expect(screen.getByText("Toast 2")).toBeTruthy();
    expect(screen.getByText("Toast 3")).toBeTruthy();
    expect(screen.queryByText("Toast 4")).toBeNull();
    expect(screen.queryByText("Toast 5")).toBeNull();

    const closeButtons = screen.getAllByRole("button", { name: "Dismiss notification" });
    expect(closeButtons).toHaveLength(3);
    const secondCloseBtn = closeButtons[1];
    if (!secondCloseBtn) {
      throw new Error("Expected second toast dismiss button to be rendered");
    }
    fireEvent.click(secondCloseBtn);
    expect(onDismiss).toHaveBeenCalledTimes(1);
    expect(onDismiss).toHaveBeenCalledWith("t2");
  });

  it("returns null when OrciaToastContainer receives an empty list", () => {
    const { container } = render(
      <OrciaToastContainer toasts={[]} onDismiss={vi.fn()} />,
    );
    expect(container.firstChild).toBeNull();
  });

  it("auto-dismisses toasts independently without resetting surviving timers", () => {
    vi.useFakeTimers();
    const onDismiss = vi.fn();
    const { rerender } = render(
      <OrciaToastContainer
        toasts={[{ id: "first", message: "First", tone: "info" }]}
        onDismiss={onDismiss}
        autoDismissMs={3000}
      />,
    );

    act(() => {
      vi.advanceTimersByTime(2000);
    });
    expect(onDismiss).not.toHaveBeenCalled();

    rerender(
      <OrciaToastContainer
        toasts={[
          { id: "first", message: "First", tone: "info" },
          { id: "second", message: "Second", tone: "success", durationMs: 4000 },
        ]}
        onDismiss={onDismiss}
        autoDismissMs={3000}
      />,
    );

    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(onDismiss).toHaveBeenCalledTimes(1);
    expect(onDismiss).toHaveBeenCalledWith("first");

    act(() => {
      vi.advanceTimersByTime(2999);
    });
    expect(onDismiss).toHaveBeenCalledTimes(1);

    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(onDismiss).toHaveBeenCalledWith("second");

    rerender(
      <OrciaToastContainer
        toasts={[{ id: "sticky", message: "Sticky", tone: "warning", durationMs: 2000 }]}
        onDismiss={onDismiss}
        autoDismissMs={2000}
      />,
    );
    rerender(
      <OrciaToastContainer
        toasts={[{ id: "sticky", message: "Sticky", tone: "warning", durationMs: 0 }]}
        onDismiss={onDismiss}
        autoDismissMs={2000}
      />,
    );
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(onDismiss).toHaveBeenCalledTimes(2);
  });

  it("exposes slidersHorizontal, cornerDownLeft, and menu monochrome SVG icons", () => {
    const requiredIcons: OrciaIconName[] = ["slidersHorizontal", "cornerDownLeft", "menu"];
    render(
      <div>
        {requiredIcons.map((name) => (
          <OrciaIcon key={name} name={name} testId={`s1-1-icon-${name}`} />
        ))}
      </div>,
    );

    for (const name of requiredIcons) {
      expect(ORCIA_ICONS[name]).toBeDefined();
      expect(ORCIA_ICON_SVG_PATHS[name].length).toBeGreaterThan(0);
      const node = screen.getByTestId(`s1-1-icon-${name}`);
      const svg = node.querySelector("svg");
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute("stroke")).toBe("currentColor");
      expect(svg?.querySelectorAll("path").length).toBe(ORCIA_ICON_SVG_PATHS[name].length);
    }
  });

  it("adds dark-mode derived tints, scrollbar styling, integrated header & toast CSS without raw hex", () => {
    const stylesDir = path.resolve(__dirname, "../styles");
    const darkCss = fs.readFileSync(path.join(stylesDir, "tokens-dark.css"), "utf8");
    const shellCss = fs.readFileSync(path.join(stylesDir, "tokens-shell.css"), "utf8");
    const headersCss = fs.readFileSync(path.join(stylesDir, "tokens-headers.css"), "utf8");

    expect(darkCss).toContain("color-scheme: dark;");
    expect(darkCss).toContain("--color-human-led-bg: color-mix(");
    expect(darkCss).toContain("--color-ontology-bg: color-mix(");
    expect(darkCss).toContain("textarea.bg-transparent");

    expect(shellCss).toContain("::-webkit-scrollbar-thumb");
    expect(shellCss).toContain(".orcia-ds-toast-container");
    expect(shellCss).toContain("background-color: var(--color-surface-card);");

    expect(headersCss).toContain(".orcia-ds-integrated-page-header");
    expect(headersCss).toContain(".orcia-ds-integrated-page-header--compact");

    // Zero raw hex in newly added blocks
    const hexRegex = /#[0-9a-fA-F]{3,8}\b/;
    const newDarkSlice = darkCss.slice(darkCss.indexOf("/* ORCIA-DS Dark-Mode Derived Tints */"));
    const newShellSlice = shellCss.slice(shellCss.indexOf("/* Subtle Scrollbars"));
    const newHeadersSlice = headersCss.slice(headersCss.indexOf("/* Canonical Integrated"));
    expect(hexRegex.test(newDarkSlice)).toBe(false);
    expect(hexRegex.test(newShellSlice)).toBe(false);
    expect(hexRegex.test(newHeadersSlice)).toBe(false);
  });
});
