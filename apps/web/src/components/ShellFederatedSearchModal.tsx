import { createOrciaApiClient } from "@orcia/api-client";
import {
  TopHeaderSearchCommand,
  type ControlCenterWorkspaceGovItem,
  type TopHeaderSearchCommandLabels,
  type TopSearchFamilyKey,
  type TopSearchHitItem,
  type TopSearchScopeMode,
  type UiCatalogExplorerItemView,
  type UiOntologyConceptView,
} from "@orcia/ui";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { useI18n } from "../i18n";
import { resolveLocalizedClientError } from "../lib/formatRfc9457ErrorToBanner";
import { buildShellSpeed1Hits } from "./buildShellSpeed1Hits";
import { resolveEffectiveWorkspaceId } from "./shellScopeOptions";

export interface ShellFederatedSearchModalProps {
  readonly isOpen: boolean;
  readonly isFr: boolean;
  readonly pathname: string | undefined;
  readonly activeScopeId: string;
  readonly isPlatformAdmin?: boolean;
  readonly primaryWorkflowKey?: string;
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly catalogItems: readonly UiCatalogExplorerItemView[];
  readonly ontologyConcepts: readonly UiOntologyConceptView[];
  readonly labels: TopHeaderSearchCommandLabels;
  readonly onSelectDeepLink: (deepLinkUri: string) => void;
  readonly onAskAssistant: (query: string) => void;
  readonly onClose: () => void;
}

function mapBackendSearchFamily(rawFamily: string): TopSearchFamilyKey {
  if (rawFamily === "AGENTS_SKILLS") return "AGENTS_TOOLS";
  if (rawFamily === "GLOSSARY_RULES") return "ONTOLOGY_GLOSSARY";
  if (
    rawFamily === "FOLDERS_DISCUSSIONS" ||
    rawFamily === "PROCESSES_EXECUTIONS" ||
    rawFamily === "AGENTS_TOOLS" ||
    rawFamily === "DELIVERABLES_ARTIFACTS" ||
    rawFamily === "SOURCES_SNIPPETS" ||
    rawFamily === "ONTOLOGY_GLOSSARY" ||
    rawFamily === "HELP_ACTIONS"
  ) {
    return rawFamily;
  }
  return "SOURCES_SNIPPETS";
}

