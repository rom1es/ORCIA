import {
  buildDeliverableStatusTabs,
  computeDeliverableStatusCounts,
  type DeliverableStatusFilter,
  DeliverablesTabPanel,
  DnaStarlarkCompilerAndGlossaryLifecycleView,
  OrciaAlertBanner,
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  StatusBadge,
  type ControlCenterWorkspaceGovItem,
  type WorkspaceDeliverableItem,
} from "@orcia/ui";
import React, { useEffect, useMemo, useState } from "react";
import { usePlatformSetup } from "../components/platformSetupStore";
import { isPersonalSpace } from "../components/sessionLastVisitedSpace";
import { useShellNavigation } from "../components/ShellContainer";
import { useWorkspacePacksController } from "../features/settings/packs/useWorkspacePacksController";
import { PluginRuntimeTierBadges } from "../features/spaces/PluginRuntimeTierBadges";
import { WorkspaceGlossaryAndOntologyTab } from "../features/workspaces/WorkspaceGlossaryAndOntologyTab";
import { WorkspaceMembersAndSettingsTab } from "../features/workspaces/WorkspaceMembersAndSettingsTab";
import {
  countWorkspaceRosterMembers,
  type SpaceSettingsTab,
} from "../features/workspaces/WorkspaceMembersRosterTable";
import { WorkspaceSourcesRagTab } from "../features/workspaces/WorkspaceSourcesRagTab";
import { useWorkspaceDnaAndWaivers } from "../features/workspaces/useWorkspaceDnaAndWaivers";
import {
  formatWorkspaceDisplaySlug,
  toKebabWorkspaceSlug,
} from "../features/workspaces/workspaceDisplayHelpers";
import {
  normalizeWorkspaceFeedback,
  type WorkspaceAlertFeedback,
  type WorkspaceFeedbackInput,
} from "../features/workspaces/workspaceFeedbackTypes";
import { formatI18nTemplate, useI18n } from "../i18n";

function useResolvedSpace(workspaceId: string): ControlCenterWorkspaceGovItem | null {
  const { workspaces } = usePlatformSetup();
  return useMemo(
    () =>
      workspaces.find((w) => w.workspaceId === workspaceId || w.slug === workspaceId) ?? null,
    [workspaces, workspaceId],
  );
}

function SpaceRouteAlertSlot({
  feedback,
}: {
  readonly feedback: WorkspaceAlertFeedback | null;
}): React.ReactNode {
  if (!feedback) return null;
  return (
    <OrciaAlertBanner
      tone={feedback.tone}
      role={feedback.tone === "crimson" ? "alert" : "status"}
      testId="space-secondary-feedback-banner"
    >
      {feedback.message}
    </OrciaAlertBanner>
  );
}

