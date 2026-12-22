import React, { useState } from "react";
import {
  resolveAgentLifecycleAndBenchStatus,
  type UiAgentHumanPartnerRole,
  type UiAgentOutputContractFormat,
  type UiAgentPosture,
} from "./AgentGovernanceTypesAndDefaults";
import {
  AgentStudioCardBadgesRow,
  AgentStudioGovernancePassport,
} from "./AgentStudioCardBadgesAndPassport";
import type { AgentStudioCardItemProps } from "./AgentStudioCardTypes";
import type {
  UiAgentSkillVisibilityScope,
  UiAgentThinkingLevel,
} from "./AgentsAndSkillsTypes";
import { FormattedMarkdownContent } from "./FormattedMarkdownContent";
import { OrciaIcon } from "./icons";

export type { AgentStudioCardItemProps };

export const AgentStudioCardItem: React.FC<AgentStudioCardItemProps> = ({
  agent,
  skills,
  labels,
  onDeleteAgent,
  onDuplicateAgent,
  onToggleAgentEnabled,
  onUpdateAgentLifecycle,
  onOpenDetailModal,
  onUpdateAgentThinkingLevel,
  onUpdateAgentVisibility,
  onUseAgentInAssistant,
}) => {
  const [copiedHandle, setCopiedHandle] = useState(false);
  const [autosavedBadgeVisible, setAutosavedBadgeVisible] = useState(false);
  const [isUpdatingLifecycle, setIsUpdatingLifecycle] = useState(false);
  const studio = labels.studio;

  const visibilityScope: UiAgentSkillVisibilityScope = agent.visibilityScope ?? "TEAM";
  const isPack = visibilityScope === "PACK";
  const isEnabled = agent.enabledOnWorkspace !== false;
  const posture: UiAgentPosture = agent.posture ?? "PRODUCER";
  const partnerRole: UiAgentHumanPartnerRole = agent.humanPartnerRole ?? "PO_PM";
  const outputFormat: UiAgentOutputContractFormat =
    agent.outputContractFormat ?? "markdown_structure";
  const writePreviewRequired = agent.writePreviewRequired !== false;
  const { lifecycleStatus, testBenchStatus } = resolveAgentLifecycleAndBenchStatus(agent);
  const isDraft = lifecycleStatus === "DRAFT";
  const attachedSkills = skills.filter((sk) => agent.skillIds.includes(sk.skillId));

  const displayedHandle =
    agent.isColliding && agent.qualifiedRef ? agent.qualifiedRef : agent.handle;

  const handleCopyHandle = () => {
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(displayedHandle).catch((err: unknown) => {
        if (typeof console !== "undefined") {
          console.debug(
            "[orcia:clipboard]",
            err instanceof Error ? err.message : String(err),
          );
        }
      });
    }
    setCopiedHandle(true);
  };

  const handleToggleVisibilityClick = async (): Promise<void> => {
    if (isPack || !onUpdateAgentVisibility) return;
    const nextScope: UiAgentSkillVisibilityScope =
      visibilityScope === "PRIVATE" ? "TEAM" : "PRIVATE";
    const ok = await onUpdateAgentVisibility(agent.agentId, nextScope);
    if (ok !== false) setAutosavedBadgeVisible(true);
  };

  const handleUpdateThinkingClick = async (lvl: UiAgentThinkingLevel): Promise<void> => {
    if (isPack || !onUpdateAgentThinkingLevel) return;
    const ok = await onUpdateAgentThinkingLevel(agent.agentId, lvl);
    if (ok !== false) setAutosavedBadgeVisible(true);
  };

  const handleActivateAgentClick = async (): Promise<void> => {
    if (isPack || !isDraft || !onUpdateAgentLifecycle || isUpdatingLifecycle) return;
    setIsUpdatingLifecycle(true);
    try {
      await onUpdateAgentLifecycle(agent.agentId, "ACTIVE");
    } catch (err: unknown) {
      console.error("[ORCIA] Failed to activate agent:", err);
    } finally {
      setIsUpdatingLifecycle(false);
    }
  };

  return (
    <article
      data-testid={`agent-card-${agent.agentId}`}
      className="flex flex-col justify-between gap-3.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-4 text-xs shadow-[var(--shadow-card)] transition-colors hover:border-[var(--color-badge-cobalt-border)]"
    >
      <div className="space-y-2.5">
      <AgentStudioCardBadgesRow
        agent={agent}
        labels={labels}
        visibilityScope={visibilityScope}
        isPack={isPack}
        isEnabled={isEnabled}
        posture={posture}
        partnerRole={partnerRole}
        lifecycleStatus={lifecycleStatus}
        testBenchStatus={testBenchStatus}
        copiedHandle={copiedHandle}
        autosavedBadgeVisible={autosavedBadgeVisible}
        onCopyHandle={handleCopyHandle}
        onToggleVisibility={() => {
          void handleToggleVisibilityClick();
        }}
        onUpdateThinkingLevel={(lvl) => {
          void handleUpdateThinkingClick(lvl);
        }}
      />

      <div className="space-y-2">
        <p className="m-0 line-clamp-2 leading-relaxed text-[var(--color-muted-foreground)]">
          {agent.roleMission}
        </p>

        <AgentStudioGovernancePassport
          agent={agent}
          labels={labels}
          outputFormat={outputFormat}
          writePreviewRequired={writePreviewRequired}
        />

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="font-medium text-[var(--color-muted-foreground)]">
            {labels.attachedSkillsLabel} :
          </span>
          {attachedSkills.length === 0 ? (
            <span className="text-[11px] text-[var(--color-muted-foreground)]">
              {studio.noAttachedSkillsLabel}
            </span>
          ) : (
            attachedSkills.map((sk) => (
              <span
                key={sk.skillId}
                className="inline-flex items-center gap-1 rounded-full border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2 py-0.5 text-[11px]"
              >
                <OrciaIcon name="tools" size={11} /> {sk.name} (
                <code className="font-mono text-[10px]">{sk.commandHandle}</code>)
              </span>
            ))
          )}
          <button
            type="button"
            onClick={() => onOpenDetailModal?.(agent)}
            className="rounded border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-foreground)] transition-colors hover:border-[var(--color-badge-cobalt-border)]"
          >
            {studio.manageBlocksButton}
          </button>
        </div>
      </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-3">
        <div className="flex flex-wrap items-center gap-2">
          {!isPack && isDraft && onUpdateAgentLifecycle && (
            <button
              type="button"
              data-testid={`activate-agent-btn-${agent.agentId}`}
              disabled={isUpdatingLifecycle}
              onClick={() => {
                void handleActivateAgentClick();
              }}
              className="orcia-ds-btn orcia-ds-btn-primary text-[11px] disabled:opacity-50"
            >
              <OrciaIcon name="check" /> {studio.activateAgentButton}
            </button>
          )}
          {onUseAgentInAssistant && (
            <button
              type="button"
              data-testid={`use-agent-in-assistant-btn-${agent.agentId}`}
              disabled={isDraft}
              title={isDraft ? studio.draftAgentDisabledHint : undefined}
              onClick={() => {
                if (!isDraft) onUseAgentInAssistant(agent);
              }}
              className="orcia-ds-btn orcia-ds-btn-cobalt-outline text-[11px] disabled:opacity-50"
            >
              <OrciaIcon name="assistant" /> {studio.useInAssistantButton}
            </button>
          )}
          <button
            type="button"
            data-testid={`open-agent-detail-modal-btn-${agent.agentId}`}
            onClick={() => onOpenDetailModal?.(agent)}
            className="orcia-ds-btn orcia-ds-btn-secondary text-[11px]"
          >
            <OrciaIcon name="configuration" />{" "}
            {studio.configureAndTestSixBlocksButton}
          </button>
          {isDraft && (
            <span
              data-testid={`agent-draft-hint-${agent.agentId}`}
              className="text-[11px] text-[var(--orcia-text-secondary)]"
            >
              {studio.draftAgentDisabledHint}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isPack ? (
            <>
              <button
                type="button"
                data-testid={`duplicate-agent-btn-${agent.agentId}`}
                onClick={() => onDuplicateAgent?.(agent)}
                className="orcia-ds-btn orcia-ds-btn-secondary text-[11px]"
              >
                <OrciaIcon name="copy" /> {studio.duplicateAndCustomizeButton}
              </button>
              <button
                type="button"
                data-testid={`toggle-agent-enabled-btn-${agent.agentId}`}
                disabled={isPack}
                title={isPack ? studio.mcpPackPresetReadOnlyHint : undefined}
                onClick={() => {
                  if (!isPack) void onToggleAgentEnabled?.(agent.agentId, !isEnabled);
                }}
                className="orcia-ds-btn orcia-ds-btn-secondary text-[11px] disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {isEnabled
                  ? studio.disableOnWorkspaceButton
                  : studio.enableOnWorkspaceButton}
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                data-testid={`duplicate-agent-btn-${agent.agentId}`}
                onClick={() => onDuplicateAgent?.(agent)}
                className="orcia-ds-btn orcia-ds-btn-secondary text-[11px]"
              >
                <OrciaIcon name="copy" /> {studio.duplicateButton}
              </button>
              <button
                type="button"
                data-testid={`delete-agent-btn-${agent.agentId}`}
                onClick={() => onDeleteAgent(agent.agentId)}
                className="orcia-ds-btn orcia-ds-btn-secondary text-[11px]"
              >
                {labels.deleteAgentButtonLabel}
              </button>
            </>
          )}
        </div>
      </div>

      {agent.lastExecutionOutput && (
        <div
          data-testid={`agent-execution-output-${agent.agentId}`}
          className="rounded border border-[var(--color-border)] bg-[var(--color-surface-base)] p-2.5"
        >
          <FormattedMarkdownContent
            content={agent.lastExecutionOutput}
            copyLabel={studio.copyCodeLabel}
            copiedLabel={studio.copiedShortLabel}
          />
        </div>
      )}
    </article>
  );
};
