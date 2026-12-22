import React, { useMemo, useState } from "react";
import { OrciaAlertBanner } from "../primitives/OrciaAlertBanner";
import {
  AgentCreateFormDrawer,
  AgentsAndSkillsHeaderAndToolbar,
} from "./AgentAndSkillCreateForms";
import {
  type AgentPackFilterOption,
  type AgentsViewMode,
} from "./AgentsAndSkillsHeaderAndToolbar";
import { AgentDetailAndSandboxModal } from "./AgentDetailAndSandboxModal";
import type { AgentSixBlocksDraftState } from "./AgentGovernanceTypesAndDefaults";
import { createDefaultAgentSixBlocksDraft } from "./AgentGovernanceTypesAndDefaults";
import { AgentStudioCardItem } from "./AgentStudioCardItem";
import { AgentStudioTable } from "./AgentStudioTable";
import type {
  AgentsAndSkillsManagerLabels,
  AgentsAndSkillsManagerViewProps,
  AgentsAndSkillsSubTab,
  CreateAgentSixBlocksInput,
  UiAgentLifecycleStatus,
  UiAgentSkillVisibilityFilter,
  UiAgentSkillVisibilityScope,
  UiAgentTestBenchStatus,
  UiAgentThinkingLevel,
  UiManagedAgentItem,
  UiManagedSkillItem,
} from "./AgentsAndSkillsTypes";
import { AgentsAndSkillsSkillsPanel } from "./AgentsAndSkillsSkillsPanel";
import {
  matchesAgentQueryAndScope,
  matchesSkillQueryAndScope,
} from "./SkillCreateFormDrawer";
import { WorkspaceAssistantPinnedCard } from "./WorkspaceAssistantPinnedCard";

export type {
  AgentsAndSkillsManagerLabels,
  AgentsAndSkillsManagerViewProps,
  AgentsAndSkillsSubTab,
  CreateAgentSixBlocksInput,
  UiAgentLifecycleStatus,
  UiAgentSkillVisibilityFilter,
  UiAgentSkillVisibilityScope,
  UiAgentTestBenchStatus,
  UiAgentThinkingLevel,
  UiManagedAgentItem,
  UiManagedSkillItem,
};

function normalizePackKey(raw: string | null | undefined): string {
  const lowered = (raw ?? "").trim().toLowerCase();
  if (!lowered) return "";
  return lowered.startsWith("orcia-pack-")
    ? lowered.slice("orcia-pack-".length)
    : lowered;
}

export const AgentsAndSkillsManagerView: React.FC<
  AgentsAndSkillsManagerViewProps
