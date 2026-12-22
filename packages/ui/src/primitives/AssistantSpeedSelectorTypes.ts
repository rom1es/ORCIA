import type React from "react";
import type { AssistantActiveStreamLabels } from "./AssistantActiveStreamContent";
import type {
  AssistantModelAndEffortPopoverLabels,
  UiAssistantAutocompleteSuggestion,
  UiAssistantEffortOption,
  UiAssistantModelOption,
} from "./AssistantModelAndEffortPopover";
import type {
  AssistantPromptPlusLabels,
  UiAssistantAttachedFileItem,
  UiAssistantAutocompleteOption,
  UiAssistantOrciaDocumentOption,
} from "./AssistantPromptPlusAndAutocomplete";
import type {
  AssistantResponseFooterLabels,
  UiAssistantRagCitationItem,
} from "./AssistantResponseFooterActionsAndCitations";
import type {
  UiInferenceEffort,
  UiInferenceTier,
} from "./InferenceTierAndEffortSelector";

export type {
  AssistantActiveStreamLabels,
  AssistantModelAndEffortPopoverLabels,
  AssistantPromptPlusLabels,
  AssistantResponseFooterLabels,
  UiAssistantAutocompleteSuggestion,
  UiAssistantEffortOption,
  UiAssistantModelOption,
};
export type UiAssistantSpeedMode =
  | "SPEED_1_FAST"
  | "SPEED_2_AGENT_TOOLS"
  | "SPEED_3_DEEP_AUDIT";

export type UiAssistantErrorKind =
  | "auth_expired"
  | "ai_unavailable"
  | "stream_error";

export interface UiThreeSpeedStepProgress {
  readonly stepCode: string;
  readonly label: string;
  readonly durationMs: number;
  readonly status: "COMPLETED" | "RUNNING";
  readonly connectorOrLens?: string | null;
  readonly intermediateOutput?: string | null;
}

export interface AssistantSpeedSelectorAndStreamViewLabels {
  readonly headerTitle: string;
  readonly speed1PillLabel: string;
  readonly speed2PillLabel: string;
  readonly speed3DeepAuditPillLabel: string;
  readonly cacheHitBadge: string;
  readonly cacheMissBadge: string;
  readonly nodesDeterministicLabel: string;
  readonly ttftBadgePrefix: string;
  readonly inputPlaceholder: string;
  readonly sendPromptCta: string;
  readonly toolsUnsupportedNotice?: string;
  readonly toolsUnsupportedBadge?: string;
  readonly deepenCta?: string;
  readonly deepenLowEvidenceCta?: string;
  readonly defaultWelcomeTitle: string;
  readonly stopGenerationAriaLabel: string;
  readonly sendTitle: string;
  readonly stopTitle: string;
  readonly followLiveResponseCta: string;
  readonly plusMenuAriaLabel: string;
  readonly durationMsUnit: string;
  readonly defaultGreetingPrompt: string;
  readonly activeFolderPrefix: string;
  readonly activeNoteAppliedText: string;
  readonly detachActiveFolderAriaLabel: string;
  readonly defaultModelOptions: readonly UiAssistantModelOption[];
  readonly stream: Omit<AssistantActiveStreamLabels, "responseFooter">;
  readonly responseFooter: AssistantResponseFooterLabels;
  readonly modelPopover: AssistantModelAndEffortPopoverLabels;
  readonly plusMenu: AssistantPromptPlusLabels;
}

export interface AssistantSpeedSelectorAndStreamViewProps {
  readonly workspaceId: string;
  readonly userId: string;
  readonly hat: string;
  readonly activeSpeed?: UiAssistantSpeedMode;
  readonly deepAuditPillActive?: boolean;
  readonly supportsTools?: boolean;
  readonly lowEvidence?: boolean;
  readonly selectedTier?: UiInferenceTier;
  readonly selectedEffort?: UiInferenceEffort;
  readonly modelOptions?: readonly UiAssistantModelOption[];
  readonly agentOptions?: readonly UiAssistantAutocompleteOption[];
  readonly skillOptions?: readonly UiAssistantAutocompleteOption[];
  readonly orciaDocuments?: readonly UiAssistantOrciaDocumentOption[];
  readonly ragCitations?: readonly UiAssistantRagCitationItem[];
  readonly autocompleteSuggestions?: readonly UiAssistantAutocompleteSuggestion[];
  readonly prefillPrompt?: string | null;
  readonly onPrefillConsumed?: () => void;
  readonly activeFolderTitle?: string | null;
  readonly activeFolderNotes?: string | null;
  readonly onClearActiveFolder?: () => void;
  readonly previousTurnsSlot?: React.ReactNode;
  readonly reflexiveTraceSlot?: React.ReactNode;
  readonly welcomeTitle?: string;
  readonly welcomeHeroSlot?: React.ReactNode;
  readonly showWelcomeHero?: boolean;
  readonly hideTechnicalCacheHeader?: boolean;
  readonly hideLegacySpeedPills?: boolean;
  readonly hideDuplicateCompletedStream?: boolean;
  readonly cacheHit?: boolean;
  readonly cacheLookupMs?: number;
  readonly nodes1To4DeterministicMs?: number;
  readonly ttftMs?: number;
  readonly stepProgress: readonly UiThreeSpeedStepProgress[];
  readonly streamedText?: string;
  readonly activeUserPrompt?: string;
  readonly isGenerating?: boolean;
  readonly initialElapsedSeconds?: number;
  readonly generationStopped?: boolean;
  readonly errorMessage?: string | null;
  readonly errorKind?: UiAssistantErrorKind | null;
  readonly errorSlot?: React.ReactNode;
  readonly reconnectCtaLabel?: string;
  readonly onReconnect?: () => void;
  readonly disabled?: boolean;
  readonly disabledReasonBanner?: React.ReactNode;
  readonly capabilityPillSlot?: React.ReactNode;
  readonly fullHeightCanvas?: boolean;
  readonly resetSignal?: number;
  readonly activeConversationId?: string | null;
  readonly labels: AssistantSpeedSelectorAndStreamViewLabels;
  readonly onOpenFoldersFromPlus?: () => void;
  readonly onStopGeneration?: () => void;
  readonly onRegenerateLastTurn?: () => void;
  readonly onSaveDraftFromResponse?: (content: string) => void;
  readonly onContinueInProcessFromResponse?: (content: string) => void;
  readonly onInspectCitation?: (
    source: UiAssistantRagCitationItem,
    index: number,
  ) => void;
  readonly currentTurnFeedback?: "LIKE" | "DISLIKE" | null;
  readonly onFeedbackLastTurn?: (feedback: "LIKE" | "DISLIKE" | null) => void;
  readonly onDeepenLastTurn?: () => void;
  readonly onSendTurn?: (payload: {
    userPrompt: string;
    requestedSpeed: UiAssistantSpeedMode;
    deepAuditPillActive: boolean;
    requestedTier?: UiInferenceTier;
    thinkingEffort?: UiInferenceEffort;
    attachedFiles?: readonly UiAssistantAttachedFileItem[];
  }) => void;
}
