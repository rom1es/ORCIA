import { useEffect, useRef, useState } from "react";
import {
  computeDefaultHelpColumnOpen,
  useResponsiveBreakpoint,
  type EightFixedMenuKey,
  type UiModuleKey,
} from "@orcia/ui";
import { ignoreBenignStorageError } from "../utils/benignBrowserError";
import {
  clearLastVisitedWorkspaceId,
  clearTransientSpaceState,
  parseSpaceRouteFromPathname,
} from "./sessionLastVisitedSpace";

export const ORCIA_ACTIVE_SCOPE_STORAGE_KEY = "orcia.shell.active_scope_id.v1";

export function clearSavedActiveScopeId(): void {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.removeItem(ORCIA_ACTIVE_SCOPE_STORAGE_KEY);
    }
  } catch (err: unknown) {
    ignoreBenignStorageError("shell.clear_active_scope", err);
  }
}

export function useShellContainerState(
  runsLength: number,
  pathname?: string,
  options?: {
    readonly isAuthenticated?: boolean;
    readonly currentUserEmail?: string | null;
  },
) {
  const spaceRoute = parseSpaceRouteFromPathname(pathname);
  const activeScopeId = spaceRoute?.workspaceId ?? "";

  const prevAuthSessionRef = useRef<{
    isAuthenticated: boolean | undefined;
    email: string | null | undefined;
  }>({
    isAuthenticated: options?.isAuthenticated,
    email: options?.currentUserEmail,
  });

  useEffect(() => {
    const prev = prevAuthSessionRef.current;
    const prevEmail = prev.email?.trim().toLowerCase() ?? null;
    const nextEmail = options?.currentUserEmail?.trim().toLowerCase() ?? null;
    const loggedOut = prev.isAuthenticated === true && options?.isAuthenticated === false;
    const switchedUser =
      options?.isAuthenticated === true &&
      prevEmail !== null &&
      nextEmail !== null &&
      prevEmail !== nextEmail;
    prevAuthSessionRef.current = {
      isAuthenticated: options?.isAuthenticated,
      email: options?.currentUserEmail,
    };
    if (loggedOut || switchedUser) {
      clearLastVisitedWorkspaceId();
      clearTransientSpaceState();
      clearSavedActiveScopeId();
      setSpaceSourcesCountByWs({});
    }
  }, [options?.isAuthenticated, options?.currentUserEmail]);

  const [selectedModuleOverride, setSelectedModuleOverride] = useState<UiModuleKey | null>(null);
  const [selectedMenuKeyOverride, setSelectedMenuKeyOverride] =
    useState<EightFixedMenuKey | null>(null);
  const { viewportWidthPx: viewportWidth } = useResponsiveBreakpoint();
  const [searchModalOpen, setSearchModalOpen] = useState<boolean>(false);
  const [newSpaceModalOpen, setNewSpaceModalOpen] = useState<boolean>(false);
  const [spacePacksCountByWs, setSpacePacksCountByWs] = useState<
    Readonly<Record<string, number | undefined>>
  >({});
  const [spaceSourcesCountByWs, setSpaceSourcesCountByWs] = useState<
    Readonly<Record<string, number | undefined>>
  >({});
  const [helpColumnOpen, setHelpColumnOpen] = useState<boolean>(() =>
    computeDefaultHelpColumnOpen(viewportWidth, runsLength),
  );
  const [activeHelpSectionId, setActiveHelpSectionId] = useState<string | null>(null);
  const [adminModalDismissed, setAdminModalDismissed] = useState<boolean>(false);

  useEffect(() => {
    setSelectedModuleOverride(null);
    setSelectedMenuKeyOverride(null);
  }, [pathname]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchModalOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const setActiveSpacePacksCount = (workspaceId: string, count: number | undefined): void => {
    setSpacePacksCountByWs((prev) =>
      prev[workspaceId] === count ? prev : { ...prev, [workspaceId]: count },
    );
  };
  const setActiveSpaceSourcesCount = (workspaceId: string, count: number | undefined): void => {
    setSpaceSourcesCountByWs((prev) =>
      prev[workspaceId] === count ? prev : { ...prev, [workspaceId]: count },
    );
  };

  return {
    viewportWidth,
    activeScopeId,
    selectedModuleOverride,
    setSelectedModuleOverride,
    selectedMenuKeyOverride,
    setSelectedMenuKeyOverride,
    searchModalOpen,
    setSearchModalOpen,
    newSpaceModalOpen,
    setNewSpaceModalOpen,
    spacePacksCountByWs,
    setActiveSpacePacksCount,
    spaceSourcesCountByWs,
    setActiveSpaceSourcesCount,
    helpColumnOpen,
    setHelpColumnOpen,
    activeHelpSectionId,
    setActiveHelpSectionId,
    adminModalDismissed,
    setAdminModalDismissed,
  };
}

export function useShellAuthRedirects(params: {
  readonly isHydrating: boolean;
  readonly isInitialLoading: boolean;
  readonly isAuthenticated: boolean;
  readonly isAdminModalOpen: boolean;
  readonly isShowcaseStandalone: boolean;
  readonly pathname?: string;
  readonly hydrateSession: () => Promise<void>;
  readonly dispatchNavigation: (href: string) => void;
}) {
  const {
    isHydrating,
    isInitialLoading,
    isAuthenticated,
    isAdminModalOpen,
    isShowcaseStandalone,
    pathname,
    hydrateSession,
    dispatchNavigation,
  } = params;

  useEffect(() => {
    if (isHydrating) {
      void hydrateSession();
    }
  }, [isHydrating, hydrateSession]);

  useEffect(() => {
    if (
      !isHydrating &&
      !(isInitialLoading && !isAuthenticated) &&
      !isAuthenticated &&
      !isAdminModalOpen &&
      !isShowcaseStandalone &&
      pathname !== "/login"
    ) {
      dispatchNavigation("/login");
    }
  }, [
    isHydrating,
    isInitialLoading,
    isAuthenticated,
    isAdminModalOpen,
    isShowcaseStandalone,
    pathname,
  ]);

  useEffect(() => {
    if (isAuthenticated && pathname === "/login") {
      dispatchNavigation("/");
    }
  }, [isAuthenticated, pathname]);
}
