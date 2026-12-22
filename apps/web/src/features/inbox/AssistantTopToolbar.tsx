import { OrciaIcon, OrciaIntegratedPageHeader } from "@orcia/ui";
import React from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";

export interface AssistantTopToolbarProps {
  readonly isFr: boolean;
  readonly savedCount: number;
  readonly historyDrawerOpen: boolean;
  readonly governanceModalTitle: string;
  readonly alertSlot?: React.ReactNode;
  readonly onNewConversation: () => void;
  readonly onToggleHistoryDrawer: () => void;
  readonly onToggleGovernanceModal: () => void;
  readonly onOpenHelpSection: (sectionId: string) => void;
}

export function AssistantTopToolbar({
  savedCount,
  historyDrawerOpen,
  governanceModalTitle,
  alertSlot,
  onNewConversation,
  onToggleHistoryDrawer,
  onToggleGovernanceModal,
}: AssistantTopToolbarProps): React.JSX.Element {
  const { dictionary } = useI18n();
  const tbCopy = dictionary.featureInboxAssistant.toolbar;
  const pageCopy = dictionary.modulePages.inbox;

  const historyLabel =
    savedCount > 0
      ? formatI18nTemplate(tbCopy.historyDrawerCountTemplate, { count: savedCount })
      : tbCopy.historyDrawerToggleLabel;

  return (
    <OrciaIntegratedPageHeader
      compact={true}
      testId="assistant-page-header"
      icon="assistant"
      title={pageCopy.uriBadgeExample}
      subtitle={pageCopy.subtitle}
      secondaryActions={
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            data-testid="assistant-history-drawer-toggle-btn"
            aria-expanded={historyDrawerOpen}
            aria-pressed={historyDrawerOpen}
            onClick={onToggleHistoryDrawer}
            className={`orcia-ds-btn orcia-ds-btn-sm orcia-ds-nowrap ${
              historyDrawerOpen ? "orcia-ds-btn-secondary" : "orcia-ds-btn-ghost"
            }`}
          >
            <OrciaIcon name="clock" size={14} />
            <span>{historyLabel}</span>
          </button>
          <button
            type="button"
            data-testid="assistant-open-governance-btn"
            onClick={onToggleGovernanceModal}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap"
          >
            <OrciaIcon name="configuration" size={14} />
            <span>{governanceModalTitle}</span>
          </button>
        </div>
      }
      primaryAction={
        <button
          type="button"
          data-testid="assistant-new-conversation-btn"
          onClick={onNewConversation}
          className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap"
        >
          <OrciaIcon name="plus" size={14} />
          <span>{tbCopy.newConversationBtn}</span>
        </button>
      }
      alertSlot={alertSlot}
    />
  );
}
