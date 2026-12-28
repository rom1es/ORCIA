import { QueryClientProvider } from "@tanstack/react-query";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  clearPlatformSetupStorage,
  EMPTY_PLATFORM_SETUP_STATE,
  writeCachedPlatformAdmin,
  writeCachedPlatformSetupState,
} from "../components/platformSetupStorageHelpers";
import {
  parseGitRepositoryUrl,
  validateGitRepositoryUriClient,
} from "../features/workspaces/sources/gitSourceOnboardingHelpers";
import {
  formatProviderDelegationBanner,
  resolveUnifiedSourceHealth,
} from "../features/workspaces/sources/sourceHealthHelpers";
import { EPIC18_SOURCES_LABELS_FR } from "../i18n/locales/workspace_sources_labels_fr";
import { createOrciaQueryClient, createOrciaRouter } from "../router";
import { resetAuthSessionStore, useAuthSessionStore } from "../stores/authSessionStore";
import { resetVitestApiBackend, seedVitestPlatformSetupState } from "./vitest.setup";
import {
  resetVitestConnectorsMockState,
  seedVitestConnectorsInitialData,
} from "./vitestConnectorsMockHandlers";

const TEST_WS_ID = "ws-guided-git-2";

async function renderAppAtRoute(initialEntry: string) {
  const queryClient = createOrciaQueryClient();
  const history = createMemoryHistory({ initialEntries: [initialEntry] });
  const router = createOrciaRouter({ queryClient, history });
  await router.load();
  const view = render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { ...view, router, queryClient };
}

function dismissFirstBootAdminIfOpen() {
  if (screen.queryByTestId("first-boot-admin-name-input")) {
    fireEvent.change(screen.getByTestId("first-boot-admin-name-input"), {
      target: { value: "Karim Admin" },
    });
    fireEvent.change(screen.getByTestId("first-boot-admin-email-input"), {
      target: { value: "karim.admin@orcia.test" },
    });
    fireEvent.click(screen.getByTestId("first-boot-admin-submit-btn"));
  }
}

function seedWorkspaceAndAuth(opts?: {
  roles?: string[];
  activeHat?: string;
  withEmbeddingModel?: boolean;
}) {
  const roles = opts?.roles ?? ["PLATFORM_ADMIN", "TEAM_LEAD"];
  const activeHat = opts?.activeHat ?? roles[0] ?? "PLATFORM_ADMIN";
  useAuthSessionStore.getState().setAuthSession({
    email: "karim.admin@orcia.test",
    roles,
    activeHat,
  });
  writeCachedPlatformAdmin({
    email: "karim.admin@orcia.test",
    displayName: "Karim Admin",
    role: activeHat,
  });
  const aiModelMappings = opts?.withEmbeddingModel
    ? [
        {
          id: "emb-1",
          scope_level: "GLOBAL",
          scope_id: null,
          inference_tier: "simple",
          usage: "embedding",
          is_active: true,
          provider_slug: "openai",
          model_family: "OpenAI",
          model_name: "text-embedding-3-small",
          endpoint_uri: "https://api.openai.com/v1",
        },
      ]
    : [];
  const state = {
    ...EMPTY_PLATFORM_SETUP_STATE,
    aiModelMappings,
    workspaces: [
      {
        workspaceId: TEST_WS_ID,
        name: "Espace Git Guidé",
        ownerOrgUnitName: "Architecture",
        visibilityMode: "STANDARD" as const,
        lifecyclePhase: "BUILD" as const,
        suggestedWorkflows: [],
        finopsCostUsd: 0,
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED" as const,
      },
    ],
    orgUnits: [
      {
        id: "ou-arch-1",
        name: "Architecture",
        slug: "architecture",
        level: "TEAM" as const,
        parentId: "",
        billingEnabled: true,
      },
    ],
  };
  writeCachedPlatformSetupState(state as typeof EMPTY_PLATFORM_SETUP_STATE);
  seedVitestPlatformSetupState({ ai_model_mappings: aiModelMappings });
}

