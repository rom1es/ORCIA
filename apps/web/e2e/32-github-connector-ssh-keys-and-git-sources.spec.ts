/** @uj UJ-15, UJ-18 | @cap CAP-054, CAP-180, CAP-320 */
import { expect, test } from "./support/e2eCaptureFixture";
import { watchUnexpectedPageAndApiErrors } from "./support/apiErrors";
import {
  bootstrapAdminSession,
  getBearerTokenFromSession,
  openSettingsTabViaUi,
} from "./support/authAndOrgHelpers";
import { resetDay0 } from "./support/day0";
import { expectDbRowExists, queryDbRows } from "./support/dbAssertions";
import { assertVisibleErrorBannerOnHttpError } from "./support/layoutGeometryAssertions";
import {
  assertNoPrivateKeyLeak,
  registerGithubConnectorViaUi,
  startLocalGitStubServer,
} from "./support/localGitStubServer";
import { apiGet, apiPost, reloadColdFromPg } from "./support/typedApiRequest";
import {
  createOrgAndWorkspaceWithId,
  openWorkspaceSourcesPage,
} from "./support/workspaceAndCatalogHelpers";

test.describe("Native GitHub connector, Ed25519 SSH deploy keys, Git probe, and guided Git sources", () => {
  test.beforeEach(() => {
    resetDay0();
  });

  test("REQ-09a/b: GITHUB connector creation, Ed25519 deploy key, SSRF rejection, local Git probe, and cold F5 persistence", async ({
    page,
  }) => {
    const gitStub = await startLocalGitStubServer();
    try {
      await bootstrapAdminSession(page);
      await openSettingsTabViaUi(page, "connectors");
      await expect(page.getByTestId("settings-connectors-section")).toBeVisible({ timeout: 15000 });

      // 1. Selecting GITHUB applies default URL and default auth mode.
      await page.getByTestId("connector-kind-select").selectOption("GITHUB");
      await expect(page.getByTestId("connector-base-url-input")).toHaveValue("https://github.com");
      await expect(page.getByTestId("connector-auth-mode-select")).toHaveValue("PERSONAL_ACCESS_TOKEN");

      // 2. SSRF metadata host rejected cleanly on connector creation.
      await page.getByTestId("connector-name-input").fill("Blocked Metadata SSRF");
      await page.getByTestId("connector-base-url-input").fill("http://169.254.169.254/latest/meta-data");
      await assertVisibleErrorBannerOnHttpError(
        page,
        () => page.getByTestId("register-connector-submit-btn").click(),
        {
          urlIncludes: "/api/v1/settings/connectors",
          expectedStatus: 422,
          alertSelector: '[data-testid="connectors-error-banner"]',
        },
      );

      // 3. Create native GITHUB connector with SSH_DEPLOY_KEY (no admin secret input shown).
      const { id: sshConnectorId } = await registerGithubConnectorViaUi(page, {
        name: "GitHub Enterprise SSH E2E",
        baseUrl: "https://github.com",
        authMode: "SSH_DEPLOY_KEY",
      });

      // 4. Generate Ed25519 SSH deploy key; verify public-only display and zero private key leak.
      await expect(page.getByTestId(`enterprise-connector-row-${sshConnectorId}`)).toBeVisible({
        timeout: 15000,
      });
      const [sshKeyRes] = await Promise.all([
        page.waitForResponse(
          (res) =>
            res.url().includes(`/api/v1/settings/connectors/${sshConnectorId}/ssh-key`) &&
            res.request().method() === "POST",
          { timeout: 15000 },
        ),
        page.getByTestId(`generate-ssh-key-btn-${sshConnectorId}`).click(),
      ]);
      expect(sshKeyRes.status()).toBe(200);
      const sshKeyText = await sshKeyRes.text();
      assertNoPrivateKeyLeak(sshKeyText, "POST /settings/connectors/{id}/ssh-key");
      const sshKeyJson = JSON.parse(sshKeyText) as {
        ssh_public_key: string;
        ssh_key_fingerprint: string;
      };
      expect(sshKeyJson.ssh_public_key).toMatch(/^ssh-ed25519\s+/);
      expect(sshKeyJson.ssh_key_fingerprint).toMatch(/^SHA256:/);

      await expect(page.getByTestId(`connector-ssh-public-key-${sshConnectorId}`)).toContainText("ssh-ed25519 ");
      await expect(page.getByTestId(`connector-ssh-fingerprint-${sshConnectorId}`)).toHaveText(sshKeyJson.ssh_key_fingerprint);
      await expect(page.getByTestId(`copy-ssh-key-btn-${sshConnectorId}`)).toBeVisible();
      assertNoPrivateKeyLeak(
        await page.getByTestId("settings-connectors-section").innerText(),
        "settings-connectors-section DOM",
      );

      const adminToken = await getBearerTokenFromSession(page);
      const listRes = await apiGet<unknown>(page, "/api/v1/settings/connectors", { token: adminToken });
      expect(listRes.status()).toBe(200);
      const listText = await listRes.text();
      assertNoPrivateKeyLeak(listText, "GET /settings/connectors");
      expect(listText).toContain(sshKeyJson.ssh_key_fingerprint);

      // 5. Probe SSRF block (metadata IP) and scheme downgrade (https -> http) rejected with 422.
      await page
        .getByTestId(`connector-probe-uri-input-${sshConnectorId}`)
        .fill("http://169.254.169.254/latest/meta-data.git");
      await assertVisibleErrorBannerOnHttpError(
        page,
        () => page.getByTestId(`probe-connector-btn-${sshConnectorId}`).click(),
        {
          urlIncludes: `/api/v1/settings/connectors/${sshConnectorId}/probe`,
          expectedStatus: 422,
          alertSelector: '[data-testid="connectors-error-banner"]',
        },
      );
      const downgradeRes = await apiPost<unknown>(
        page,
        `/api/v1/settings/connectors/${sshConnectorId}/probe`,
        { token: adminToken, data: { repository_uri: "http://github.com/acme/repo.git" } },
      );
      expect(downgradeRes.status()).toBe(422);

      // 6. Create second GITHUB connector pointed at local Smart HTTP stub and run $0 Git probe.
      const patPlaceholder = "e2e-github-pat-placeholder-0001"; // pragma: allowlist secret
      const { id: patConnectorId } = await registerGithubConnectorViaUi(page, {
        name: "GitHub Local Probe E2E",
        baseUrl: gitStub.baseUrl,
        authMode: "PERSONAL_ACCESS_TOKEN",
        adminSecret: patPlaceholder,
      });
      await expect(page.getByTestId(`connector-secret-badge-${patConnectorId}`)).toBeVisible({ timeout: 15000 });
      await expect(page.getByTestId("settings-connectors-section")).not.toContainText(patPlaceholder);

      await page
        .getByTestId(`connector-probe-uri-input-${patConnectorId}`)
        .fill(`${gitStub.baseUrl}/acme/platform-core.git`);
      const [probeOkRes] = await Promise.all([
        page.waitForResponse(
          (res) =>
            res.url().includes(`/api/v1/settings/connectors/${patConnectorId}/probe`) &&
            res.request().method() === "POST",
          { timeout: 15000 },
        ),
        page.getByTestId(`probe-connector-btn-${patConnectorId}`).click(),
      ]);
      expect(probeOkRes.status()).toBe(200);
      const probeOkText = await probeOkRes.text();
      expect(probeOkText).not.toContain(patPlaceholder);
      const probeOkJson = JSON.parse(probeOkText) as {
        reachable: boolean;
        status_code: string;
        head_sha: string | null;
      };
      expect(probeOkJson.reachable).toBe(true);
      expect(probeOkJson.status_code).toBe("OK");
      expect(probeOkJson.head_sha).toBe(gitStub.headSha);

      const probeBanner = page.getByTestId(`connector-probe-result-${patConnectorId}`);
      await expect(probeBanner).toBeVisible({ timeout: 15000 });
      await expect(probeBanner).toHaveAttribute("role", "status");
      await expect(probeBanner).toContainText(gitStub.headSha.slice(0, 10));

      const expectedBasic = `Basic ${Buffer.from(`x-access-token:${patPlaceholder}`).toString("base64")}`;
      expect(gitStub.getObservedAuthHeaders()).toContain(expectedBasic);

      // 7. Cold F5 reload persistence + zero secret exposure.
      await reloadColdFromPg(page);
      await openSettingsTabViaUi(page, "connectors");
      await expect(page.getByTestId(`connector-ssh-public-key-${sshConnectorId}`)).toContainText("ssh-ed25519 ", { timeout: 15000 });
      await expect(page.getByTestId(`connector-ssh-fingerprint-${sshConnectorId}`)).toHaveText(sshKeyJson.ssh_key_fingerprint);
      await expect(page.getByTestId(`connector-secret-badge-${patConnectorId}`)).toBeVisible();
      const postReloadDom = await page.getByTestId("settings-connectors-section").innerText();
      assertNoPrivateKeyLeak(postReloadDom, "post-reload connectors DOM");
      expect(postReloadDom).not.toContain(patPlaceholder);

      // 8. PG18 persistence assertions (ciphertext stored, metadata host never persisted).
      const sshDbRow = expectDbRowExists(
        "SELECT id::text AS id, connector_kind, auth_mode, ssh_public_key, ssh_key_fingerprint, encrypted_ssh_private_key FROM enterprise_connectors WHERE id = :id",
        { id: sshConnectorId },
        "GITHUB SSH connector persisted in PG18",
      );
      expect(sshDbRow.connector_kind).toBe("GITHUB");
      expect(sshDbRow.auth_mode).toBe("SSH_DEPLOY_KEY");
      expect(String(sshDbRow.ssh_public_key)).toMatch(/^ssh-ed25519\s+/);
      expect(sshDbRow.ssh_key_fingerprint).toBe(sshKeyJson.ssh_key_fingerprint);
      expect(sshDbRow.encrypted_ssh_private_key).toBeTruthy();
      assertNoPrivateKeyLeak(String(sshDbRow.encrypted_ssh_private_key), "PG18 encrypted_ssh_private_key");

      const patDbRow = expectDbRowExists(
        "SELECT id::text AS id, connector_kind, auth_mode, encrypted_admin_secret FROM enterprise_connectors WHERE id = :id",
        { id: patConnectorId },
        "GITHUB PAT connector persisted in PG18",
      );
      expect(patDbRow.connector_kind).toBe("GITHUB");
      expect(patDbRow.auth_mode).toBe("PERSONAL_ACCESS_TOKEN");
      expect(patDbRow.encrypted_admin_secret).toBeTruthy();
      expect(String(patDbRow.encrypted_admin_secret)).not.toBe(patPlaceholder);

      const blockedRows = queryDbRows<{ id: string }>(
        "SELECT id::text AS id FROM enterprise_connectors WHERE name = :name",
        { name: "Blocked Metadata SSRF" },
      );
      expect(blockedRows.length).toBe(0);
    } finally {
      await gitStub.close();
    }
  });

  test("REQ-09c: guided Git sources onboarding in Workspace Sources with URI guard, auto-detect, datasource SSH key, and cold F5 persistence", async ({
    page,
  }) => {
    const unexpectedErrors = watchUnexpectedPageAndApiErrors(page);
    await bootstrapAdminSession(page);

    // Register a GITHUB platform connector for the PLATFORM_CONNECTOR guided flow.
    await openSettingsTabViaUi(page, "connectors");
    await expect(page.getByTestId("settings-connectors-section")).toBeVisible({ timeout: 15000 });
    const guidedPatPlaceholder = "e2e-guided-github-pat-0002"; // pragma: allowlist secret
    const { id: githubConnectorId } = await registerGithubConnectorViaUi(page, {
      name: "GitHub Org Guided E2E",
      baseUrl: "https://github.com",
      authMode: "PERSONAL_ACCESS_TOKEN",
      adminSecret: guidedPatPlaceholder,
    });

    const ws = await createOrgAndWorkspaceWithId(page, {
      name: "Workspace Guided Git E2E",
      slug: "ws-guided-git-e2e",
    });
    await openWorkspaceSourcesPage(page, ws.uiWorkspaceId);

    // Modal A: URI guard + GitHub auto-detection + PLATFORM_CONNECTOR attachment.
    await page.getByTestId("open-attach-source-modal-btn").click();
    await expect(page.getByTestId("workspace-source-attach-modal")).toBeVisible({ timeout: 10000 });
    await page.getByTestId("modal-source-nature-select").selectOption("SOURCE_CODE");

    await page.getByTestId("modal-source-uri-input").fill("--upload-pack=evil");
    await expect(page.getByTestId("modal-source-uri-guard-error")).toBeVisible();
    await expect(page.getByTestId("modal-source-save-btn")).toBeDisabled();

    await page.getByTestId("modal-source-uri-input").fill("http://169.254.169.254/latest/meta-data.git");
    await expect(page.getByTestId("modal-source-uri-guard-error")).toBeVisible();
    await expect(page.getByTestId("modal-source-save-btn")).toBeDisabled();

    await page.getByTestId("modal-source-uri-input").fill("https://github.com/acme-corp/checkout-service/tree/release-2026");
    await expect(page.getByTestId("modal-git-detected-provider-pill")).toContainText("GitHub");
    await expect(page.getByTestId("modal-source-alias-input")).toHaveValue("checkout-service");
    await expect(page.getByTestId("modal-source-scheme-input")).toHaveCount(0);
    await expect(page.getByTestId("modal-git-access-mode-group")).toBeVisible();
    await expect(page.getByTestId("modal-git-access-mode-public")).toHaveAttribute("aria-checked", "true");

    await page.getByTestId("modal-git-access-mode-connector").click();
    await page.getByTestId("modal-connector-select").selectOption(githubConnectorId);
    const [attachConnRes] = await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes(`/api/v1/workspaces/${ws.pgWorkspaceId}/datasources`) &&
          res.request().method() === "POST",
        { timeout: 15000 },
      ),
      page.getByTestId("modal-source-save-btn").click(),
    ]);
    expect([200, 201]).toContain(attachConnRes.status());
    const connDsId = ((await attachConnRes.json()) as { id: string }).id;
    expect(connDsId).toBeTruthy();

    await expect(page.getByTestId("workspace-source-attach-modal")).toBeHidden({ timeout: 15000 });
    const connRow = page.getByTestId(`workspace-detail-source-row-${connDsId}`);
    await expect(connRow).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId(`source-nature-label-${connDsId}`)).not.toHaveText("SOURCE_CODE");
    await expect(connRow).toContainText("GitHub Org Guided E2E");
    await expect(page.getByTestId(`source-unified-health-badge-${connDsId}`)).toBeVisible();

    // Modal B: SCP SSH URI auto-switches access selector to SSH_DEPLOY_KEY + generates key.
    await page.getByTestId("open-attach-source-modal-btn").click();
    await expect(page.getByTestId("workspace-source-attach-modal")).toBeVisible({ timeout: 10000 });
    await page.getByTestId("modal-source-nature-select").selectOption("SOURCE_CODE");
    await page.getByTestId("modal-source-uri-input").fill("git@github.com:acme-corp/payments-core.git");
    await expect(page.getByTestId("modal-git-detected-provider-pill")).toContainText("GitHub");
    await expect(page.getByTestId("modal-source-alias-input")).toHaveValue("payments-core");
    await expect(page.getByTestId("modal-git-access-mode-ssh")).toHaveAttribute("aria-checked", "true");

    const [dsSshKeyRes] = await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes("/ssh-key") && res.request().method() === "POST",
        { timeout: 15000 },
      ),
      page.getByTestId("modal-git-generate-ssh-key-btn").click(),
    ]);
    expect(dsSshKeyRes.status()).toBe(200);
    const dsSshKeyText = await dsSshKeyRes.text();
    assertNoPrivateKeyLeak(dsSshKeyText, "POST /datasources/{id}/ssh-key");
    const dsSshKeyJson = JSON.parse(dsSshKeyText) as {
      target_id: string;
      ssh_public_key: string;
      ssh_key_fingerprint: string;
    };
    const sshDsId = dsSshKeyJson.target_id;
    expect(sshDsId).toBeTruthy();
    expect(dsSshKeyJson.ssh_public_key).toMatch(/^ssh-ed25519\s+/);
    expect(dsSshKeyJson.ssh_key_fingerprint).toMatch(/^SHA256:/);

    await expect(page.getByTestId("modal-git-ssh-public-key")).toContainText("ssh-ed25519 ");
    await expect(page.getByTestId("modal-git-ssh-fingerprint")).toHaveText(dsSshKeyJson.ssh_key_fingerprint);
    assertNoPrivateKeyLeak(
      await page.getByTestId("workspace-source-attach-modal").innerText(),
      "workspace-source-attach-modal DOM",
    );

    await page.getByTestId("modal-source-save-btn").click();
    await expect(page.getByTestId("workspace-source-attach-modal")).toBeHidden({ timeout: 15000 });
    await expect(page.getByTestId(`workspace-detail-source-row-${sshDsId}`)).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId(`source-unified-health-badge-${sshDsId}`)).toBeVisible();

    // Cold F5 reload persistence + edit modal retains public key only.
    await page.goto(`/spaces/${encodeURIComponent(ws.uiWorkspaceId)}/sources`);
    await reloadColdFromPg(page);
    await expect(page.getByTestId(`workspace-detail-source-row-${connDsId}`)).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId(`workspace-detail-source-row-${sshDsId}`)).toBeVisible({ timeout: 20000 });
    await expect(page.getByTestId(`source-unified-health-badge-${connDsId}`)).toBeVisible();
    await expect(page.getByTestId(`source-unified-health-badge-${sshDsId}`)).toBeVisible();

    await page.getByTestId(`edit-datasource-btn-${sshDsId}`).click();
    await expect(page.getByTestId("workspace-source-attach-modal")).toBeVisible({ timeout: 10000 });
    await expect(page.getByTestId("modal-git-ssh-public-key")).toContainText("ssh-ed25519 ");
    await expect(page.getByTestId("modal-git-ssh-fingerprint")).toHaveText(dsSshKeyJson.ssh_key_fingerprint);
    assertNoPrivateKeyLeak(
      await page.getByTestId("workspace-source-attach-modal").innerText(),
      "edit datasource modal DOM",
    );
    await page.getByTestId("modal-source-cancel-btn").click();
    await expect(page.getByTestId("workspace-source-attach-modal")).toBeHidden({ timeout: 10000 });

    // PG18 persistence assertions for both datasources.
    const connDsRow = expectDbRowExists(
      "SELECT id::text AS id, scheme, connector_id::text AS connector_id FROM workspace_datasources WHERE workspace_id = :ws_id AND alias = :alias",
      { ws_id: ws.pgWorkspaceId, alias: "checkout-service" },
      "PLATFORM_CONNECTOR GitHub datasource persisted in PG18",
    );
    expect(connDsRow.scheme).toBe("github");
    expect(connDsRow.connector_id).toBe(githubConnectorId);

    const sshDsRow = expectDbRowExists(
      "SELECT id::text AS id, scheme, connector_id::text AS connector_id, ssh_public_key, ssh_key_fingerprint, encrypted_ssh_private_key FROM workspace_datasources WHERE workspace_id = :ws_id AND alias = :alias",
      { ws_id: ws.pgWorkspaceId, alias: "payments-core" },
      "SSH_DEPLOY_KEY GitHub datasource persisted in PG18",
    );
    expect(sshDsRow.scheme).toBe("github");
    expect(sshDsRow.connector_id).toBeNull();
    expect(String(sshDsRow.ssh_public_key)).toMatch(/^ssh-ed25519\s+/);
    expect(sshDsRow.ssh_key_fingerprint).toBe(dsSshKeyJson.ssh_key_fingerprint);
    expect(sshDsRow.encrypted_ssh_private_key).toBeTruthy();
    assertNoPrivateKeyLeak(String(sshDsRow.encrypted_ssh_private_key), "PG18 datasource encrypted_ssh_private_key");

    expect(unexpectedErrors).toEqual([]);
  });
});
