import type {
  ControlCenterWorkspaceGovItem,
  TopHeaderSearchCommandLabels,
  TopSearchFamilyKey,
  TopSearchHitItem,
  UiCatalogExplorerItemView,
  UiOntologyConceptView,
} from "@orcia/ui";
import type { TranslationDictionary } from "../i18n/types";

export interface BuildShellSpeed1HitsParams {
  readonly query: string;
  readonly activeWsId: string | null;
  readonly isPlatformAdmin: boolean;
  readonly primaryWorkflowKey?: string;
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly catalogItems: readonly UiCatalogExplorerItemView[];
  readonly ontologyConcepts: readonly UiOntologyConceptView[];
  readonly labels: TopHeaderSearchCommandLabels;
  readonly menuEntries: TranslationDictionary["fourZoneShell"]["menuEntries"];
  readonly organizationMenuLabel?: string;
  readonly activityMenuLabel?: string;
  readonly quickJumps: TranslationDictionary["shellSearchQuickJumps"];
}

function normalizeSearchText(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function classifyCatalogFamily(item: UiCatalogExplorerItemView): TopSearchFamilyKey {
  if (item.resourceType === "workflow") return "PROCESSES_EXECUTIONS";
  if (item.resourceType === "agent" || item.resourceType === "skill") return "AGENTS_TOOLS";
  const probe = `${item.uri} ${item.title}`.toLowerCase();
  if (probe.includes("workflow") || probe.includes("process")) {
    return "PROCESSES_EXECUTIONS";
  }
  return "AGENTS_TOOLS";
}

function buildSpeed1Hit(
  itemId: string,
  family: TopSearchFamilyKey,
  title: string,
  snippet: string,
  workspaceId: string,
  deepLinkUri: string,
  score: number,
): TopSearchHitItem {
  return {
    itemId,
    family,
    title,
    snippet,
    workspaceId,
    screenRoute: deepLinkUri,
    deepLinkUri,
    speedTier: 1,
    lockedTop: true,
    score,
    badge: null,
    highlightDurationMs: 2000,
    opensContextualHelpColumn: false,
  };
}

export function buildShellSpeed1Hits({
  query,
  activeWsId,
  isPlatformAdmin,
  primaryWorkflowKey,
  workspaces,
  catalogItems,
  ontologyConcepts,
  labels,
  menuEntries,
  organizationMenuLabel,
  activityMenuLabel,
  quickJumps,
}: BuildShellSpeed1HitsParams): readonly TopSearchHitItem[] {
  const organizationLabel = menuEntries.organization ?? organizationMenuLabel ?? "";
  const targetWsId = activeWsId ?? workspaces[0]?.workspaceId ?? "";
  const targetWsName =
    workspaces.find((ws) => ws.workspaceId === targetWsId)?.name ?? targetWsId;
  const catalogDeepLink = targetWsId
    ? `/spaces/${encodeURIComponent(targetWsId)}/agents`
    : "/cockpit";
  const processesDeepLink = targetWsId
    ? `/spaces/${encodeURIComponent(targetWsId)}/processes`
    : "/cockpit";
  const glossaryDeepLink = targetWsId
    ? `/spaces/${encodeURIComponent(targetWsId)}/glossary`
    : "/organization?tab=glossary";
  const studioDeepLink = primaryWorkflowKey
    ? targetWsId
      ? `/processes/studio/${encodeURIComponent(primaryWorkflowKey)}?workspaceId=${encodeURIComponent(targetWsId)}`
      : `/processes/studio/${encodeURIComponent(primaryWorkflowKey)}`
    : processesDeepLink;

  const hits: TopSearchHitItem[] = [
    ...workspaces.map((ws) =>
      buildSpeed1Hit(
        ws.workspaceId,
        "FOLDERS_DISCUSSIONS",
        ws.name,
        quickJumps.workspaceAssistantSubtitleTemplate.replace("{phase}", ws.lifecyclePhase),
        ws.workspaceId,
        `/spaces/${encodeURIComponent(ws.workspaceId)}/assistant`,
        0.99,
      ),
    ),
    buildSpeed1Hit(
      "plat-cockpit",
      "HELP_ACTIONS",
      menuEntries.cockpit,
      quickJumps.cockpitSubtitle,
      "",
      "/cockpit",
      0.98,
    ),
    ...(organizationLabel
      ? [
          buildSpeed1Hit(
            "plat-organization",
            "HELP_ACTIONS",
            organizationLabel,
            quickJumps.organizationSubtitle,
            "",
            "/organization",
            0.975,
          ),
        ]
      : []),
    buildSpeed1Hit(
      "plat-glossary",
      "ONTOLOGY_GLOSSARY",
      quickJumps.glossaryLabel,
      quickJumps.glossarySubtitle,
      "",
      "/organization?tab=glossary",
      0.972,
    ),
    buildSpeed1Hit(
      "plat-finops",
      "HELP_ACTIONS",
      menuEntries.finops,
      quickJumps.finopsSubtitle,
      "",
      "/finops",
      0.97,
    ),
    ...(isPlatformAdmin
      ? [
          buildSpeed1Hit(
            "plat-admin",
            "HELP_ACTIONS",
            menuEntries.configuration,
            quickJumps.adminSubtitle,
            "",
            "/admin",
            0.968,
          ),
        ]
      : []),
    buildSpeed1Hit(
      "plat-help",
      "HELP_ACTIONS",
      menuEntries.help,
      quickJumps.helpSubtitle,
      "",
      "/help",
      0.965,
    ),
    ...(activityMenuLabel
      ? [
          buildSpeed1Hit(
            "plat-activity",
            "HELP_ACTIONS",
            activityMenuLabel,
            quickJumps.activitySubtitle,
            "",
            "/activity",
            0.963,
          ),
        ]
      : []),
    buildSpeed1Hit(
      "studio-shortcut",
      "PROCESSES_EXECUTIONS",
      quickJumps.processStudioLabel,
      quickJumps.processStudioSubtitle,
      targetWsId,
      studioDeepLink,
      0.96,
    ),
    ...(targetWsId
      ? [
          buildSpeed1Hit(
            `space-agents-${targetWsId}`,
            "AGENTS_TOOLS",
            quickJumps.spaceAgentsLabel,
            quickJumps.spaceAgentsSubtitleTemplate.replace("{space}", targetWsName),
            targetWsId,
            catalogDeepLink,
            0.955,
          ),
          buildSpeed1Hit(
            `space-processes-${targetWsId}`,
            "PROCESSES_EXECUTIONS",
            quickJumps.spaceProcessesLabel,
            quickJumps.spaceProcessesSubtitleTemplate.replace("{space}", targetWsName),
            targetWsId,
            processesDeepLink,
            0.954,
          ),
        ]
      : []),
    ...catalogItems.map((cat) => {
      const family = classifyCatalogFamily(cat);
      return buildSpeed1Hit(
        cat.resourceId,
        family,
        cat.title,
        cat.uri,
        targetWsId,
        family === "PROCESSES_EXECUTIONS" ? processesDeepLink : catalogDeepLink,
        0.95,
      );
    }),
    ...ontologyConcepts.map((c) =>
      buildSpeed1Hit(
        c.conceptKey,
        "ONTOLOGY_GLOSSARY",
        c.canonicalTerm,
        c.definitionText,
        targetWsId,
        glossaryDeepLink,
        0.92,
      ),
    ),
  ];

  const normalizedQuery = normalizeSearchText(query);
  if (!normalizedQuery) {
    return hits;
  }

  return hits.filter((hit) => {
    const haystack = normalizeSearchText(
      `${hit.title} ${hit.snippet} ${hit.deepLinkUri} ${labels.familyLabels[hit.family]}`,
    );
    return haystack.includes(normalizedQuery);
  });
}
