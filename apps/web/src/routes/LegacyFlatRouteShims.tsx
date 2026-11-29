import { useNavigate, useParams, useSearch } from "@tanstack/react-router";
import React, { useEffect } from "react";
import { usePlatformSetup } from "../components/platformSetupStore";
import { resolveShimTargetWorkspaceId } from "../components/sessionLastVisitedSpace";
import { useAuthSessionStore } from "../stores/authSessionStore";
import type { OrciaRouteSearch } from "./searchSchema";

type FlatSpaceShimTarget =
  | "assistant"
  | "processes"
  | "reviews"
  | "agents"
  | "packs"
  | "settings";

export function FlatSpaceRedirectShim({
  section,
}: {
  readonly section: FlatSpaceShimTarget;
}): React.ReactElement {
  const navigate = useNavigate();
  const auth = useAuthSessionStore();
  const { isInitialLoading, hasHydratedWorkspaces, workspaces } = usePlatformSetup();
  const isHydrated =
    !auth.isHydrating &&
    auth.isAuthenticated &&
    !isInitialLoading &&
    (workspaces.length > 0 || hasHydratedWorkspaces);

  useEffect(() => {
    if (!isHydrated) return;
    const targetWsId = resolveShimTargetWorkspaceId(workspaces);
    if (!targetWsId) {
      void navigate({ to: "/cockpit", replace: true });
      return;
    }
    void navigate({
      to: `/spaces/${encodeURIComponent(targetWsId)}/${section}`,
      replace: true,
    });
  }, [isHydrated, navigate, section, workspaces]);

  return <div data-testid={`legacy-shim-redirect-${section}`} />;
}

export function LegacyWorkspaceIdRedirectShim({
  section,
}: {
  readonly section: "settings" | "sources";
}): React.ReactElement {
  const { wsId } = useParams({ strict: false }) as { wsId?: string };
  const navigate = useNavigate();
  const auth = useAuthSessionStore();
  const { isInitialLoading } = usePlatformSetup();
  const isHydrated = !auth.isHydrating && auth.isAuthenticated && !isInitialLoading;

  useEffect(() => {
    if (!isHydrated) return;
    const target = (wsId ?? "").trim();
    if (!target) {
      void navigate({ to: "/cockpit", replace: true });
      return;
    }
    void navigate({
      to: `/spaces/${encodeURIComponent(target)}/${section}`,
      replace: true,
    });
  }, [isHydrated, navigate, section, wsId]);

  return <div data-testid={`legacy-workspace-shim-redirect-${section}`} />;
}

export function LegacySettingsRedirectShim({
  forcedTab,
}: {
  readonly forcedTab?: "packs" | "models";
}): React.ReactElement {
  const search = useSearch({ strict: false }) as OrciaRouteSearch;
  const navigate = useNavigate();

  useEffect(() => {
    if (!forcedTab && search?.tab === "organization") {
      void navigate({ to: "/organization", replace: true });
      return;
    }
    const nextTab = forcedTab ?? search?.tab;
    void navigate({
      to: "/admin",
      search: nextTab ? { tab: nextTab } : undefined,
      replace: true,
    });
  }, [forcedTab, navigate, search?.tab]);

  return <div data-testid="legacy-settings-shim-redirect" />;
}
