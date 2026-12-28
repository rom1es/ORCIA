import { CommandPaletteModal, OrciaAlertBanner } from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import { CreateWorkspaceModal } from "./CreateWorkspaceModal";
import { WorkspaceDnaAndWaiversSection } from "./WorkspaceDnaAndWaiversSection";
import {
  normalizeWorkspaceFeedback,
  type WorkspaceAlertFeedback,
  type WorkspaceFeedbackInput,
} from "./workspaceFeedbackTypes";
import { WorkspaceStudioCardsAndDetailView } from "./WorkspaceStudioCardsAndDetailView";

export interface WorkspacesFeaturePanelProps {
  readonly initialWorkspaceId?: string;
  readonly initialTab?: string;
}

export function WorkspacesFeaturePanel({
  initialWorkspaceId,
  initialTab,
}: WorkspacesFeaturePanelProps = {}) {
  const { dictionary, isFr } = useI18n();
  const wsPanelCopy = dictionary.featureWorkspaces.panel;
  const { activeScopeId, navigateToRoute, openHelpSection } =
    useShellNavigation();
  const {
    orgUnits,
    workspaces,
    runs,
    ontologyConcepts,
    createWorkspace,
    updateWorkspaceVisibility,
    addOntologyConcept,
    promoteOntologyConcept,
  } = usePlatformSetup();

  const [isCreateFormOpen, setIsCreateFormOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [actionFeedback, setActionFeedback] = useState<WorkspaceAlertFeedback | null>(null);
  const [fallbackSelectedWsId, setFallbackSelectedWsId] = useState<string | null>(null);
  const [autosavedWsIds, setAutosavedWsIds] = useState<readonly string[]>([]);

  const handleFeedback = (feedback: WorkspaceFeedbackInput) => {
    setActionFeedback(normalizeWorkspaceFeedback(feedback));
  };

  useEffect(() => {
    setFallbackSelectedWsId(null);
  }, [activeScopeId]);

  const authEmail = useAuthSessionStore((s) => s.email);

  const explicitTargetWs = initialWorkspaceId
    ? workspaces.find((w) => w.workspaceId === initialWorkspaceId)
    : undefined;

  const resolvedActiveWsId = resolveEffectiveWorkspaceId(activeScopeId, workspaces, authEmail);
  const effectiveWsId =
    explicitTargetWs?.workspaceId ??
    (fallbackSelectedWsId && workspaces.some((w) => w.workspaceId === fallbackSelectedWsId)
      ? fallbackSelectedWsId
      : resolvedActiveWsId);
  const targetWorkspace =
    workspaces.find((w) => w.workspaceId === effectiveWsId) ?? workspaces[0] ?? null;

  const effectiveCreateFormVisible = isCreateFormOpen;
  const markAutosaved = (workspaceId: string) => {
    setAutosavedWsIds((prev) => (prev.includes(workspaceId) ? prev : [...prev, workspaceId]));
  };
  const headerAlertSlot = actionFeedback ? (
    <OrciaAlertBanner
      tone={actionFeedback.tone}
      role={actionFeedback.tone === "crimson" ? "alert" : "status"}
      testId="workspaces-action-feedback-banner"
    >
      {actionFeedback.message}
    </OrciaAlertBanner>
  ) : undefined;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      <CreateWorkspaceModal
        open={effectiveCreateFormVisible}
        onOpenChange={setIsCreateFormOpen}
        orgUnits={orgUnits}
        onCreateWorkspace={createWorkspace}
        onNavigateToSpace={(workspaceId) =>
          navigateToRoute(`/spaces/${encodeURIComponent(workspaceId)}/assistant`)
        }
        onNavigateToOrganization={() => navigateToRoute("/organization")}
      />

      <WorkspaceStudioCardsAndDetailView
        isFr={isFr}
        initialWorkspaceId={targetWorkspace?.workspaceId}
        workspaces={workspaces}
        isAutosaved={Boolean(targetWorkspace && autosavedWsIds.includes(targetWorkspace.workspaceId))}
        isCreateFormExpanded={effectiveCreateFormVisible}
        alertSlot={headerAlertSlot}
        onToggleCreateForm={() => setIsCreateFormOpen((prev) => !prev)}
        onNavigateToRoute={navigateToRoute}
      />

      {targetWorkspace !== null ? (
        <WorkspaceDnaAndWaiversSection
          isFr={isFr}
          initialTab={initialTab}
          targetWorkspace={targetWorkspace}
          runs={runs}
          ontologyConcepts={ontologyConcepts}
          orgUnits={orgUnits}
          dictionary={dictionary}
          openHelpSection={openHelpSection}
          onAddOntologyConcept={addOntologyConcept}
          onPromoteOntologyConcept={promoteOntologyConcept}
          onUpdateWorkspaceVisibility={updateWorkspaceVisibility}
          onMarkAutosaved={markAutosaved}
          onFeedback={handleFeedback}
        />
      ) : null}

      <CommandPaletteModal
        isOpen={paletteOpen}
        rgaaLabels={dictionary.rgaaModal}
        items={[
          {
            entryId: "nav-cockpit",
            category: "NAVIGATION",
            label: wsPanelCopy.paletteCockpitLabel,
            subtitle: wsPanelCopy.paletteCockpitSubtitle,
            shortcut: "g c",
            targetRoute: "/cockpit",
          },
          {
            entryId: "nav-settings",
            category: "NAVIGATION",
            label: wsPanelCopy.paletteSettingsLabel,
            subtitle: wsPanelCopy.paletteSettingsSubtitle,
            shortcut: "g s",
            targetRoute: "/settings",
          },
          ...runs.map((r) => ({
            entryId: r.runId,
            category: "RUN" as const,
            label: r.title,
            subtitle: `${r.workspaceName} • ${r.currentStepKey}`,
            shortcut: "Alt + ↑/↓",
            targetRoute: `/cockpit?runId=${r.runId}`,
            accessMode: r.accessMode,
          })),
        ]}
        labels={dictionary.commandPalette}
        onSelectItem={(item) => {
          setPaletteOpen(false);
          navigateToRoute(item.targetRoute);
        }}
        onClose={() => setPaletteOpen(false)}
      />
    </div>
  );
}
