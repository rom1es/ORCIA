import { QueryClient } from "@tanstack/react-query";
import { createRoute, createRouter, type RouterHistory } from "@tanstack/react-router";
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
import { Route as glossaryRoute } from "./routes/glossary";
import { Route as helpRoute } from "./routes/help";
import { Route as indexRoute } from "./routes/index";
import { Route as loginRoute } from "./routes/login";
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

export const routeTree = rootRoute.addChildren([
  indexRoute,
  loginRoute,
  cockpitRoute,
  organizationRoute,
  glossaryRoute,
  finopsRoute,
  adminRoute,
  helpRoute,
  profileRoute,
  activityRoute,
  bootstrapRoute,
  showcaseRoute,
  wizardsRoute,
  processesVsmRoute,
  processesStudioRoute,
  processesRunFocusRoute,
  spaceRouteBranch,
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
