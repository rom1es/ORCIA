import {
  createRootRouteWithContext,
  Outlet,
  useLocation,
  useRouter,
} from "@tanstack/react-router";
import React from "react";
import { OrciaNavigationProvider } from "../components/navigationAdapter";
import { ShellContainer } from "../components/ShellContainer";
import { I18nProvider } from "../i18n";
import { type OrciaRouterContext, validateOrciaRouteSearch } from "./searchSchema";

export const LEGACY_PADDED_ROUTE_ALLOWLIST = [
  "/login",
  "/bootstrap",
  "/showcase",
  "/wizards",
] as const;

export function isIntegratedLayoutRoute(pathname: string): boolean {
  const normalized = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
  return !LEGACY_PADDED_ROUTE_ALLOWLIST.some(
    (prefix) => normalized === prefix || normalized.startsWith(`${prefix}/`),
  );
}

function RootLayoutComponent() {
  const location = useLocation();
  const router = useRouter();
  const integratedLayout = isIntegratedLayoutRoute(location.pathname);

  return (
    <I18nProvider initialLocale="fr">
      <OrciaNavigationProvider
        adapter={{
          pathname: location.pathname,
          navigateTo: (href: string) => {
            void router.navigate({ href });
          },
        }}
      >
        <ShellContainer integratedLayout={integratedLayout}>
          <Outlet />
        </ShellContainer>
      </OrciaNavigationProvider>
    </I18nProvider>
  );
}

export const Route = createRootRouteWithContext<OrciaRouterContext>()({
  validateSearch: validateOrciaRouteSearch,
  component: RootLayoutComponent,
});
