import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import React, { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  OrciaUserPillsSelect,
  resolvePendingKnownUserId,
} from "../primitives/OrciaUserPillsSelect";
import type { KnownUserOption } from "../primitives/OrciaKnownUserCombobox";

describe("OrciaUserPillsSelect", () => {
  afterEach(() => {
    cleanup();
  });

  const testUsers: readonly KnownUserOption[] = [
    {
      principalId: "alex.martin@example.com",
      displayName: "Alex Martin",
      email: "alex.martin@example.com",
    },
    {
      principalId: "claire.bu@orcia.test",
      displayName: "Claire Delorme",
      email: "claire.bu@orcia.test",
    },
    {
      principalId: "marc.lead@orcia.test",
      displayName: "Marc Chef d'Équipe",
      email: "marc.lead@orcia.test",
    },
  ];

  it("resolves pending known user id from draft query accurately", () => {
    expect(resolvePendingKnownUserId("", testUsers)).toBeNull();
    expect(resolvePendingKnownUserId("   ", testUsers)).toBeNull();
    expect(
      resolvePendingKnownUserId("claire.bu@orcia.test", testUsers),
    ).toBe("claire.bu@orcia.test");
    expect(
      resolvePendingKnownUserId("Claire Delorme", testUsers),
    ).toBe("claire.bu@orcia.test");
    expect(
      resolvePendingKnownUserId("ALEX.MARTIN@EXAMPLE.COM", testUsers),
    ).toBe("alex.martin@example.com");
    expect(
      resolvePendingKnownUserId("unknown.user@example.com", testUsers),
    ).toBe("unknown.user@example.com");
  });

  function TestSelectHarness({
    initialSelected = ["claire.bu@orcia.test"],
    disabled = false,
  }: {
    initialSelected?: readonly string[];
    disabled?: boolean;
  }) {
    const [selected, setSelected] = useState<readonly string[]>(initialSelected);
    return (
      <OrciaUserPillsSelect
        inputId="test-pills-input"
        inputTestId="test-pills"
        selectedUserIds={selected}
        onChange={setSelected}
        knownUsers={testUsers}
        placeholder="Sélectionnez un responsable"
        addButtonLabel="Ajouter"
        disabled={disabled}
      />
    );
  }

  it("renders existing selected user pills and handles removal", () => {
    render(<TestSelectHarness initialSelected={["claire.bu@orcia.test", "marc.lead@orcia.test"]} />);

    expect(screen.getByTestId("test-pills-pill-claire.bu@orcia.test")).toBeDefined();
    expect(screen.getByText("Claire Delorme (claire.bu@orcia.test)")).toBeDefined();
    expect(screen.getByTestId("test-pills-pill-marc.lead@orcia.test")).toBeDefined();

    const removeClaireBtn = screen.getByTestId("test-pills-remove-claire.bu@orcia.test");
    fireEvent.click(removeClaireBtn);

    expect(screen.queryByTestId("test-pills-pill-claire.bu@orcia.test")).toBeNull();
    expect(screen.getByTestId("test-pills-pill-marc.lead@orcia.test")).toBeDefined();
  });

  it("adds a user from input via add button", () => {
    render(<TestSelectHarness initialSelected={["claire.bu@orcia.test"]} />);

    const input = screen.getByTestId("test-pills") as HTMLInputElement;
    const addBtn = screen.getByTestId("test-pills-add-btn") as HTMLButtonElement;

    expect(addBtn.disabled).toBe(true);

    fireEvent.change(input, { target: { value: "alex" } });
    expect(addBtn.disabled).toBe(false);

    fireEvent.click(addBtn);

    expect(screen.getByTestId("test-pills-pill-alex.martin@example.com")).toBeDefined();
    expect(input.value).toBe("");
  });

  it("does not add duplicates", () => {
    const handleChange = vi.fn();
    render(
      <OrciaUserPillsSelect
        inputId="test-pills-input"
        inputTestId="test-pills"
        selectedUserIds={["claire.bu@orcia.test"]}
        onChange={handleChange}
        knownUsers={testUsers}
      />,
    );

    const input = screen.getByTestId("test-pills");
    const addBtn = screen.getByTestId("test-pills-add-btn");

    fireEvent.change(input, { target: { value: "claire.bu@orcia.test" } });
    fireEvent.click(addBtn);

    expect(handleChange).not.toHaveBeenCalled();
  });
});