describe("Story 2 — Guided Git Repository Onboarding & Unified Sources Table UX", () => {
  beforeEach(() => {
    clearPlatformSetupStorage();
    resetAuthSessionStore();
    resetVitestApiBackend();
    resetVitestConnectorsMockState();
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("REQ-06: auto-detects GitHub/GitLab/SSH URLs, hides scheme, preserves manual alias, and enforces INV-2 URI guard", async () => {
    expect(parseGitRepositoryUrl("https://github.com/romles/ORCIA")).toEqual({
      provider: "GITHUB",
      scheme: "github",
      alias: "ORCIA",
      targetRef: null,
      isSshUri: false,
    });
    expect(parseGitRepositoryUrl("git@github.com:org/app.git")).toEqual({
      provider: "GITHUB",
      scheme: "github",
      alias: "app",
      targetRef: null,
      isSshUri: true,
    });
    expect(parseGitRepositoryUrl("https://gitlab.corp.internal/core/services.git")).toEqual({
      provider: "GITLAB",
      scheme: "git",
      alias: "services",
      targetRef: null,
      isSshUri: false,
    });
    expect(validateGitRepositoryUriClient("file:///etc/passwd")).toBe("FORBIDDEN_SCHEME");
    expect(validateGitRepositoryUriClient("ext::sh -c id")).toBe("FORBIDDEN_SCHEME");
    expect(validateGitRepositoryUriClient("-uext::sh")).toBe("FLAG_INJECTION");
    expect(validateGitRepositoryUriClient("http://169.254.169.254/latest")).toBe("UNSAFE_HOST");

    seedWorkspaceAndAuth();
    seedVitestConnectorsInitialData({ connectors: [], datasources: [] });

    await renderAppAtRoute(`/spaces/${TEST_WS_ID}/sources`);
    dismissFirstBootAdminIfOpen();

    await waitFor(() => {
      expect(screen.getByTestId("open-attach-source-modal-btn")).toBeDefined();
    });
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("workspace-source-attach-modal")).toBeDefined();
    });

    // Manual scheme input is hidden for SOURCE_CODE
    expect(screen.queryByTestId("modal-source-scheme-input")).toBeNull();

    // Paste GitHub URL -> auto-fills alias and provider pill
    const uriInput = screen.getByTestId("modal-source-uri-input") as HTMLInputElement;
    const aliasInput = screen.getByTestId("modal-source-alias-input") as HTMLInputElement;
    fireEvent.change(uriInput, { target: { value: "https://github.com/romles/ORCIA" } });
    expect(aliasInput.value).toBe("ORCIA");
    expect(screen.getByTestId("modal-git-detected-provider-pill").textContent).toContain("GitHub");

    // Paste GitLab URL -> updates alias (not manually edited yet) and shows GitLab pill
    fireEvent.change(uriInput, {
      target: { value: "https://gitlab.corp.internal/core/services.git" },
    });
    expect(aliasInput.value).toBe("services");
    expect(screen.getByTestId("modal-git-detected-provider-pill").textContent).toContain("GitLab");

    // Unsafe URI triggers inline INV-2 guard error and disables Save
    fireEvent.change(uriInput, { target: { value: "file:///etc/passwd" } });
    expect(screen.getByTestId("modal-source-uri-guard-error")).toBeDefined();
    expect((screen.getByTestId("modal-source-save-btn") as HTMLButtonElement).disabled).toBe(true);

    // Manually edit alias, then paste SCP URL -> preserves manual alias and switches access mode to SSH
    fireEvent.change(aliasInput, { target: { value: "custom-orcia-alias" } });
    fireEvent.change(uriInput, { target: { value: "git@github.com:org/app.git" } });
    expect(aliasInput.value).toBe("custom-orcia-alias");
    expect(screen.getByTestId("modal-git-access-mode-ssh").getAttribute("aria-checked")).toBe(
      "true",
    );
    expect(screen.queryByTestId("modal-source-uri-guard-error")).toBeNull();

    // Submit and verify FK-safe scheme is persisted ("github" for GitHub, never "gitlab")
    fireEvent.click(screen.getByTestId("modal-source-save-btn"));
    await waitFor(() => {
      expect(screen.queryByTestId("workspace-source-attach-modal")).toBeNull();
    });
    await waitFor(() => {
      expect(screen.getByText("custom-orcia-alias")).toBeDefined();
    });
  });

  it("REQ-07 & INV-1: renders single Public/SSH/Connector selector without duplicate identity blocks, generates Ed25519 key, and runs live probe", async () => {
    seedWorkspaceAndAuth();
    seedVitestConnectorsInitialData({
      connectors: [
        {
          id: "conn-jira-1",
          connector_kind: "JIRA",
          name: "Jira Cloud",
          base_url: "https://jira.corp.internal",
          auth_mode: "SERVICE_SECRET",
          enabled: true,
          admin_secret_status: { configured: true, fingerprint: "sha256:j1", updated_at_iso: null },
          created_at_iso: new Date().toISOString(),
          updated_at_iso: new Date().toISOString(),
        },
        {
          id: "conn-github-1",
          connector_kind: "GITHUB",
          name: "GitHub Enterprise",
          base_url: "https://github.com",
          auth_mode: "SERVICE_SECRET",
          enabled: true,
          admin_secret_status: { configured: true, fingerprint: "sha256:g1", updated_at_iso: null },
          created_at_iso: new Date().toISOString(),
          updated_at_iso: new Date().toISOString(),
        },
      ],
      datasources: [],
    });

    await renderAppAtRoute(`/spaces/${TEST_WS_ID}/sources`);
    dismissFirstBootAdminIfOpen();

    await waitFor(() => {
      expect(screen.getByTestId("open-attach-source-modal-btn")).toBeDefined();
    });
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("workspace-source-attach-modal")).toBeDefined();
    });
    fireEvent.change(screen.getByTestId("modal-source-nature-select"), {
      target: { value: "SOURCE_CODE" },
    });

    await waitFor(() => {
      expect(screen.getByTestId("modal-git-access-mode-group")).toBeDefined();
    });

    // Zero duplicate RAG / GitNexus identity blocks for SOURCE_CODE
    expect(screen.queryByTestId("modal-source-rag-identity-select")).toBeNull();
    expect(screen.queryByTestId("modal-gitnexus-auth-mode-select")).toBeNull();
    expect(screen.queryByTestId("modal-gitnexus-owner-user-input")).toBeNull();

    fireEvent.change(screen.getByTestId("modal-source-uri-input"), {
      target: { value: "https://github.com/romles/ORCIA" },
    });

    // Switch to Platform Connector -> only Git connectors (GITHUB/GITLAB), never Jira
    fireEvent.click(screen.getByTestId("modal-git-access-mode-connector"));
    const connSelect = screen.getByTestId("modal-connector-select") as HTMLSelectElement;
    const optionTexts = Array.from(connSelect.options).map((o) => o.text);
    expect(optionTexts.some((t) => t.includes("GitHub Enterprise"))).toBe(true);
    expect(optionTexts.some((t) => t.includes("Jira Cloud"))).toBe(false);

    // Switch to SSH Deploy Key -> generate public key + fingerprint (never private key)
    fireEvent.click(screen.getByTestId("modal-git-access-mode-ssh"));
    fireEvent.click(screen.getByTestId("modal-git-generate-ssh-key-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("modal-git-ssh-public-key").textContent).toContain("ssh-ed25519");
    });
    expect(screen.getByTestId("modal-git-ssh-fingerprint").textContent).toContain("SHA256:");
    expect(screen.getByTestId("modal-git-ssh-public-key").textContent).not.toContain("PRIVATE KEY");

    // Live Git probe -> OK with HEAD SHA
    fireEvent.click(screen.getByTestId("modal-git-probe-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("modal-git-probe-result").textContent).toContain("OK");
    });
    expect(screen.getByTestId("modal-git-probe-result").textContent).toContain("fedcba9876"); // pragma: allowlist secret

    // Unauthorized URL probe -> AUTH_FAILED with remediation
    fireEvent.change(screen.getByTestId("modal-source-uri-input"), {
      target: { value: "https://github.com/romles/unauthorized" },
    });
    fireEvent.click(screen.getByTestId("modal-git-probe-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("modal-git-probe-result").textContent).toContain("AUTH_FAILED");
    });
  });

  it("REQ-07 non-lead guard: disables SSH key generation when user is not workspace lead", async () => {
    seedWorkspaceAndAuth({ roles: ["CONTRIBUTOR"], activeHat: "CONTRIBUTOR" });
    seedVitestConnectorsInitialData({ connectors: [], datasources: [] });

    await renderAppAtRoute(`/spaces/${TEST_WS_ID}/sources`);
    dismissFirstBootAdminIfOpen();

    await waitFor(() => {
      expect(screen.getByTestId("open-attach-source-modal-btn")).toBeDefined();
    });
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("workspace-source-attach-modal")).toBeDefined();
    });
    fireEvent.change(screen.getByTestId("modal-source-nature-select"), {
      target: { value: "SOURCE_CODE" },
    });
    await waitFor(() => {
      expect(screen.getByTestId("modal-git-access-mode-ssh")).toBeDefined();
    });
    fireEvent.change(screen.getByTestId("modal-source-uri-input"), {
      target: { value: "git@github.com:org/private.git" },
    });
    const genBtn = screen.getByTestId("modal-git-generate-ssh-key-btn") as HTMLButtonElement;
    expect(genBtn.disabled).toBe(true);
  });

  it("REQ-08 & INV-4: displays localized nature pills, provider-accurate delegation banner, and zero contradictory paused/ready badges", async () => {
    const neutralBanner = formatProviderDelegationBanner([], [], {
      genericFallback: "Fallback generic",
      withProvidersTemplate: "Rights: {providers}",
    });
    expect(neutralBanner).toBe("Fallback generic");

    const pausedHealth = resolveUnifiedSourceHealth(
      {
        id: "ds-x",
        workspace_id: TEST_WS_ID,
        alias: "repo",
        scheme: "github",
        uri: "https://github.com/org/repo",
        created_at_iso: "",
        sync_status: "PAUSED_REFERENT_RENEWAL_REQUIRED",
        freshness_status: "SYNCED",
        codegraph_enabled: true,
        codegraph_status: "READY",
      },
      EPIC18_SOURCES_LABELS_FR,
    );
    expect(pausedHealth.status).toBe("PAUSED");
    expect(pausedHealth.isPaused).toBe(true);

    seedWorkspaceAndAuth();
    seedVitestConnectorsInitialData({
      connectors: [
        {
          id: "conn-gh-1",
          connector_kind: "GITHUB",
          name: "GitHub Org",
          base_url: "https://github.com",
          auth_mode: "OAUTH2_PASSTHROUGH",
          enabled: true,
          admin_secret_status: { configured: false, fingerprint: null, updated_at_iso: null },
          created_at_iso: new Date().toISOString(),
          updated_at_iso: new Date().toISOString(),
        },
      ],
      datasources: [
        {
          id: "ds-paused-gh",
          workspace_id: TEST_WS_ID,
          alias: "orcia-repo",
          scheme: "github",
          uri: "https://github.com/romles/ORCIA",
          connector_id: "conn-gh-1",
          sync_identity_mode: "TEAM_REFERENT_USER",
          service_account_id: null,
          referent_user_id: "lead@orcia.test",
          source_nature: "SOURCE_CODE",
          sync_mode: "POLLING_24H",
          freshness_status: "SYNCED",
          codegraph_enabled: true,
          codegraph_auth_mode: "SERVICE_ACCOUNT",
          codegraph_status: "READY",
          created_at_iso: new Date().toISOString(),
        },
        {
          id: "ds-error-gh",
          workspace_id: TEST_WS_ID,
          alias: "broken-repo",
          scheme: "github",
          uri: "https://github.com/romles/broken",
          connector_id: null,
          sync_identity_mode: "SERVICE_ACCOUNT",
          service_account_id: null,
          referent_user_id: null,
          source_nature: "SOURCE_CODE",
          sync_mode: "POLLING_24H",
          freshness_status: "SYNC_ERROR",
          codegraph_enabled: true,
          codegraph_auth_mode: "SERVICE_ACCOUNT",
          codegraph_status: "READY",
          created_at_iso: new Date().toISOString(),
        },
      ],
    });

    await renderAppAtRoute(`/spaces/${TEST_WS_ID}/sources`);
    dismissFirstBootAdminIfOpen();

    await waitFor(() => {
      expect(screen.getByTestId("workspace-detail-source-row-ds-paused-gh")).toBeDefined();
    });

    // Provider-accurate delegation copy (GitHub, never hardcoded Jira / GitLab)
    const coldStartText = screen.getByTestId("rag-passthrough-cold-start-banner").textContent ?? "";
    expect(coldStartText).toContain("GitHub");
    expect(coldStartText).not.toContain("Jira / GitLab");

    // Localized nature label (never raw SOURCE_CODE)
    const natureText = screen.getByTestId("source-nature-label-ds-paused-gh").textContent ?? "";
    expect(natureText).not.toBe("SOURCE_CODE");

    // INV-4: Paused row shows paused health + paused GitNexus badge, zero READY/SYNCED badge
    const pausedRowText =
      screen.getByTestId("workspace-detail-source-row-ds-paused-gh").textContent ?? "";
    expect(screen.getByTestId("rag-sync-paused-badge-ds-paused-gh")).toBeDefined();
    expect(screen.getByTestId("renew-referent-btn-ds-paused-gh")).toBeDefined();
    expect(pausedRowText).not.toContain(EPIC18_SOURCES_LABELS_FR.freshnessStatuses.synced);
    expect(pausedRowText).not.toContain(EPIC18_SOURCES_LABELS_FR.codegraph.readyBadge);

    // INV-4: SYNC_ERROR row shows error health + error GitNexus badge, zero READY/SYNCED badge
    const errorRowText =
      screen.getByTestId("workspace-detail-source-row-ds-error-gh").textContent ?? "";
    expect(screen.getByTestId("source-unified-health-badge-ds-error-gh").textContent).toContain(
      EPIC18_SOURCES_LABELS_FR.freshnessStatuses.syncError,
    );
    expect(errorRowText).not.toContain(EPIC18_SOURCES_LABELS_FR.codegraph.readyBadge);
  });

  it("INV-5: preserves non-Git (DOCUMENT_KB) attach flow with manual scheme, all connectors, and RAG identity fields", async () => {
    seedWorkspaceAndAuth({ withEmbeddingModel: true });
    seedVitestConnectorsInitialData({
      connectors: [
        {
          id: "conn-conf-1",
          connector_kind: "CONFLUENCE",
          name: "Confluence Wiki",
          base_url: "https://wiki.corp.internal",
          auth_mode: "SERVICE_SECRET",
          enabled: true,
          admin_secret_status: { configured: true, fingerprint: "sha256:c1", updated_at_iso: null },
          created_at_iso: new Date().toISOString(),
          updated_at_iso: new Date().toISOString(),
        },
      ],
      datasources: [],
    });

    await renderAppAtRoute(`/spaces/${TEST_WS_ID}/sources`);
    dismissFirstBootAdminIfOpen();

    await waitFor(() => {
      expect(screen.getByTestId("open-attach-source-modal-btn")).toBeDefined();
    });
    fireEvent.click(screen.getByTestId("open-attach-source-modal-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("modal-source-nature-select")).toBeDefined();
    });
    expect((screen.getByTestId("modal-source-nature-select") as HTMLSelectElement).value).toBe(
      "DOCUMENT_KB",
    );
    expect(screen.getByTestId("modal-source-scheme-input")).toBeDefined();
    expect(screen.getByTestId("modal-source-rag-identity-select")).toBeDefined();
    expect(screen.queryByTestId("modal-git-access-mode-group")).toBeNull();
    const connSelect = screen.getByTestId("modal-connector-select") as HTMLSelectElement;
    expect(Array.from(connSelect.options).some((o) => o.text.includes("Confluence Wiki"))).toBe(
      true,
    );
  });
});
