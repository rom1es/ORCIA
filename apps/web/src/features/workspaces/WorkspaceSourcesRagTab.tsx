import type { ControlCenterDatasourceItem, ControlCenterWorkspaceGovItem } from "@orcia/ui";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  createOrciaApiClient,
  type CreateWorkspaceDatasourceRequest,
  type EnterpriseConnectorItemResponse,
  type UpdateWorkspaceDatasourceRequest,
  type WorkspaceDatasourceItemResponse,
} from "@orcia/api-client";
import { useShellNavigation } from "../../components/ShellContainer";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import { useI18n } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { useActiveEmbeddingModelStatus } from "../shared/useActiveEmbeddingModelStatus";
import {
  computeSourcesHeaderStats,
  resolveWorkspaceSourcesAccess,
  type SourcesNatureFilter,
  WorkspaceSourcesFeedbackBanners,
  WorkspaceSourcesIntegratedShell,
} from "./sources/WorkspaceSourcesHeaderAndToolbar";
import { WorkspaceSourcesMasterTable } from "./sources/WorkspaceSourcesMasterTable";
import { WorkspaceSourceAttachModal } from "./sources/WorkspaceSourceAttachModal";
import { mapFallbackWorkspaceDatasources } from "./sources/WorkspaceSourcesFallbackHelper";
import { WorkspaceSourcesColdStartBanner } from "./sources/WorkspaceSourcesColdStartBanner";
import { WorkspaceSourcesRenewReferentForm } from "./sources/WorkspaceSourcesRenewReferentForm";
import { formatProviderDelegationBanner } from "./sources/sourceHealthHelpers";
import type { WorkspaceFeedbackInput } from "./workspaceFeedbackTypes";

export interface WorkspaceSourcesRagTabProps {
  readonly isFr?: boolean;
  readonly activeWorkspace: ControlCenterWorkspaceGovItem;
  readonly initialDatasources?: readonly WorkspaceDatasourceItemResponse[];
  readonly fallbackDatasources?: readonly ControlCenterDatasourceItem[];
  readonly layoutMode?: "embedded" | "integrated";
  readonly headerTitle?: string;
  readonly headerSubtitle?: string;
  readonly headerTestId?: string;
  readonly headerAlertSlot?: React.ReactNode;
  readonly contentTopSlot?: React.ReactNode;
  readonly openHelpSection?: (sectionId: string) => void;
  readonly onSourcesChanged?: (items: readonly WorkspaceDatasourceItemResponse[]) => void;
  readonly onFeedback?: (feedback: WorkspaceFeedbackInput) => void;
}

const EMPTY_FALLBACK_DATASOURCES: readonly ControlCenterDatasourceItem[] = [];
const EMPTY_INITIAL_DATASOURCES: readonly WorkspaceDatasourceItemResponse[] = [];

