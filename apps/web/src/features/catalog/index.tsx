import {
  AgentsAndSkillsManagerView,
  EntityUnlinkConfirmDialog,
  SourceLineInspectorDrawer,
  SpaceGovernedMcpExposureCard,
} from "@orcia/ui";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AGENTS_AND_SKILLS_STORAGE_KEY,
  ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
  consumeAssistantPrefillPrompt,
  readCachedAgentsAndSkills,
  resetCachedAgentsAndSkillsForTest,
  writeAssistantPrefillPrompt,
} from "../../components/agentsAndSkillsBridgeStore";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import { type AlertFeedback, type AlertFeedbackInput, normalizeAlertFeedback } from "../shared/alertFeedback";
import { useGuardedEntityDelete } from "../shared/useGuardedEntityDelete";
import { useReflexiveExecutionController } from "../shared/useReflexiveExecutionController";
import { useSourceLineInspector } from "../shared/useSourceLineInspector";
import { SpaceNoActivePacksEmptyState } from "../spaces/SpaceNoActivePacksEmptyState";
import { PluginRuntimeTierBadges } from "../spaces/PluginRuntimeTierBadges";
import { filterAgentsByActiveSpacePacks, filterSkillsByActiveSpacePacks } from "../spaces/spacePackScopeHelpers";
import { useSpaceActivePacks } from "../spaces/useSpaceActivePacks";
import { CatalogExplorerModeSection, CatalogFeedbackBanner, CatalogSandboxTraceSlot } from "./CatalogSubcomponents";
import { useManagedAgentsAndSkills } from "./useManagedAgentsAndSkills";
import { useSpaceMcpExposure } from "./useSpaceMcpExposure";

export { AGENTS_AND_SKILLS_STORAGE_KEY, ASSISTANT_PREFILL_PROMPT_STORAGE_KEY, consumeAssistantPrefillPrompt, readCachedAgentsAndSkills, resetCachedAgentsAndSkillsForTest, writeAssistantPrefillPrompt };

export const CATALOG_SANDBOX_REFLEXIVE_STORAGE_KEY = "orcia.reflexive_exec.catalog_sandbox.v1";

export interface CatalogFeaturePanelProps { readonly catalogMode?: "catalog" | "agents"; }

