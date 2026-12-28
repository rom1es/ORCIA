import React from "react";
import type { EnterpriseConnectorItemResponse } from "@orcia/api-client";
import type { Epic18SourcesLabels } from "../../../i18n/locales/workspace_sources_labels";
import type {
  DetectedGitProvider,
  GitUriGuardErrorCode,
} from "./gitSourceOnboardingHelpers";
import { FormInput, modalInputStyle } from "./WorkspaceSourceAttachCodegraphFields";

export type WorkspaceSourceNature =
  | "DOCUMENT_KB"
  | "WORK_TRACKER"
  | "SOURCE_CODE"
  | "RELATIONAL_SCHEMA";

export interface WorkspaceSourceAttachBaseFieldsProps {
  readonly nature: WorkspaceSourceNature;
  readonly connectorId: string;
  readonly alias: string;
  readonly scheme: string;
  readonly uri: string;
  readonly connectors: readonly EnterpriseConnectorItemResponse[];
  readonly hasActiveEmbeddingModel: boolean;
  readonly detectedProvider?: DetectedGitProvider | null;
  readonly uriGuardError?: GitUriGuardErrorCode | null;
  readonly copy: Epic18SourcesLabels["modal"];
  readonly onNatureChange: (nature: WorkspaceSourceNature) => void;
  readonly onConnectorIdChange: (connectorId: string) => void;
  readonly onAliasChange: (alias: string) => void;
  readonly onSchemeChange: (scheme: string) => void;
  readonly onUriChange: (uri: string) => void;
}

export function WorkspaceSourceAttachBaseFields({
  nature,
  connectorId,
  alias,
  scheme,
  uri,
  connectors,
  hasActiveEmbeddingModel,
  detectedProvider = null,
  uriGuardError = null,
  copy,
  onNatureChange,
  onConnectorIdChange,
  onAliasChange,
  onSchemeChange,
  onUriChange,
}: WorkspaceSourceAttachBaseFieldsProps): React.ReactElement {
  const isGitSource = nature === "SOURCE_CODE";
  const gitCopy = copy.gitOnboarding;

  const providerLabel =
    detectedProvider === "GITHUB"
      ? gitCopy.providerGithub
      : detectedProvider === "GITLAB"
        ? gitCopy.providerGitlab
        : detectedProvider === "GENERIC_GIT"
          ? gitCopy.providerGenericGit
          : null;

  const guardMessage =
    uriGuardError === "FLAG_INJECTION"
      ? gitCopy.uriGuardFlagInjection
      : uriGuardError === "FORBIDDEN_SCHEME"
        ? gitCopy.uriGuardForbiddenScheme
        : uriGuardError === "UNSAFE_HOST"
          ? gitCopy.uriGuardUnsafeHost
          : uriGuardError === "INVALID_SYNTAX"
            ? gitCopy.uriGuardInvalidSyntax
            : null;

  return (
    <>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: isGitSource ? "1fr" : "1fr 1fr",
          gap: "8px",
        }}
      >
        <div>
          <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.natureLabel}</label>
          <select
            data-testid="modal-source-nature-select"
            value={nature}
            onChange={(e) => onNatureChange(e.target.value as WorkspaceSourceNature)}
            style={modalInputStyle}
          >
            <option value="DOCUMENT_KB" disabled={!hasActiveEmbeddingModel}>
              {copy.natureDoc}
              {!hasActiveEmbeddingModel ? copy.ragOptionDisabledSuffix : ""}
            </option>
            <option value="WORK_TRACKER" disabled={!hasActiveEmbeddingModel}>
              {copy.natureTracker}
              {!hasActiveEmbeddingModel ? copy.ragOptionDisabledSuffix : ""}
            </option>
            <option value="SOURCE_CODE">{copy.natureCode}</option>
            <option value="RELATIONAL_SCHEMA" disabled={!hasActiveEmbeddingModel}>
              {copy.natureSchema}
              {!hasActiveEmbeddingModel ? copy.ragOptionDisabledSuffix : ""}
            </option>
          </select>
        </div>
        {!isGitSource ? (
          <div>
            <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.connectorLabel}</label>
            <select
              data-testid="modal-connector-select"
              value={connectorId}
              onChange={(e) => onConnectorIdChange(e.target.value)}
              style={modalInputStyle}
            >
              <option value="">{copy.connectorNone}</option>
              {connectors.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.connector_kind})
                </option>
              ))}
            </select>
          </div>
        ) : null}
      </div>

      {isGitSource ? (
        <>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "2px" }}>
              <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.uriLabel} *</label>
              {providerLabel ? (
                <span
                  data-testid="modal-git-detected-provider-pill"
                  style={{
                    padding: "1px 7px",
                    borderRadius: "999px",
                    fontSize: "10px",
                    fontWeight: 600,
                    backgroundColor: "var(--color-action-primary-subtle)",
                    color: "var(--color-action-primary)",
                  }}
                >
                  {gitCopy.detectedProviderLabel}: {providerLabel}
                </span>
              ) : null}
            </div>
            <FormInput
              testId="modal-source-uri-input"
              type="text"
              required
              placeholder={gitCopy.gitUrlPlaceholder}
              value={uri}
              onChange={(e) => onUriChange(e.target.value)}
            />
            {guardMessage ? (
              <div
                role="alert"
                data-testid="modal-source-uri-guard-error"
                className="mt-1 text-xs text-status-danger"
              >
                {guardMessage}
              </div>
            ) : null}
          </div>

          <div>
            <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.aliasLabel} *</label>
            <FormInput
              testId="modal-source-alias-input"
              type="text"
              required
              placeholder={copy.aliasPlaceholder}
              value={alias}
              onChange={(e) => onAliasChange(e.target.value)}
            />
          </div>
        </>
      ) : (
        <>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
            <div>
              <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.aliasLabel} *</label>
              <FormInput
                testId="modal-source-alias-input"
                type="text"
                required
                placeholder={copy.aliasPlaceholder}
                value={alias}
                onChange={(e) => onAliasChange(e.target.value)}
              />
            </div>
            <div>
              <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.schemeLabel}</label>
              <FormInput
                testId="modal-source-scheme-input"
                type="text"
                required
                value={scheme}
                onChange={(e) => onSchemeChange(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label style={{ fontSize: "11px", fontWeight: 600 }}>{copy.uriLabel} *</label>
            <FormInput
              testId="modal-source-uri-input"
              type="text"
              required
              placeholder={copy.uriPlaceholder}
              value={uri}
              onChange={(e) => onUriChange(e.target.value)}
            />
          </div>
        </>
      )}
    </>
  );
}
