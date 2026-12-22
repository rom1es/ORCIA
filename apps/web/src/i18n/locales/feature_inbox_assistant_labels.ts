import type { UiAssistantAutocompleteOption } from "@orcia/ui";

export interface FeatureInboxAssistantDictionary {
  readonly notificationsCenter: {
    readonly directClaimPrefix: string;
    readonly inboxReviewStepLabel: string;
    readonly title: string;
    readonly liveStreamBadge: string;
    readonly restSyncBadge: string;
    readonly filterAll: string;
    readonly filterPersonal: string;
    readonly filterTeam: string;
    readonly loadingText: string;
    readonly emptyText: string;
    readonly loadErrorTemplate: string;
    readonly claimErrorTemplate: string;
    readonly releaseErrorTemplate: string;
  };
  readonly toolbar: {
    readonly tabsAriaLabel: string;
    readonly activeDiscussionTab: string;
    readonly newConversationBtn: string;
    readonly savedConversationsLabel: string;
    readonly savedConversationsCountTemplate: string;
    readonly foldersLabel: string;
    readonly foldersCountTemplate: string;
    readonly historyDrawerTitle: string;
    readonly historyDrawerToggleLabel: string;
    readonly historyDrawerCountTemplate: string;
    readonly closeHistoryDrawerLabel: string;
  };
  readonly savedConversations: {
    readonly panelTitle: string;
    readonly panelTitleCountTemplate: string;
    readonly emptyText: string;
    readonly turnSingular: string;
    readonly turnPlural: string;
    readonly deleteBtn: string;
    readonly deleteConversationTooltip: string;
    readonly defaultThreadTitle: string;
    readonly defaultNewDiscussionTitle: string;
    readonly defaultModelLabel: string;
  };
  readonly assistantFlow: {
    readonly welcomeTitle: string;
    readonly collaborativeMessageAddedTemplate: string;
    readonly mcpConfigCopiedBanner: string;
    readonly folderCreatedTemplate: string;
    readonly folderNotesSavedBanner: string;
    readonly folderVisibilityUpdatedTemplate: string;
    readonly attachmentHeader: string;
    readonly explorationGroupLabel: string;
    readonly callingToolTemplate: string;
    readonly toolResultTemplate: string;
    readonly modelReasoningLabel: string;
    readonly modelReasoningInProgressLabel: string;
    readonly actionPendingApprovalLabel: string;
    readonly streamProviderErrorFallback: string;
    readonly fastEffortLabel: string;
    readonly deepEffortLabel: string;
    readonly standardEffortLabel: string;
    readonly feedbackErrorContext: string;
    readonly turnErrorContext: string;
    readonly governanceErrorContext: string;
    readonly personalPrefsSavedBanner: string;
    readonly workspaceSettingsSavedBanner: string;
    readonly draftSavedBanner: string;
  };
  readonly autocomplete: {
    readonly configuredModelSubtitle: string;
    readonly tierSimpleTitle: string;
    readonly tierSimpleSubtitle: string;
    readonly tierMediumTitle: string;
    readonly tierMediumSubtitle: string;
    readonly tierComplexTitle: string;
    readonly tierComplexSubtitle: string;
    readonly badgePrivate: string;
    readonly badgeTeam: string;
    readonly badgePackDefault: string;
    readonly sdlcArchitectName: string;
    readonly sdlcArchitectDesc: string;
    readonly sdlcAnalystName: string;
    readonly sdlcAnalystDesc: string;
    readonly sdlcReviewName: string;
    readonly sdlcReviewDesc: string;
    readonly defaultAgents: readonly UiAssistantAutocompleteOption[];
    readonly defaultSkills: readonly UiAssistantAutocompleteOption[];
  };
  readonly emptyState: {
    readonly title: string;
    readonly subtitle: string;
    readonly zeroPacksTitle: string;
    readonly zeroPacksManagerBody: string;
    readonly zeroPacksMemberBody: string;
    readonly activatePacksCta: string;
    readonly copyRequestCta: string;
    readonly copyRequestTemplate: string;
    readonly copyRequestCopiedBanner: string;
  };
  readonly citations: {
    readonly serverVerifiedSourcesTemplate: string;
    readonly folderTitleTemplate: string;
    readonly defaultDraftTitle: string;
    readonly defaultResponseDraftTitle: string;
  };
  readonly processPicker: {
    readonly title: string;
    readonly description: string;
    readonly closeLabel: string;
    readonly loadingLabel: string;
    readonly emptyNoPacksBody: string;
    readonly emptyNoProcessesBody: string;
    readonly activatePacksCta: string;
    readonly humanGateLabel: string;
    readonly errorContext: string;
  };
}