export function CatalogFeaturePanel({ catalogMode = "agents" }: CatalogFeaturePanelProps = {}) {
  const { dictionary, isFr, locale } = useI18n();
  const catCopy = dictionary.featureAdminCatalogSettings.catalog;
  const { catalogItems, datasources, packs, workspaces, hasHydratedWorkspaces } = usePlatformSetup();
  const { activeScopeId, navigateToRoute } = useShellNavigation();
  const authEmail = useAuthSessionStore((s) => s.email);
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const activeWorkspaceId = resolveEffectiveWorkspaceId(activeScopeId, workspaces, authEmail);
  const activeWorkspaceObj =
    workspaces.find((w) => w.workspaceId === activeWorkspaceId) ?? workspaces[0];
  const [pinnedAssistantMcpExposed, setPinnedAssistantMcpExposed] = useState(false);
  const [catalogActionFeedback, setCatalogActionFeedbackRaw] = useState<AlertFeedback | null>(null);
  const [catalogProblemError, setCatalogProblemError] = useState<unknown | null>(null);
  const [agentModalError, setAgentModalError] = useState<string | null>(null);
  const setCatalogActionFeedback = useCallback((next: AlertFeedbackInput) => {
    setCatalogActionFeedbackRaw(normalizeAlertFeedback(next));
  }, []);

  useEffect(() => {
    setCatalogProblemError(null);
    setCatalogActionFeedbackRaw(null);
  }, [activeWorkspaceId]);

  const targetSpaceId =
    activeWorkspaceId ||
    (activeScopeId && activeScopeId !== "scope-global" ? activeScopeId : "");
  const assistantRoute = targetSpaceId
    ? `/spaces/${encodeURIComponent(targetSpaceId)}/assistant`
    : "/cockpit";
  const activeWorkspaceSlug =
    activeWorkspaceObj?.slug || activeWorkspaceId || "global";

  const spacePacks = useSpaceActivePacks(activeWorkspaceId);
  const spaceMcp = useSpaceMcpExposure({
    workspaceId: activeWorkspaceId,
    workspaceSlug: activeWorkspaceSlug,
    datasources,
    isFr,
    canManagePacks: spacePacks.canManagePacks,
    setFeedback: setCatalogActionFeedback,
  });

  const inspector = useSourceLineInspector({
    locale,
    workspaceId: activeWorkspaceId,
    onFeedback: setCatalogActionFeedback,
  });

  const sandboxReflexive = useReflexiveExecutionController({
    storageKey: CATALOG_SANDBOX_REFLEXIVE_STORAGE_KEY,
    locale,
    onFeedback: setCatalogActionFeedback,
  });

  const guardedDelete = useGuardedEntityDelete();

  const managed = useManagedAgentsAndSkills(
    packs,
    setCatalogActionFeedback,
    locale,
    catCopy,
    setAgentModalError,
    guardedDelete.interceptDeleteError,
    activeWorkspaceId,
    setCatalogProblemError,
  );

  const waitingSpaceHydration = isAuthenticated && !hasHydratedWorkspaces && !activeWorkspaceId;
  const scopedAgents = useMemo(() => {
    if (waitingSpaceHydration || (activeWorkspaceId && spacePacks.isLoading)) return [];
    if (!activeWorkspaceId) return managed.agents;
    return filterAgentsByActiveSpacePacks(managed.agents, spacePacks.activePacks);
  }, [waitingSpaceHydration, activeWorkspaceId, managed.agents, spacePacks.activePacks, spacePacks.isLoading]);

  const scopedSkills = useMemo(() => {
    if (waitingSpaceHydration || (activeWorkspaceId && spacePacks.isLoading)) return [];
    if (!activeWorkspaceId) return managed.skills;
    return filterSkillsByActiveSpacePacks(managed.skills, spacePacks.activePacks);
  }, [waitingSpaceHydration, activeWorkspaceId, managed.skills, spacePacks.activePacks, spacePacks.isLoading]);

  const showNoActivePacksEmptyState =
    Boolean(activeWorkspaceId) &&
    !spacePacks.isLoading &&
    spacePacks.activeCount === 0 &&
    scopedAgents.length === 0;

  const handleExecuteAgentWithTrace = async (agentId: string, prompt: string): Promise<boolean> => {
    const targetAgent = scopedAgents.find((a) => a.agentId === agentId);
    if (targetAgent?.visibilityScope === "PACK") return false;
    const ok = await managed.handleExecuteAgent(agentId, prompt);
    if (!ok) return false;
    const isComplex = targetAgent?.thinkingLevel === "complex";
    try {
      await sandboxReflexive.startExecution({
        actor_slug: targetAgent?.slug || "assistant",
        objective: prompt,
        effort_level: isComplex ? "high" : "medium",
        effort_mode: isComplex ? "approfondi" : "standard",
        allow_sub_agent_delegation: true,
        initial_resources: [],
        ...(activeWorkspaceId ? { workspace_id: activeWorkspaceId } : {}),
      });
    } catch (err: unknown) {
      setCatalogProblemError(err);
      setAgentModalError(err instanceof Error ? err.message : String(err));
      return false;
    }
    return true;
  };

  const feedbackBanner = (
    <CatalogFeedbackBanner
      problemError={catalogProblemError}
      feedback={catalogActionFeedback}
      workspaceId={activeWorkspaceId}
      onNavigateToSources={navigateToRoute}
    />
  );

  const availablePacks = useMemo(
    () =>
      spacePacks.activePacks
        .filter((p) => p.isActive)
        .map((p) => ({ key: p.slug, label: p.name })),
    [spacePacks.activePacks],
  );

  const handleManagePacks =
    spacePacks.canManagePacks && activeWorkspaceId
      ? () => navigateToRoute(`/spaces/${encodeURIComponent(activeWorkspaceId)}/packs`)
      : undefined;

  return (
    <div
      className={
        catalogMode === "agents"
          ? "flex h-full min-h-0 flex-1 flex-col"
          : "flex flex-col gap-4"
      }
    >
      {catalogMode === "catalog" ? feedbackBanner : null}

      {catalogMode === "catalog" ? (
        <CatalogExplorerModeSection
          catalogItems={catalogItems}
          labels={dictionary.catalogExplorer}
          emptySetupTitle={catCopy.emptySetupTitle}
          openAdminBtn={catCopy.openAdminBtn}
          onOpenSettings={() => navigateToRoute("/admin?tab=models")}
        />
      ) : (
        <AgentsAndSkillsManagerView
          agents={scopedAgents}
          skills={scopedSkills}
          labels={dictionary.agentsAndSkillsManager}
          alertSlot={catalogProblemError || catalogActionFeedback ? feedbackBanner : undefined}
          availablePacks={availablePacks}
          onManagePacks={handleManagePacks}
          agentModalError={agentModalError}
          onClearAgentModalError={() => setAgentModalError(null)}
          onCreateAgent={managed.handleCreateAgent}
          onDuplicateAgent={managed.handleDuplicateAgent}
          onToggleAgentEnabled={managed.handleToggleAgentEnabled}
          onToggleAgentMcpExposure={managed.handleToggleAgentMcpExposure}
          onUpdateAgentLifecycle={managed.handleUpdateAgentLifecycle}
          onUpdateAgentDetails={managed.handleUpdateAgentDetails}
          onToggleAgentSkill={managed.handleToggleAgentSkill}
          onUpdateAgentThinkingLevel={managed.handleUpdateAgentThinkingLevel}
          onUpdateAgentVisibility={managed.handleUpdateAgentVisibility}
          onDeleteAgent={managed.handleDeleteAgent}
          onExecuteAgent={handleExecuteAgentWithTrace}
          renderAgentSandboxSlot={() => (
            <CatalogSandboxTraceSlot
              reflexive={sandboxReflexive}
              labels={dictionary.executionTrace}
              onInspectLines={inspector.openInspectTarget}
            />
          )}
          onUseAgentInAssistant={(agent) => {
            writeAssistantPrefillPrompt(`${agent.handle} `);
            navigateToRoute(assistantRoute);
          }}
          onCreateSkill={managed.handleCreateSkill}
          onUpdateSkillVisibility={managed.handleUpdateSkillVisibility}
          onDeleteSkill={managed.handleDeleteSkill}
          onExecuteSkill={managed.handleExecuteSkill}
          onUseSkillInAssistant={(skill) => {
            writeAssistantPrefillPrompt(`${skill.commandHandle} `);
            navigateToRoute(assistantRoute);
          }}
          onLoadPackTemplates={() => {
            spacePacks.refresh();
            managed.handleLoadPackTemplates();
          }}
          pinnedAssistantMcpExposed={pinnedAssistantMcpExposed}
          onTogglePinnedAssistantMcp={(next) => {
            setPinnedAssistantMcpExposed(next);
            setCatalogActionFeedback(
              next ? catCopy.pinnedMcpEnabledBanner : catCopy.pinnedMcpDisabledBanner,
            );
          }}
          onOpenAssistantSettings={() => navigateToRoute(assistantRoute)}
          onOpenAssistant={() => navigateToRoute(assistantRoute)}
          emptyAgentsSlot={
            showNoActivePacksEmptyState ? (
              <SpaceNoActivePacksEmptyState
                domain="agents"
                workspaceId={activeWorkspaceId}
                workspaceName={spacePacks.activeWorkspaceName}
                canManagePacks={spacePacks.canManagePacks}
                onNavigateToPacks={navigateToRoute}
                testId="agents-no-active-packs-empty-state"
              />
            ) : undefined
          }
          connectionsContent={
            spacePacks.canManagePacks ? (
              <div className="flex flex-col gap-3">
                <PluginRuntimeTierBadges isFr={isFr} testId="space-agents-plugin-tier-badges" />
                <SpaceGovernedMcpExposureCard
                  mcpExposed={spaceMcp.mcpExposed}
                  isSavingMcp={spaceMcp.isSavingMcp}
                  exposedToolNames={spaceMcp.exposedToolNames}
                  labels={dictionary.remoteServiceTestBench}
                  onToggleMcpExposure={spaceMcp.handleToggleMcp}
                />
              </div>
            ) : null
          }
        />
      )}

      <SourceLineInspectorDrawer
        open={inspector.inspectorState.open}
        onOpenChange={inspector.setInspectorOpen}
        resourceUri={inspector.inspectorState.resourceUri}
        displayFilename={inspector.inspectorState.displayFilename}
        fileBadgeCode={inspector.inspectorState.fileBadgeCode}
        startLine={inspector.inspectorState.startLine}
        endLine={inspector.inspectorState.endLine}
        totalLines={inspector.inspectorState.totalLines}
        lines={inspector.inspectorState.lines}
        isLoading={inspector.inspectorState.isLoading}
        redacted={inspector.inspectorState.redacted}
        redactedReason={inspector.inspectorState.redactedReason}
        permissionRequestHint={inspector.inspectorState.permissionRequestHint}
        errorMessage={inspector.inspectorState.errorMessage}
        copiedFeedback={inspector.inspectorState.copiedFeedback}
        labels={dictionary.sourceLineInspector}
        onCopySlice={inspector.copyCurrentSlice}
      />

      <EntityUnlinkConfirmDialog
        open={guardedDelete.pendingTarget !== null}
        entityLabel={guardedDelete.pendingTarget?.entityLabel ?? ""}
        draftPacks={guardedDelete.pendingTarget?.draftPacks ?? []}
        isDeleting={guardedDelete.isConfirming}
        errorMessage={guardedDelete.dialogError}
        labels={dictionary.packsUi.unlinkDialog}
        onCancel={guardedDelete.cancelUnlink}
        onConfirmUnlinkAndDelete={guardedDelete.confirmUnlink}
      />
    </div>
  );
}
