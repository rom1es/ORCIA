import type {
  EightFixedMenuKey,
  PlatformSectionKey,
  ShellBreadcrumbItem,
  ShellContextMode,
  ShellSpaceSummaryItem,
  SpaceSectionKey,
  UiLocalePreference,
  UiModuleKey,
  UiScopeNode,
} from "@orcia/ui";
import { resolveLocaleForFlag } from "../i18n";
import type { TranslationDictionary } from "../i18n/types";
import {
  canAccessConfigurationSettings,
  resolveSessionHatLabel,
  type AuthSessionStoreState,
} from "../stores/authSessionStore";
import type { PlatformSetupContextValue } from "./platformSetupStore";
import { isPersonalSpace } from "./sessionLastVisitedSpace";
import {
  buildShellBreadcrumbItems,
  resolveEightMenuKeyFromModule,
  resolveModuleFromPathname,
  resolvePlatformSectionFromPathname,
  resolveShellContextMode,
  resolveSpaceSectionFromPathname,
} from "./shellPresets";
import {
  buildShellDisabledMenuKeys,
  buildShellNotificationItems,
} from "./shellScopeOptions";

export interface DerivedShellScopeAndBreadcrumbs {
  readonly shellMode: ShellContextMode;
  readonly activePlatformSection: PlatformSectionKey | null;
  readonly activeSpaceSection: SpaceSectionKey | null;
  readonly shellSpaces: readonly ShellSpaceSummaryItem[];
  readonly activeSpace: ShellSpaceSummaryItem | null;
  readonly showConfigurationMenu: boolean;
  readonly safeModuleKey: UiModuleKey;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly selectedScope: UiScopeNode;
  readonly hasAuthenticatedIdentity: boolean;
  readonly effectiveDisplayName: string;
  readonly effectiveEmail: string;
  readonly userHatLabel: string;
  readonly activeWorkspaceName: string;
  readonly breadcrumbItems: readonly ShellBreadcrumbItem[];
  readonly disabledMenuKeys: Partial<Record<EightFixedMenuKey, string>>;
  readonly notificationItems: ReturnType<typeof buildShellNotificationItems>;
}