export function ShellFederatedSearchModal({
  isOpen,
  pathname,
  activeScopeId,
  isPlatformAdmin = false,
  primaryWorkflowKey,
  workspaces,
  catalogItems,
  ontologyConcepts,
  labels,
  onSelectDeepLink,
  onAskAssistant,
  onClose,
}: ShellFederatedSearchModalProps): React.ReactElement | null {
  const { locale, dictionary } = useI18n();
  const [query, setQuery] = useState<string>("");
  const [speed2Hits, setSpeed2Hits] = useState<readonly TopSearchHitItem[]>([]);
  const [speed2Loading, setSpeed2Loading] = useState<boolean>(false);
  const [speed2Executed, setSpeed2Executed] = useState<boolean>(false);
  const [speed2Error, setSpeed2Error] = useState<string | null>(null);
  const requestSeqRef = useRef<number>(0);

  useEffect(() => {
    if (!isOpen) {
      requestSeqRef.current += 1;
      setQuery("");
      setSpeed2Hits([]);
      setSpeed2Loading(false);
      setSpeed2Executed(false);
      setSpeed2Error(null);
    }
  }, [isOpen]);

  const activeWsId = activeScopeId.trim()
    ? resolveEffectiveWorkspaceId(activeScopeId, workspaces) || activeScopeId.trim()
    : null;

  const speed1Hits = useMemo(
    () =>
      buildShellSpeed1Hits({
        query,
        activeWsId,
        isPlatformAdmin,
        primaryWorkflowKey,
        workspaces,
        catalogItems,
        ontologyConcepts,
        labels,
        menuEntries: dictionary.fourZoneShell.menuEntries,
        organizationMenuLabel: dictionary.fourZoneShell.organizationMenuLabel,
        activityMenuLabel: dictionary.fourZoneShell.activityMenuLabel,
        quickJumps: dictionary.shellSearchQuickJumps,
      }),
    [
      query,
      activeWsId,
      isPlatformAdmin,
      primaryWorkflowKey,
      workspaces,
      catalogItems,
      ontologyConcepts,
      labels,
      dictionary.fourZoneShell.menuEntries,
      dictionary.fourZoneShell.organizationMenuLabel,
      dictionary.fourZoneShell.activityMenuLabel,
      dictionary.shellSearchQuickJumps,
    ],
  );

  if (!isOpen) {
    return null;
  }

  const runFederatedSpeed2Search = (
    requestedQuery: string,
    requestedScope: TopSearchScopeMode = "ALL_WORKSPACES",
  ): void => {
    const trimmed = requestedQuery.trim();
    requestSeqRef.current += 1;
    const reqId = requestSeqRef.current;
    if (!trimmed) {
      setSpeed2Hits([]);
      setSpeed2Loading(false);
      setSpeed2Executed(false);
      setSpeed2Error(null);
      return;
    }
    setSpeed2Loading(true);
    setSpeed2Executed(false);
    setSpeed2Error(null);
    const resolvedWsId = resolveEffectiveWorkspaceId(activeScopeId, workspaces) || null;
    const effectiveScope: TopSearchScopeMode =
      resolvedWsId === null && requestedScope === "WORKSPACE" ? "ALL_WORKSPACES" : requestedScope;
    const client = createOrciaApiClient({ baseUrl: "" });
    void client
      .searchFederated(
        trimmed,
        effectiveScope,
        resolvedWsId,
        pathname ?? "/cockpit",
        true,
        locale,
      )
      .then((res) => {
        if (reqId !== requestSeqRef.current) return;
        setSpeed2Loading(false);
        setSpeed2Executed(Boolean(res.speed2_executed ?? true));
        const mapped = (res.hits ?? []).map(
          (hit): TopSearchHitItem => ({
            itemId: hit.item_id,
            family: mapBackendSearchFamily(String(hit.family ?? "")),
            title: hit.title,
            snippet: hit.snippet,
            workspaceId: hit.workspace_id,
            screenRoute: hit.screen_route,
            deepLinkUri: hit.deep_link_uri,
            speedTier: 2,
            lockedTop: false,
            score: Number(hit.score ?? 0.85),
            badge: hit.badge ?? labels.semanticCloseMatchBadge,
            highlightDurationMs: Number(hit.highlight_duration_ms ?? 2000),
            opensContextualHelpColumn: Boolean(hit.opens_contextual_help_column),
          }),
        );
        setSpeed2Hits(mapped);
      })
      .catch((err: unknown) => {
        if (reqId !== requestSeqRef.current) return;
        setSpeed2Loading(false);
        setSpeed2Executed(false);
        setSpeed2Hits([]);
        const detail = err instanceof Error ? err.message : String(err);
        setSpeed2Error(
          resolveLocalizedClientError("ERR_CLIENT_FEDERATED_SEARCH", locale, { detail }),
        );
      });
  };

  return (
    <div data-testid="cmdk-modal-backdrop" className="contents">
      <TopHeaderSearchCommand
        labels={labels}
        rgaaLabels={dictionary.rgaaModal}
        initialScope={activeWsId ? "WORKSPACE" : "ALL_WORKSPACES"}
        speed1Hits={speed1Hits}
        speed2Hits={speed2Hits}
        speed2Loading={speed2Loading}
        speed2Executed={speed2Executed}
        speed2Error={speed2Error}
        onQueryChange={(nextQuery) => {
          setQuery(nextQuery);
          if (!nextQuery.trim()) {
            requestSeqRef.current += 1;
            setSpeed2Hits([]);
            setSpeed2Loading(false);
            setSpeed2Executed(false);
            setSpeed2Error(null);
          }
        }}
        onTriggerSpeed2Now={(nextQuery, scope) => runFederatedSpeed2Search(nextQuery, scope)}
        onSelectDeepLink={(payload) => onSelectDeepLink(payload.deepLinkUri)}
        onAskAssistant={(nextQuery) => onAskAssistant(nextQuery)}
        onClose={onClose}
      />
    </div>
  );
}
