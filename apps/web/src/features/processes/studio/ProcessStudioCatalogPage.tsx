import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaIcon,
  OrciaInput,
  OrciaIntegratedPageHeader,
  OrciaSelect,
  OrciaSpinner,
  OrciaTabStrip,
  StatusBadge,
  type OrciaTabStripItem,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { CreateProcessFormDialog } from "../../../components/CreateProcessFormDialog";
import { useOptionalPlatformSetup } from "../../../components/platformSetupStore";
import { useShellNavigation } from "../../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../../components/shellScopeOptions";
import { formatI18nTemplate, useI18n } from "../../../i18n";
import { useAuthSessionStore } from "../../../stores/authSessionStore";
import { SpaceNoActivePacksEmptyState } from "../../spaces/SpaceNoActivePacksEmptyState";
import { buildProcessRouteWithWorkspace } from "../../spaces/spacePackScopeHelpers";
import {
  savePersistedWorkflowV2,
  type WorkflowDefinitionV2Item,
} from "../processStudioV2Data";
import { useProcessesHubData } from "../useProcessesHubData";

type StudioCatalogTabKey = "published" | "drafts" | "disabled";

export interface ProcessStudioCatalogPageProps {
  readonly workspaceId?: string;
}

function getStatusTone(status: WorkflowDefinitionV2Item["status"]) {
  if (status === "published") return "emerald" as const;
  if (status === "archived") return "neutral" as const;
  return "amber" as const;
}

