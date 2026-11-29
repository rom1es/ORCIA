import { createRoute, redirect, useNavigate } from "@tanstack/react-router";
import React, { useEffect } from "react";
import { Route as rootRoute } from "./__root";
import { validateOrciaRouteSearch } from "./searchSchema";

function OntologyLegacyRedirectShim(): React.ReactElement {
  const navigate = useNavigate();

  useEffect(() => {
    void navigate({
      to: "/organization",
      search: { tab: "glossary" },
      replace: true,
    });
  }, [navigate]);

  return <div data-testid="legacy-ontology-shim-redirect" />;
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ontology",
  validateSearch: validateOrciaRouteSearch,
  beforeLoad: () => {
    throw redirect({
      to: "/organization",
      search: { tab: "glossary" },
      replace: true,
    });
  },
  component: OntologyLegacyRedirectShim,
});
