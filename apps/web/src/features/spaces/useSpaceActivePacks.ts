import { createOrciaApiClient } from "@orcia/api-client";
import type { UiWorkspacePackItem } from "@orcia/ui";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useOptionalPlatformSetup } from "../../components/platformSetupStore";
import { useI18n } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl, useAuthSessionStore } from "../../stores/authSessionStore";
import {
  mapWorkspacePackDtoToUi,
  resolveCanManageWorkspacePacks,
} from "../settings/packs/packMappers";
import {
  getSpacePacksProbeCache,
  invalidateSpacePacksProbeCache,
  setSpacePacksProbeCache,
  subscribeSpacePacksProbeCache,
} from "./spacePacksProbeCache";

export interface UseSpaceActivePacksResult {
  readonly packs: readonly UiWorkspacePackItem[];
  readonly activePacks: readonly UiWorkspacePackItem[];
  readonly activeCount: number;
  readonly isLoading: boolean;
  readonly error: string | null;
  readonly canManagePacks: boolean;
  readonly activeWorkspaceName: string;
  readonly refresh: () => void;
}

export function useSpaceActivePacks(workspaceId: string): UseSpaceActivePacksResult {
  const { locale, dictionary } = useI18n();
  const setupCtx = useOptionalPlatformSetup();
  const workspaces = setupCtx?.workspaces ?? [];
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const isHydrating = useAuthSessionStore((s) => s.isHydrating);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const roles = useAuthSessionStore((s) => s.roles);
  const activeHat = useAuthSessionStore((s) => s.activeHat);

  const normalizedWsId = workspaceId.trim();
  const activeWorkspace = useMemo(
    () =>
      workspaces.find(
        (w) => w.workspaceId === normalizedWsId || w.slug === normalizedWsId,
      ) ?? null,
    [workspaces, normalizedWsId],
  );

  const [cacheVersion, setCacheVersion] = useState(0);
  useEffect(() => {
    return subscribeSpacePacksProbeCache(() => setCacheVersion((v) => v + 1));
  }, []);

  const [state, setState] = useState<{
    readonly loadedWorkspaceId: string;
    readonly packs: readonly UiWorkspacePackItem[];
    readonly isLoading: boolean;
    readonly error: string | null;
  }>(() => {
    const cached = normalizedWsId ? getSpacePacksProbeCache(normalizedWsId) : undefined;
    if (cached !== undefined) {
      return { loadedWorkspaceId: normalizedWsId, packs: cached, isLoading: false, error: null };
    }
    return {
      loadedWorkspaceId: "",
      packs: [],
      isLoading: Boolean(normalizedWsId),
      error: null,
    };
  });

  useEffect(() => {
    if (!normalizedWsId) {
      setState({ loadedWorkspaceId: "", packs: [], isLoading: false, error: null });
      return;
    }
    if (isHydrating || !isAuthenticated) {
      setState({ loadedWorkspaceId: "", packs: [], isLoading: true, error: null });
      return;
    }
    const cached = getSpacePacksProbeCache(normalizedWsId);
    if (cached !== undefined) {
      setState({ loadedWorkspaceId: normalizedWsId, packs: cached, isLoading: false, error: null });
      return;
    }

    let cancelled = false;
    setState({ loadedWorkspaceId: "", packs: [], isLoading: true, error: null });
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });

    void client
      .listWorkspacePacks(normalizedWsId)
      .then((res) => {
        if (cancelled) return;
        const mapped = (res.packs ?? []).map((dto) => mapWorkspacePackDtoToUi(dto));
        setSpacePacksProbeCache(normalizedWsId, mapped);
        setState({ loadedWorkspaceId: normalizedWsId, packs: mapped, isLoading: false, error: null });
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setState({
          loadedWorkspaceId: normalizedWsId,
          packs: [],
          isLoading: false,
          error: formatRfc9457ErrorToBanner(
            err,
            locale,
            dictionary.spacePacksHeader.title,
          ).fullText,
        });
      });

    return () => {
      cancelled = true;
    };
  }, [
    normalizedWsId,
    isAuthenticated,
    isHydrating,
    locale,
    dictionary.spacePacksHeader.title,
    cacheVersion,
  ]);

  const refresh = useCallback(() => {
    if (normalizedWsId) invalidateSpacePacksProbeCache(normalizedWsId);
  }, [normalizedWsId]);

  const cachedPacks = normalizedWsId ? getSpacePacksProbeCache(normalizedWsId) : undefined;
  const scopedPacks = useMemo(() => {
    if (cachedPacks !== undefined) return cachedPacks;
    return state.loadedWorkspaceId === normalizedWsId ? state.packs : [];
  }, [cachedPacks, state.loadedWorkspaceId, state.packs, normalizedWsId]);

  const activePacks = useMemo(
    () => scopedPacks.filter((p) => p.isActive),
    [scopedPacks],
  );

  const canManagePacks = useMemo(
    () =>
      resolveCanManageWorkspacePacks({
        readOnlyObserver,
        roles,
        activeHat,
        activeWorkspace,
      }),
    [readOnlyObserver, roles, activeHat, activeWorkspace],
  );

  const effectiveLoading =
    cachedPacks === undefined && (state.isLoading || state.loadedWorkspaceId !== normalizedWsId);

  return {
    packs: scopedPacks,
    activePacks,
    activeCount: activePacks.length,
    isLoading: effectiveLoading,
    error: cachedPacks !== undefined ? null : state.loadedWorkspaceId === normalizedWsId ? state.error : null,
    canManagePacks,
    activeWorkspaceName: activeWorkspace?.name ?? normalizedWsId,
    refresh,
  };
}
