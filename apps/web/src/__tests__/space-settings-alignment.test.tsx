// @vitest-environment jsdom
import { createOrciaApiClient } from "@orcia/api-client";
import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ConfiguredOrgUnit } from "../components/platformSetupStorageHelpers";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import {
  clearLastVisitedWorkspaceId,
  setLastVisitedWorkspaceId,
} from "../components/sessionLastVisitedSpace";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { WorkspaceMembersAndSettingsTab } from "../features/workspaces/WorkspaceMembersAndSettingsTab";
import {
  buildWorkspaceRosterEntries,
  deriveMemberIdentity,
} from "../features/workspaces/WorkspaceMembersRosterTable";
import { I18nProvider } from "../i18n";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestPlatformSetupState,
} from "./vitest.setup";

const BU_ID = "0195f250-0000-7000-8000-000000000001";
const TEAM_ID = "0195f250-0000-7000-8000-000000000002";
const TEAM_WS_ID = "0195f250-0000-7000-8000-000000000101";
const PERSONAL_WS_ID = "0195f250-0000-7000-8000-000000000102";
const CONF_WS_ID = "0195f250-0000-7000-8000-000000000103";

const ORG_UNITS: readonly ConfiguredOrgUnit[] = [
  {
    id: TEAM_ID,
    name: "Direction Produit",
    slug: "direction-produit",
    level: "TEAM",
    parentId: BU_ID,
    billingEnabled: true,
    leadUserId: "claire.martin@orcia.test",
    leadUserIds: ["claire.martin@orcia.test"],
    memberUserIds: ["bob.dev@orcia.test", "nadia.ops@orcia.test"],
  },
];

