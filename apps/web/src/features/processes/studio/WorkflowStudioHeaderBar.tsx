import {
  OrciaAlertBanner,
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  StatusBadge,
} from "@orcia/ui";
import React from "react";
import { formatI18nTemplate, resolveDictionaryForFlag } from "../../../i18n";
import type { WorkflowDefinitionV2Item } from "../processStudioV2Data";

export type StudioViewMode = "design" | "canvas" | "history" | "what_if" | "yaml";

export interface StudioStatusBannerState {
  readonly message: string;
  readonly tone: "success" | "error";
}

export interface WorkflowStudioHeaderBarProps {
  readonly workflow: WorkflowDefinitionV2Item;
  readonly viewMode: StudioViewMode;
  readonly isFr: boolean;
  readonly statusBanner: StudioStatusBannerState | null;
  readonly hasActiveAutonomyContract: boolean;
  readonly autonomyButtonLabel: string;
  readonly autonomyActiveBadgeLabel: string;
  readonly triggersButtonLabel: string;
  readonly activeTriggersCount: number;
  readonly publishDisabledReason?: string | null;
  readonly showCopilot?: boolean;
  readonly onToggleCopilot?: () => void;
  readonly onBackToHub: () => void;
  readonly onOpenParentVsm: () => void;
  readonly onSelectViewMode: (mode: StudioViewMode) => void;
  readonly onSaveAsDraft: () => void;
  readonly onPublishWorkflow: () => void;
  readonly onOpenRunDrawer: () => void;
  readonly onOpenHelpSection: (sectionId: string) => void;
  readonly onOpenAutonomyContract: () => void;
  readonly onOpenTriggers: () => void;
}

export function WorkflowStudioHeaderBar({
  workflow,
  viewMode,
  isFr,
  statusBanner,
  hasActiveAutonomyContract,
  autonomyButtonLabel,
  autonomyActiveBadgeLabel,
  triggersButtonLabel,
  activeTriggersCount,
  publishDisabledReason = null,
  showCopilot = false,
  onToggleCopilot,
  onBackToHub,
  onOpenParentVsm,
  onSelectViewMode,
  onSaveAsDraft,
  onPublishWorkflow,
  onOpenRunDrawer,
  onOpenAutonomyContract,
  onOpenTriggers,
}: WorkflowStudioHeaderBarProps) {
  const dict = resolveDictionaryForFlag(isFr);
  const copy = dict.processStudioUi.studio;
  const studio2d = dict.processStudio2d.canvas;
  const isPublished = workflow.status === "published";
  const versionBadgeLabel = isPublished
    ? formatI18nTemplate(copy.activeVersionBadgeTemplate, {
        version: workflow.version,
      })
    : formatI18nTemplate(copy.draftVersionBadgeTemplate, {
        version: workflow.version,
      });

  return (
    <OrciaIntegratedPageHeader
      testId="workflow-studio-header"
      icon="processes"
      title={formatI18nTemplate(copy.studioTitleTemplate, { title: workflow.title })}
      contextBadge={
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusBadge
            testId="studio-workflow-version-badge"
            tone={isPublished ? "emerald" : "amber"}
            pill
            label={versionBadgeLabel}
          />
          {hasActiveAutonomyContract ? (
            <StatusBadge
              testId="studio-autonomy-contract-active-badge"
              tone="cyan"
              pill
              label={autonomyActiveBadgeLabel}
            />
          ) : null}
        </div>
      }
      secondaryActions={
        <>
          <button
            type="button"
            data-testid="studio-back-to-hub-btn"
            onClick={onBackToHub}
            className="orcia-ds-btn-secondary"
          >
            {copy.backToProcessesBtn}
          </button>
          {workflow.vsm_step_num ? (
            <button
              type="button"
              data-testid="studio-open-parent-vsm-btn"
              onClick={onOpenParentVsm}
              className="orcia-ds-btn-secondary inline-flex items-center gap-1.5"
            >
              <OrciaIcon name="compass" size={14} />
              <span>
                {formatI18nTemplate(copy.viewStepInVsmTemplate, {
                  step: workflow.vsm_step_num,
                })}
              </span>
            </button>
          ) : null}
        </>
      }
      actions={
        <>
          {onToggleCopilot ? (
            <button
              type="button"
              data-testid="studio-toggle-copilot-btn"
              aria-pressed={showCopilot}
              onClick={onToggleCopilot}
              className="orcia-ds-btn-secondary inline-flex items-center gap-1.5"
            >
              <OrciaIcon name="sparkles" size={14} />
              <span>{copy.copilotTitle}</span>
            </button>
          ) : null}
          <button
            type="button"
            data-testid="studio-autonomy-contract-btn"
            onClick={onOpenAutonomyContract}
            className="orcia-ds-btn-secondary inline-flex items-center gap-1.5"
          >
            <OrciaIcon name="shield" size={14} />
            <span>{autonomyButtonLabel}</span>
          </button>
          <button
            type="button"
            data-testid="studio-triggers-btn"
            onClick={onOpenTriggers}
            className="orcia-ds-btn-secondary inline-flex items-center gap-1.5"
          >
            <OrciaIcon name="lightning" size={14} />
            <span>
              {activeTriggersCount > 0
                ? `${triggersButtonLabel} (${activeTriggersCount})`
                : triggersButtonLabel}
            </span>
          </button>
          <button
            type="button"
            data-testid="studio-save-draft-btn"
            onClick={onSaveAsDraft}
            className="orcia-ds-btn-secondary"
          >
            {copy.saveDraftBtn}
          </button>
          <button
            type="button"
            data-testid="studio-publish-workflow-btn"
            disabled={Boolean(publishDisabledReason)}
            title={publishDisabledReason ?? undefined}
            onClick={onPublishWorkflow}
            className="orcia-ds-btn-secondary disabled:cursor-not-allowed disabled:opacity-50"
          >
            {copy.publishBtn}
          </button>
        </>
      }
      primaryAction={
        <button
          type="button"
          data-testid="studio-launch-interactive-run-btn"
          onClick={onOpenRunDrawer}
          className="orcia-ds-btn-primary inline-flex items-center gap-1.5"
        >
          <OrciaIcon name="play" size={14} />
          <span>{copy.testRunBtn}</span>
        </button>
      }
      tabs={
        <OrciaTabStrip<StudioViewMode>
          variant="underline"
          ariaLabel={copy.viewModesAriaLabel}
          testId="studio-view-mode-tabs"
          activeTabId={viewMode}
          onSelectTab={onSelectViewMode}
          tabs={[
            {
              key: "canvas",
              testId: "studio-view-mode-canvas",
              label: studio2d.tabCanvas2d,
            },
            {
              key: "design",
              testId: "studio-view-mode-design",
              label: copy.tabStepsAndRules,
            },
            {
              key: "history",
              testId: "studio-view-mode-history",
              label: studio2d.tabHistory,
            },
            {
              key: "what_if",
              testId: "studio-view-mode-whatif",
              label: copy.tabSimulateImpact,
            },
            {
              key: "yaml",
              testId: "studio-view-mode-yaml",
              label: copy.tabSpecification,
            },
          ]}
        />
      }
      alertSlot={
        statusBanner ? (
          <OrciaAlertBanner
            tone={statusBanner.tone === "error" ? "crimson" : "emerald"}
            role={statusBanner.tone === "error" ? "alert" : "status"}
            testId="studio-status-banner"
          >
            {statusBanner.message}
          </OrciaAlertBanner>
        ) : undefined
      }
    />
  );
}