export function SpaceSourcesRouteView({ workspaceId }: { readonly workspaceId: string }) {
  const { dictionary, isFr } = useI18n();
  const copy = dictionary.spaceSecondaryViews;
  const { navigateToRoute, openHelpSection, setActiveSpaceSourcesCount } = useShellNavigation();
  const activeWorkspace = useResolvedSpace(workspaceId);
  const [feedback, setFeedback] = useState<WorkspaceAlertFeedback | null>(null);
  const wsPacks = useWorkspacePacksController({ workspaceId, activeWorkspace });

  const missingPrereqLabels = useMemo(() => {
    const labels = new Set<string>();
    for (const pack of wsPacks.packs) {
      if (!pack.isActive) continue;
      if ((pack.missingDatasourceSlots ?? []).length > 0) {
        for (const slot of pack.missingDatasourceSlots ?? []) {
          labels.add(slot.label || slot.slotId);
        }
      } else {
        for (const key of pack.missingSlots) {
          labels.add(key);
        }
      }
    }
    return Array.from(labels);
  }, [wsPacks.packs]);

  const alertSlot = feedback ? <SpaceRouteAlertSlot feedback={feedback} /> : undefined;

  if (!activeWorkspace) {
    return (
      <div
        data-testid="space-sources-route-view"
        className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
      >
        <OrciaIntegratedPageHeader
          testId="space-sources-header"
          icon="books"
          title={copy.sourcesTitle}
          subtitle={copy.sourcesSubtitle}
          alertSlot={alertSlot}
        />
        <div className="px-6 py-5">
          <PluginRuntimeTierBadges isFr={isFr} testId="space-sources-plugin-tier-badges" />
        </div>
      </div>
    );
  }

  return (
    <div
      data-testid="space-sources-route-view"
      className="flex h-full min-h-0 flex-1 flex-col"
    >
      <WorkspaceSourcesRagTab
        isFr={isFr}
        layoutMode="integrated"
        headerTitle={copy.sourcesTitle}
        headerSubtitle={copy.sourcesSubtitle}
        headerTestId="space-sources-header"
        headerAlertSlot={alertSlot}
        contentTopSlot={
          <>
            <PluginRuntimeTierBadges isFr={isFr} testId="space-sources-plugin-tier-badges" />
            {missingPrereqLabels.length > 0 ? (
              <OrciaAlertBanner
                tone="amber"
                role="status"
                testId="space-sources-missing-pack-slots-banner"
                action={
                  <button
                    type="button"
                    data-testid="space-sources-open-packs-btn"
                    onClick={() => navigateToRoute(`/spaces/${encodeURIComponent(workspaceId)}/packs`)}
                    className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm whitespace-nowrap"
                  >
                    {copy.sourcesViewPacksCta}
                  </button>
                }
              >
                <span className="text-xs">
                  <strong>{copy.sourcesMissingPackPrereqPrefix}</strong>{" "}
                  <span className="font-semibold">{missingPrereqLabels.join(", ")}</span>{" "}
                  {copy.sourcesMissingPackPrereqSuffix}
                </span>
              </OrciaAlertBanner>
            ) : null}
          </>
        }
        activeWorkspace={activeWorkspace}
        openHelpSection={openHelpSection}
        onSourcesChanged={(items) =>
          setActiveSpaceSourcesCount?.(activeWorkspace.workspaceId, items.length)
        }
        onFeedback={(next: WorkspaceFeedbackInput) =>
          setFeedback(normalizeWorkspaceFeedback(next))
        }
      />
    </div>
  );
}

export function SpaceDeliverablesRouteView({ workspaceId }: { readonly workspaceId: string }) {
  const { dictionary } = useI18n();
  const copy = dictionary.spaceSecondaryViews;
  const tabLabels = dictionary.workspaceFiveTabs;
  const { runs } = usePlatformSetup();
  const activeWorkspace = useResolvedSpace(workspaceId);
  const resolvedId = activeWorkspace?.workspaceId ?? workspaceId;
  const displaySlug = activeWorkspace
    ? formatWorkspaceDisplaySlug(activeWorkspace)
    : toKebabWorkspaceSlug(workspaceId);

  const [statusFilter, setStatusFilter] = useState<DeliverableStatusFilter>("ALL");
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    setStatusFilter("ALL");
    setSearchQuery("");
  }, [resolvedId]);

  const scopedDeliverables: readonly WorkspaceDeliverableItem[] = useMemo(
    () =>
      runs
        .filter((r) => r.workspaceId === resolvedId)
        .map((r) => ({
          deliverableId: r.runId,
          title: r.title,
          casUri: `orcia://workspaces/${displaySlug}/artifacts/${toKebabWorkspaceSlug(r.title)}@v1`,
          versionLabel: "@v1",
          status: r.status,
          type: r.executionMode,
          sourceProcess: r.currentStepKey,
          summary: r.blackboardSummary || undefined,
          previewContent: r.blackboardSummary || undefined,
        })),
    [displaySlug, resolvedId, runs],
  );

  const statusCounts = useMemo(
    () => computeDeliverableStatusCounts(scopedDeliverables),
    [scopedDeliverables],
  );
  const statusTabs = useMemo(
    () => buildDeliverableStatusTabs(statusCounts, tabLabels),
    [statusCounts, tabLabels],
  );

  return (
    <div
      data-testid="space-deliverables-route-view"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="space-deliverables-header"
        icon="document"
        title={copy.deliverablesTitle}
        subtitle={copy.deliverablesSubtitle}
        contextBadge={
          <StatusBadge testId="space-deliverables-badge" label={copy.deliverablesTitle} tone="cobalt" />
        }
        tabs={
          <OrciaTabStrip<DeliverableStatusFilter>
            ariaLabel={tabLabels.deliverablesStatusTabsAriaLabel ?? copy.deliverablesTitle}
            variant="underline"
            activeTabId={statusFilter}
            onSelectTab={setStatusFilter}
            testId="deliverables-status-tabs"
            testIdPrefix="deliverables-status-tab"
            tabs={statusTabs}
          />
        }
      />
      {activeWorkspace ? (
        <DeliverablesTabPanel
          workspaceSlug={displaySlug}
          defaultArtifactDestinationUri={`orcia://workspaces/${displaySlug}/deliverables`}
          deliverables={scopedDeliverables}
          rebasedChunks={[]}
          labels={tabLabels}
          layoutMode="integrated"
          hideInlineTabs={true}
          statusFilter={statusFilter}
          onStatusFilterChange={setStatusFilter}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
        />
      ) : null}
    </div>
  );
}

