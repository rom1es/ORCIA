import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React, { createRef } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  WorkflowPortAnchor,
  type WorkflowPortAnchorTone,
} from "../index";

describe("S5.2 — WorkflowPortAnchor primitive", () => {
  afterEach(() => {
    cleanup();
  });

  it.each<[WorkflowPortAnchorTone, string]>([
    ["cobalt", "var(--color-primary-cobalt)"],
    ["emerald", "var(--color-gate-emerald)"],
    ["amber", "var(--color-arbitration-amber)"],
    ["crimson", "var(--color-stale-crimson)"],
    ["neutral", "var(--color-border-strong)"],
  ])("renders idle %s tone using design token classes", (tone, expectedToken) => {
    render(
      <WorkflowPortAnchor
        testId={`port-${tone}`}
        tone={tone}
        ariaLabel={`Port ${tone}`}
      />,
    );

    const button = screen.getByTestId(`port-${tone}`);
    expect(button.tagName).toBe("BUTTON");
    expect(button.getAttribute("type")).toBe("button");
    expect(button.getAttribute("aria-label")).toBe(`Port ${tone}`);
    expect(button.getAttribute("title")).toBe(`Port ${tone}`);
    expect(button.getAttribute("aria-pressed")).toBeNull();
    expect(button.getAttribute("data-tone")).toBe(tone);
    expect(button.getAttribute("data-connected")).toBe("false");
    expect(button.className).toContain(expectedToken);
    expect(button.className).toContain("focus-visible:ring-[var(--color-border-focus)]");
    expect(button.className).not.toMatch(/#[0-9a-fA-F]{3,8}/);
    expect(button.className).not.toContain("rgba(");
    expect(button.className).not.toContain("text-white");
  });

  it("renders connected, active, and validTarget states with aria-pressed and cobalt highlight", () => {
    const { rerender } = render(
      <WorkflowPortAnchor
        testId="port-state"
        tone="emerald"
        connected
        ariaLabel="Output port"
        title="Connect output"
      />,
    );

    let button = screen.getByTestId("port-state");
    expect(button.getAttribute("title")).toBe("Connect output");
    expect(button.getAttribute("data-connected")).toBe("true");
    expect(button.getAttribute("data-tone")).toBe("emerald");
    expect(button.className).toContain("bg-[var(--color-gate-emerald)]");
    expect(button.getAttribute("aria-pressed")).toBeNull();

    rerender(
      <WorkflowPortAnchor
        testId="port-state"
        tone="amber"
        active
        ariaLabel="Output port"
      />,
    );
    button = screen.getByTestId("port-state");
    expect(button.getAttribute("aria-pressed")).toBe("true");
    expect(button.getAttribute("data-active")).toBe("true");
    expect(button.getAttribute("data-tone")).toBe("cobalt");
    expect(button.className).toContain("bg-[var(--color-primary-cobalt)]");
    expect(button.className).toContain("ring-[var(--color-action-primary-subtle)]");

    rerender(
      <WorkflowPortAnchor
        testId="port-state"
        tone="crimson"
        validTarget
        ariaLabel="Input port"
      />,
    );
    button = screen.getByTestId("port-state");
    expect(button.getAttribute("aria-pressed")).toBeNull();
    expect(button.getAttribute("data-valid-target")).toBe("true");
    expect(button.getAttribute("data-tone")).toBe("cobalt");
    expect(button.className).toContain("bg-[var(--color-primary-cobalt)]");
  });

  it("forwards anchorRef and mouse/click handlers", () => {
    const ref = createRef<HTMLButtonElement>();
    const onMouseDown = vi.fn();
    const onMouseUp = vi.fn();
    const onClick = vi.fn();

    render(
      <WorkflowPortAnchor
        testId="port-events"
        anchorRef={ref}
        ariaLabel="Wire handle"
        className="absolute right-0"
        onMouseDown={onMouseDown}
        onMouseUp={onMouseUp}
        onClick={onClick}
      />,
    );

    const button = screen.getByTestId("port-events");
    expect(ref.current).toBe(button);
    expect(button.className).toContain("absolute right-0");

    fireEvent.mouseDown(button);
    fireEvent.mouseUp(button);
    fireEvent.click(button);

    expect(onMouseDown).toHaveBeenCalledTimes(1);
    expect(onMouseUp).toHaveBeenCalledTimes(1);
    expect(onClick).toHaveBeenCalledTimes(1);
  });
});
