import { ProgressiveDay0AccostageBanner } from "@orcia/ui";
import { cleanup, render, screen } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ShellCentralWorkspaceBody } from "../components/ShellAuthFallbackView";
import { frDictionary } from "../i18n/locales/fr";

describe("Wave 0 Lot 0.2 — WIP-UX-11 Banner Layout & WIP-UX-12 Accostage PII/Counter/Grid", () => {
  afterEach(() => {
    cleanup();
  });

  it("WIP-UX-11 — wraps temporary password banner with pb-3 spacing and inner flex-wrap row", () => {
    render(
      <ShellCentralWorkspaceBody
        lastSyncError={null}
        mustChangePassword={true}
        isFr={true}
        onOpenAccountSecurity={vi.fn()}
      >
        <div>Body content</div>
      </ShellCentralWorkspaceBody>,
    );

    const banner = screen.getByTestId("temporary-password-warning-banner");
    expect(banner.parentElement?.className).toContain("pb-3");
    const cta = screen.getByTestId("temporary-password-open-settings-btn");
    expect(cta.parentElement?.className).toContain("flex-wrap");
    expect(cta.parentElement?.className).toContain("justify-between");
    expect(cta.parentElement?.className).toContain("gap-3");
  });

  it("WIP-UX-12 — strips Platform Admin PII for non-admins, counts visible milestones, avoids 0/0 toggle, and puts 3-col grid inside w-full button", () => {
    const teamLeadMilestones = [
      { index: 3, key: "step-iam", title: "3. Organisation", completed: true, targetRoute: "/organization" },
      { index: 4, key: "step-workspaces", title: "4. Premier Espace d'équipe", completed: false, targetRoute: "/spaces" },
      { index: 6, key: "step-workflows", title: "6. Premier Processus", completed: false, targetRoute: "/processes" },
    ];

    const { rerender } = render(
      <ProgressiveDay0AccostageBanner
        completedCount={1}
        totalCount={3}
        canConfigurePlatform={false}
        adminCreated={true}
        adminDisplayName="Alice Secret Admin"
        adminEmail="alice.secret@orcia.test"
        milestones={teamLeadMilestones}
        labels={frDictionary.progressiveAccostage}
      />,
    );

    const banner = screen.getByTestId("progressive-day0-accostage-banner");
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("1 / 3 complétées");
    expect(screen.queryByTestId("welcome-setup-admin-identity-name")).toBeNull();
    expect(banner.textContent).not.toContain("Alice Secret Admin");
    expect(banner.textContent).not.toContain("alice.secret@orcia.test");

    const iamBtn = screen.getByTestId("accostage-milestone-step-iam");
    expect(iamBtn.className).toContain("block");
    expect(iamBtn.className).toContain("w-full");
    expect(iamBtn.className).not.toContain("grid-cols-");
    const gridRow = iamBtn.querySelector('[class*="grid-cols-"]');
    expect(gridRow).not.toBeNull();
    expect(gridRow?.className).toContain("grid");

    // 0/0 observer edge case never unlocks compact toggle
    rerender(
      <ProgressiveDay0AccostageBanner
        completedCount={0}
        totalCount={0}
        defaultCompact={true}
        canConfigurePlatform={false}
        adminCreated={true}
        milestones={[]}
        labels={frDictionary.progressiveAccostage}
      />,
    );
    expect(screen.queryByTestId("accostage-compact-toggle-btn")).toBeNull();
    expect(screen.getByTestId("progressive-day0-accostage-banner").getAttribute("data-compact")).toBe("false");

    // Platform Admin sees admin identity and 6-step progress
    rerender(
      <ProgressiveDay0AccostageBanner
        completedCount={1}
        totalCount={6}
        canConfigurePlatform={true}
        adminCreated={true}
        adminDisplayName="Alice Secret Admin"
        milestones={[
          { index: 1, key: "first-admin", title: "1. Compte Admin", completed: true, targetRoute: "/profile" },
          ...teamLeadMilestones,
        ]}
        labels={frDictionary.progressiveAccostage}
      />,
    );
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("1 / 6 complétées");
    expect(screen.getByTestId("welcome-setup-admin-identity-name").textContent).toBe(
      "Alice Secret Admin",
    );
  });
});
