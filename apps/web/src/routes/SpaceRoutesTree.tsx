import { createRoute, useNavigate } from "@tanstack/react-router";
import React, { useEffect } from "react";
import { ModuleWorkspaceView } from "../components/ModuleWorkspaceView";
import { ProcessesHubPage } from "../features/processes/ProcessesHubPage";
import { validateOrciaRouteSearch } from "./searchSchema";
import { Route as rootRoute } from "./__root";
import { SpaceLayoutGuardView } from "./SpaceLayoutGuardView";
import { SpacePacksRouteView } from "./SpacePacksRouteView";

export const spacesWorkspaceLayoutRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/spaces/$workspaceId",
  validateSearch: validateOrciaRouteSearch,
  component: SpaceLayoutGuardView,
});

const spaceIndexRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/",
  component: function SpaceIndexRedirectComponent() {
    const { workspaceId } = spacesWorkspaceLayoutRoute.useParams();
    const navigate = useNavigate();
    useEffect(() => {
      void navigate({
        to: `/spaces/${encodeURIComponent(workspaceId)}/assistant`,
        replace: true,
      });
    }, [navigate, workspaceId]);
    return <div data-testid="space-index-redirect" />;
  },
});

const spaceAssistantRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/assistant",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceAssistantRouteComponent() {
    return <ModuleWorkspaceView moduleKey="inbox" inboxMode="assistant" />;
  },
});

const spaceProcessesRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/processes",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceProcessesRouteComponent() {
    return <ProcessesHubPage />;
  },
});

const spaceReviewsRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/reviews",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceReviewsRouteComponent() {
    return <ModuleWorkspaceView moduleKey="gates" />;
  },
});

const spaceDeliverablesRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/deliverables",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceDeliverablesRouteComponent() {
    const { workspaceId } = spacesWorkspaceLayoutRoute.useParams();
    return (
      <ModuleWorkspaceView
        moduleKey="admin"
        initialWorkspaceId={workspaceId}
        initialTab="DELIVERABLES"
      />
    );
  },
});

const spaceSourcesRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/sources",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceSourcesRouteComponent() {
    const { workspaceId } = spacesWorkspaceLayoutRoute.useParams();
    return (
      <ModuleWorkspaceView
        moduleKey="admin"
        initialWorkspaceId={workspaceId}
        initialTab="SOURCES"
      />
    );
  },
});

const spaceAgentsRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/agents",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceAgentsRouteComponent() {
    return <ModuleWorkspaceView moduleKey="catalog" catalogMode="agents" />;
  },
});

const spaceGlossaryRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/glossary",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceGlossaryRouteComponent() {
    const { workspaceId } = spacesWorkspaceLayoutRoute.useParams();
    return (
      <ModuleWorkspaceView
        moduleKey="admin"
        initialWorkspaceId={workspaceId}
        initialTab="GLOSSARY"
      />
    );
  },
});

const spacePacksRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/packs",
  validateSearch: validateOrciaRouteSearch,
  component: function SpacePacksRouteComponent() {
    const { workspaceId } = spacesWorkspaceLayoutRoute.useParams();
    return <SpacePacksRouteView workspaceId={workspaceId} />;
  },
});

const spaceSettingsRoute = createRoute({
  getParentRoute: () => spacesWorkspaceLayoutRoute,
  path: "/settings",
  validateSearch: validateOrciaRouteSearch,
  component: function SpaceSettingsRouteComponent() {
    const { workspaceId } = spacesWorkspaceLayoutRoute.useParams();
    return (
      <ModuleWorkspaceView
        moduleKey="admin"
        initialWorkspaceId={workspaceId}
        initialTab="MEMBERS"
      />
    );
  },
});

export const spaceRouteBranch = spacesWorkspaceLayoutRoute.addChildren([
  spaceIndexRoute,
  spaceAssistantRoute,
  spaceProcessesRoute,
  spaceReviewsRoute,
  spaceDeliverablesRoute,
  spaceSourcesRoute,
  spaceAgentsRoute,
  spaceGlossaryRoute,
  spacePacksRoute,
  spaceSettingsRoute,
]);
