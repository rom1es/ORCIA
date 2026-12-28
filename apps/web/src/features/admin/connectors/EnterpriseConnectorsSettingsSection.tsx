import { OrciaAlertBanner, OrciaIcon, OrciaTooltip, StatusBadge } from "@orcia/ui";
import React, { useEffect, useMemo } from "react";
import { resolveDictionaryForFlag } from "../../../i18n";
import type { FeatureAdminCatalogSettingsDictionary } from "../../../i18n/locales/feature_admin_catalog_settings_labels";
import type { TranslationDictionary } from "../../../i18n/types";
import { ConnectorGitActionsPanel } from "./ConnectorGitActionsPanel";
import {
  CONNECTOR_PROVIDER_ORDER,
  type ConnectorAuthMode,
  type ConnectorKind,
  getConnectorProviderPreset,
} from "./connectorProviderPresets";
import { useEnterpriseConnectorsController } from "./useEnterpriseConnectorsController";

function getKindOptionLabel(kind: ConnectorKind, c: FeatureAdminCatalogSettingsDictionary["connectors"]): string {
  const m: Record<ConnectorKind, string> = {
    GITHUB: c.kindGithubOption, GITLAB: c.kindGitlabOption, JIRA: c.kindJiraOption,
    CONFLUENCE: c.kindConfluenceOption, OIDC_SSO: c.kindOidcOption, S3_OBJECT_STORE: c.kindS3Option, SMTP_MAIL: c.kindSmtpOption,
  };
  return m[kind];
}

function getAuthModeOptionLabel(mode: ConnectorAuthMode, c: FeatureAdminCatalogSettingsDictionary["connectors"]): string {
  const m: Record<ConnectorAuthMode, string> = {
    OAUTH2_PASSTHROUGH: c.authOAuth2Option, PERSONAL_ACCESS_TOKEN: c.authPatOption,
    OIDC_FEDERATION: c.authOidcOption, SERVICE_SECRET: c.authServiceSecretOption, SSH_DEPLOY_KEY: c.authSshDeployKeyOption,
  };
  return m[mode];
}

export interface EnterpriseConnectorsSettingsSectionProps {
  readonly isFr: boolean;
  readonly copy: TranslationDictionary["settingsHub"];
  readonly searchQuery?: string;
  readonly onVisibleCountChange?: (count: number) => void;
  readonly openHelpSection: (sectionId: string) => void;
  readonly canMutate?: boolean;
}

const inputStyle: React.CSSProperties = {
  padding: "7px 10px",
  borderRadius: "var(--radius-sm)",
  border: "1px solid var(--color-border)",
  backgroundColor: "var(--color-surface-card)",
  color: "var(--color-foreground)",
  fontSize: "12px",
};

