import type {
  FourZoneDirectionCShellLabels,
  ShellBreadcrumbItem,
  ShellSpaceSummaryItem,
} from "@orcia/ui";
import { resolveDictionaryForFlag } from "../i18n";
import { parseSpaceRouteFromPathname } from "./sessionLastVisitedSpace";

function buildPlatformBreadcrumbItems(params: {
  readonly pathname: string | null | undefined;
  readonly isFr: boolean;
  readonly locale?: "fr" | "en";
  readonly labels: FourZoneDirectionCShellLabels;
}): readonly ShellBreadcrumbItem[] {
  const { pathname, isFr, locale, labels } = params;
  const copy = resolveDictionaryForFlag(isFr, locale).shellBreadcrumbsAndScope.breadcrumbs;
  const platformLabels = labels.contextual?.platformSections;
  const menuEntries = labels.menuEntries;

  if (!pathname || pathname === "/" || pathname.startsWith("/cockpit")) {
    return [{ label: platformLabels?.cockpit ?? menuEntries.cockpit, route: "/cockpit" }];
  }
  if (pathname.startsWith("/organization")) {
    return [
      {
        label: platformLabels?.organization ?? menuEntries.organization ?? copy.organization,
        route: "/organization",
      },
    ];
  }
  if (pathname.startsWith("/activity")) {
    return [
      { label: platformLabels?.finops ?? menuEntries.finops, route: "/finops" },
      { label: copy.activityLog, route: "/activity" },
    ];
  }
  if (pathname.startsWith("/finops")) {
    return [{ label: platformLabels?.finops ?? menuEntries.finops, route: "/finops" }];
  }
  if (pathname.startsWith("/wizards")) {
    return [
      { label: platformLabels?.admin ?? menuEntries.configuration, route: "/admin" },
      { label: copy.guidedWizards, route: "/wizards" },
    ];
  }
  if (
    pathname.startsWith("/admin") ||
    pathname.startsWith("/configuration") ||
    pathname.startsWith("/settings") ||
    pathname.startsWith("/bootstrap")
  ) {
    return [{ label: platformLabels?.admin ?? menuEntries.configuration, route: "/admin" }];
  }
  if (pathname.startsWith("/profile")) {
    return [{ label: copy.profile, route: "/profile" }];
  }
  if (pathname.startsWith("/showcase")) {
    return [
      { label: platformLabels?.help ?? menuEntries.help, route: "/help" },
      { label: copy.showcase, route: "/showcase" },
    ];
  }
  if (pathname.startsWith("/help")) {
    return [{ label: platformLabels?.help ?? menuEntries.help, route: "/help" }];
  }
  if (pathname.startsWith("/processes/runs")) {
    return [{ label: copy.runReview }];
  }
  if (pathname.startsWith("/processes/studio")) {
    return [{ label: copy.studio }];
  }
  if (pathname.startsWith("/processes/vsm")) {
    return [{ label: copy.valueStream }];
  }
  if (pathname.startsWith("/glossary")) {
    return [{ label: platformLabels?.glossary ?? copy.glossary, route: "/glossary" }];
  }
  if (pathname.startsWith("/ontology")) {
    return [{ label: copy.glossary, route: "/ontology" }];
  }
  return [{ label: platformLabels?.cockpit ?? menuEntries.cockpit, route: "/cockpit" }];
}

export function buildShellBreadcrumbItems(params: {
  readonly pathname: string | null | undefined;
  readonly isFr: boolean;
  readonly locale?: "fr" | "en";
  readonly labels?: FourZoneDirectionCShellLabels;
  readonly menuEntries: FourZoneDirectionCShellLabels["menuEntries"];
  readonly activeSpace?: ShellSpaceSummaryItem | null;
  readonly activeTeamLabel?: string | null;
  readonly activeWorkspaceLabel?: string | null;
  readonly canAccessConfiguration?: boolean;
}): readonly ShellBreadcrumbItem[] {
  const { pathname, isFr, locale, labels, menuEntries, activeSpace } = params;
  const effectiveLabels: FourZoneDirectionCShellLabels = labels ?? ({
    menuEntries,
  } as FourZoneDirectionCShellLabels);

  const spaceRoute = parseSpaceRouteFromPathname(pathname);
  if (!spaceRoute) {
    return buildPlatformBreadcrumbItems({
      pathname,
      isFr,
      locale,
      labels: effectiveLabels,
    });
  }

  const items: ShellBreadcrumbItem[] = [];
  if (activeSpace && !activeSpace.isPersonal && activeSpace.billingTeamName?.trim()) {
    items.push({ label: activeSpace.billingTeamName.trim() });
  }
  const spaceDisplayName = activeSpace
    ? activeSpace.isPersonal
      ? (effectiveLabels.contextual?.personalSpaceLabel ?? activeSpace.name)
      : activeSpace.name
    : spaceRoute.workspaceId;
  items.push({
    label: spaceDisplayName,
    route: `/spaces/${encodeURIComponent(spaceRoute.workspaceId)}/assistant`,
  });
  const sectionLabel =
    effectiveLabels.contextual?.spaceSections[spaceRoute.section] ?? spaceRoute.section;
  items.push({ label: sectionLabel });
  return items;
}