function seedSettingsFixture(options?: { readonly readOnlyObserver?: boolean }) {
  const email = "claire.martin@orcia.test";
  seedVitestPlatformSetupState(
    {
      org_units: [
        {
          id: BU_ID,
          name: "Division Produit",
          slug: "division-produit",
          kind: "BU",
          level: "BU",
          parentId: null,
          billingEnabled: true,
        },
        {
          id: TEAM_ID,
          name: "Direction Produit",
          slug: "direction-produit",
          kind: "TEAM",
          level: "TEAM",
          parentId: BU_ID,
          billingEnabled: true,
          lead_user_id: email,
          lead_user_ids: [email],
          member_user_ids: ["bob.dev@orcia.test", "nadia.ops@orcia.test"],
        },
      ],
      workspaces: [
        {
          workspaceId: TEAM_WS_ID,
          slug: "socle-produit",
          name: "Espace Socle Produit",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Direction Produit",
          visibilityMode: "STANDARD",
          lifecyclePhase: "BUILD",
          accessMode: options?.readOnlyObserver
            ? "READ_ONLY_OBSERVER"
            : "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: PERSONAL_WS_ID,
          slug: `personal-${PERSONAL_WS_ID}`,
          name: "Mon Espace Personnel",
          ownerUserId: email,
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Direction Produit",
          visibilityMode: "PRIVATE_USER",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
        {
          workspaceId: CONF_WS_ID,
          slug: "conf-audit",
          name: "Audit Confidentiel",
          ownerOrgUnitId: TEAM_ID,
          ownerOrgUnitName: "Direction Produit",
          visibilityMode: "CONFIDENTIAL_RESTRICTED",
          lifecyclePhase: "BUILD",
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        },
      ],
      llm_tiers: [
        { id: "llm-1", provider: "openai", model_id: "gpt-4o-mini", tier: "standard", enabled: true },
      ],
    },
    {
      email,
      displayName: "Claire Martin",
      roles: options?.readOnlyObserver ? ["AUDITOR"] : ["PLATFORM_ADMIN"],
    },
  );

  useAuthSessionStore.setState({
    isAuthenticated: true,
    isHydrating: false,
    accessToken: "mock-token-s25",
    email,
    displayName: "Claire Martin",
    roles: options?.readOnlyObserver ? ["AUDITOR"] : ["PLATFORM_ADMIN"],
    activeHat: options?.readOnlyObserver ? "AUDITOR" : "PLATFORM_ADMIN",
    readOnlyObserver: Boolean(options?.readOnlyObserver),
  });
}

async function mountAt(path: string, locale: "fr" | "en" = "fr") {
  const queryClient = createOrciaQueryClient();
  const router = createOrciaRouter({
    queryClient,
    history: createMemoryHistory({ initialEntries: [path] }),
  });
  await router.load();
  const view = render(
    <I18nProvider initialLocale={locale}>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </I18nProvider>,
  );
  return { ...view, router };
}

beforeEach(() => {
  clearPlatformSetupStorage();
  clearLastVisitedWorkspaceId();
  clearSavedActiveScopeId();
  resetAuthSessionStore();
  resetVitestApiBackend();
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("S2.5 — Space Settings Integrated Header, Tabs, Member Search & 3-Col Roster Table", () => {
  it("renders OrciaIntegratedPageHeader, space-type badge, Général/Membres tabs, conditional search, and 3-column roster table in FR", async () => {
    seedSettingsFixture();
    setLastVisitedWorkspaceId(TEAM_WS_ID);
    await mountAt(`/spaces/${TEAM_WS_ID}/settings`, "fr");

    const header = await screen.findByTestId("space-settings-header");
    expect(header.className).toContain("orcia-ds-integrated-page-header");
    expect(screen.getByTestId("space-settings-header-title").textContent).toBe("Paramètres");
    expect(screen.getByTestId("space-settings-badge").textContent).toBe("Espace d’équipe");

    // General tab is active by default: visibility + instructions visible, search toolbar absent
    expect(screen.getByTestId("workspace-settings-summary-card")).toBeDefined();
    expect(screen.getByTestId("workspace-detail-members-content")).toBeDefined();
    expect(screen.queryByTestId("workspace-members-search-toolbar")).toBeNull();
    expect(screen.queryByTestId("workspace-members-roster-card")).toBeNull();

    // Membres tab count matches 1 lead + 2 members = 3
    const membersTab = screen.getByTestId("space-settings-tab-members");
    expect(membersTab.textContent).toContain("Membres");
    expect(membersTab.textContent).toContain("3");

    // Switch to Membres tab -> search toolbar + 3-column roster table appear
    fireEvent.click(membersTab);
    expect(await screen.findByTestId("workspace-members-search-toolbar", undefined, { timeout: 5000 })).toBeDefined();
    expect(screen.getByTestId("workspace-members-roster-card")).toBeDefined();
    expect(screen.queryByTestId("workspace-settings-summary-card")).toBeNull();
    expect(screen.getByTestId("workspace-members-count").textContent).toContain("3");

    const table = screen.getByTestId("workspace-members-roster-table");
    const headers = within(table)
      .getAllByRole("columnheader")
      .map((th) => th.textContent?.trim());
    expect(headers).toEqual(["Membre", "Adresse e-mail", "Rôle"]);

    const leadRow = screen.getByTestId("workspace-member-lead-claire.martin@orcia.test");
    expect(leadRow.textContent).toContain("CM");
    expect(leadRow.textContent).toContain("Claire Martin");
    expect(leadRow.textContent).toContain("claire.martin@orcia.test");
    expect(leadRow.textContent).toContain("Responsable");

    const memberRow = screen.getByTestId("workspace-member-item-bob.dev@orcia.test");
    expect(memberRow.textContent).toContain("BD");
    expect(memberRow.textContent).toContain("bob.dev@orcia.test");
    expect(memberRow.textContent).toContain("Membre");

    // Filter by role / email / name
    const searchInput = screen.getByTestId("workspace-members-search-input");
    fireEvent.change(searchInput, { target: { value: "nadia" } });
    expect(screen.getByTestId("workspace-members-count").textContent).toContain("1");
    expect(screen.getByTestId("workspace-member-item-nadia.ops@orcia.test")).toBeDefined();
    expect(screen.queryByTestId("workspace-member-lead-claire.martin@orcia.test")).toBeNull();

    // Zero-match state
    fireEvent.change(searchInput, { target: { value: "nonexistent-user" } });
    expect(screen.getByTestId("workspace-members-no-match-hint")).toBeDefined();
    expect(screen.getByTestId("workspace-members-count").textContent).toContain("0");

    // Clear restores all 3 rows
    fireEvent.click(screen.getByTestId("workspace-members-search-clear-btn"));
    expect(screen.getByTestId("workspace-members-count").textContent).toContain("3");
    expect(screen.getByTestId("workspace-member-lead-claire.martin@orcia.test")).toBeDefined();
  });

  it("renders Personal space badge, FinOps exclusion notice, and hides team roster & visibility", async () => {
    seedSettingsFixture();
    await createOrciaApiClient({ baseUrl: "" }).updateUserPreferences({ locale: "en" });
    setLastVisitedWorkspaceId(PERSONAL_WS_ID);
    await mountAt(`/spaces/${PERSONAL_WS_ID}/settings`, "en");

    await screen.findByTestId("space-settings-header");
    await waitFor(() => {
      expect(screen.getByTestId("space-settings-header-title").textContent).toBe("Settings");
    });
    expect(screen.getByTestId("space-settings-badge").textContent).toBe("Personal space");
    expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
    expect(screen.queryByTestId(`workspace-card-visibility-select-${PERSONAL_WS_ID}`)).toBeNull();
    expect(screen.queryByTestId("workspace-members-roster-card")).toBeNull();

    fireEvent.click(screen.getByTestId("space-settings-tab-members"));
    expect(screen.getByTestId("workspace-personal-finops-notice")).toBeDefined();
    expect(screen.queryByTestId("workspace-members-roster-card")).toBeNull();
    expect(screen.queryByTestId("workspace-members-search-toolbar")).toBeNull();
  });

  it("preserves workspace governance fields when saving custom instructions (E02-REQ-08b)", async () => {
    seedSettingsFixture();
    setLastVisitedWorkspaceId(TEAM_WS_ID);
    await mountAt(`/spaces/${TEAM_WS_ID}/settings`, "fr");

    const textarea = (await screen.findByTestId(
      "workspace-instructions-textarea",
    )) as HTMLTextAreaElement;
    await waitFor(() => {
      expect(textarea.value.length).toBeGreaterThan(0);
    });

    fireEvent.change(textarea, {
      target: { value: "Toujours citer les décisions d'architecture validées." },
    });
    fireEvent.click(screen.getByTestId("workspace-instructions-save-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("workspace-instructions-saved-badge")).toBeDefined();
    });

    const patchCall = [...getRecordedVitestApiCalls()]
      .reverse()
      .find(
        (call) =>
          call.path === "/api/v1/assistant/governance/mode-a/workspace" && call.method === "PUT",
      );
    expect(patchCall).toBeDefined();
    const payload = patchCall?.body as Record<string, unknown>;
    expect(payload.workspace_id).toBe(TEAM_WS_ID);
    expect(payload.workspace_instructions).toBe(
      "Toujours citer les décisions d'architecture validées.",
    );
    expect(payload).toHaveProperty("arbitration_policy");
    expect(payload).toHaveProperty("default_checked_sources");
    expect(payload).toHaveProperty("recommended_agents");
    expect(payload).toHaveProperty("mcp_expose_assistant");
  });

  it("preserves CONFIDENTIAL_RESTRICTED hint, READ_ONLY_OBSERVER locks, and embedded mode compatibility", async () => {
    seedSettingsFixture({ readOnlyObserver: true });
    setLastVisitedWorkspaceId(CONF_WS_ID);
    render(
      <I18nProvider initialLocale="en">
        <WorkspaceMembersAndSettingsTab
          isFr={false}
          activeWorkspace={{
            workspaceId: CONF_WS_ID,
            slug: "conf-audit",
            name: "Audit Confidentiel",
            ownerOrgUnitId: TEAM_ID,
            ownerOrgUnitName: "Direction Produit",
            visibilityMode: "CONFIDENTIAL_RESTRICTED",
            lifecyclePhase: "BUILD",
            accessMode: "READ_ONLY_OBSERVER",
            finopsCostUsd: 0,
            suggestedWorkflows: [],
          }}
          orgUnits={ORG_UNITS}
          hidePacksSection={true}
          onUpdateWorkspaceVisibility={vi.fn()}
        />
      </I18nProvider>,
    );

    // Embedded mode renders roster table + visibility card + instructions card simultaneously
    expect(screen.getByTestId("workspace-members-roster-card")).toBeDefined();
    expect(screen.getByTestId("workspace-members-roster-table")).toBeDefined();
    expect(screen.getByTestId("workspace-settings-summary-card")).toBeDefined();
    expect(screen.getByTestId(`workspace-visibility-confidential-preserved-${CONF_WS_ID}`)).toBeDefined();
    expect(screen.getByTestId(`workspace-visibility-observer-locked-hint-${CONF_WS_ID}`)).toBeDefined();
    expect(
      (screen.getByTestId(`workspace-card-visibility-select-${CONF_WS_ID}`) as HTMLSelectElement)
        .disabled,
    ).toBe(true);
    expect(screen.queryByTestId("workspace-packs-tab-section")).toBeNull();
  });

  it("handles non-email/empty IDs, deduplicates leads over members, and renders empty team hint", () => {
    expect(deriveMemberIdentity("")).toEqual({ displayName: "—", initials: "?", email: "—" });
    expect(deriveMemberIdentity("svc-bot")).toEqual({
      displayName: "svc-bot",
      initials: "SB",
      email: "—",
    });
    const deduped = buildWorkspaceRosterEntries(
      {
        ...ORG_UNITS[0]!,
        leadUserId: "claire.martin@orcia.test",
        leadUserIds: ["claire.martin@orcia.test"],
        memberUserIds: ["claire.martin@orcia.test", "bob.dev@orcia.test", "bob.dev@orcia.test"],
      },
      "Responsable",
      "Membre",
    );
    expect(deduped.map((e) => [e.id, e.role])).toEqual([
      ["claire.martin@orcia.test", "LEAD"],
      ["bob.dev@orcia.test", "MEMBER"],
    ]);

    render(
      <I18nProvider initialLocale="fr">
        <WorkspaceMembersAndSettingsTab
          isFr={true}
          layoutMode="integrated"
          activeTab="members"
          activeWorkspace={{
            workspaceId: TEAM_WS_ID,
            slug: "socle-produit",
            name: "Espace Vide",
            ownerOrgUnitId: TEAM_ID,
            ownerOrgUnitName: "Direction Produit",
            visibilityMode: "STANDARD",
            lifecyclePhase: "BUILD",
            accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
            finopsCostUsd: 0,
            suggestedWorkflows: [],
          }}
          orgUnits={[{ ...ORG_UNITS[0]!, leadUserId: null, leadUserIds: [], memberUserIds: [] }]}
          hidePacksSection={true}
        />
      </I18nProvider>,
    );
    expect(screen.getByTestId("workspace-members-empty-hint")).toBeDefined();
  });
});