export function deriveShellScopeAndBreadcrumbs(params: {
  readonly pathname: string | undefined;
  readonly locale: UiLocalePreference;
  readonly auth: Pick<
    AuthSessionStoreState,
    "isAuthenticated" | "roles" | "readOnlyObserver" | "email" | "displayName" | "mustChangePassword"
  >;
  readonly setup: Pick<
    PlatformSetupContextValue,
    | "scopes"
    | "orgUnits"
    | "workspaces"
    | "datasources"
    | "llmTiers"
    | "runs"
    | "platformAdmin"
    | "accostageSummary"
  >;
  readonly activeScopeId: string;
  readonly spacePacksCountByWs: Readonly<Record<string, number | undefined>>;
  readonly spaceSourcesCountByWs?: Readonly<Record<string, number | undefined>>;
  readonly selectedModuleOverride: UiModuleKey | null;
  readonly selectedMenuKeyOverride: EightFixedMenuKey | null;
  readonly dictionary: TranslationDictionary;
  readonly autonomousRuns: Parameters<typeof buildShellNotificationItems>[0]["autonomousRuns"];
  readonly inboxNotifications: Parameters<typeof buildShellNotificationItems>[0]["inboxNotifications"];
  readonly lastClaimEvent: Parameters<typeof buildShellNotificationItems>[0]["lastClaimEvent"];
}): DerivedShellScopeAndBreadcrumbs {
  const {
    pathname,
    locale,
    auth,
    setup,
    activeScopeId,
    spacePacksCountByWs,
    spaceSourcesCountByWs,
    selectedModuleOverride,
    selectedMenuKeyOverride,
    dictionary,
    autonomousRuns,
    inboxNotifications,
    lastClaimEvent,
  } = params;
  const {
    isAuthenticated,
    roles,
    readOnlyObserver,
    email: sessionEmail,
    displayName: sessionDisplayName,
    mustChangePassword,
  } = auth;
  const {
    scopes,
    orgUnits,
    workspaces,
    datasources,
    llmTiers,
    runs,
    platformAdmin,
    accostageSummary,
  } = setup;
  const { adminCreated, hasModels, hasOrgUnits, hasWorkspaces } = accostageSummary;

  const isFr = resolveLocaleForFlag(undefined, locale) === "fr";
  const shellMode = resolveShellContextMode(pathname);
  const activePlatformSection =
    shellMode === "platform" ? resolvePlatformSectionFromPathname(pathname) : null;
  const activeSpaceSection =
    shellMode === "space" ? resolveSpaceSectionFromPathname(pathname) : null;
  const showConfigurationMenu = canAccessConfigurationSettings({ roles, readOnlyObserver });
  const safeModuleKey: UiModuleKey =
    selectedModuleOverride ?? resolveModuleFromPathname(pathname ?? null);
  const activeMenuKey: EightFixedMenuKey | null =
    selectedMenuKeyOverride ??
    resolveEightMenuKeyFromModule(safeModuleKey, pathname ?? null, {
      canAccessConfiguration: showConfigurationMenu,
    });

  const shellSpaces: ShellSpaceSummaryItem[] = workspaces.map((ws) => {
    const matchedTeam = ws.ownerOrgUnitId
      ? orgUnits.find((u) => u.id === ws.ownerOrgUnitId)?.name
      : undefined;
    const pendingReviewsCount = runs.filter(
      (r) => r.workspaceId === ws.workspaceId && r.status === "AWAITING_HUMAN_GATE",
    ).length;
    const liveSourcesCount = spaceSourcesCountByWs?.[ws.workspaceId];
    const connectedSourcesCount =
      liveSourcesCount !== undefined
        ? liveSourcesCount
        : ws.datasourcesCount !== undefined
          ? ws.datasourcesCount
          : datasources.filter((d) => d.workspaceName === ws.name).length;
    return {
      workspaceId: ws.workspaceId,
      slug: ws.slug,
      name: ws.name,
      isPersonal: isPersonalSpace(ws),
      billingTeamName: ws.ownerOrgUnitName ?? matchedTeam,
      pendingReviewsCount,
      connectedSourcesCount,
      activePacksCount: spacePacksCountByWs[ws.workspaceId],
    };
  });

  const activeSpace =
    activeScopeId.trim().length > 0
      ? shellSpaces.find(
          (sp) => sp.workspaceId === activeScopeId || sp.slug === activeScopeId,
        ) ?? null
      : null;

  const selectedScope: UiScopeNode = activeSpace
    ? {
        id: activeSpace.workspaceId,
        level: "WORKSPACE",
        name: activeSpace.name,
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
      }
    : scopes.find((s) => s.id === activeScopeId) ?? {
        id: "",
        level: "GLOBAL",
        name: dictionary.shellChrome.brandName,
        accessMode: "CONTRIBUTOR_ACTION_REQUIRED",
      };

  const hasAuthenticatedIdentity =
    isAuthenticated &&
    (platformAdmin !== null || Boolean(sessionDisplayName?.trim() || sessionEmail?.trim()));
  const effectiveDisplayName = hasAuthenticatedIdentity
    ? (sessionDisplayName ?? platformAdmin?.displayName ?? "")
    : "";
  const effectiveEmail = hasAuthenticatedIdentity
    ? (sessionEmail ?? platformAdmin?.email ?? "")
    : "";
  const userHatLabel = hasAuthenticatedIdentity
    ? resolveSessionHatLabel({ roles, readOnlyObserver }, locale)
    : "";

  const breadcrumbItems = buildShellBreadcrumbItems({
    pathname,
    isFr,
    locale,
    labels: dictionary.fourZoneShell,
    menuEntries: dictionary.fourZoneShell.menuEntries,
    activeSpace,
    canAccessConfiguration: showConfigurationMenu,
  });

  const activeWorkspaceName =
    activeSpace?.name ?? dictionary.shellChrome.brandName;

  const disabledMenuKeys = buildShellDisabledMenuKeys({
    isFr,
    adminCreated,
    day0AdminMissingReason: dictionary.firstBootAdminModal.day0DisabledAdminMissingReason,
    llmTiers,
    workspaces,
    hasModels,
    hasWorkspaces,
  });

  const notificationItems = buildShellNotificationItems({
    isFr,
    locale,
    platformAdmin,
    orgUnits,
    workspaces,
    llmTiers,
    hasModels,
    hasOrgUnits,
    hasWorkspaces,
    runs,
    autonomousRuns,
    inboxNotifications,
    lastClaimEvent,
    mustChangePassword,
    activeScopeId,
    readOnlyObserver,
    sseLatencyMs: lastClaimEvent?.dispatchLatencyMs,
  });

  return {
    shellMode,
    activePlatformSection,
    activeSpaceSection,
    shellSpaces,
    activeSpace,
    showConfigurationMenu,
    safeModuleKey,
    activeMenuKey,
    selectedScope,
    hasAuthenticatedIdentity,
    effectiveDisplayName,
    effectiveEmail,
    userHatLabel,
    activeWorkspaceName,
    breadcrumbItems,
    disabledMenuKeys,
    notificationItems,
  };
}
