import { OrciaProblemError, createOrciaApiClient } from "@orcia/api-client";
import { OrciaAlertBanner, OrciaButton } from "@orcia/ui";
import { Outlet, useNavigate, useParams } from "@tanstack/react-router";
import React, { useEffect, useRef, useState } from "react";
import { usePlatformSetup } from "../components/platformSetupStore";
import {
  clearTransientSpaceState,
  setLastVisitedWorkspaceId,
} from "../components/sessionLastVisitedSpace";
import { useShellNavigation } from "../components/shellNavigationContext";
import { mapWorkspacePackDtoToUi } from "../features/settings/packs/packMappers";
import { setSpacePacksProbeCache } from "../features/spaces/spacePacksProbeCache";
import { useI18n } from "../i18n";
import { formatRfc9457ErrorToBanner } from "../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl, useAuthSessionStore } from "../stores/authSessionStore";

type ProbeState =
  | { readonly status: "hydrating" }
  | { readonly status: "probing" }
  | { readonly status: "granted"; readonly workspaceId: string }
  | { readonly status: "forbidden"; readonly workspaceId: string }
  | { readonly status: "not_found"; readonly workspaceId: string }
  | { readonly status: "error"; readonly workspaceId: string; readonly message: string };

export function SpaceLayoutGuardView(): React.ReactElement {
  const { workspaceId } = useParams({ strict: false }) as { workspaceId?: string };
  const resolvedWsId = (workspaceId ?? "").trim();
  const navigate = useNavigate();
  const { locale, dictionary } = useI18n();
  const copy = dictionary.spaceRouteGuard;
  const auth = useAuthSessionStore();
  const { isInitialLoading } = usePlatformSetup();
  const { setActiveSpacePacksCount } = useShellNavigation();

  const [probeState, setProbeState] = useState<ProbeState>({ status: "hydrating" });
  const [retryCounter, setRetryCounter] = useState(0);
  const lastGrantedWsRef = useRef<string | null>(null);
  const packsCountCbRef = useRef(setActiveSpacePacksCount);
  packsCountCbRef.current = setActiveSpacePacksCount;
  const localeRef = useRef(locale);
  localeRef.current = locale;
  const probeErrorTitleRef = useRef(copy.probeErrorTitle);
  probeErrorTitleRef.current = copy.probeErrorTitle;

  const isHydrated = !auth.isHydrating && auth.isAuthenticated && !isInitialLoading;
  const authUserKey = `${auth.isAuthenticated ? "1" : "0"}:${(auth.email ?? "").trim().toLowerCase()}`;

  useEffect(() => {
    if (!isHydrated || !resolvedWsId) {
      setProbeState({ status: "hydrating" });
      return undefined;
    }

    let cancelled = false;
    setProbeState({ status: "probing" });
    const currentLocale = localeRef.current;

    const client = createOrciaApiClient({
      baseUrl: resolveWebApiBaseUrl(),
      locale: currentLocale,
    });

    void client
      .listWorkspacePacks(resolvedWsId)
      .then((res) => {
        if (cancelled) return;
        const uiPacks = Array.isArray(res?.packs)
          ? res.packs.map((dto) => mapWorkspacePackDtoToUi(dto))
          : [];
        const activeCount = uiPacks.filter((p) => p.isActive).length;
        if (lastGrantedWsRef.current && lastGrantedWsRef.current !== resolvedWsId) {
          clearTransientSpaceState();
        }
        lastGrantedWsRef.current = resolvedWsId;
        setLastVisitedWorkspaceId(resolvedWsId);
        const canonicalWsId =
          (res as { readonly workspace_id?: string })?.workspace_id || resolvedWsId;
        setSpacePacksProbeCache(resolvedWsId, uiPacks);
        if (canonicalWsId !== resolvedWsId) {
          setSpacePacksProbeCache(canonicalWsId, uiPacks);
        }
        packsCountCbRef.current?.(canonicalWsId, activeCount);
        setProbeState({ status: "granted", workspaceId: resolvedWsId });
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        packsCountCbRef.current?.(resolvedWsId, undefined);
        const status =
          err instanceof OrciaProblemError
            ? err.problem.status
            : typeof (err as { status?: unknown })?.status === "number"
              ? ((err as { status: number }).status)
              : 0;
        const errorCode =
          err instanceof OrciaProblemError ? err.problem.error_code : undefined;

        if (status === 404 || errorCode === "ERR_RESOURCE_NOT_FOUND") {
          setProbeState({ status: "not_found", workspaceId: resolvedWsId });
          return;
        }
        if (status === 403 || errorCode === "ERR_SCOPE_ACCESS_DENIED") {
          setProbeState({ status: "forbidden", workspaceId: resolvedWsId });
          return;
        }
        setProbeState({
          status: "error",
          workspaceId: resolvedWsId,
          message: formatRfc9457ErrorToBanner(err, currentLocale, probeErrorTitleRef.current).fullText,
        });
      });

    return () => {
      cancelled = true;
    };
  }, [resolvedWsId, authUserKey, isHydrated, retryCounter]);

  const goCockpit = (): void => {
    void navigate({ to: "/cockpit" });
  };

  if (!isHydrated || probeState.status === "hydrating" || probeState.status === "probing") {
    return (
      <div
        data-testid="space-route-loading"
        className="flex items-center justify-center p-8 text-sm"
        style={{ color: "var(--color-text-secondary)" }}
      >
        …
      </div>
    );
  }

  if (probeState.status === "forbidden") {
    return (
      <div data-testid="space-route-access-denied" className="mx-auto max-w-xl p-6">
        <OrciaAlertBanner tone="crimson" role="alert" testId="space-route-403-banner">
          <div className="flex flex-col gap-2">
            <strong className="text-sm">{copy.accessDeniedTitle}</strong>
            <p className="m-0 text-xs">{copy.accessDeniedBody}</p>
            <div>
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="space-error-back-to-cockpit"
                onClick={goCockpit}
              >
                {`← ${copy.backToCockpitCta}`}
              </OrciaButton>
            </div>
          </div>
        </OrciaAlertBanner>
      </div>
    );
  }

  if (probeState.status === "not_found") {
    return (
      <div data-testid="space-route-not-found" className="mx-auto max-w-xl p-6">
        <OrciaAlertBanner tone="amber" role="alert" testId="space-route-404-banner">
          <div className="flex flex-col gap-2">
            <strong className="text-sm">{copy.notFoundTitle}</strong>
            <p className="m-0 text-xs">{copy.notFoundBody}</p>
            <div>
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="space-error-back-to-cockpit"
                onClick={goCockpit}
              >
                {`← ${copy.backToCockpitCta}`}
              </OrciaButton>
            </div>
          </div>
        </OrciaAlertBanner>
      </div>
    );
  }

  if (probeState.status === "error" || probeState.workspaceId !== resolvedWsId) {
    return (
      <div data-testid="space-route-error" className="mx-auto max-w-xl p-6">
        <OrciaAlertBanner tone="crimson" role="alert" testId="space-route-error-banner">
          <div className="flex flex-col gap-2">
            <strong className="text-sm">{copy.probeErrorTitle}</strong>
            {probeState.status === "error" && (
              <p className="m-0 text-xs">{probeState.message}</p>
            )}
            <div className="flex flex-wrap gap-2">
              <OrciaButton
                variant="primary"
                size="sm"
                testId="space-error-retry-btn"
                onClick={() => setRetryCounter((c) => c + 1)}
              >
                {copy.retryCta}
              </OrciaButton>
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="space-error-back-to-cockpit"
                onClick={goCockpit}
              >
                {`← ${copy.backToCockpitCta}`}
              </OrciaButton>
            </div>
          </div>
        </OrciaAlertBanner>
      </div>
    );
  }

  return (
    <div
      key={resolvedWsId}
      data-testid={`space-route-shell-${resolvedWsId}`}
      className="flex h-full min-h-0 flex-1 flex-col"
    >
      <Outlet />
    </div>
  );
}
