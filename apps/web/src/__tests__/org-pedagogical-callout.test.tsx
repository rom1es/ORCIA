import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { OrgPedagogicalCallout } from "../features/admin/organization/OrgPedagogicalCallout";
import { DICTIONARIES } from "../i18n";

describe("OrgPedagogicalCallout", () => {
  it("renders organization hierarchy summaries in French and English and invokes workspace navigation CTA", () => {
    const frLabels = DICTIONARIES.fr.settingsHub.organizationTab;
    const enLabels = DICTIONARIES.en.settingsHub.organizationTab;
    const onOpenWorkspaces = vi.fn();

    const { rerender } = render(
      <OrgPedagogicalCallout labels={frLabels} onOpenWorkspaces={onOpenWorkspaces} />,
    );

    expect(screen.getByTestId("organization-pedagogical-callout")).toBeDefined();
    expect(screen.getByText(frLabels.pedagogyTitle)).toBeDefined();
    expect(
      screen.getByText(
        `${frLabels.pedagogyBuSummary} · ${frLabels.pedagogyTeamSummary} · ${frLabels.pedagogyWorkspaceSummary}`,
      ),
    ).toBeDefined();

    fireEvent.click(screen.getByTestId("organization-open-workspaces-btn"));
    expect(onOpenWorkspaces).toHaveBeenCalledTimes(1);

    rerender(<OrgPedagogicalCallout labels={enLabels} onOpenWorkspaces={onOpenWorkspaces} />);
    expect(screen.getByText(enLabels.pedagogyTitle)).toBeDefined();
    expect(
      screen.getByText(
        `${enLabels.pedagogyBuSummary} · ${enLabels.pedagogyTeamSummary} · ${enLabels.pedagogyWorkspaceSummary}`,
      ),
    ).toBeDefined();
    expect(screen.getByText(enLabels.openWorkspacesCta)).toBeDefined();
  });
});
