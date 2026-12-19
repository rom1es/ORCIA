import { createOrciaApiClient, type ResolveMcpAppResult } from "@orcia/api-client";
import { useEffect, useState } from "react";
import { resolveWebApiBaseUrl } from "../../stores/authSessionStore";

export interface UsePinnedMcpAppResourceResult {
  readonly resource: ResolveMcpAppResult | null;
  readonly isLoading: boolean;
  readonly errorCode: string | null;
  readonly errorMessage: string | null;
}

export function usePinnedMcpAppResource(
  workspaceId: string | null | undefined,
  uiUri: string | null | undefined,
  upstreamSha256?: string | null,
): UsePinnedMcpAppResourceResult {
  const [resource, setResource] = useState<ResolveMcpAppResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    const cleanWs = workspaceId?.trim() ?? "";
    const cleanUri = uiUri?.trim() ?? "";
    if (!cleanWs || !cleanUri || !cleanUri.toLowerCase().startsWith("ui://")) {
      setResource(null);
      setIsLoading(false);
      setErrorCode(null);
      setErrorMessage(null);
      return;
    }
    let cancelled = false;
    setIsLoading(true);
    setErrorCode(null);
    setErrorMessage(null);

    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl() });
    void client
      .resolveWorkspaceMcpApp(cleanWs, {
        ui_uri: cleanUri,
        upstream_sha256: upstreamSha256 ?? undefined,
      })
      .then((res) => {
        if (!cancelled) {
          setResource(res);
          setIsLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setResource(null);
          setIsLoading(false);
          const rec = err as { code?: string; detail?: string; message?: string };
          setErrorCode(rec?.code ?? "ERR_PLUGIN_DIGEST_UNPINNED");
          setErrorMessage(rec?.detail ?? rec?.message ?? null);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [workspaceId, uiUri, upstreamSha256]);

  return { resource, isLoading, errorCode, errorMessage };
}
