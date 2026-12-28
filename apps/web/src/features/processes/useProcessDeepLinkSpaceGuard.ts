import { createOrciaApiClient, OrciaProblemError } from "@orcia/api-client";
import { useEffect, useRef, useState } from "react";
import { useOptionalPlatformSetup } from "../../components/platformSetupStore";
import { setLastVisitedWorkspaceId } from "../../components/sessionLastVisitedSpace";
import { useI18n } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl, useAuthSessionStore } from "../../stores/authSessionStore";
import { mapWorkspacePackDtoToUi } from "../settings/packs/packMappers";
import {
  buildActiveSpacePackTokens,
  isPackTokenActive,
} from "../spaces/spacePackScopeHelpers";
import { setSpacePacksProbeCache } from "../spaces/spacePacksProbeCache";
import { setProcessDeepLinkRunCache } from "./processDeepLinkRunCache";

export type ProcessDeepLinkKind = "run" | "vsm" | "studio";

export type ProcessDeepLinkGuardState =
  | { readonly status: "hydrating" }
  | { readonly status: "granted"; readonly resolvedWorkspaceId: string }
  | { readonly status: "forbidden"; readonly scopeKind: "run" | "space" }
  | { readonly status: "not_found"; readonly scopeKind: "run" | "space" }
  | { readonly status: "error"; readonly message: string };

function classifyProblemStatus(err: unknown): 403 | 404 | null {
  const status =
    err instanceof OrciaProblemError
      ? err.problem.status
      : typeof (err as { status?: unknown })?.status === "number"
        ? (err as { status: number }).status
        : 0;
  const code = err instanceof OrciaProblemError ? err.problem.error_code : undefined;
  if (status === 403 || code === "ERR_SCOPE_ACCESS_DENIED") return 403;
  if (status === 404 || code === "ERR_RESOURCE_NOT_FOUND") return 404;
  return null;
}

async function resolveSpaceByPackOrFallback(
  client: ReturnType<typeof createOrciaApiClient>,
  workspaces: readonly { readonly workspaceId: string; readonly isPersonal?: boolean }[],
  packId: string | null | undefined,
): Promise<{ readonly status: "granted"; readonly workspaceId: string } | { readonly status: "forbidden" | "not_found" }> {
  if (workspaces.length === 0) {
    return { status: "granted", workspaceId: "" };
  }
  const orderedWorkspaces =
    !packId && workspaces.some((w) => w.isPersonal)
      ? [...workspaces.filter((w) => w.isPersonal), ...workspaces.filter((w) => !w.isPersonal)]
      : workspaces;

  let firstAccessibleWsId: string | null = null;
  let firstPersonalWsId: string | null = null;
  let sawForbidden = false;
  let sawNotFound = false;

  for (const ws of orderedWorkspaces) {
    try {
      const packsRes = await client.listWorkspacePacks(ws.workspaceId);
      if (!firstAccessibleWsId) firstAccessibleWsId = ws.workspaceId;
      if (ws.isPersonal && !firstPersonalWsId) firstPersonalWsId = ws.workspaceId;
      const uiPacks = (packsRes.packs ?? []).map((dto) => mapWorkspacePackDtoToUi(dto));
      setSpacePacksProbeCache(ws.workspaceId, uiPacks);
      if (!packId) {
        return { status: "granted", workspaceId: ws.workspaceId };
      }
      const activeTokens = buildActiveSpacePackTokens(uiPacks);
      if (isPackTokenActive([packId], activeTokens)) {
        return { status: "granted", workspaceId: ws.workspaceId };
      }
    } catch (err: unknown) {
      const code = classifyProblemStatus(err);
      if (code === 403) sawForbidden = true;
      else if (code === 404) sawNotFound = true;
    }
  }

  const chosen = firstPersonalWsId || firstAccessibleWsId;
  if (chosen) return { status: "granted", workspaceId: chosen };
  if (sawNotFound && !sawForbidden) return { status: "not_found" };
  return { status: "forbidden" };
}

