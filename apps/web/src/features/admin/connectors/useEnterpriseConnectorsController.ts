import { useCallback, useEffect, useState } from "react";
import {
  createOrciaApiClient,
  type EnterpriseConnectorItemResponse,
  type GitProbeResponse,
} from "@orcia/api-client";
import { useI18n } from "../../../i18n";
import { extractLocalizedApiError } from "../../../lib/formatRfc9457ErrorToBanner";
import { useAuthSessionStore } from "../../../stores/authSessionStore";
import {
  type ConnectorAuthMode,
  type ConnectorKind,
  getConnectorProviderPreset,
  resolveNextAuthModeOnKindChange,
  resolveNextBaseUrlOnKindChange,
} from "./connectorProviderPresets";

export function useEnterpriseConnectorsController(_useFrench?: boolean) {
  const { dictionary, locale } = useI18n();
  const copy = dictionary.categoryAControllers.connectors;
  const connCopy = dictionary.featureAdminCatalogSettings.connectors;
  const [connectors, setConnectors] = useState<readonly EnterpriseConnectorItemResponse[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [kind, setKindState] = useState<ConnectorKind>("GITLAB");
  const [name, setName] = useState<string>("");
  const [baseUrl, setBaseUrl] = useState<string>("");
  const [authMode, setAuthMode] = useState<ConnectorAuthMode>("OAUTH2_PASSTHROUGH");
  const [adminSecret, setAdminSecret] = useState<string>("");
  const [generatingSshKeyId, setGeneratingSshKeyId] = useState<string | null>(null);
  const [copiedSshKeyId, setCopiedSshKeyId] = useState<string | null>(null);
  const [probingConnectorId, setProbingConnectorId] = useState<string | null>(null);
  const [probeRepoUriByConnector, setProbeRepoUriByConnector] = useState<
    Readonly<Record<string, string>>
  >({});
  const [probeResultByConnector, setProbeResultByConnector] = useState<
    Readonly<Record<string, GitProbeResponse>>
  >({});

  const client = createOrciaApiClient({ baseUrl: "", locale });

  const setKind = useCallback(
    (nextKind: ConnectorKind) => {
      setKindState((prevKind) => {
        setBaseUrl((prevUrl) => resolveNextBaseUrlOnKindChange(prevKind, nextKind, prevUrl));
        setAuthMode(resolveNextAuthModeOnKindChange(nextKind));
        return nextKind;
      });
    },
    [],
  );

  const preset = getConnectorProviderPreset(kind);
  const canSubmit = Boolean(name.trim()) && (Boolean(baseUrl.trim()) || Boolean(preset.defaultBaseUrl));

  const loadConnectors = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const res = await client.listEnterpriseConnectors();
      setConnectors(res.items);
    } catch (err) {
      setErrorMessage(
        extractLocalizedApiError(err, locale, "ERR_CLIENT_CONNECTORS_LOAD").errorMessage,
      );
    } finally {
      setIsLoading(false);
    }
  }, [locale]);

  const isHydrating = useAuthSessionStore((s) => s.isHydrating);
  const accessToken = useAuthSessionStore((s) => s.accessToken);

  useEffect(() => {
    if (isHydrating) return;
    setErrorMessage(null);
    void loadConnectors();
  }, [loadConnectors, isHydrating, accessToken]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;
    setErrorMessage(null);
    setSuccessMessage(null);
    try {
      const effectiveSecret =
        authMode !== "SSH_DEPLOY_KEY" && adminSecret.trim() ? adminSecret.trim() : undefined;
      await client.createEnterpriseConnector({
        connector_kind: kind,
        name: name.trim(),
        base_url: baseUrl.trim(),
        auth_mode: authMode,
        admin_secret_value: effectiveSecret,
        enabled: true,
      });
      setName("");
      setBaseUrl(preset.defaultBaseUrl);
      setAdminSecret("");
      setSuccessMessage(copy.registeredSuccess);
      await loadConnectors();
    } catch (err) {
      setErrorMessage(
        extractLocalizedApiError(err, locale, "ERR_CLIENT_CONNECTOR_SAVE").errorMessage,
      );
    }
  };

  const handleDelete = async (connectorId: string) => {
    setErrorMessage(null);
    setSuccessMessage(null);
    try {
      await client.deleteEnterpriseConnector(connectorId);
      setSuccessMessage(copy.deletedSuccess);
      await loadConnectors();
    } catch (err) {
      setErrorMessage(
        extractLocalizedApiError(err, locale, "ERR_CLIENT_CONNECTOR_DELETE").errorMessage,
      );
    }
  };

  const handleGenerateSshKey = async (connectorId: string) => {
    setErrorMessage(null);
    setSuccessMessage(null);
    setGeneratingSshKeyId(connectorId);
    try {
      const res = await client.generateEnterpriseConnectorSshKey(connectorId);
      setConnectors((prev) =>
        prev.map((item) =>
          item.id === connectorId
            ? {
                ...item,
                ssh_public_key: res.ssh_public_key,
                ssh_key_fingerprint: res.ssh_key_fingerprint,
                updated_at_iso: res.updated_at_iso ?? item.updated_at_iso,
              }
            : item,
        ),
      );
      setCopiedSshKeyId(null);
      setSuccessMessage(connCopy.sshKeyGeneratedSuccess);
    } catch (err) {
      setErrorMessage(
        extractLocalizedApiError(err, locale, "ERR_CLIENT_CONNECTOR_SAVE").errorMessage,
      );
    } finally {
      setGeneratingSshKeyId(null);
    }
  };

  const handleCopySshPublicKey = async (connectorId: string, publicKey: string) => {
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(publicKey);
      }
      setCopiedSshKeyId(connectorId);
    } catch (err) {
      setErrorMessage(
        extractLocalizedApiError(err, locale, "ERR_CLIENT_CONNECTOR_SAVE").errorMessage,
      );
    }
  };

  const setProbeRepoUri = (connectorId: string, value: string) => {
    setProbeRepoUriByConnector((prev) => ({ ...prev, [connectorId]: value }));
  };

  const handleProbeConnector = async (connectorId: string) => {
    setErrorMessage(null);
    setSuccessMessage(null);
    setProbingConnectorId(connectorId);
    try {
      const repoUri = probeRepoUriByConnector[connectorId]?.trim();
      const res = await client.probeEnterpriseConnectorGit(
        connectorId,
        repoUri ? { repository_uri: repoUri } : {},
      );
      setProbeResultByConnector((prev) => ({ ...prev, [connectorId]: res }));
    } catch (err) {
      setErrorMessage(
        extractLocalizedApiError(err, locale, "ERR_CLIENT_CONNECTOR_SAVE").errorMessage,
      );
    } finally {
      setProbingConnectorId(null);
    }
  };

  return {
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
    allowedAuthModes: preset.allowedAuthModes,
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
  };
}
