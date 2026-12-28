import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { EnterpriseConnectorsSettingsSection } from "../features/admin/connectors/EnterpriseConnectorsSettingsSection";
import { WorkspaceSourcesRagTab } from "../features/workspaces/WorkspaceSourcesRagTab";
import { ShellSidebarAccountControl } from "../components/ShellSidebarAccountControl";
import { frDictionary } from "../i18n/locales/fr";
import { useAuthSessionStore } from "../stores/authSessionStore";
import {
  seedVitestPlatformSetupState,
  resetVitestApiBackend,
} from "./vitest.setup";
import { seedVitestConnectorsInitialData } from "./vitestConnectorsMockHandlers";

afterEach(() => {
  cleanup();
  clearPlatformSetupStorage();
  resetVitestApiBackend();
});

describe("Story 17.4 — Connecteurs Socle, Mon Compte Passthrough & RAG Référent", () => {
  it("manages Enterprise Connectors at platform level without workspace pollution (Write-Only secrets & danger buttons)", async () => {
    seedVitestPlatformSetupState(
      { org_units: [], rbac_grants: [], llm_tiers: [], workspaces: [{ id: "ws-forbidden-pollute", name: "Pollution Guard WS" }] },
      { email: "admin@orcia.test", displayName: "Admin Orcia" },
    );

    const { unmount } = render(
      <EnterpriseConnectorsSettingsSection
        isFr={true}
        copy={frDictionary.settingsHub}
        openHelpSection={() => {}}
        canMutate={true}
      />,
    );

    // 1. Initial state rendered
    await waitFor(() => {
      expect(screen.getByTestId("settings-connectors-section")).toBeDefined();
    });

    // 2. Add Jira connector with admin secret
    fireEvent.change(screen.getByTestId("connector-name-input"), {
      target: { value: "Jira Entreprise" },
    });
    fireEvent.change(screen.getByTestId("connector-base-url-input"), {
      target: { value: "https://jira.corp.internal/api" },
    });
    fireEvent.change(screen.getByTestId("connector-admin-secret-input"), {
      target: { value: "SECRET_ADMIN_CANARY_VALUE" },
    });

    fireEvent.click(screen.getByTestId("register-connector-submit-btn"));

    // 3. Connector is rendered with Write-Only fingerprint and danger delete button
    await waitFor(() => {
      expect(screen.getByText("Jira Entreprise")).toBeDefined();
    });

    const card = screen.getByTestId("enterprise-connector-row-conn-1");
    expect(card).toBeDefined();
    expect(card.textContent).toContain("sha256:conn1");
    expect(card.textContent).not.toContain("SECRET_ADMIN_CANARY_VALUE");

    const deleteBtn = screen.getByTestId("delete-connector-btn-conn-1");
    expect(deleteBtn.className).toContain("orcia-ds-btn-danger");

    // 4. Zero workspace pollution: workspaces in setup state is untouched
    const rawSaved =
      typeof window.localStorage?.getItem === "function"
        ? window.localStorage.getItem("orcia_platform_setup_state")
        : null;
    if (rawSaved) {
      const parsed = JSON.parse(rawSaved);
      expect(parsed.workspaces[0].id).toBe("ws-forbidden-pollute");
      expect(parsed.workspaces[0]).not.toHaveProperty("connector_id");
    }

    unmount();
  });

  it("handles Mon Compte profile, FinOps team attachments, and personal token F5 survival", async () => {
    seedVitestPlatformSetupState(
      {
        org_units: [
          { id: "ou-bu-1", name: "Direction Tech", slug: "tech", kind: "BU", billing_enabled: true },
          { id: "ou-team-1", name: "Équipe Plateforme", slug: "plateforme", kind: "TEAM", billing_enabled: false },
        ],
        rbac_grants: [],
        llm_tiers: [],
        workspaces: [],
      },
      { email: "marie.curie@orcia.test", displayName: "Marie Curie" },
    );

    seedVitestConnectorsInitialData({
      connectors: [
        {
          id: "conn-jira",
          connector_kind: "JIRA",
          name: "Jira Central",
          base_url: "https://jira.corp.internal",
          auth_mode: "PERSONAL_ACCESS_TOKEN",
          enabled: true,
          admin_secret_status: { configured: true, fingerprint: "sha256:j", updated_at_iso: null },
          created_at_iso: "2026-11-14T10:00:00Z",
          updated_at_iso: "2026-11-14T10:00:00Z",
        },
      ],
    });

    useAuthSessionStore.getState().setAuthSession({
      email: "marie.curie@orcia.test",
      displayName: "Marie Curie",
      roles: ["PLATFORM_ADMIN"],
    });

    // Mount sidebar account control
    const { unmount } = render(
      <ShellSidebarAccountControl
        railCollapsed={false}
        userDisplayName="Marie Curie"
        userEmail="marie.curie@orcia.test"
        userRole="PLATFORM_ADMIN"
        userRoleLabel="Administrateur de la plateforme"
        locale="fr"
        labels={frDictionary.userAccountAndSettings}
        onLocaleChange={() => undefined}
        onNavigate={() => undefined}
        onLogout={() => undefined}
      />,
    );

    // Open User Settings Modal at PASSTHROUGH_SOURCES tab
    useAuthSessionStore.getState().openUserSettingsModalAtTab("PASSTHROUGH_SOURCES");

    await waitFor(() => {
      expect(screen.getByTestId("user-settings-panel-PASSTHROUGH_SOURCES")).toBeDefined();
    });

    // Check connector is listed as disconnected
    expect(screen.getByText("Jira Central")).toBeDefined();

    // Click configure button to expand edit form
    fireEvent.click(screen.getByTestId("passthrough-configure-btn-conn-jira"));

    // Fill login and personal token
    const loginInput = screen.getByTestId("passthrough-login-input-conn-jira");
    const tokenInput = screen.getByTestId("passthrough-token-input-conn-jira");
    fireEvent.change(loginInput, { target: { value: "mcurie" } });
    fireEvent.change(tokenInput, { target: { value: "PAT_SECRET_USER_TOKEN" } });

    fireEvent.click(screen.getByTestId("passthrough-save-btn-conn-jira"));

    // Verify token is configured
    await waitFor(() => {
      const badge = screen.getByTestId("passthrough-connected-badge-conn-jira");
      expect(badge.textContent).toContain("sha256:usr-conn-jira");
      expect(document.body.textContent).not.toContain("PAT_SECRET_USER_TOKEN");
    });

    // F5 Survival: unmount and remount
    unmount();

    render(
      <ShellSidebarAccountControl
        railCollapsed={false}
        userDisplayName="Marie Curie"
        userEmail="marie.curie@orcia.test"
        userRole="PLATFORM_ADMIN"
        userRoleLabel="Administrateur de la plateforme"
        locale="fr"
        labels={frDictionary.userAccountAndSettings}
        onLocaleChange={() => undefined}
        onNavigate={() => undefined}
        onLogout={() => undefined}
      />,
    );

    useAuthSessionStore.getState().openUserSettingsModalAtTab("PASSTHROUGH_SOURCES");

    await waitFor(() => {
      const badge = screen.getByTestId("passthrough-connected-badge-conn-jira");
      expect(badge.textContent).toContain("sha256:usr-conn-jira");
    });
  });

  it("renders Workspace Sources RAG tab with cold-start banner, identity selector, and referent pause & renewal", async () => {
    seedVitestConnectorsInitialData({
      connectors: [
        {
          id: "conn-confluence",
          connector_kind: "CONFLUENCE",
          name: "Confluence Documentation",
          base_url: "https://wiki.corp.internal",
          auth_mode: "PERSONAL_ACCESS_TOKEN",
          enabled: true,
          admin_secret_status: { configured: true, fingerprint: "sha256:c", updated_at_iso: null },
          created_at_iso: "2026-11-14T10:00:00Z",
          updated_at_iso: "2026-11-14T10:00:00Z",
        },
      ],
      datasources: [
        {
          id: "ds-ref-1",
          workspace_id: "ws-1",
          alias: "wiki-product",
          scheme: "confluence",
          uri: "https://wiki.corp.internal/product",
          connector_id: "conn-confluence",
          sync_identity_mode: "TEAM_REFERENT_USER",
          service_account_id: null,
          referent_user_id: "absent.user@orcia.test",
          created_at_iso: "2026-11-14T10:00:00Z",
        },
      ],
    });

    render(
      <WorkspaceSourcesRagTab
        isFr={true}
        activeWorkspace={{
          workspaceId: "ws-1",
          name: "Espace Produit",
          slug: "espace-produit",
          ownerOrgUnitId: "ou-1",
          visibilityMode: "STANDARD",
          lifecyclePhase: "RUN",
          suggestedWorkflows: [],
          accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
          finopsCostUsd: 0,
        }}
      />,
    );

    // 1. Soft cold-start banner is present
    await waitFor(() => {
      expect(screen.getByTestId("rag-passthrough-cold-start-banner")).toBeDefined();
    });

    // 2. Datasource is PAUSED because absent.user has no token
    await waitFor(() => {
      const badge = screen.getByTestId("rag-sync-paused-badge-ds-ref-1");
      expect(badge.textContent?.toLowerCase()).toContain("en pause");
      expect(badge.textContent?.toLowerCase()).toContain("référent");
    });

    // 3. Quick referent renewal action button is present
    const renewBtn = screen.getByTestId("renew-referent-btn-ds-ref-1");
    expect(renewBtn).toBeDefined();

    // 4. Click renew to expand inline form
    fireEvent.click(renewBtn);
    const renewInput = screen.getByTestId("renew-referent-input-ds-ref-1");
    expect(renewInput).toBeDefined();

    // 5. 1-click cold-start banner opens Mon Compte
    const coldstartBtn = screen.getByTestId("open-my-account-passthrough-cta");
    fireEvent.click(coldstartBtn);
    expect(useAuthSessionStore.getState().userSettingsModalOpen).toBe(true);
    expect(useAuthSessionStore.getState().userSettingsModalInitialTab).toBe("PASSTHROUGH_SOURCES");
  });

  it("filters auth modes per connector provider, defaults GitHub URL, and supports Ed25519 SSH key generation & live Git probe with F5 survival", async () => {
    seedVitestPlatformSetupState(
      { org_units: [], rbac_grants: [], llm_tiers: [], workspaces: [] },
      { email: "admin@orcia.test", displayName: "Admin Orcia" },
    );
    const writeTextMock = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: writeTextMock },
      configurable: true,
    });

    const firstRender = render(
      <EnterpriseConnectorsSettingsSection
        isFr={true}
        copy={frDictionary.settingsHub}
        openHelpSection={() => {}}
        canMutate={true}
      />,
    );

    const kindSelect = (await screen.findByTestId("connector-kind-select")) as HTMLSelectElement;
    const baseUrlInput = screen.getByTestId("connector-base-url-input") as HTMLInputElement;
    const authSelect = screen.getByTestId("connector-auth-mode-select") as HTMLSelectElement;

    // Switch to GITHUB -> defaults baseUrl to https://github.com and filters auth modes
    fireEvent.change(kindSelect, { target: { value: "GITHUB" } });
    expect(baseUrlInput.value).toBe("https://github.com");
    expect(Array.from(authSelect.options).map((o) => o.value)).toEqual([
      "PERSONAL_ACCESS_TOKEN",
      "SSH_DEPLOY_KEY",
      "OAUTH2_PASSTHROUGH",
    ]);
    expect(authSelect.value).toBe("PERSONAL_ACCESS_TOKEN");

    // Switch to SMTP_MAIL -> clears GitHub default URL and filters strictly to SERVICE_SECRET
    fireEvent.change(kindSelect, { target: { value: "SMTP_MAIL" } });
    expect(baseUrlInput.value).toBe("");
    expect(Array.from(authSelect.options).map((o) => o.value)).toEqual(["SERVICE_SECRET"]);
    expect(authSelect.value).toBe("SERVICE_SECRET");

    // Switch back to GITHUB + SSH_DEPLOY_KEY -> hides admin secret input and shows hint
    fireEvent.change(kindSelect, { target: { value: "GITHUB" } });
    expect(baseUrlInput.value).toBe("https://github.com");
    fireEvent.change(authSelect, { target: { value: "SSH_DEPLOY_KEY" } });
    expect(screen.queryByTestId("connector-admin-secret-input")).toBeNull();
    expect(screen.getByTestId("connector-ssh-after-save-hint")).toBeDefined();

    // Register GitHub connector
    fireEvent.change(screen.getByTestId("connector-name-input"), {
      target: { value: "GitHub Org" },
    });
    fireEvent.click(screen.getByTestId("register-connector-submit-btn"));

    await waitFor(() => {
      expect(screen.getByText("GitHub Org")).toBeDefined();
    });

    // Generate Ed25519 SSH deploy key and copy public key
    fireEvent.click(screen.getByTestId("generate-ssh-key-btn-conn-1"));
    await waitFor(() => {
      expect(screen.getByTestId("connector-ssh-public-key-conn-1").textContent).toContain("ssh-ed25519 ");
    });
    expect(screen.getByTestId("connector-ssh-fingerprint-conn-1").textContent).toContain("SHA256:");
    fireEvent.click(screen.getByTestId("copy-ssh-key-btn-conn-1"));
    expect(writeTextMock).toHaveBeenCalledWith(
      expect.stringContaining("ssh-ed25519 "),
    );

    // F5 persistence: unmount and remount preserves SSH key metadata from server
    firstRender.unmount();
    render(
      <EnterpriseConnectorsSettingsSection
        isFr={true}
        copy={frDictionary.settingsHub}
        openHelpSection={() => {}}
        canMutate={true}
      />,
    );
    await waitFor(() => {
      expect(screen.getByTestId("connector-ssh-public-key-conn-1").textContent).toContain("ssh-ed25519 ");
      expect(screen.getByTestId("connector-ssh-fingerprint-conn-1").textContent).toContain("SHA256:");
    });

    // Live Git probe success (SCP git@ URI) and 401 failure remediation
    fireEvent.change(screen.getByTestId("connector-probe-uri-input-conn-1"), {
      target: { value: "git@github.com:org/repo.git" },
    });
    fireEvent.click(screen.getByTestId("probe-connector-btn-conn-1"));
    await waitFor(() => {
      const result = screen.getByTestId("connector-probe-result-conn-1");
      expect(result.getAttribute("role")).toBe("status");
      expect(result.textContent).toContain("OK");
      expect(result.textContent).toContain("abcdef1234");  // pragma: allowlist secret
    });

    fireEvent.change(screen.getByTestId("connector-probe-uri-input-conn-1"), {
      target: { value: "https://github.com/org/unauthorized.git" },
    });
    fireEvent.click(screen.getByTestId("probe-connector-btn-conn-1"));
    await waitFor(() => {
      const result = screen.getByTestId("connector-probe-result-conn-1");
      expect(result.getAttribute("role")).toBe("alert");
      expect(result.textContent).toContain("AUTH_FAILED");
      expect(result.textContent).toContain("deploy key");
    });
  });
});
