import { QueryClient } from "@tanstack/react-query";
import { createRoute, createRouter, redirect, type RouterHistory } from "@tanstack/react-router";
import React from "react";
import { ProcessRunFocusReviewPage } from "./features/processes/execution/ProcessRunFocusReviewPage";
import { renderGuardedProcessDeepLink } from "./features/processes/ProcessDeepLinkGuardView";
import { WorkflowFiveBlocksCanvas } from "./features/processes/studio/WorkflowFiveBlocksCanvas";
import { ValueStreamMapView } from "./features/processes/vsm/ValueStreamMapView";
import { Route as rootRoute } from "./routes/__root";
import { Route as activityRoute } from "./routes/activity";
import { Route as bootstrapRoute } from "./routes/bootstrap";
import { Route as cockpitRoute } from "./routes/cockpit";
import { Route as finopsRoute } from "./routes/finops";
import { Route as helpRoute } from "./routes/help";
import { Route as indexRoute } from "./routes/index";
import {
  FlatSpaceRedirectShim,
  LegacySettingsRedirectShim,
  LegacyWorkspaceIdRedirectShim,
} from "./routes/LegacyFlatRouteShims";
import { Route as loginRoute } from "./routes/login";
import { Route as ontologyRoute } from "./routes/ontology";
import { Route as organizationRoute } from "./routes/organization";
import { Route as profileRoute } from "./routes/profile";
import { validateOrciaRouteSearch } from "./routes/searchSchema";
import {
  SettingsHubView,
  type SettingsSectionTab,
  VALID_SETTINGS_TABS,
} from "./routes/settings";
import { Route as showcaseRoute } from "./routes/showcase";
import { spaceRouteBranch } from "./routes/SpaceRoutesTree";
import { Route as wizardsRoute } from "./routes/wizards";

const adminRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/admin",
  validateSearch: validateOrciaRouteSearch,
  component: function AdminRouteComponent() {
    const search = adminRoute.useSearch();
    const initialTab: SettingsSectionTab | undefined =
      search.tab && VALID_SETTINGS_TABS.includes(search.tab)
        ? (search.tab as SettingsSectionTab)
        : undefined;
    return <SettingsHubView initialTab={initialTab} requestedTab={search.tab} />;
  },
});

const processesVsmRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/processes/vsm/$vsmId",
  validateSearch: validateOrciaRouteSearch,
  component: function ProcessesVsmRouteComponent() {
    const { vsmId } = processesVsmRoute.useParams();
    const { workspaceId } = processesVsmRoute.useSearch();
    return renderGuardedProcessDeepLink({
      kind: "vsm",
      resourceId: vsmId,
      searchWorkspaceId: workspaceId,
      renderGranted: (wsId) => <ValueStreamMapView vsmId={vsmId} resolvedWorkspaceId={wsId} />,
    });
  },
});

const processesStudioRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/processes/studio/$workflowId",
  validateSearch: validateOrciaRouteSearch,
  component: function ProcessesStudioRouteComponent() {
    const { workflowId } = processesStudioRoute.useParams();
    const { workspaceId } = processesStudioRoute.useSearch();
    return renderGuardedProcessDeepLink({
      kind: "studio",
      resourceId: workflowId,
      searchWorkspaceId: workspaceId,
      renderGranted: (wsId) => <WorkflowFiveBlocksCanvas workflowId={workflowId} resolvedWorkspaceId={wsId} />,
    });
  },
});

const processesRunFocusRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/processes/runs/$runId",
  validateSearch: validateOrciaRouteSearch,
  component: function ProcessesRunFocusRouteComponent() {
    const { runId } = processesRunFocusRoute.useParams();
    const { workspaceId } = processesRunFocusRoute.useSearch();
    return renderGuardedProcessDeepLink({
      kind: "run",
      resourceId: runId,
      searchWorkspaceId: workspaceId,
      renderGranted: (wsId) => <ProcessRunFocusReviewPage runId={runId} resolvedWorkspaceId={wsId} />,
    });
  },
});

const assistantShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/assistant",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="assistant" />,
});

const inboxShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/inbox",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="reviews" />,
});

const processesShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/processes",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="processes" />,
});

const agentsShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/agents",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="agents" />,
});

const catalogShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/catalog",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="packs" />,
});

const gatesShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/gates",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="reviews" />,
});

const workspacesShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/workspaces",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="settings" />,
});

const spacesShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/spaces",
  validateSearch: validateOrciaRouteSearch,
  component: () => <FlatSpaceRedirectShim section="settings" />,
});

const workspaceDetailShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/workspaces/$wsId",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: ({ params }) => {
    throw redirect({
      to: "/spaces/$workspaceId/settings",
      params: { workspaceId: params.wsId },
      replace: true,
    });
  },
  component: () => <LegacyWorkspaceIdRedirectShim section="settings" />,
});

const workspaceSourcesShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/workspaces/$wsId/sources",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: ({ params }) => {
    throw redirect({
      to: "/spaces/$workspaceId/sources",
      params: { workspaceId: params.wsId },
      replace: true,
    });
  },
  component: () => <LegacyWorkspaceIdRedirectShim section="sources" />,
});

const settingsShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/settings",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: ({ search }) => {
    if (search.tab === "organization") {
      throw redirect({ to: "/organization", replace: true });
    }
    throw redirect({
      to: "/admin",
      search: search.tab ? { tab: search.tab } : undefined,
      replace: true,
    });
  },
  component: () => <LegacySettingsRedirectShim />,
});

const settingsPacksShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/settings/packs",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: () => {
    throw redirect({ to: "/admin", search: { tab: "packs" }, replace: true });
  },
  component: () => <LegacySettingsRedirectShim forcedTab="packs" />,
});

const settingsAiModelsShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/settings/ai-models",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: () => {
    throw redirect({ to: "/admin", search: { tab: "models" }, replace: true });
  },
  component: () => <LegacySettingsRedirectShim forcedTab="models" />,
});

const configurationShimRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/configuration",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: ({ search }) => {
    if (search.tab === "organization") {
      throw redirect({ to: "/organization", replace: true });
    }
    throw redirect({
      to: "/admin",
      search: search.tab ? { tab: search.tab } : undefined,
      replace: true,
    });
  },
  component: () => <LegacySettingsRedirectShim />,
});

export const routeTree = rootRoute.addChildren([
  indexRoute,
  loginRoute,
  cockpitRoute,
  organizationRoute,
  finopsRoute,
  adminRoute,
  helpRoute,
  profileRoute,
  activityRoute,
  bootstrapRoute,
  showcaseRoute,
  wizardsRoute,
  ontologyRoute,
  processesVsmRoute,
  processesStudioRoute,
  processesRunFocusRoute,
  spaceRouteBranch,
  assistantShimRoute,
  inboxShimRoute,
  processesShimRoute,
  agentsShimRoute,
  catalogShimRoute,
  gatesShimRoute,
  workspacesShimRoute,
  spacesShimRoute,
  workspaceDetailShimRoute,
  workspaceSourcesShimRoute,
  settingsShimRoute,
  settingsPacksShimRoute,
  settingsAiModelsShimRoute,
  configurationShimRoute,
]);

export function createOrciaQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: false,
      },
    },
  });
}

export function createOrciaRouter(options?: {
  queryClient?: QueryClient;
  history?: RouterHistory;
}) {
  const queryClient = options?.queryClient ?? createOrciaQueryClient();
  return createRouter({
    routeTree,
    context: { queryClient },
    defaultPreload: "intent",
    history: options?.history,
  });
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof createOrciaRouter>;
  }
}