> = ({
  agents,
  skills,
  labels,
  initialTab = "AGENTS",
  alertSlot,
  agentModalError = null,
  onClearAgentModalError,
  onCreateAgent,
  onToggleAgentSkill,
  onExecuteAgent,
  onDeleteAgent,
  onDuplicateAgent,
  onToggleAgentEnabled,
  onToggleAgentMcpExposure,
  onUpdateAgentLifecycle,
  onUpdateAgentDetails,
  onUpdateAgentThinkingLevel,
  onUpdateAgentVisibility,
  onUseAgentInAssistant,
  onCreateSkill,
  onExecuteSkill,
  onDeleteSkill,
  onUpdateSkillVisibility,
  onUseSkillInAssistant,
  onLoadPackTemplates,
  onManagePacks,
  availablePacks,
  onOpenMcpTestBench,
  pinnedAssistantMcpExposed = false,
  onTogglePinnedAssistantMcp,
  onOpenAssistantSettings,
  onOpenAssistant,
  connectionsContent,
  emptyAgentsSlot,
  renderAgentSandboxSlot,
}) => {
  const [activeTab, setActiveTab] = useState<AgentsAndSkillsSubTab>(initialTab);
  const [searchQuery, setSearchQuery] = useState("");
  const [visibilityFilter, setVisibilityFilter] = useState<UiAgentSkillVisibilityFilter>("ALL");
  const [selectedPackFilter, setSelectedPackFilter] = useState<string>("ALL");
  const [viewMode, setViewMode] = useState<AgentsViewMode>("cards");
  const [isCreateAgentOpen, setIsCreateAgentOpen] = useState(false);
  const [isCreateSkillOpen, setIsCreateSkillOpen] = useState(false);
  const [activeDetailAgentId, setActiveDetailAgentId] = useState<string | null>(null);
  const [activeDetailSkillId, setActiveDetailSkillId] = useState<string | null>(null);
  const [agentDraft, setAgentDraft] = useState<AgentSixBlocksDraftState>(() => createDefaultAgentSixBlocksDraft(null));
  const [agentTestInputs, setAgentTestInputs] = useState<Record<string, string>>({});

  const packFilterOptions = useMemo<readonly AgentPackFilterOption[]>(() => {
    const byKey = new Map<string, string>();
    for (const pack of availablePacks ?? []) {
      const normalized = normalizePackKey(pack.key);
      if (normalized && !byKey.has(normalized)) byKey.set(normalized, pack.label);
    }
    for (const ag of agents) {
      const rawKey = ag.packSlug || ag.sourcePackKey;
      const normalized = normalizePackKey(rawKey);
      if (normalized && !byKey.has(normalized)) {
        byKey.set(normalized, ag.packSlug || ag.sourcePackKey || normalized);
      }
    }
    return Array.from(byKey.entries()).map(([key, label]) => ({ key, label }));
  }, [agents, availablePacks]);

  const effectivePackFilter =
    selectedPackFilter !== "ALL" &&
    packFilterOptions.some((p) => p.key === selectedPackFilter)
      ? selectedPackFilter
      : "ALL";

  const filteredAgents = agents.filter((ag) => {
    if (!matchesAgentQueryAndScope(ag, searchQuery, visibilityFilter)) {
      return false;
    }
    if (effectivePackFilter !== "ALL") {
      const agPackKey = normalizePackKey(ag.packSlug || ag.sourcePackKey);
      if (agPackKey !== effectivePackFilter) return false;
    }
    return true;
  });
  const filteredSkills = skills.filter((sk) =>
    matchesSkillQueryAndScope(sk, searchQuery, visibilityFilter),
  );
  const activeAgentsCount = agents.filter((a) => a.enabledOnWorkspace !== false).length;
  const packOrTeamAgentsCount = agents.filter(
    (a) => (a.visibilityScope ?? "TEAM") === "PACK" || (a.visibilityScope ?? "TEAM") === "TEAM",
  ).length;
  const mcpExposedAgentsCount =
    agents.filter((a) => a.mcpExposed).length + (pinnedAssistantMcpExposed ? 1 : 0);
  const activeDetailAgent = agents.find((a) => a.agentId === activeDetailAgentId) ?? null;
  const activeDetailSkill = skills.find((s) => s.skillId === activeDetailSkillId) ?? null;

  const handleSubmitAgent = (e: React.FormEvent) => {
    e.preventDefault();
    const resolvedInst =
      agentDraft.instructions.trim() || agentDraft.promptRef.trim();
    if (!agentDraft.name.trim() || !agentDraft.roleMission.trim() || !resolvedInst) {
      return;
    }
    onCreateAgent({
      name: agentDraft.name.trim(),
      roleMission: agentDraft.roleMission.trim(),
      instructions: resolvedInst,
      thinkingLevel: agentDraft.thinkingLevel,
      skillIds: agentDraft.skillIds.filter((sid) =>
        skills.some((s) => s.skillId === sid),
      ),
      visibilityScope: agentDraft.visibilityScope === "PRIVATE" ? "PRIVATE" : "TEAM",
      posture: agentDraft.posture,
      humanPartnerRole: agentDraft.humanPartnerRole,
      llmModelTier: agentDraft.llmModelTier,
      temperature: agentDraft.temperature,
      maxTokens: agentDraft.maxTokens,
      promptRef: agentDraft.promptRef.trim() || undefined,
      invocationModes: agentDraft.invocationModes,
      dialogueMechanism: agentDraft.dialogueMechanism,
      allowedRagSources: agentDraft.allowedRagSources,
      ontologyViews: agentDraft.ontologyViews,
      mcpToolPermissions: agentDraft.mcpToolPermissions,
      guardrails: agentDraft.guardrails,
      outputContractFormat: agentDraft.outputContractFormat,
      writePreviewRequired: agentDraft.writePreviewRequired,
    });
    setAgentDraft(createDefaultAgentSixBlocksDraft(null));
    setIsCreateAgentOpen(false);
  };

  const hasActiveFilters =
    searchQuery.trim().length > 0 ||
    visibilityFilter !== "ALL" ||
    effectivePackFilter !== "ALL";

  const handleOpenAgentDetail = (item: UiManagedAgentItem) => {
    onClearAgentModalError?.();
    setActiveDetailAgentId(item.agentId);
  };

  return (
    <section
      aria-label={labels.heading}
      data-testid="agents-and-skills-manager-view"
      className="orcia-ds-page flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)] text-[var(--orcia-text-primary)]"
    >
      <AgentsAndSkillsHeaderAndToolbar
        labels={labels}
        activeTab={activeTab}
        agentsCount={agents.length}
        activeAgentsCount={activeAgentsCount}
        filteredAgentsCount={filteredAgents.length}
        skillsCount={skills.length}
        packOrTeamAgentsCount={packOrTeamAgentsCount}
        mcpExposedAgentsCount={mcpExposedAgentsCount}
        searchQuery={searchQuery}
        visibilityFilter={visibilityFilter}
        packFilterOptions={packFilterOptions}
        selectedPackFilter={effectivePackFilter}
        viewMode={viewMode}
        alertSlot={alertSlot}
        onSelectTab={setActiveTab}
        onToggleCreateAgent={() => setIsCreateAgentOpen((prev) => !prev)}
        onToggleCreateSkill={() => setIsCreateSkillOpen((prev) => !prev)}
        onOpenMcpTestBench={onOpenMcpTestBench}
        onChangeSearchQuery={setSearchQuery}
        onChangeVisibilityFilter={setVisibilityFilter}
        onChangePackFilter={setSelectedPackFilter}
        onChangeViewMode={setViewMode}
        onLoadPackTemplates={onLoadPackTemplates}
        onManagePacks={onManagePacks}
      />
      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto max-w-7xl space-y-4">
      {activeTab === "AGENTS" && (
        <div data-testid="agents-subview-panel" className="space-y-4">
          {agentModalError && !activeDetailAgent && (
            <OrciaAlertBanner
              tone="crimson"
              role="alert"
              testId="agents-lifecycle-inline-error"
              action={
                onClearAgentModalError ? (
                  <button
                    type="button"
                    aria-label={labels.studio.closeEscapeLabel}
                    onClick={onClearAgentModalError}
                    className="text-[11px] underline"
                  >
                    ×
                  </button>
                ) : undefined
              }
            >
              {agentModalError}
            </OrciaAlertBanner>
          )}
          <WorkspaceAssistantPinnedCard
            labels={labels.studio}
            mcpExposed={pinnedAssistantMcpExposed}
            onToggleMcpExposed={onTogglePinnedAssistantMcp}
            onOpenSettings={onOpenAssistantSettings}
            onOpenAssistant={onOpenAssistant}
          />
          <AgentCreateFormDrawer
            isOpen={isCreateAgentOpen}
            labels={labels}
            skills={skills}
            draft={agentDraft}
            onChangeDraft={(patch) =>
              setAgentDraft((prev) => ({ ...prev, ...patch }))
            }
            onToggleSkillId={(skillId, checked) =>
              setAgentDraft((prev) => ({
                ...prev,
                skillIds: checked
                  ? [...prev.skillIds, skillId]
                  : prev.skillIds.filter((id) => id !== skillId),
              }))
            }
            onSubmit={handleSubmitAgent}
            onClose={() => setIsCreateAgentOpen(false)}
          />
          {agents.length === 0 ? (
            emptyAgentsSlot ?? (
              <div
                data-testid="agents-empty-state"
                className="rounded-xl border border-dashed border-[var(--color-border)] bg-[var(--color-surface-card)] p-6 text-center text-xs text-[var(--color-muted-foreground)]"
              >
                <strong className="block text-[var(--color-foreground)]">
                  {labels.emptyAgentsTitle}
                </strong>
                <span>{labels.emptyAgentsDescription}</span>
              </div>
            )
          ) : filteredAgents.length === 0 && hasActiveFilters ? (
            <div
              data-testid="agents-filtered-empty-state"
              className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)] shadow-[var(--shadow-card)]"
            >
              {labels.studio.noFilteredAgentsMessage ?? labels.emptyAgentsDescription}
            </div>
          ) : viewMode === "list" ? (
            <AgentStudioTable
              agents={filteredAgents}
              skills={skills}
              labels={labels}
              onDeleteAgent={onDeleteAgent}
              onDuplicateAgent={onDuplicateAgent}
              onToggleAgentEnabled={onToggleAgentEnabled}
              onUpdateAgentLifecycle={onUpdateAgentLifecycle}
              onOpenDetailModal={handleOpenAgentDetail}
              onUseAgentInAssistant={onUseAgentInAssistant}
            />
          ) : (
            <div
              data-testid="agents-cards-grid"
              className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
            >
              {filteredAgents.map((ag) => (
                <AgentStudioCardItem
                  key={ag.agentId}
                  agent={ag}
                  skills={skills}
                  labels={labels}
                  onDeleteAgent={onDeleteAgent}
                  onDuplicateAgent={onDuplicateAgent}
                  onToggleAgentEnabled={onToggleAgentEnabled}
                  onUpdateAgentLifecycle={onUpdateAgentLifecycle}
                  onOpenDetailModal={handleOpenAgentDetail}
                  onUpdateAgentThinkingLevel={onUpdateAgentThinkingLevel}
                  onUpdateAgentVisibility={onUpdateAgentVisibility}
                  onUseAgentInAssistant={onUseAgentInAssistant}
                />
              ))}
            </div>
          )}
          <AgentDetailAndSandboxModal
            agent={activeDetailAgent}
            skills={skills}
            labels={labels}
            testInputValue={
              activeDetailAgent
                ? (agentTestInputs[activeDetailAgent.agentId] ?? "")
                : ""
            }
            modalError={agentModalError}
            onClearModalError={onClearAgentModalError}
            onChangeTestInput={(agentId, val) =>
              setAgentTestInputs((p) => ({ ...p, [agentId]: val }))
            }
            onToggleAgentSkill={onToggleAgentSkill}
            onExecuteAgent={onExecuteAgent}
            onToggleAgentMcpExposure={onToggleAgentMcpExposure}
            onUpdateAgentLifecycle={onUpdateAgentLifecycle}
            onUpdateAgentDetails={onUpdateAgentDetails}
            sandboxTraceSlot={
              activeDetailAgent && renderAgentSandboxSlot
                ? renderAgentSandboxSlot(activeDetailAgent)
                : null
            }
            onClose={() => {
              onClearAgentModalError?.();
              setActiveDetailAgentId(null);
            }}
          />
        </div>
      )}
      {activeTab === "SKILLS" && (
        <AgentsAndSkillsSkillsPanel
          labels={labels}
          filteredSkills={filteredSkills}
          isCreateSkillOpen={isCreateSkillOpen}
          activeDetailSkill={activeDetailSkill}
          onCloseCreateSkill={() => setIsCreateSkillOpen(false)}
          onOpenDetailModal={(item) => setActiveDetailSkillId(item.skillId)}
          onCloseDetailModal={() => setActiveDetailSkillId(null)}
          onCreateSkill={onCreateSkill}
          onExecuteSkill={onExecuteSkill}
          onDeleteSkill={onDeleteSkill}
          onUpdateSkillVisibility={onUpdateSkillVisibility}
          onUseSkillInAssistant={onUseSkillInAssistant}
        />
      )}
      {activeTab === "CONNECTIONS" && (
        <div data-testid="connections-subview-panel">{connectionsContent}</div>
      )}
        </div>
      </div>
    </section>
  );
};
