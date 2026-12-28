import { createOrciaApiClient } from "@orcia/api-client";
import type { ControlCenterDatasourceItem } from "@orcia/ui";
import { useCallback, useEffect, useState } from "react";
import { resolveDictionaryForFlag, resolveLocaleForFlag } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl, useAuthSessionStore } from "../../stores/authSessionStore";
import type { AlertFeedbackInput } from "../shared/alertFeedback";

export interface UseSpaceMcpExposureParams {
  readonly workspaceId: string;
  readonly workspaceSlug?: string;
  readonly datasources: readonly ControlCenterDatasourceItem[];
  readonly isFr: boolean;
  readonly canManagePacks: boolean;
  readonly setFeedback: (message: AlertFeedbackInput) => void;
}

export function useSpaceMcpExposure({
  workspaceId,
  workspaceSlug,
  datasources,
  isFr,
  canManagePacks,
  setFeedback,
}: UseSpaceMcpExposureParams) {
  const resolvedLocale = resolveLocaleForFlag(isFr);
  const catCopy = resolveDictionaryForFlag(isFr, resolvedLocale).featureAdminCatalogSettings.catalog;
  const effectiveWorkspaceSlug = workspaceSlug?.trim() || workspaceId.trim() || "global";
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const isHydrating = useAuthSessionStore((s) => s.isHydrating);

  const [mcpExposed, setMcpExposed] = useState<boolean>(false);
  const [exposedToolNames, setExposedToolNames] = useState<readonly string[]>([]);
  const [isSavingMcp, setIsSavingMcp] = useState<boolean>(false);

  useEffect(() => {
    setMcpExposed(false);
    setExposedToolNames([]);
    if (!isAuthenticated || isHydrating || !canManagePacks || !workspaceId.trim()) {
      return;
    }
    let cancelled = false;
    const client = createOrciaApiClient({
      baseUrl: resolveWebApiBaseUrl(),
      locale: resolvedLocale,
    });
    void client
      .getMcpExposureState(effectiveWorkspaceSlug)
      .then((state) => {
        if (cancelled) return;
        setMcpExposed(Boolean(state.any_exposed));
        setExposedToolNames(state.exposed_tools ?? []);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setFeedback({
          tone: "crimson",
          message: formatRfc9457ErrorToBanner(err, resolvedLocale, catCopy.mcpExposureErrorContext)
            .fullText,
        });
      });
    return () => {
      cancelled = true;
    };
  }, [
    workspaceId,
    effectiveWorkspaceSlug,
    isAuthenticated,
    isHydrating,
    canManagePacks,
    resolvedLocale,
    catCopy.mcpExposureErrorContext,
    setFeedback,
  ]);

  const handleToggleMcp = useCallback(
    (nextExposed: boolean) => {
      if (!canManagePacks) return;
      const targetName = datasources[0]?.alias?.trim() || catCopy.defaultMcpConnectorName;
      setIsSavingMcp(true);
      const client = createOrciaApiClient({
        baseUrl: resolveWebApiBaseUrl(),
        locale: resolvedLocale,
      });
      void client
        .configureAgentMcpExposure({
          workspace_slug: effectiveWorkspaceSlug,
          agent_slug: "governed-mcp-connector",
          display_name: targetName,
          mcp_exposed: nextExposed,
          regime: "GOVERNED_STAGED_COPILOT",
          human_authored_required: false,
        })
        .then((updated) => {
          setMcpExposed(Boolean(updated.mcp_exposed));
          setExposedToolNames(updated.exposed_tools ?? []);
          setFeedback(nextExposed ? catCopy.mcpEnabledBanner : catCopy.mcpDisabledBanner);
        })
        .catch((err: unknown) => {
          setFeedback({
            tone: "crimson",
            message: formatRfc9457ErrorToBanner(err, resolvedLocale, catCopy.mcpExposureErrorContext)
              .fullText,
          });
        })
        .finally(() => {
          setIsSavingMcp(false);
        });
    },
    [
      canManagePacks,
      datasources,
      catCopy.defaultMcpConnectorName,
      catCopy.mcpEnabledBanner,
      catCopy.mcpDisabledBanner,
      catCopy.mcpExposureErrorContext,
      effectiveWorkspaceSlug,
      resolvedLocale,
      setFeedback,
    ],
  );

  return {
    mcpExposed,
    exposedToolNames,
    isSavingMcp,
    handleToggleMcp,
  };
}
