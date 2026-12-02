import {
  AssistantGovernanceModalAndStudio,
  type UiAssembledLayerItem,
  type UiAssistantPromptTelemetryRecord,
} from "@orcia/ui";
import React from "react";
import type { TranslationDictionary } from "../../i18n/types";
import type { SavedAssistantGovernancePrefs } from "./assistantFoldersAndPrefsStore";

export interface InboxAuxiliaryPanelsProps {
  readonly activeWorkspaceId: string;
  readonly governanceOpen: boolean;
  readonly governancePrefs: SavedAssistantGovernancePrefs;
  readonly canEditWorkspaceLayer: boolean;
  readonly mcpFrozenByUpperLayer: boolean;
  readonly mcpIdeConfigJson: string;
  readonly assembledLayers: readonly UiAssembledLayerItem[];
  readonly promptTelemetryLog: readonly UiAssistantPromptTelemetryRecord[];
  readonly dictionary: TranslationDictionary;
  readonly setGovernanceOpen: (open: boolean) => void;
  readonly setGovernanceFeedback: (msg: string | null) => void;
  readonly governanceModalError?: string | null;
  readonly onClearGovernanceModalError?: () => void;
  readonly onSaveUserPreferences: (payload: {
    responseTone: SavedAssistantGovernancePrefs["responseTone"];
    favoriteFormat: SavedAssistantGovernancePrefs["favoriteFormat"];
    defaultHat: string;
    personalInstructions: string;
  }) => Promise<boolean>;
  readonly onSaveWorkspaceSettings: (payload: {
    workspaceInstructions: string;
    mcpExposeAssistant: boolean;
  }) => Promise<boolean>;
}

/**
 * Assistant governance modal host. Folder UI is paused per D3 / ACTION_ITEM-33.1
 * and unrequested auto-generated draft cards are removed per Story 33.3.
 */
export function InboxAuxiliaryPanels({
  activeWorkspaceId,
  governanceOpen,
  governancePrefs,
  canEditWorkspaceLayer,
  mcpFrozenByUpperLayer,
  mcpIdeConfigJson,
  assembledLayers,
  promptTelemetryLog,
  dictionary,
  setGovernanceOpen,
  setGovernanceFeedback,
  governanceModalError = null,
  onClearGovernanceModalError,
  onSaveUserPreferences,
  onSaveWorkspaceSettings,
}: InboxAuxiliaryPanelsProps): React.JSX.Element {
  const flowCopy = dictionary.featureInboxAssistant.assistantFlow;
  return (
    <>
      {governanceOpen ? (
        <AssistantGovernanceModalAndStudio
          workspaceId={activeWorkspaceId}
          canEditWorkspaceLayer={canEditWorkspaceLayer}
          initialUserTone={governancePrefs.responseTone}
          initialUserFormat={governancePrefs.favoriteFormat}
          initialDefaultHat={governancePrefs.defaultHat}
          initialPersonalInstructions={governancePrefs.personalInstructions}
          initialWorkspaceInstructions={governancePrefs.workspaceInstructions}
          initialMcpExposed={governancePrefs.mcpExposeAssistant}
          mcpFrozenByUpperLayer={mcpFrozenByUpperLayer}
          mcpIdeConfigJson={mcpIdeConfigJson}
          assembledLayers={assembledLayers}
          promptTelemetryLog={promptTelemetryLog}
          saveError={governanceModalError}
          labels={dictionary.assistantGovernance}
          onSaveUserPreferences={onSaveUserPreferences}
          onSaveWorkspaceSettings={onSaveWorkspaceSettings}
          onClearSaveError={onClearGovernanceModalError}
          onCopyMcpConfig={(jsonText) => {
            if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
              void navigator.clipboard.writeText(jsonText).catch((err: unknown) => {
                console.warn("[orcia:assistant.copyMcp]", err instanceof Error ? err.message : String(err));
              });
            }
            setGovernanceFeedback(flowCopy.mcpConfigCopiedBanner);
          }}
          onClose={() => {
            onClearGovernanceModalError?.();
            setGovernanceOpen(false);
          }}
        />
      ) : null}
    </>
  );
}
