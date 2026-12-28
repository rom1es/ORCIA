import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ShellFederatedSearchModal } from "../components/ShellFederatedSearchModal";
import { CreateWorkspaceModal } from "../features/workspaces/CreateWorkspaceModal";
import { I18nProvider, useI18n } from "../i18n";

const searchUrls: string[] = [];
let fetchSpy: { mockRestore: () => void } | null = null;

afterEach(() => {
  fetchSpy?.mockRestore();
  fetchSpy = null;
  cleanup();
});

beforeEach(() => {
  searchUrls.length = 0;
  fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url.includes("/api/v1/search")) {
      searchUrls.push(url);
      return new Response(
        JSON.stringify({
          speed2_executed: true,
          hits: [
            {
              item_id: "s2-hit-1",
              family: "SOURCES_SNIPPETS",
              title: "Politique Budgétaire 2026",
              snippet: "Plafond mensuel et suivi FinOps par équipe.",
              workspace_id: "ws-pay",
              screen_route: "/spaces/ws-pay/sources",
              deep_link_uri: "/spaces/ws-pay/sources#doc-1",
              score: 0.91,
              badge: "Passage proche",
              highlight_duration_ms: 2000,
              opens_contextual_help_column: false,
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
  });
});

function SearchHarness({
  isOpen = true,
  isPlatformAdmin = false,
  primaryWorkflowKey,
  onSelectDeepLink = vi.fn(),
  onAskAssistant = vi.fn(),
  onClose = vi.fn(),
}: {
  isOpen?: boolean;
  isPlatformAdmin?: boolean;
  primaryWorkflowKey?: string;
  onSelectDeepLink?: (uri: string) => void;
  onAskAssistant?: (query: string) => void;
  onClose?: () => void;
}) {
  const { dictionary } = useI18n();
  return (
    <ShellFederatedSearchModal
      isOpen={isOpen}
      isFr={dictionary.locale === "fr"}
      pathname="/cockpit"
      activeScopeId="ws-pay"
      isPlatformAdmin={isPlatformAdmin}
      primaryWorkflowKey={primaryWorkflowKey}
      workspaces={[
        {
          workspaceId: "ws-pay",
          name: "Paiement Core",
          lifecyclePhase: "BUILD",
          visibilityMode: "STANDARD",
          ownerOrgUnitId: "ou-1",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 12.5,
        },
      ]}
      catalogItems={[
        {
          resourceId: "res-agent-1",
          uri: "agent://support-l2",
          scheme: "orcia",
          title: "Agent Support N2",
          description: "Analyse tickets",
          resourceType: "agent",
          sourceFormat: "ORCIA",
          version: "1.0.0",
          sha256Short: "abc1234",
          casKey: "cas-agent-1",
          visibilityScope: "SHARED_WORKSPACE",
          grantedPermissions: ["DISCOVER"],
          sourceMasked: false,
        },
        {
          resourceId: "res-proc-1",
          uri: "workflow://incident-triage",
          scheme: "orcia",
          title: "Triage Incident",
          description: "Escalade automatique",
          resourceType: "workflow",
          sourceFormat: "ORCIA",
          version: "1.0.0",
          sha256Short: "def5678",
          casKey: "cas-proc-1",
          visibilityScope: "SHARED_WORKSPACE",
          grantedPermissions: ["DISCOVER"],
          sourceMasked: false,
        },
      ]}
      ontologyConcepts={[
        {
          conceptKey: "sla-p1",
          canonicalTerm: "SLA P1",
          level: "3_WORKSPACE",
          scopeId: "ws-pay",
          definitionText: "Temps de réponse critique",
          immutable: false,
          synonyms: [],
          profileTranslations: {},
          impactedTemplates: [],
          impactedWorkflows: [],
          impactedRuns: [],
        },
      ]}
      labels={dictionary.topHeaderSearch}
      onSelectDeepLink={onSelectDeepLink}
      onAskAssistant={onAskAssistant}
      onClose={onClose}
    />
  );
}

describe("S1.5 — CreateWorkspaceModal RGAA guard & Command Palette Speed 1 enrichment", () => {
  it("guards dirty CreateWorkspaceModal on Escape and Cancel with RGAA unsaved-changes alert", () => {
    const onOpenChange = vi.fn();
    render(
      <I18nProvider initialLocale="fr">
        <CreateWorkspaceModal
          open={true}
          onOpenChange={onOpenChange}
          orgUnits={[
            {
              id: "ou-team",
              name: "Équipe Paiement",
              slug: "equipe-paiement",
              level: "TEAM",
              parentId: "ou-bu",
            },
          ]}
          onCreateWorkspace={vi.fn(async () => ({ workspaceId: "ws-1" }))}
          onNavigateToSpace={vi.fn()}
          onNavigateToOrganization={vi.fn()}
        />
      </I18nProvider>,
    );

    const dialog = screen.getByTestId("create-workspace-modal");
    expect(dialog.getAttribute("role")).toBe("dialog");
    expect(dialog.getAttribute("aria-modal")).toBe("true");
    expect(dialog.getAttribute("style")).toContain("var(--color-modal-backdrop)");

    // Anti-password-manager attributes preserved on form
    const form = screen.getByTestId("create-space-modal-form");
    expect(form.getAttribute("autocomplete")).toBe("off");
    expect(form.getAttribute("data-lpignore")).toBe("true");
    expect(form.getAttribute("data-1p-ignore")).toBe("true");
    expect(form.getAttribute("data-bwignore")).toBe("true");
    expect(form.getAttribute("data-form-type")).toBe("other");

    // Clean Escape closes directly
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onOpenChange).toHaveBeenCalledWith(false);
    onOpenChange.mockClear();

    // Dirty Escape triggers unsaved-changes alert instead of closing
    fireEvent.change(screen.getByTestId("create-space-name-input"), {
      target: { value: "Refonte Facturation" },
    });
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onOpenChange).not.toHaveBeenCalled();
    expect(screen.getByTestId("create-space-unsaved-changes-alert")).toBeDefined();

    // Stay keeps modal open with value intact
    fireEvent.click(screen.getByTestId("create-space-unsaved-stay-btn"));
    expect(screen.queryByTestId("create-space-unsaved-changes-alert")).toBeNull();
    expect((screen.getByTestId("create-space-name-input") as HTMLInputElement).value).toBe(
      "Refonte Facturation",
    );

    // Cancel also triggers unsaved alert, Discard closes cleanly
    fireEvent.click(screen.getByTestId("create-space-cancel-btn"));
    expect(screen.getByTestId("create-space-unsaved-changes-alert")).toBeDefined();
    fireEvent.click(screen.getByTestId("create-space-unsaved-discard-btn"));
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("preserves RFC 9457 error banner, auto-slug, and empty-name error on CreateWorkspaceModal", async () => {
    const onCreate = vi
      .fn()
      .mockRejectedValueOnce(new Error("409 Conflict: Slug already exists"))
      .mockResolvedValueOnce({ workspaceId: "ws-created-1" });
    const onNavigateToSpace = vi.fn();
    const onOpenChange = vi.fn();

    render(
      <I18nProvider initialLocale="en">
        <CreateWorkspaceModal
          open={true}
          onOpenChange={onOpenChange}
          orgUnits={[
            {
              id: "ou-team",
              name: "Core Team",
              slug: "core-team",
              level: "TEAM",
              parentId: "ou-bu",
            },
          ]}
          onCreateWorkspace={onCreate}
          onNavigateToSpace={onNavigateToSpace}
          onNavigateToOrganization={vi.fn()}
        />
      </I18nProvider>,
    );

    fireEvent.click(screen.getByTestId("create-space-submit-btn"));
    expect(screen.getByTestId("create-space-name-error")).toBeDefined();

    fireEvent.change(screen.getByTestId("create-space-name-input"), {
      target: { value: "Café Ops" },
    });
    fireEvent.click(screen.getByTestId("create-space-submit-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("create-space-error-banner")).toBeDefined();
    });

    fireEvent.click(screen.getByTestId("create-space-submit-btn"));
    await waitFor(() => {
      expect(onCreate).toHaveBeenLastCalledWith({
        name: "Café Ops",
        slug: "cafe-ops",
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        ownerOrgUnitId: "ou-team",
      });
    });
    expect(onNavigateToSpace).toHaveBeenCalledWith("ws-created-1");
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("gates Administration shortcut by RBAC and surfaces Speed 1 quick-jumps above live Speed 2 results", async () => {
    const onSelectDeepLink = vi.fn();
    const { rerender } = render(
      <I18nProvider initialLocale="fr">
        <SearchHarness isPlatformAdmin={false} onSelectDeepLink={onSelectDeepLink} />
      </I18nProvider>,
    );

    // Non-admin does NOT see Administration shortcut
    expect(screen.queryByTestId("cmdk-hit-plat-admin")).toBeNull();
    expect(screen.getByTestId("cmdk-hit-plat-cockpit")).toBeDefined();
    expect(screen.getByTestId("cmdk-hit-plat-finops")).toBeDefined();
    expect(screen.getByTestId("cmdk-hit-studio-shortcut")).toBeDefined();
    expect(screen.getByTestId("cmdk-hit-res-agent-1")).toBeDefined();
    expect(screen.getByTestId("cmdk-hit-res-proc-1")).toBeDefined();

    // Admin sees Administration shortcut and Studio deep-links to real workflow route
    rerender(
      <I18nProvider initialLocale="fr">
        <SearchHarness
          isPlatformAdmin={true}
          primaryWorkflowKey="wf-claims-v1"
          onSelectDeepLink={onSelectDeepLink}
        />
      </I18nProvider>,
    );
    expect(screen.getByTestId("cmdk-hit-plat-admin")).toBeDefined();

    // Clicking Studio shortcut navigates to /processes/studio/wf-claims-v1?workspaceId=ws-pay
    fireEvent.click(screen.getByTestId("cmdk-open-btn-studio-shortcut"));
    expect(onSelectDeepLink).toHaveBeenCalledWith(
      "/processes/studio/wf-claims-v1?workspaceId=ws-pay",
    );

    // Filtering "finops" keeps Speed 1 FinOps quick-jump on top and appends live Speed 2 below
    fireEvent.change(screen.getByTestId("cmdk-search-input"), { target: { value: "finops" } });
    expect(screen.getByTestId("cmdk-hit-plat-finops")).toBeDefined();
    expect(screen.queryByTestId("cmdk-hit-plat-cockpit")).toBeNull();

    // Tab scope cycling preserved (WORKSPACE -> ALL_WORKSPACES)
    fireEvent.keyDown(screen.getByTestId("top-header-search-command"), { key: "Tab" });
    expect(screen.getByTestId("cmdk-scope-ALL_WORKSPACES").getAttribute("aria-selected")).toBe(
      "true",
    );

    // ⌘↵ preview preserved
    fireEvent.click(screen.getByTestId("cmdk-preview-btn-plat-finops"));
    expect(screen.getByTestId("cmdk-preview-pane")).toBeDefined();

    // Live Speed 2 searchFederated coexists below Speed 1
    fireEvent.click(screen.getByTestId("cmdk-trigger-speed2-btn"));
    await waitFor(() => {
      expect(searchUrls.length).toBeGreaterThanOrEqual(1);
      const lastUrl = searchUrls[searchUrls.length - 1] ?? "";
      expect(lastUrl).toContain("q=finops");
      expect(lastUrl).toContain("scope=ALL_WORKSPACES");
      expect(lastUrl).toContain("workspace_id=ws-pay");
      expect(lastUrl).toContain("locale=fr");
      expect(screen.getByTestId("cmdk-speed2-appended-group")).toBeDefined();
      expect(screen.getByTestId("cmdk-hit-s2-hit-1")).toBeDefined();
    });
    expect(screen.getByTestId("cmdk-speed1-locked-group")).toBeDefined();
    expect(screen.getByTestId("cmdk-hit-plat-finops")).toBeDefined();
  });

  it("resets query and Speed 2 results when ShellFederatedSearchModal closes and reopens", async () => {
    const { rerender } = render(
      <I18nProvider initialLocale="fr">
        <SearchHarness isPlatformAdmin={false} />
      </I18nProvider>,
    );

    fireEvent.change(screen.getByTestId("cmdk-search-input"), { target: { value: "finops" } });
    fireEvent.click(screen.getByTestId("cmdk-trigger-speed2-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("cmdk-hit-s2-hit-1")).toBeDefined();
    });
    expect(screen.queryByTestId("cmdk-hit-plat-cockpit")).toBeNull();

    // Close modal
    rerender(
      <I18nProvider initialLocale="fr">
        <SearchHarness isOpen={false} isPlatformAdmin={false} />
      </I18nProvider>,
    );

    // Reopen modal -> query filter & Speed 2 hits must be cleared
    rerender(
      <I18nProvider initialLocale="fr">
        <SearchHarness isPlatformAdmin={false} />
      </I18nProvider>,
    );
    expect(screen.getByTestId("cmdk-hit-plat-cockpit")).toBeDefined();
    expect(screen.queryByTestId("cmdk-hit-s2-hit-1")).toBeNull();
  });

  it("prevents duplicate onCreateWorkspace submission when pressing Enter while submitting", async () => {
    let resolveCreate!: (value: { workspaceId: string }) => void;
    const onCreate = vi.fn(
      () =>
        new Promise<{ workspaceId: string }>((resolve) => {
          resolveCreate = resolve;
        }),
    );

    render(
      <I18nProvider initialLocale="en">
        <CreateWorkspaceModal
          open={true}
          onOpenChange={vi.fn()}
          orgUnits={[
            {
              id: "ou-team",
              name: "Core Team",
              slug: "core-team",
              level: "TEAM",
              parentId: "ou-bu",
            },
          ]}
          onCreateWorkspace={onCreate}
          onNavigateToSpace={vi.fn()}
          onNavigateToOrganization={vi.fn()}
        />
      </I18nProvider>,
    );

    fireEvent.change(screen.getByTestId("create-space-name-input"), {
      target: { value: "Billing Ops" },
    });
    const form = screen.getByTestId("create-space-modal-form");
    fireEvent.submit(form);
    fireEvent.submit(form);

    expect(onCreate).toHaveBeenCalledTimes(1);
    resolveCreate({ workspaceId: "ws-billing" });
    await waitFor(() => {
      expect(onCreate).toHaveBeenCalledTimes(1);
    });
  });
});
