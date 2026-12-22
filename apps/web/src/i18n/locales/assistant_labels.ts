import type {
  AssistantApprovalRequiredCardLabels,
  AssistantCitationPillsAndArtifactCardLabels,
  AssistantFoldersAndCollaborativeThreadViewLabels,
  AssistantGovernanceModalAndStudioLabels,
  AssistantSpeedSelectorAndStreamViewLabels,
  AssistantToolCallTraceLabels,
} from "@orcia/ui";

export interface AssistantDictionarySection {
  readonly assistantGovernance: AssistantGovernanceModalAndStudioLabels;
  readonly assistantSpeedStream: AssistantSpeedSelectorAndStreamViewLabels;
  readonly assistantCitations: AssistantCitationPillsAndArtifactCardLabels;
  readonly assistantFolders: AssistantFoldersAndCollaborativeThreadViewLabels;
  readonly assistantFoldersSync: {
    readonly workspaceRequired: string;
    readonly loadFailed: (detail: string) => string;
    readonly saveFailed: (detail: string) => string;
  };
  readonly assistantNoEmbeddingModel: {
    readonly bannerTitle: string;
    readonly bannerDescription: string;
    readonly configureCta: string;
  };
  readonly assistantNoChatModel: {
    readonly bannerTitle: string;
    readonly bannerDescription: string;
    readonly configureCta: string;
    readonly contactAdminGuidance: string;
  };
  readonly assistantRagNotice: {
    readonly noEmbeddingTitle: string;
    readonly noEmbeddingDescription: string;
    readonly configureEmbeddingCta: string;
    readonly contactAdminGuidance: string;
    readonly reindexingTitle: string;
    readonly reindexingDescription: string;
    readonly reindexFailedTitle: string;
    readonly reindexFailedDescription: string;
    readonly relaunchReindexCta: string;
    readonly checkEmbeddingCta: string;
  };
  readonly assistantStreamErrors: {
    readonly sessionExpiredMessage: string;
    readonly reconnectCta: string;
    readonly aiUnavailableMessage: (detail?: string) => string;
  };
  readonly assistantToolTrace: AssistantToolCallTraceLabels;
  readonly assistantApprovalCard: AssistantApprovalRequiredCardLabels;
  readonly assistantCapabilityPill: {
    readonly noChatModelLabel: string;
    readonly toolsActiveBadge: string;
    readonly toolsDirectOnlyBadge: string;
    readonly embeddingsReadyBadge: string;
    readonly embeddingsInactiveBadge: string;
    readonly embeddingsReindexingTemplate: string;
    readonly embeddingsReindexFailedBadge: string;
    readonly configureInAdminCta: string;
    readonly copyRequestCta: string;
    readonly copiedRequestFeedback: string;
    readonly copyRequestTemplate: string;
    readonly popoverTitle: string;
    readonly closePopoverAriaLabel: string;
    readonly popoverModelLabel: string;
    readonly popoverToolsLabel: string;
    readonly popoverToolsEnabled: string;
    readonly popoverToolsDisabled: string;
    readonly popoverRagLabel: string;
    readonly popoverRagReadyTemplate: string;
    readonly popoverRagUnconfigured: string;
    readonly popoverReindexErrorLabel: string;
    readonly nonAdminGuidance: string;
  };
}

export { ASSISTANT_FR_LABELS } from "./assistant_labels_fr";
export { ASSISTANT_EN_LABELS } from "./assistant_labels_en";
