import { createRoute } from "@tanstack/react-router";
import React from "react";
import { OntologyFeaturePanel } from "../features/ontology";
import { Route as rootRoute } from "./__root";
import { validateOrciaRouteSearch } from "./searchSchema";

export function PlatformGlossaryPageView(): React.ReactElement {
  return (
    <div
      data-testid="organization-glossary-tab-panel"
      className="flex h-full min-h-0 flex-1 flex-col"
    >
      <OntologyFeaturePanel embeddedInOrganization />
    </div>
  );
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/glossary",
  validateSearch: validateOrciaRouteSearch,
  component: PlatformGlossaryPageView,
});
