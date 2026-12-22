import React, { useState } from "react";
import { StatusBadge } from "../primitives/StatusBadge";
import { resolveAgentLifecycleAndBenchStatus } from "./AgentGovernanceTypesAndDefaults";
import type {
  AgentsAndSkillsManagerLabels,
  UiAgentLifecycleStatus,
  UiAgentSkillVisibilityScope,
  UiManagedAgentItem,
  UiManagedSkillItem,
} from "./AgentsAndSkillsTypes";
import { OrciaIcon } from "./icons";

export interface AgentStudioTableProps {
  readonly agents: readonly UiManagedAgentItem[];
  readonly skills: readonly UiManagedSkillItem[];
  readonly labels: AgentsAndSkillsManagerLabels;
  readonly onDeleteAgent: (agentId: string) => Promise<boolean> | boolean | void;
  readonly onDuplicateAgent?: (agent: UiManagedAgentItem) => Promise<boolean> | boolean | void;
  readonly onToggleAgentEnabled?: (
    agentId: string,
    nextEnabled: boolean,
  ) => Promise<boolean> | boolean | void;
  readonly onUpdateAgentLifecycle?: (
    agentId: string,
    nextLifecycle: UiAgentLifecycleStatus,
  ) => Promise<boolean> | boolean | void;
  readonly onOpenDetailModal?: (agent: UiManagedAgentItem) => void;
  readonly onUseAgentInAssistant?: (agent: UiManagedAgentItem) => void;
}

const ICON_BTN_CLASS =
  "inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:cursor-not-allowed disabled:opacity-45";