export function WorkspaceSourcesRagTab({
  activeWorkspace,
  initialDatasources = EMPTY_INITIAL_DATASOURCES,
  fallbackDatasources = EMPTY_FALLBACK_DATASOURCES,
  layoutMode = "embedded",
  headerTitle,
  headerSubtitle,
  headerTestId = "space-sources-header",
  headerAlertSlot,
  contentTopSlot,
  onSourcesChanged,
  onFeedback,
}: WorkspaceSourcesRagTabProps): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const sourcesCopy = dictionary.categoryAControllers.workspaceSources;
  const epic18Copy = dictionary.epic18Sources;
  const openUserSettingsModalAtTab = useAuthSessionStore((s) => s.openUserSettingsModalAtTab);
  const sessionRoles = useAuthSessionStore((s) => s.roles);
  const sessionActiveHat = useAuthSessionStore((s) => s.activeHat);
  const sessionReadOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const { navigateToRoute } = useShellNavigation();
  const { hasActiveEmbeddingModel } = useActiveEmbeddingModelStatus();

  const wsId = activeWorkspace.workspaceId || "";
  const [datasources, setDatasources] = useState<readonly WorkspaceDatasourceItemResponse[]>(() =>
    initialDatasources.length > 0
      ? initialDatasources
      : mapFallbackWorkspaceDatasources(fallbackDatasources, activeWorkspace.name, wsId),
  );
  const onSourcesChangedRef = useRef(onSourcesChanged);
  onSourcesChangedRef.current = onSourcesChanged;
  const onFeedbackRef = useRef(onFeedback);
  onFeedbackRef.current = onFeedback;
  const fallbackRef = useRef(fallbackDatasources);
  fallbackRef.current = fallbackDatasources;
  const prevWsIdRef = useRef(wsId);
  const [connectors, setConnectors] = useState<readonly EnterpriseConnectorItemResponse[]>([]);
  const [isAttachModalOpen, setIsAttachModalOpen] = useState(false);
  const [editingDatasource, setEditingDatasource] = useState<WorkspaceDatasourceItemResponse | null>(null);
  const [renewingDsId, setRenewingDsId] = useState<string | null>(null);
  const [newReferentInput, setNewReferentInput] = useState<string>("");
  const [feedbackBanner, setFeedbackBanner] = useState<string | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [natureFilter, setNatureFilter] = useState<SourcesNatureFilter>("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [isReconciling, setIsReconciling] = useState(false);

  const client = useMemo(() => createOrciaApiClient({ baseUrl: "", locale }), [locale]);
  const { isWorkspaceLead, isReadOnlyObserver } = resolveWorkspaceSourcesAccess({
    accessMode: activeWorkspace.accessMode,
    effectiveRole: (activeWorkspace as { effectiveRole?: string }).effectiveRole,
    sessionRoles,
    sessionActiveHat,
    sessionReadOnlyObserver,
  });

  const showFeedback = (msg: string) => {
    setErrorBanner(null);
    if (onFeedbackRef.current) {
      setFeedbackBanner(null);
      onFeedbackRef.current({ tone: "emerald", message: msg });
    } else {
      setFeedbackBanner(msg);
    }
  };

  const showApiError = useCallback(
    (err: unknown) => {
      const formatted = formatRfc9457ErrorToBanner(err, locale);
      setFeedbackBanner(null);
      if (onFeedbackRef.current) {
        setErrorBanner(null);
        onFeedbackRef.current({ tone: "crimson", message: formatted.fullText });
      } else {
        setErrorBanner(formatted.fullText);
      }
    },
    [locale],
  );

  const loadData = useCallback(async () => {
    if (!wsId) return;
    try {
      const [dsRes, connRes] = await Promise.all([
        client.listWorkspaceDatasources(wsId),
        client.listEnterpriseConnectors(),
      ]);
      setDatasources(dsRes.items);
      setConnectors(connRes.items);
      onSourcesChangedRef.current?.(dsRes.items);
    } catch (err: unknown) {
      showApiError(err);
      if (fallbackRef.current.length > 0) {
        const mapped = mapFallbackWorkspaceDatasources(fallbackRef.current, activeWorkspace.name, wsId);
        setDatasources(mapped);
        onSourcesChangedRef.current?.(mapped);
      }
    }
  }, [wsId, activeWorkspace.name, client, showApiError]);

  useEffect(() => {
    if (prevWsIdRef.current !== wsId) {
      prevWsIdRef.current = wsId;
      setNatureFilter("ALL");
      setSearchQuery("");
      setDatasources(mapFallbackWorkspaceDatasources(fallbackRef.current, activeWorkspace.name, wsId));
    }
    void loadData();
  }, [wsId, activeWorkspace.name, loadData]);

  const toUpdatePayload = (
    payload: CreateWorkspaceDatasourceRequest | UpdateWorkspaceDatasourceRequest,
  ): UpdateWorkspaceDatasourceRequest => {
    const { scheme: _omitScheme, ...rest } = payload as CreateWorkspaceDatasourceRequest;
    void _omitScheme;
    return rest;
  };

  const handleAttachOrUpdate = async (
    payload: CreateWorkspaceDatasourceRequest | UpdateWorkspaceDatasourceRequest,
    isEdit: boolean,
    explicitDatasourceId?: string,
  ) => {
    if (!wsId) return;
    const targetId = explicitDatasourceId ?? editingDatasource?.id;
    try {
      if (isEdit && targetId) {
        await client.updateWorkspaceDatasource(wsId, targetId, toUpdatePayload(payload));
        showFeedback(sourcesCopy.updated);
      } else {
        await client.createWorkspaceDatasource(wsId, payload as CreateWorkspaceDatasourceRequest);
        showFeedback(sourcesCopy.attached);
      }
      setIsAttachModalOpen(false);
      setEditingDatasource(null);
      await loadData();
    } catch (err: unknown) {
      showApiError(err);
      throw err;
    }
  };

  const handleEnsureDatasourceForGitAction = async (
    payload: CreateWorkspaceDatasourceRequest | UpdateWorkspaceDatasourceRequest,
    existingDatasourceId: string | null,
  ): Promise<WorkspaceDatasourceItemResponse | null> => {
    if (!wsId) return null;
    const saved = existingDatasourceId
      ? await client.updateWorkspaceDatasource(wsId, existingDatasourceId, toUpdatePayload(payload))
      : await client.createWorkspaceDatasource(wsId, payload as CreateWorkspaceDatasourceRequest);
    await loadData();
    return saved;
  };

  const handleTriggerSync = async (datasourceId: string) => {
    if (!wsId) return;
    try {
      const res = await client.triggerWorkspaceDatasourceSync(wsId, datasourceId);
      showFeedback(
        sourcesCopy.syncTriggered.replace("{status}", res.datasource.freshness_status ?? ""),
      );
      await loadData();
    } catch (err: unknown) {
      showApiError(err);
    }
  };

  const handleDeleteDatasource = async (datasourceId: string) => {
    if (!wsId) return;
    try {
      await client.deleteWorkspaceDatasource(wsId, datasourceId);
      showFeedback(sourcesCopy.deleted);
      await loadData();
    } catch (err: unknown) {
      showApiError(err);
    }
  };

  const handleToggleGitNexus = async (datasource: WorkspaceDatasourceItemResponse, enabled: boolean) => {
    if (!wsId) return;
    try {
      await client.updateWorkspaceDatasource(wsId, datasource.id, {
        codegraph_enabled: enabled,
      });
      showFeedback(enabled ? sourcesCopy.gitNexusEnabled : sourcesCopy.gitNexusDisabled);
      await loadData();
    } catch (err: unknown) {
      showApiError(err);
    }
  };

  const handleRenewReferent = async (datasourceId: string) => {
    if (!newReferentInput.trim() || !wsId) return;
    try {
      await client.updateWorkspaceDatasource(wsId, datasourceId, {
        referent_user_id: newReferentInput.trim(),
        sync_identity_mode: "TEAM_REFERENT_USER",
      });
      setRenewingDsId(null);
      setNewReferentInput("");
      showFeedback(sourcesCopy.referentRenewed);
      await loadData();
    } catch (err: unknown) {
      showApiError(err);
    }
  };

  const handleReconcileStaleness = async () => {
    if (!wsId) return;
    setIsReconciling(true);
    try {
      const res = await client.reconcileWorkspaceStaleness(wsId);
      showFeedback(
        sourcesCopy.reconciled
          .replace("{evaluated}", String(res.evaluated_count))
          .replace("{stale}", String(res.stale_count)),
      );
      await loadData();
    } catch (err: unknown) {
      showApiError(err);
    } finally {
      setIsReconciling(false);
    }
  };

  const { counts: natureCounts, filteredCount } = useMemo(
    () => computeSourcesHeaderStats(datasources, connectors, epic18Copy, natureFilter, searchQuery),
    [datasources, connectors, epic18Copy, natureFilter, searchQuery],
  );
  const openAttachModal = () => { setEditingDatasource(null); setIsAttachModalOpen(true); };

  const delegationBannerText = useMemo(
    () =>
      formatProviderDelegationBanner(connectors, datasources, {
        genericFallback: sourcesCopy.coldStartBanner,
        withProvidersTemplate: sourcesCopy.coldStartBannerWithProviders,
      }),
    [connectors, datasources, sourcesCopy.coldStartBanner, sourcesCopy.coldStartBannerWithProviders],
  );

  const isIntegrated = layoutMode === "integrated";
  const bodyContent = (
    <>
      <WorkspaceSourcesColdStartBanner
        bannerText={delegationBannerText}
        ctaLabel={sourcesCopy.myAccountCta}
        onOpenMyAccount={() => openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")}
      />

      {contentTopSlot}

      {!onFeedback ? (
        <WorkspaceSourcesFeedbackBanners errorBanner={errorBanner} feedbackBanner={feedbackBanner} />
      ) : null}

      {!isIntegrated ? (
        <strong className="text-sm">{sourcesCopy.sourcesTitle.replace("{name}", activeWorkspace.name)}</strong>
      ) : null}

      {renewingDsId ? (
        <WorkspaceSourcesRenewReferentForm
          datasourceId={renewingDsId}
          value={newReferentInput}
          placeholder={sourcesCopy.newReferentPlaceholder}
          confirmLabel={sourcesCopy.confirmRenewalCta}
          cancelLabel={sourcesCopy.cancelCta}
          onChange={setNewReferentInput}
          onSubmit={() => void handleRenewReferent(renewingDsId)}
          onCancel={() => setRenewingDsId(null)}
        />
      ) : null}

      <WorkspaceSourcesMasterTable
        datasources={datasources}
        connectors={connectors}
        isWorkspaceLead={isWorkspaceLead}
        isReadOnlyObserver={isReadOnlyObserver}
        natureFilter={natureFilter}
        onNatureFilterChange={setNatureFilter}
        searchQuery={searchQuery}
        onSearchQueryChange={setSearchQuery}
        hideInlineControls={isIntegrated}
        onTriggerSync={handleTriggerSync}
        onOpenAttachModal={openAttachModal}
        onEditDatasource={(ds) => { setEditingDatasource(ds); setIsAttachModalOpen(true); }}
        onDeleteDatasource={handleDeleteDatasource}
        onToggleGitNexus={handleToggleGitNexus}
        onRenewReferent={(dsId, curRef) => { setRenewingDsId(dsId); setNewReferentInput(curRef || ""); }}
        onReconcileStaleness={handleReconcileStaleness}
      />

      <WorkspaceSourceAttachModal
        isOpen={isAttachModalOpen}
        editingDatasource={editingDatasource}
        connectors={connectors}
        isWorkspaceLead={isWorkspaceLead}
        hasActiveEmbeddingModel={hasActiveEmbeddingModel}
        onNavigateToAiModels={() => navigateToRoute("/admin?tab=models")}
        onClose={() => { setIsAttachModalOpen(false); setEditingDatasource(null); }}
        onSubmit={handleAttachOrUpdate}
        onEnsureDatasourceForGitAction={handleEnsureDatasourceForGitAction}
        onGenerateSshKey={async (dsId) => {
          const res = await client.generateWorkspaceDatasourceSshKey(wsId, dsId);
          void loadData();
          return res;
        }}
        onProbeGit={(dsId, repositoryUri, targetRef) =>
          client.probeWorkspaceDatasourceGit(wsId, dsId, {
            repository_uri: repositoryUri,
            target_ref: targetRef ?? null,
          })
        }
      />
    </>
  );

  if (isIntegrated) {
    return (
      <WorkspaceSourcesIntegratedShell
        title={headerTitle ?? sourcesCopy.sourcesTitle.replace("{name}", activeWorkspace.name)}
        subtitle={headerSubtitle}
        testId={headerTestId}
        alertSlot={headerAlertSlot}
        copy={epic18Copy}
        natureFilter={natureFilter}
        counts={natureCounts}
        showNatureTabs={datasources.length > 0 || natureFilter !== "ALL"}
        isReadOnlyObserver={isReadOnlyObserver}
        isReconciling={isReconciling}
        searchQuery={searchQuery}
        filteredCount={filteredCount}
        onSearchChange={setSearchQuery}
        onSelectNature={setNatureFilter}
        onReconcileStaleness={() => void handleReconcileStaleness()}
        onOpenAttachModal={openAttachModal}
      >
        {bodyContent}
      </WorkspaceSourcesIntegratedShell>
    );
  }

  return (
    <div data-testid="workspace-detail-sources-content" className="flex flex-col gap-3.5">
      {bodyContent}
    </div>
  );
}