export function SpaceGlossaryRouteView({ workspaceId }: { readonly workspaceId: string }) {
  const { dictionary, isFr } = useI18n();
  const copy = dictionary.spaceSecondaryViews;
  const gCopy = dictionary.ontologyGlossary;
  const tabsCopy = dictionary.featureWorkspaces.detailTabs;
  const { navigateToRoute, openHelpSection } = useShellNavigation();
  const { orgUnits, ontologyConcepts, addOntologyConcept, promoteOntologyConcept } = usePlatformSetup();
  const activeWorkspace = useResolvedSpace(workspaceId);
  const resolvedId = activeWorkspace?.workspaceId ?? workspaceId;
  const [feedback, setFeedback] = useState<WorkspaceAlertFeedback | null>(null);
  const [glossaryRefreshNonce, setGlossaryRefreshNonce] = useState(0);
  const [activeTab, setActiveTab] = useState<"l4" | "cascade" | "dna">("l4");
  const [searchQuery, setSearchQuery] = useState("");
  const [counts, setCounts] = useState({ l4: 0, cascade: 0 });
  useEffect(() => { setActiveTab("l4"); setSearchQuery(""); setFeedback(null); setCounts({ l4: 0, cascade: 0 }); }, [resolvedId]);

  const onFeedback = (next: WorkspaceFeedbackInput) => setFeedback(normalizeWorkspaceFeedback(next));
  const dna = useWorkspaceDnaAndWaivers({ isFr, targetWorkspace: activeWorkspace, onFeedback, onGlossaryMutated: () => setGlossaryRefreshNonce((n) => n + 1) });
  const tabItems = [
    { key: "l4" as const, label: gCopy.spaceGlossaryTabL4, icon: "vocabulary" as const, count: counts.l4 || undefined },
    { key: "cascade" as const, label: gCopy.spaceGlossaryTabCascade, icon: "organizationBu" as const, count: counts.cascade || undefined },
    { key: "dna" as const, label: gCopy.spaceGlossaryTabDna, icon: "dna" as const, count: dna.glossaryCandidates.length || undefined },
  ];

  return (
    <div data-testid="space-glossary-route-view" className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]">
      <OrciaIntegratedPageHeader
        testId="space-glossary-header"
        icon="vocabulary"
        title={copy.glossaryTitle}
        subtitle={copy.glossarySubtitle}
        contextBadge={<StatusBadge testId="space-glossary-badge" label={copy.glossaryTitle} tone="cobalt" />}
        secondaryActions={
          <button type="button" data-testid="space-glossary-platform-link-btn" onClick={() => navigateToRoute("/organization?tab=glossary")} className="orcia-ds-btn orcia-ds-btn-secondary inline-flex items-center gap-1.5">
            <OrciaIcon name="vocabulary" size={14} /><span>{gCopy.spaceGlossaryPlatformLinkCta}</span>
          </button>
        }
        tabs={<OrciaTabStrip<"l4" | "cascade" | "dna"> ariaLabel={gCopy.spaceGlossaryTabsAriaLabel} variant="underline" activeTabId={activeTab} onSelectTab={setActiveTab} testId="space-glossary-tabs" testIdPrefix="space-glossary-tab" tabs={tabItems} />}
        alertSlot={feedback ? <SpaceRouteAlertSlot feedback={feedback} /> : undefined}
      />
      {activeWorkspace ? activeTab === "dna" ? (
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5"><div className="mx-auto max-w-7xl">
          <DnaStarlarkCompilerAndGlossaryLifecycleView mechanism={dna.compiledMechanism} pendingQueueCandidates={dna.glossaryCandidates} top3PrecheckedCandidates={dna.glossaryCandidates.slice(0, 3)} labels={dictionary.dnaStarlarkGlossary} submitting={dna.submitting} onCompileFromNorm={(ruleId) => void dna.handleCompileFromNorm(ruleId)} onSignAndActivate={(mechanismId) => void dna.handleSignAndActivate(mechanismId)} onPromoteInFlow={(candidateIds) => void dna.handlePromoteInFlow(candidateIds)} onRejectCandidate={(candidateId) => void dna.handleRejectCandidate(candidateId)} />
        </div></div>
      ) : (
        <WorkspaceGlossaryAndOntologyTab
          key={resolvedId}
          isFr={isFr} layoutMode="integrated" activeTab={activeTab} searchQuery={searchQuery} onSearchQueryChange={setSearchQuery} onCountsChange={setCounts}
          selectedWorkspace={activeWorkspace} orgUnits={orgUnits} ontologyConcepts={ontologyConcepts} refreshNonce={glossaryRefreshNonce} openHelpSection={openHelpSection}
          onAddConcept={(concept) => { addOntologyConcept(concept); onFeedback(formatI18nTemplate(tabsCopy.termAddedTemplate, { term: concept.canonicalTerm })); }}
          onPromoteConcept={(conceptKey, targetLevel, targetScopeId) => { promoteOntologyConcept(conceptKey, targetLevel, targetScopeId); onFeedback(tabsCopy.termPromoted); }}
          onPromotionsChanged={() => void dna.reloadGovernanceState()} onFeedback={onFeedback}
        />
      ) : null}
    </div>
  );
}

