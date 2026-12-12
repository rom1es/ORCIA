import type { EnterpriseConnectorCreateRequest } from "@orcia/api-client";

export type ConnectorKind = EnterpriseConnectorCreateRequest["connector_kind"];
export type ConnectorAuthMode = EnterpriseConnectorCreateRequest["auth_mode"];

export interface ConnectorProviderPreset {
  readonly kind: ConnectorKind;
  readonly defaultBaseUrl: string;
  readonly allowedAuthModes: readonly ConnectorAuthMode[];
  readonly defaultAuthMode: ConnectorAuthMode;
  readonly supportsGitDeployKey: boolean;
  readonly supportsGitProbe: boolean;
}

export const CONNECTOR_PROVIDER_ORDER: readonly ConnectorKind[] = [
  "GITHUB",
  "GITLAB",
  "JIRA",
  "CONFLUENCE",
  "OIDC_SSO",
  "S3_OBJECT_STORE",
  "SMTP_MAIL",
];

export const CONNECTOR_PROVIDER_PRESETS: Readonly<Record<ConnectorKind, ConnectorProviderPreset>> = {
  GITHUB: {
    kind: "GITHUB",
    defaultBaseUrl: "https://github.com",
    allowedAuthModes: ["PERSONAL_ACCESS_TOKEN", "SSH_DEPLOY_KEY", "OAUTH2_PASSTHROUGH"],
    defaultAuthMode: "PERSONAL_ACCESS_TOKEN",
    supportsGitDeployKey: true,
    supportsGitProbe: true,
  },
  GITLAB: {
    kind: "GITLAB",
    defaultBaseUrl: "",
    allowedAuthModes: ["OAUTH2_PASSTHROUGH", "PERSONAL_ACCESS_TOKEN", "SSH_DEPLOY_KEY"],
    defaultAuthMode: "OAUTH2_PASSTHROUGH",
    supportsGitDeployKey: true,
    supportsGitProbe: true,
  },
  JIRA: {
    kind: "JIRA",
    defaultBaseUrl: "",
    allowedAuthModes: ["OAUTH2_PASSTHROUGH", "PERSONAL_ACCESS_TOKEN", "SERVICE_SECRET"],
    defaultAuthMode: "OAUTH2_PASSTHROUGH",
    supportsGitDeployKey: false,
    supportsGitProbe: false,
  },
  CONFLUENCE: {
    kind: "CONFLUENCE",
    defaultBaseUrl: "",
    allowedAuthModes: ["OAUTH2_PASSTHROUGH", "PERSONAL_ACCESS_TOKEN", "SERVICE_SECRET"],
    defaultAuthMode: "OAUTH2_PASSTHROUGH",
    supportsGitDeployKey: false,
    supportsGitProbe: false,
  },
  OIDC_SSO: {
    kind: "OIDC_SSO",
    defaultBaseUrl: "",
    allowedAuthModes: ["OIDC_FEDERATION", "SERVICE_SECRET"],
    defaultAuthMode: "OIDC_FEDERATION",
    supportsGitDeployKey: false,
    supportsGitProbe: false,
  },
  S3_OBJECT_STORE: {
    kind: "S3_OBJECT_STORE",
    defaultBaseUrl: "",
    allowedAuthModes: ["SERVICE_SECRET", "OIDC_FEDERATION"],
    defaultAuthMode: "SERVICE_SECRET",
    supportsGitDeployKey: false,
    supportsGitProbe: false,
  },
  SMTP_MAIL: {
    kind: "SMTP_MAIL",
    defaultBaseUrl: "",
    allowedAuthModes: ["SERVICE_SECRET"],
    defaultAuthMode: "SERVICE_SECRET",
    supportsGitDeployKey: false,
    supportsGitProbe: false,
  },
};

export function getConnectorProviderPreset(kind: ConnectorKind): ConnectorProviderPreset {
  return CONNECTOR_PROVIDER_PRESETS[kind];
}

export function resolveNextBaseUrlOnKindChange(
  previousKind: ConnectorKind,
  nextKind: ConnectorKind,
  currentBaseUrl: string,
): string {
  const prevDefault = CONNECTOR_PROVIDER_PRESETS[previousKind].defaultBaseUrl;
  const nextDefault = CONNECTOR_PROVIDER_PRESETS[nextKind].defaultBaseUrl;
  const trimmed = currentBaseUrl.trim();
  if (!trimmed || trimmed === prevDefault) {
    return nextDefault;
  }
  return currentBaseUrl;
}

export function resolveNextAuthModeOnKindChange(nextKind: ConnectorKind): ConnectorAuthMode {
  return CONNECTOR_PROVIDER_PRESETS[nextKind].defaultAuthMode;
}