export function ProcessStudioCatalogPage({
  workspaceId,
}: ProcessStudioCatalogPageProps): React.ReactElement {
  const { isFr, dictionary } = useI18n();
  const { activeScopeId, navigateToRoute, openHelpSection } = useShellNavigation();
  const setupCtx = useOptionalPlatformSetup();
  const authEmail = useAuthSessionStore((s) => s.email);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const effectiveWorkspaceId =
    workspaceId ||
    resolveEffectiveWorkspaceId(activeScopeId, setupCtx?.workspaces ?? [], authEmail);

  const labels = dictionary.processStudio2d.catalog;
  const [activeTab, setActiveTab] = useState<StudioCatalogTabKey>("published");
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [isCreateOpen, setIsCreateOpen] = useState(false);

  const {
    workflows,
    setWorkflows,
    isLoadingPendingRuns,
    hubErrorBanner,
    spacePacks,
  } = useProcessesHubData({
    activeScopeId: effectiveWorkspaceId || activeScopeId,
    activeWorkspaceId: effectiveWorkspaceId,
    navigateToRoute,
  });

  const publishedWorkflows = useMemo(
    () => workflows.filter((wf) => wf.status === "published"),
    [workflows],
  );
  const draftWorkflows = useMemo(
    () => workflows.filter((wf) => wf.status === "draft"),
    [workflows],
  );
  const disabledWorkflows = useMemo(
    () => workflows.filter((wf) => wf.status === "archived"),
    [workflows],
  );

  const categories = useMemo(() => {
    const unique = new Set<string>();
    for (const wf of workflows) {
      if (wf.pack_id) unique.add(wf.pack_id);
    }
    return Array.from(unique).sort((a, b) => a.localeCompare(b));
  }, [workflows]);
  const effectiveCategoryFilter =
    categoryFilter !== "all" && categories.includes(categoryFilter) ? categoryFilter : "all";

  const tabWorkflows = useMemo(() => {
    if (activeTab === "published") return publishedWorkflows;
    if (activeTab === "drafts") return draftWorkflows;
    return disabledWorkflows;
  }, [activeTab, publishedWorkflows, draftWorkflows, disabledWorkflows]);

  const filteredWorkflows = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    return tabWorkflows.filter((wf) => {
      if (effectiveCategoryFilter !== "all" && wf.pack_id !== effectiveCategoryFilter) {
        return false;
      }
      if (!query) return true;
      return (
        wf.title.toLowerCase().includes(query) ||
        wf.slug.toLowerCase().includes(query) ||
        wf.pack_id.toLowerCase().includes(query) ||
        wf.version.toLowerCase().includes(query)
      );
    });
  }, [tabWorkflows, effectiveCategoryFilter, searchQuery]);

  const tabs: readonly OrciaTabStripItem<StudioCatalogTabKey>[] = [
    {
      key: "published",
      label: labels.tabPublished,
      icon: "processes",
      count: publishedWorkflows.length,
      testId: "process-studio-catalog-tab-published",
    },
    {
      key: "drafts",
      label: labels.tabDrafts,
      icon: "document",
      count: draftWorkflows.length,
      testId: "process-studio-catalog-tab-drafts",
    },
    {
      key: "disabled",
      label: labels.tabDisabled,
      icon: "eyeOff",
      count: disabledWorkflows.length,
      testId: "process-studio-catalog-tab-disabled",
    },
  ];

  const countLabel = formatI18nTemplate(
    filteredWorkflows.length > 1
      ? labels.countPluralTemplate
      : labels.countSingularTemplate,
    { count: String(filteredWorkflows.length) },
  );

  const isHydrating = Boolean(effectiveWorkspaceId) && (spacePacks.isLoading || isLoadingPendingRuns);
  const showNoPacks =
    Boolean(effectiveWorkspaceId) &&
    !isHydrating &&
    spacePacks.activeCount === 0 &&
    workflows.length === 0;

  const openStudio = (workflowId: string) => {
    navigateToRoute(
      buildProcessRouteWithWorkspace(
        `/processes/studio/${encodeURIComponent(workflowId)}`,
        effectiveWorkspaceId,
      ),
    );
  };

  return (
    <section
      data-testid="process-studio-catalog-page"
      className="flex flex-col flex-1 min-h-0 w-full bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="process-studio-catalog-header"
        icon="processes"
        title={labels.headerTitle}
        subtitle={labels.headerSubtitle}
        primaryAction={
          <OrciaButton
            variant="primary"
            testId="process-studio-new-btn"
            disabled={readOnlyObserver}
            disabledReason={readOnlyObserver ? labels.readOnlyReason : undefined}
            onClick={() => setIsCreateOpen(true)}
          >
            <OrciaIcon name="plus" size={14} />
            <span>{labels.newProcessBtn}</span>
          </OrciaButton>
        }
        tabs={
          <OrciaTabStrip<StudioCatalogTabKey>
            testId="process-studio-catalog-tabs"
            ariaLabel={labels.tabsAriaLabel}
            variant="underline"
            activeTabId={activeTab}
            onSelectTab={setActiveTab}
            tabs={tabs}
          />
        }
        alertSlot={
          hubErrorBanner ? (
            <OrciaAlertBanner testId="process-studio-catalog-error" tone="crimson">
              {hubErrorBanner}
            </OrciaAlertBanner>
          ) : undefined
        }
      />

      <div
        data-testid="process-studio-catalog-toolbar"
        className="px-6 py-3 bg-[var(--color-surface-bg)] border-b border-[var(--color-border)] flex flex-wrap items-center justify-between gap-3 shrink-0"
      >
        <div className="flex items-center gap-2.5 flex-wrap flex-1 min-w-[240px]">
          <div className="relative flex-1 min-w-[220px] max-w-md">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)] pointer-events-none">
              <OrciaIcon name="search" size={14} />
            </span>
            <OrciaInput
              testId="process-studio-search-input"
              aria-label={labels.searchAriaLabel}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={labels.searchPlaceholder}
              className="w-full pl-9 pr-8 text-xs"
            />
            {searchQuery.length > 0 ? (
              <button
                type="button"
                data-testid="process-studio-search-clear-btn"
                aria-label={labels.clearSearchLabel}
                title={labels.clearSearchLabel}
                onClick={() => setSearchQuery("")}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-0.5 rounded text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)] hover:bg-[var(--color-surface-hover)]"
              >
                <OrciaIcon name="close" size={14} />
              </button>
            ) : null}
          </div>

          <div className="inline-flex items-center gap-1.5">
            <span className="text-[var(--color-muted-foreground)]" aria-hidden="true">
              <OrciaIcon name="slidersHorizontal" size={14} />
            </span>
            <OrciaSelect
              testId="process-studio-category-select"
              aria-label={labels.categoryFilterAriaLabel}
              value={effectiveCategoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="text-xs"
            >
              <option value="all">{labels.allCategoriesOption}</option>
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </OrciaSelect>
          </div>
        </div>

        <span
          data-testid="process-studio-catalog-count"
          className="text-xs text-[var(--color-muted-foreground)] tabular-nums shrink-0"
        >
          {countLabel}
        </span>
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto px-6 py-5">
        <div className="max-w-7xl mx-auto">
          {isHydrating ? (
            <div className="py-12 flex justify-center">
              <OrciaSpinner label={labels.loadingLabel} testId="process-studio-catalog-loading" />
            </div>
          ) : showNoPacks ? (
            <SpaceNoActivePacksEmptyState
              domain="processes"
              workspaceId={effectiveWorkspaceId}
              workspaceName={spacePacks.activeWorkspaceName}
              canManagePacks={spacePacks.canManagePacks}
              onNavigateToPacks={navigateToRoute}
              testId="process-studio-no-active-packs"
            />
          ) : (
            <div className="bg-[var(--color-surface-card)] border border-[var(--color-border)] rounded-xl overflow-hidden shadow-[var(--shadow-card)]">
              {filteredWorkflows.length === 0 ? (
                <div data-testid="process-studio-catalog-empty" className="px-6 py-12 text-center space-y-3">
                  <p className="text-sm text-[var(--color-muted-foreground)]">
                    {activeTab === "published" ? labels.emptyPublished : activeTab === "drafts" ? labels.emptyDrafts : labels.emptyDisabled}
                  </p>
                  {activeTab === "drafts" && !readOnlyObserver ? (
                    <OrciaButton variant="primary" testId="process-studio-empty-draft-cta" onClick={() => setIsCreateOpen(true)}>
                      <OrciaIcon name="plus" size={14} />
                      <span>{labels.emptyDraftCta}</span>
                    </OrciaButton>
                  ) : null}
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table data-testid="process-studio-catalog-table" className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-muted)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                        <th className="py-3 px-4">{labels.colProcess}</th>
                        <th className="py-3 px-3 whitespace-nowrap">{labels.colVersion}</th>
                        <th className="py-3 px-3 whitespace-nowrap">{labels.colStatus}</th>
                        <th className="py-3 px-3 whitespace-nowrap">{labels.colSteps}</th>
                        <th className="py-3 px-4 text-right whitespace-nowrap">{labels.colActions}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredWorkflows.map((wf) => {
                        const statusLabel =
                          wf.status === "published" ? labels.statusPublished : wf.status === "archived" ? labels.statusDisabled : labels.statusDraft;
                        const activeSteps = wf.sub_steps.filter((s) => s.enabled).length;
                        return (
                          <tr
                            key={`${wf.id}-${wf.version}`}
                            data-testid={`process-studio-row-${wf.id}`}
                            className="border-b border-[var(--color-border)] last:border-b-0 hover:bg-[var(--color-surface-hover)] transition-colors"
                          >
                            <td className="py-3 px-4">
                              <div className="font-medium text-sm text-[var(--color-foreground)]">{wf.title}</div>
                              <div className="text-xs text-[var(--color-muted-foreground)] font-mono">{wf.pack_id} · {wf.slug}</div>
                            </td>
                            <td className="py-3 px-3 whitespace-nowrap">
                              <StatusBadge label={`v${wf.version}`} tone="cobalt" monospace />
                            </td>
                            <td className="py-3 px-3 whitespace-nowrap">
                              <StatusBadge label={statusLabel} tone={getStatusTone(wf.status)} pill />
                            </td>
                            <td className="py-3 px-3 whitespace-nowrap text-xs text-[var(--color-muted-foreground)] tabular-nums">{activeSteps}</td>
                            <td className="py-3 px-4 text-right whitespace-nowrap">
                              <OrciaButton variant="secondary" size="sm" testId={`process-studio-open-${wf.id}`} onClick={() => openStudio(wf.id)}>
                                <OrciaIcon name="pen" size={13} />
                                <span>{labels.openStudioBtn}</span>
                              </OrciaButton>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <CreateProcessFormDialog
        open={isCreateOpen}
        onOpenChange={setIsCreateOpen}
        isFr={isFr}
        openHelpSection={openHelpSection}
        upsertWorkflow={(item) => {
          setupCtx?.upsertWorkflow(item);
          const createdV2: WorkflowDefinitionV2Item = {
            id: item.workflowKey,
            slug: item.workflowKey,
            title: item.title,
            pack_id: "orcia-pack-custom",
            vsm_step_num: null,
            version: item.version,
            status: item.status === "PUBLISHED" ? "published" : "draft",
            orchestration_type: "deterministic_dbos",
            reflexive_objective: item.prePrompt || item.title,
            execution_mode: "native_orcia",
            agent_ref: "@assistant",
            skills_refs: [],
            knowledge_base_refs: [],
            triggers: [],
            contract: { inputs: [], outputs: [], exit_criteria: [] },
            sub_steps: [],
            controls: { deterministic_gates: [], probabilistic_evaluations: [] },
            guardrails: [],
          };
          savePersistedWorkflowV2(createdV2);
          setWorkflows((prev) => [
            createdV2,
            ...prev.filter((p) => p.id !== createdV2.id),
          ]);
        }}
      />
    </section>
  );
}
