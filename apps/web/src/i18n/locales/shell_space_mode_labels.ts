import type { ContextualShellLabels } from "@orcia/ui";

export interface SpaceRouteGuardLabels {
  readonly accessDeniedTitle: string;
  readonly accessDeniedBody: string;
  readonly notFoundTitle: string;
  readonly notFoundBody: string;
  readonly probeErrorTitle: string;
  readonly retryCta: string;
  readonly backToCockpitCta: string;
}

export interface CreateSpaceModalLabels {
  readonly title: string;
  readonly closeLabel: string;
  readonly nameLabel: string;
  readonly namePlaceholder: string;
  readonly nameRequiredError: string;
  readonly billingTeamLabel: string;
  readonly billingTeamPlaceholder: string;
  readonly noBillingTeamHint: string;
  readonly configureTeamCta: string;
  readonly zeroPacksHint: string;
  readonly cancelCta: string;
  readonly submitCta: string;
  readonly submittingCta: string;
  readonly errorContext: string;
}

export interface SpacePacksPageHeaderLabels {
  readonly title: string;
  readonly subtitle: string;
  readonly badgeLabel: string;
  readonly copyRequestTemplate: string;
}

export interface SpaceSecondaryViewsLabels {
  readonly sourcesTitle: string;
  readonly sourcesSubtitle: string;
  readonly sourcesMissingPackPrereqPrefix: string;
  readonly sourcesMissingPackPrereqSuffix: string;
  readonly sourcesViewPacksCta: string;
  readonly deliverablesTitle: string;
  readonly deliverablesSubtitle: string;
  readonly reviewsTitle: string;
  readonly reviewsSubtitle: string;
  readonly glossaryTitle: string;
  readonly glossarySubtitle: string;
  readonly settingsTitle: string;
  readonly settingsSubtitle: string;
  readonly settingsBadgeTeam: string;
  readonly settingsBadgePersonal: string;
  readonly settingsTabsAriaLabel: string;
  readonly settingsTabGeneral: string;
  readonly settingsTabMembers: string;
}

export interface PackSlotUnboundAlertLabels {
  readonly title: string;
  readonly bodyTemplate: string;
  readonly genericBody: string;
  readonly connectSourcesCta: string;
}

export {
  CONTEXTUAL_SHELL_FR_LABELS,
  CREATE_SPACE_MODAL_FR_LABELS,
  PACK_SLOT_UNBOUND_ALERT_FR_LABELS,
  SPACE_PACKS_HEADER_FR_LABELS,
  SPACE_ROUTE_GUARD_FR_LABELS,
  SPACE_SECONDARY_VIEWS_FR_LABELS,
} from "./shell_space_mode_labels_fr";
export {
  CONTEXTUAL_SHELL_EN_LABELS,
  CREATE_SPACE_MODAL_EN_LABELS,
  PACK_SLOT_UNBOUND_ALERT_EN_LABELS,
  SPACE_PACKS_HEADER_EN_LABELS,
  SPACE_ROUTE_GUARD_EN_LABELS,
  SPACE_SECONDARY_VIEWS_EN_LABELS,
} from "./shell_space_mode_labels_en";
export type { ContextualShellLabels };