export function SpaceSettingsRouteView({ workspaceId }: { readonly workspaceId: string }) {
  const { dictionary, isFr } = useI18n();
  const copy = dictionary.spaceSecondaryViews;
  const { orgUnits, updateWorkspaceVisibility } = usePlatformSetup();
  const activeWorkspace = useResolvedSpace(workspaceId);
  const [feedback, setFeedback] = useState<WorkspaceAlertFeedback | null>(null);
  const [activeTab, setActiveTab] = useState<SpaceSettingsTab>("general");
  const [memberSearch, setMemberSearch] = useState("");
  const resolvedId = activeWorkspace?.workspaceId ?? workspaceId;

  useEffect(() => {
    setActiveTab("general");
    setMemberSearch("");
    setFeedback(null);
  }, [resolvedId]);

  const isPersonal = activeWorkspace ? isPersonalSpace(activeWorkspace) : false;
  const rosterCount = useMemo(
    () => (isPersonal ? 0 : countWorkspaceRosterMembers(activeWorkspace, orgUnits)),
    [isPersonal, activeWorkspace, orgUnits],
  );
  const tabItems = [
    { key: "general" as const, label: copy.settingsTabGeneral, icon: "configuration" as const },
    { key: "members" as const, label: copy.settingsTabMembers, icon: "team" as const, count: isPersonal ? undefined : rosterCount },
  ];

  return (
    <div data-testid="space-settings-route-view" className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]">
      <OrciaIntegratedPageHeader
        testId="space-settings-header"
        icon="configuration"
        title={copy.settingsTitle}
        subtitle={copy.settingsSubtitle}
        contextBadge={<StatusBadge testId="space-settings-badge" label={isPersonal ? copy.settingsBadgePersonal : copy.settingsBadgeTeam} tone={isPersonal ? "neutral" : "cobalt"} />}
        tabs={<OrciaTabStrip<SpaceSettingsTab> ariaLabel={copy.settingsTabsAriaLabel} variant="underline" activeTabId={activeTab} onSelectTab={setActiveTab} testId="space-settings-tabs" testIdPrefix="space-settings-tab" tabs={tabItems} />}
        alertSlot={feedback ? <SpaceRouteAlertSlot feedback={feedback} /> : undefined}
      />
      {activeWorkspace ? (
        <WorkspaceMembersAndSettingsTab
          isFr={isFr}
          layoutMode="integrated"
          activeTab={activeTab}
          memberSearch={memberSearch}
          onMemberSearchChange={setMemberSearch}
          activeWorkspace={activeWorkspace}
          orgUnits={orgUnits}
          hidePacksSection={true}
          onUpdateWorkspaceVisibility={updateWorkspaceVisibility}
          onFeedback={(next: WorkspaceFeedbackInput) => setFeedback(normalizeWorkspaceFeedback(next))}
        />
      ) : null}
    </div>
  );
}