export function useProcessDeepLinkSpaceGuard(params: {
  readonly kind: ProcessDeepLinkKind;
  readonly resourceId: string;
  readonly searchWorkspaceId?: string;
}) {
  const { kind, resourceId, searchWorkspaceId } = params;
  const { locale, dictionary } = useI18n();
  const auth = useAuthSessionStore();
  const setupCtx = useOptionalPlatformSetup();
  const workspaces = setupCtx?.workspaces ?? [];
  const isInitialLoading = setupCtx?.isInitialLoading ?? false;
  const hasHydratedWorkspaces = setupCtx?.hasHydratedWorkspaces ?? true;
  const workspacesKey = workspaces.map((w) => w.workspaceId).join(",");
  const waitingForWorkspaces =
    setupCtx !== null &&
    !(searchWorkspaceId ?? "").trim() &&
    kind !== "run" &&
    workspaces.length === 0 &&
    !hasHydratedWorkspaces;
  const isHydrated =
    !auth.isHydrating && auth.isAuthenticated && !isInitialLoading && !waitingForWorkspaces;
  const authKey = `${auth.isAuthenticated ? "1" : "0"}:${(auth.email ?? "").trim().toLowerCase()}`;

  const [retryCounter, setRetryCounter] = useState(0);
  const [state, setState] = useState<ProcessDeepLinkGuardState>({ status: "hydrating" });
  const workspacesRef = useRef(workspaces);
  workspacesRef.current = workspaces;
  const probeErrorTitleRef = useRef(dictionary.spaceScopedCapabilities.processDeepLinkGuard.probeErrorTitle);
  probeErrorTitleRef.current = dictionary.spaceScopedCapabilities.processDeepLinkGuard.probeErrorTitle;

  useEffect(() => {
    if (!isHydrated || !resourceId.trim()) {
      setState({ status: "hydrating" });
      return undefined;
    }
    let cancelled = false;
    setState({ status: "hydrating" });
    const client = createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale });
    const requestedWs = (searchWorkspaceId ?? "").trim();

    const probeExplicitWorkspace = async (wsId: string): Promise<ProcessDeepLinkGuardState> => {
      try {
        const packsRes = await client.listWorkspacePacks(wsId);
        const uiPacks = (packsRes.packs ?? []).map((dto) => mapWorkspacePackDtoToUi(dto));
        setSpacePacksProbeCache(wsId, uiPacks);
        setLastVisitedWorkspaceId(wsId);
        return { status: "granted", resolvedWorkspaceId: wsId };
      } catch (err: unknown) {
        const code = classifyProblemStatus(err);
        if (code === 403) return { status: "forbidden", scopeKind: "space" };
        if (code === 404) return { status: "not_found", scopeKind: "space" };
        return {
          status: "error",
          message: formatRfc9457ErrorToBanner(err, locale, probeErrorTitleRef.current).fullText,
        };
      }
    };

    const runResolution = async (): Promise<ProcessDeepLinkGuardState> => {
      if (kind === "run") {
        let runWsId = "";
        try {
          const runRes = await client.getWorkflowV2Run(resourceId);
          if (runRes?.run) setProcessDeepLinkRunCache(resourceId, runRes.run);
          runWsId = (runRes.run?.workspace_id ?? "").trim();
        } catch (err: unknown) {
          const code = classifyProblemStatus(err);
          if (code === 403) return { status: "forbidden", scopeKind: "run" };
          if (code === 404) {
            if (resourceId.startsWith("exec-")) {
              try {
                const snap = await client.getReflexiveExecutionSnapshot(resourceId);
                runWsId = (snap.workspace_id ?? "").trim();
              } catch (snapErr: unknown) {
                const snapCode = classifyProblemStatus(snapErr);
                if (snapCode === 403) return { status: "forbidden", scopeKind: "run" };
                if (snapCode === 404) return { status: "not_found", scopeKind: "run" };
                return {
                  status: "error",
                  message: formatRfc9457ErrorToBanner(snapErr, locale, probeErrorTitleRef.current).fullText,
                };
              }
            } else {
              return { status: "not_found", scopeKind: "run" };
            }
          } else {
            return {
              status: "error",
              message: formatRfc9457ErrorToBanner(err, locale, probeErrorTitleRef.current).fullText,
            };
          }
        }
        if (!runWsId && !resourceId.startsWith("exec-")) {
          try {
            const lock = await client.getWorkflowV2RunLock(resourceId);
            runWsId = (lock.workspace_id ?? "").trim();
          } catch (lockErr: unknown) {
            if (classifyProblemStatus(lockErr) === 403) {
              return { status: "forbidden", scopeKind: "run" };
            }
          }
        }
        if (runWsId) {
          setLastVisitedWorkspaceId(runWsId);
          return { status: "granted", resolvedWorkspaceId: runWsId };
        }
        if (requestedWs) return probeExplicitWorkspace(requestedWs);
        return { status: "granted", resolvedWorkspaceId: workspacesRef.current[0]?.workspaceId ?? "" };
      }

      if (requestedWs) return probeExplicitWorkspace(requestedWs);

      let resourcePackId: string | null | undefined = null;
      try {
        if (kind === "vsm") {
          const vsm = await client.getValueStreamMap(resourceId);
          resourcePackId = vsm.pack_id;
        } else {
          const wf = await client.getWorkflowV2(resourceId);
          resourcePackId = wf.pack_id;
        }
      } catch (err: unknown) {
        const metaCode = classifyProblemStatus(err);
        if (metaCode === 403) return { status: "forbidden", scopeKind: "space" };
        if (metaCode === 404) return { status: "not_found", scopeKind: "space" };
        console.warn("[orcia/processes] deep-link metadata fallback:", err);
        resourcePackId = null;
      }

      const fallback = await resolveSpaceByPackOrFallback(client, workspacesRef.current, resourcePackId);
      if (fallback.status === "granted") {
        if (fallback.workspaceId) setLastVisitedWorkspaceId(fallback.workspaceId);
        return { status: "granted", resolvedWorkspaceId: fallback.workspaceId };
      }
      return { status: fallback.status, scopeKind: "space" };
    };

    void runResolution().then((next) => {
      if (!cancelled) setState(next);
    });
    return () => {
      cancelled = true;
    };
  }, [
    kind,
    resourceId,
    searchWorkspaceId,
    isHydrated,
    authKey,
    locale,
    retryCounter,
    workspacesKey,
    hasHydratedWorkspaces,
  ]);

  return { state, retry: () => setRetryCounter((c) => c + 1) };
}