export const AgentStudioTable: React.FC<AgentStudioTableProps> = ({
  agents,
  skills,
  labels,
  onDeleteAgent,
  onDuplicateAgent,
  onToggleAgentEnabled,
  onUpdateAgentLifecycle,
  onOpenDetailModal,
  onUseAgentInAssistant,
}) => {
  const studio = labels.studio;
  const [busyLifecycleId, setBusyLifecycleId] = useState<string | null>(null);

  const handleActivate = async (agentId: string) => {
    if (!onUpdateAgentLifecycle || busyLifecycleId === agentId) return;
    setBusyLifecycleId(agentId);
    try {
      await onUpdateAgentLifecycle(agentId, "ACTIVE");
    } catch (err: unknown) {
      console.error("[ORCIA] Failed to activate agent:", err);
    } finally {
      setBusyLifecycleId((prev) => (prev === agentId ? null : prev));
    }
  };

  return (
    <div
      data-testid="agents-list-table"
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
              <th scope="col" className="py-3 px-4">{studio.tableColAgent}</th>
              <th scope="col" className="py-3 px-3 whitespace-nowrap">{studio.tableColOrigin}</th>
              <th scope="col" className="py-3 px-3 whitespace-nowrap">{studio.tableColStatus}</th>
              <th scope="col" className="py-3 px-4">{studio.tableColSkills}</th>
              <th scope="col" className="py-3 px-4 text-right whitespace-nowrap">
                {studio.tableColActions}
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border)] text-xs">
            {agents.map((agent) => {
              const scope: UiAgentSkillVisibilityScope = agent.visibilityScope ?? "TEAM";
              const isPack = scope === "PACK";
              const isEnabled = agent.enabledOnWorkspace !== false;
              const { lifecycleStatus, testBenchStatus } = resolveAgentLifecycleAndBenchStatus(agent);
              const isDraft = lifecycleStatus === "DRAFT";
              const displayedHandle =
                agent.isColliding && agent.qualifiedRef ? agent.qualifiedRef : agent.handle;
              const packLabel = agent.sourcePackKey ?? agent.packSlug ?? "";
              const attachedSkills = skills.filter((sk) => agent.skillIds.includes(sk.skillId));
              const originLabel =
                scope === "PACK"
                  ? packLabel || studio.visibilityPackPrefix
                  : scope === "PRIVATE"
                    ? studio.visibilityPrivateShort
                    : studio.visibilityTeamShort;

              return (
                <tr
                  key={agent.agentId}
                  data-testid={`agent-row-${agent.agentId}`}
                  className="transition-colors hover:bg-[var(--color-surface-hover)]"
                >
                  <td className="py-3 px-4">
                    <div className="flex items-start gap-2.5 min-w-0">
                      <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--color-badge-cobalt-bg)] text-[var(--color-primary-cobalt)]">
                        <OrciaIcon name="agents" size={14} />
                      </span>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-[var(--color-foreground)]">
                            {agent.name}
                          </span>
                          <code
                            data-testid={`agent-handle-${agent.agentId}`}
                            className="font-mono text-[11px] text-[var(--color-muted-foreground)]"
                          >
                            {displayedHandle}
                          </code>
                        </div>
                        <p className="mt-0.5 mb-0 max-w-md line-clamp-2 text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
                          {agent.roleMission}
                        </p>
                      </div>
                    </div>
                  </td>

                  <td className="py-3 px-3 whitespace-nowrap">
                    <StatusBadge
                      testId={`agent-visibility-badge-${agent.agentId}`}
                      label={originLabel}
                      tone={isPack ? "cobalt" : scope === "PRIVATE" ? "neutral" : "cyan"}
                    />
                  </td>

                  <td className="py-3 px-3 whitespace-nowrap">
                    <div className="inline-flex flex-wrap items-center gap-1.5">
                      <StatusBadge
                        testId={`agent-lifecycle-badge-${agent.agentId}`}
                        label={
                          isDraft ? studio.lifecycleDraftBadge : studio.lifecycleActiveBadge
                        }
                        tone={isDraft ? "amber" : "emerald"}
                      />
                      {testBenchStatus === "FAILED" ? (
                        <StatusBadge label={studio.benchFailedBadge} tone="crimson" />
                      ) : testBenchStatus === "PASSED" ? (
                        <StatusBadge label={studio.benchValidatedBadge} tone="emerald" />
                      ) : null}
                      {!isEnabled ? (
                        <StatusBadge label={studio.disabledWorkspaceBadge} tone="neutral" />
                      ) : null}
                      {agent.mcpExposed ? (
                        <StatusBadge label={studio.mcpActiveBadge} tone="cobalt" />
                      ) : null}
                    </div>
                  </td>

                  <td className="py-3 px-4 text-[11px] text-[var(--color-muted-foreground)]">
                    {attachedSkills.length === 0 ? (
                      <span>{studio.noAttachedSkillsLabel}</span>
                    ) : (
                      <div className="flex flex-wrap items-center gap-x-1.5 gap-y-0.5">
                        {attachedSkills.map((sk, idx) => (
                          <span key={sk.skillId} className="inline-flex items-center gap-1.5">
                            {idx > 0 ? <span className="text-[var(--color-border-strong)]">·</span> : null}
                            <span>{sk.name}</span>
                          </span>
                        ))}
                      </div>
                    )}
                  </td>

                  <td className="py-3 px-4 text-right whitespace-nowrap">
                    <div className="inline-flex items-center justify-end gap-1.5">
                      {!isPack && isDraft && onUpdateAgentLifecycle ? (
                        <button
                          type="button"
                          data-testid={`activate-agent-btn-${agent.agentId}`}
                          disabled={busyLifecycleId === agent.agentId}
                          title={studio.activateAgentButton}
                          aria-label={`${studio.activateAgentButton} ${agent.name}`}
                          onClick={() => {
                            void handleActivate(agent.agentId);
                          }}
                          className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-badge-cobalt-border)] bg-[var(--color-badge-cobalt-bg)] text-[var(--color-badge-cobalt-fg)] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          <OrciaIcon name="check" size={14} />
                        </button>
                      ) : null}

                      {onUseAgentInAssistant ? (
                        <button
                          type="button"
                          data-testid={`use-agent-in-assistant-btn-${agent.agentId}`}
                          disabled={isDraft}
                          title={isDraft ? studio.draftAgentDisabledHint : studio.useInAssistantButton}
                          aria-label={`${studio.useInAssistantButton} ${agent.name}`}
                          onClick={() => {
                            if (!isDraft) onUseAgentInAssistant(agent);
                          }}
                          className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-primary-cobalt)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:bg-[var(--color-badge-cobalt-bg)] disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          <OrciaIcon name="assistant" size={14} />
                        </button>
                      ) : null}

                      <button
                        type="button"
                        data-testid={`open-agent-detail-modal-btn-${agent.agentId}`}
                        title={studio.configureAndTestSixBlocksButton}
                        aria-label={`${studio.configureAndTestSixBlocksButton} ${agent.name}`}
                        onClick={() => onOpenDetailModal?.(agent)}
                        className={ICON_BTN_CLASS}
                      >
                        <OrciaIcon name="configuration" size={14} />
                      </button>

                      <button
                        type="button"
                        data-testid={`duplicate-agent-btn-${agent.agentId}`}
                        title={
                          isPack ? studio.duplicateAndCustomizeButton : studio.duplicateButton
                        }
                        aria-label={`${isPack ? studio.duplicateAndCustomizeButton : studio.duplicateButton} ${agent.name}`}
                        onClick={() => onDuplicateAgent?.(agent)}
                        className={ICON_BTN_CLASS}
                      >
                        <OrciaIcon name="copy" size={14} />
                      </button>

                      {isPack ? (
                        <button
                          type="button"
                          data-testid={`toggle-agent-enabled-btn-${agent.agentId}`}
                          disabled={true}
                          title={studio.mcpPackPresetReadOnlyHint}
                          aria-label={
                            isEnabled
                              ? studio.disableOnWorkspaceButton
                              : studio.enableOnWorkspaceButton
                          }
                          onClick={() => {
                            // PACK presets remain read-only; duplicate to customize.
                          }}
                          className={ICON_BTN_CLASS}
                        >
                          <OrciaIcon name={isEnabled ? "powerOff" : "power"} size={14} />
                        </button>
                      ) : (
                        <button
                          type="button"
                          data-testid={`delete-agent-btn-${agent.agentId}`}
                          title={labels.deleteAgentButtonLabel}
                          aria-label={`${labels.deleteAgentButtonLabel} ${agent.name}`}
                          onClick={() => {
                            void onDeleteAgent(agent.agentId);
                          }}
                          className={ICON_BTN_CLASS}
                        >
                          <OrciaIcon name="trash" size={14} />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