export function EnterpriseConnectorsSettingsSection({
  isFr,
  searchQuery = "",
  onVisibleCountChange,
  canMutate = true,
}: EnterpriseConnectorsSettingsSectionProps): React.ReactElement {
  const dict = resolveDictionaryForFlag(isFr);
  const connCopy = dict.featureAdminCatalogSettings.connectors;
  const extra = dict.routesAndWizards.settingsHubExtra;
  const {
    connectors,
    isLoading,
    errorMessage,
    successMessage,
    kind,
    setKind,
    name,
    setName,
    baseUrl,
    setBaseUrl,
    authMode,
    setAuthMode,
    adminSecret,
    setAdminSecret,
    canSubmit,
    allowedAuthModes,
    generatingSshKeyId,
    copiedSshKeyId,
    probingConnectorId,
    probeRepoUriByConnector,
    probeResultByConnector,
    setProbeRepoUri,
    handleCreate,
    handleDelete,
    handleGenerateSshKey,
    handleCopySshPublicKey,
    handleProbeConnector,
  } = useEnterpriseConnectorsController(isFr);

  const filteredConnectors = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return connectors;
    return connectors.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.base_url.toLowerCase().includes(q) ||
        c.connector_kind.toLowerCase().includes(q) ||
        c.auth_mode.toLowerCase().includes(q),
    );
  }, [connectors, searchQuery]);

  useEffect(() => {
    onVisibleCountChange?.(filteredConnectors.length);
  }, [filteredConnectors.length, onVisibleCountChange]);

  return (
    <section
      data-testid="settings-connectors-section"
      className="orcia-bento-card"
      style={{ display: "flex", flexDirection: "column", gap: "16px" }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <strong style={{ fontSize: "15px" }}>{connCopy.title}</strong>
        </div>
        <span style={{ fontSize: "11px", color: "var(--color-muted-foreground)" }}>
          {connCopy.globalGovernanceBadge}
        </span>
      </div>

      {errorMessage && (
        <OrciaAlertBanner tone="crimson" testId="connectors-error-banner">
          {errorMessage}
        </OrciaAlertBanner>
      )}

      {successMessage && (
        <OrciaAlertBanner tone="emerald" role="status" testId="connectors-success-banner">
          {successMessage}
        </OrciaAlertBanner>
      )}

      {/* Platform connector registration form */}
      {canMutate && (
        <form
          data-testid="register-connector-form"
          autoComplete="off"
          data-lpignore="true"
          data-form-type="other"
          onSubmit={handleCreate}
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "10px",
            padding: "12px",
            borderRadius: "var(--radius-md)",
            border: "1px solid var(--color-border-subtle)",
            backgroundColor: "var(--color-surface-card)",
          }}
        >
          <span style={{ fontSize: "13px", fontWeight: 600 }}>
            {connCopy.addConnectorTitle}
          </span>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "8px" }}>
            <select
              data-testid="connector-kind-select"
              value={kind}
              onChange={(e) => setKind(e.target.value as ConnectorKind)}
              style={inputStyle}
            >
              {CONNECTOR_PROVIDER_ORDER.map((providerKind) => (
                <option key={providerKind} value={providerKind}>
                  {getKindOptionLabel(providerKind, connCopy)}
                </option>
              ))}
            </select>
            <input
              type="text"
              autoComplete="off"
              data-lpignore="true"
              data-1p-ignore="true"
              data-bwignore="true"
              data-form-type="other"
              data-testid="connector-name-input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={
                kind === "SMTP_MAIL"
                  ? connCopy.namePlaceholderSmtp
                  : kind === "GITHUB"
                    ? connCopy.namePlaceholderGithub
                    : connCopy.namePlaceholderDefault
              }
              style={inputStyle}
            />
            <input
              type="text"
              autoComplete="off"
              data-lpignore="true"
              data-1p-ignore="true"
              data-bwignore="true"
              data-form-type="other"
              data-testid="connector-base-url-input"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              placeholder={
                kind === "SMTP_MAIL"
                  ? "smtp://smtp.entreprise.internal:587"
                  : kind === "GITHUB"
                    ? connCopy.baseUrlPlaceholderGithub
                    : connCopy.baseUrlPlaceholderDefault
              }
              style={inputStyle}
            />
            <select
              data-testid="connector-auth-mode-select"
              value={authMode}
              onChange={(e) => setAuthMode(e.target.value as ConnectorAuthMode)}
              style={inputStyle}
            >
              {allowedAuthModes.map((mode) => (
                <option key={mode} value={mode}>
                  {getAuthModeOptionLabel(mode, connCopy)}
                </option>
              ))}
            </select>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", alignItems: "center" }}>
            {authMode === "SSH_DEPLOY_KEY" ? (
              <span
                data-testid="connector-ssh-after-save-hint"
                style={{ flex: 1, fontSize: "11px", color: "var(--color-muted-foreground)" }}
              >
                {connCopy.sshKeyGeneratedAfterSaveHint}
              </span>
            ) : (
              <input
                type="text"
                autoComplete="off"
                data-lpignore="true"
                data-1p-ignore="true"
                data-bwignore="true"
                data-form-type="other"
                data-testid="connector-admin-secret-input"
                value={adminSecret}
                onChange={(e) => setAdminSecret(e.target.value)}
                placeholder={connCopy.adminSecretPlaceholder}
                style={{ ...inputStyle, flex: 1, fontFamily: "monospace", WebkitTextSecurity: "disc" } as React.CSSProperties}
              />
            )}
            <button
              type="submit"
              data-testid="register-connector-submit-btn"
              disabled={!canSubmit}
              className="orcia-ds-btn-primary"
              style={{ padding: "7px 14px", fontSize: "12px", whiteSpace: "nowrap" }}
            >
              {connCopy.saveConnectorBtn}
            </button>
          </div>
        </form>
      )}

      {/* Configured connectors list */}
      <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
        <span style={{ fontSize: "13px", fontWeight: 600 }}>
          {connCopy.availableConnectorsTitle}
        </span>

        {isLoading ? (
          <p style={{ fontSize: "12px", color: "var(--color-muted-foreground)" }}>
            {connCopy.loadingConnectors}
          </p>
        ) : connectors.length === 0 ? (
          <p style={{ fontSize: "12px", color: "var(--color-muted-foreground)", fontStyle: "italic" }}>
            {connCopy.emptyConnectors}
          </p>
        ) : filteredConnectors.length === 0 ? (
          <p
            data-testid="connectors-no-search-results"
            className="m-0 py-6 text-center text-xs text-[var(--color-muted-foreground)]"
          >
            {extra.connectorsNoSearchResults}
          </p>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-[var(--color-border)]">
            <table
              data-testid="enterprise-connectors-table"
              className="w-full border-collapse text-left"
            >
              <thead>
                <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                  <th scope="col" className="px-4 py-2.5">{extra.connectorsTableColConnector}</th>
                  <th scope="col" className="px-4 py-2.5">{extra.connectorsTableColEndpoint}</th>
                  <th scope="col" className="whitespace-nowrap px-3 py-2.5">{extra.connectorsTableColSecret}</th>
                  <th scope="col" className="whitespace-nowrap px-4 py-2.5 text-right">
                    {extra.connectorsTableColActions}
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-xs">
                {filteredConnectors.map((c) => {
                  const rowPreset = getConnectorProviderPreset(c.connector_kind);
                  return (
                    <tr
                      key={c.id}
                      data-testid={`enterprise-connector-row-${c.id}`}
                      className="transition-colors hover:bg-[var(--color-surface-hover)]"
                    >
                      <td className="px-4 py-3 align-top">
                        <div className="flex flex-col gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <OrciaIcon
                              name="plug"
                              size={14}
                              className="shrink-0 text-[var(--color-primary-cobalt)]"
                            />
                            <span className="font-semibold text-[var(--color-foreground)]">
                              {c.name}
                            </span>
                            <StatusBadge label={c.connector_kind} tone="neutral" monospace />
                            <span className="text-[11px] text-[var(--color-muted-foreground)]">
                              {c.auth_mode}
                            </span>
                          </div>
                          <ConnectorGitActionsPanel
                            connectorId={c.id}
                            sshPublicKey={c.ssh_public_key}
                            sshKeyFingerprint={c.ssh_key_fingerprint}
                            supportsGitDeployKey={rowPreset.supportsGitDeployKey}
                            supportsGitProbe={rowPreset.supportsGitProbe}
                            canMutate={canMutate}
                            isGeneratingSshKey={generatingSshKeyId === c.id}
                            isCopiedSshKey={copiedSshKeyId === c.id}
                            isProbing={probingConnectorId === c.id}
                            probeRepoUri={probeRepoUriByConnector[c.id] ?? ""}
                            probeResult={probeResultByConnector[c.id]}
                            connCopy={connCopy}
                            onGenerateSshKey={(id) => {
                              void handleGenerateSshKey(id);
                            }}
                            onCopySshPublicKey={(id, pubKey) => {
                              void handleCopySshPublicKey(id, pubKey);
                            }}
                            onProbeRepoUriChange={setProbeRepoUri}
                            onProbeConnector={(id) => {
                              void handleProbeConnector(id);
                            }}
                          />
                        </div>
                      </td>

                      <td className="break-all px-4 py-3 align-top font-mono text-[11px] text-[var(--color-muted-foreground)]">
                        {c.base_url}
                      </td>

                      <td className="whitespace-nowrap px-3 py-3 align-top">
                        {c.admin_secret_status.configured ? (
                          <StatusBadge
                            testId={`connector-secret-badge-${c.id}`}
                            label={c.admin_secret_status.fingerprint || "sha256:configured"}
                            tone="emerald"
                            monospace
                          />
                        ) : (
                          <StatusBadge label={connCopy.personalDelegatedBadge} tone="neutral" />
                        )}
                      </td>

                      <td className="whitespace-nowrap px-4 py-3 text-right align-top">
                        {canMutate ? (
                          <OrciaTooltip content={connCopy.deleteBtn}>
                            <button
                              type="button"
                              data-testid={`delete-connector-btn-${c.id}`}
                              aria-label={`${connCopy.deleteBtn} — ${c.name}`}
                              title={connCopy.deleteBtn}
                              onClick={() => handleDelete(c.id)}
                              className="orcia-ds-btn-danger inline-flex h-8 w-8 items-center justify-center rounded-lg transition-colors"
                            >
                              <OrciaIcon name="trash" size={14} />
                            </button>
                          </OrciaTooltip>
                        ) : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
