import type {
  ContextualShellLabels,
  CreateSpaceModalLabels,
  PackSlotUnboundAlertLabels,
  SpacePacksPageHeaderLabels,
  SpaceRouteGuardLabels,
  SpaceSecondaryViewsLabels,
} from "./shell_space_mode_labels";

export const CONTEXTUAL_SHELL_EN_LABELS: ContextualShellLabels = {
  platformGroupLabel: "Platform",
  mySpacesGroupLabel: "My Spaces",
  personalSpaceLabel: "My Personal Space",
  backToPlatformLabel: "Back to Platform",
  newSpaceLabel: "New space",
  filterSpacesPlaceholder: "Filter spaces…",
  noSpacesMatchLabel: "No matching spaces.",
  spaceWorkGroupLabel: "MY WORK",
  spaceConfigGroupLabel: "CONFIGURATION",
  switchSpaceAriaLabel: "Switch space",
  platformSections: {
    cockpit: "Cockpit",
    organization: "My Organization",
    glossary: "My Glossary",
    finops: "FinOps",
    admin: "Administration",
    help: "Help",
  },
  spaceSections: {
    assistant: "My Assistant",
    processes: "My Processes",
    reviews: "My Reviews",
    deliverables: "My Deliverables",
    sources: "My Sources",
    "process-studio": "Processes",
    agents: "Agents",
    glossary: "Glossary",
    packs: "Packs",
    settings: "Settings",
  },
};

export const SPACE_ROUTE_GUARD_EN_LABELS: SpaceRouteGuardLabels = {
  accessDeniedTitle: "Space access denied (403)",
  accessDeniedBody:
    "Your current permissions do not allow opening this space.",
  notFoundTitle: "Space not found (404)",
  notFoundBody:
    "This space does not exist or is not visible in your current session.",
  probeErrorTitle: "Unable to verify space access",
  retryCta: "Retry",
  backToCockpitCta: "Back to Cockpit",
};

export const CREATE_SPACE_MODAL_EN_LABELS: CreateSpaceModalLabels = {
  title: "New space",
  closeLabel: "Close",
  nameLabel: "Space name",
  namePlaceholder: "e.g. Payment Portal",
  nameRequiredError: "Please enter a space name.",
  billingTeamLabel: "Billing team",
  billingTeamPlaceholder: "Select a team",
  noBillingTeamHint:
    "No team available. Create a team in My Organization first.",
  configureTeamCta: "Open My Organization",
  zeroPacksHint:
    "The space is created with Standard visibility and 0 active packs.",
  cancelCta: "Cancel",
  submitCta: "Create space",
  submittingCta: "Creating…",
  errorContext: "Space creation",
};

export const SPACE_PACKS_HEADER_EN_LABELS: SpacePacksPageHeaderLabels = {
  title: "Space Packs",
  subtitle: "Activate business packs to immediately unlock their agents and processes in this space.",
  badgeLabel: "Packs",
  copyRequestTemplate:
    'Hello, could you activate an additional pack on the "{spaceName}" space in ORCIA? Thank you.',
};

export const SPACE_SECONDARY_VIEWS_EN_LABELS: SpaceSecondaryViewsLabels = {
  sourcesTitle: "Sources",
  sourcesSubtitle: "Connect repositories and document spaces accessible to agents in this space.",
  sourcesMissingPackPrereqPrefix: "Active pack prerequisites: connect",
  sourcesMissingPackPrereqSuffix: 'to clear the "Connect sources" indicator on the Packs screen.',
  sourcesViewPacksCta: "View Packs →",
  deliverablesTitle: "Deliverables",
  deliverablesSubtitle: "Structured documents produced by processes in this space.",
  reviewsTitle: "Reviews",
  reviewsSubtitle: "Human review checkpoints triggered by high-impact processes in this space.",
  glossaryTitle: "Glossary",
  glossarySubtitle: "Inherited definitions and business vocabulary specific to this space.",
  settingsTitle: "Settings",
  settingsSubtitle: "Identity, visibility, instructions, and governance for this space.",
  settingsBadgeTeam: "Team space",
  settingsBadgePersonal: "Personal space",
  settingsTabsAriaLabel: "Settings sections",
  settingsTabGeneral: "General",
  settingsTabMembers: "Members",
};

export const PACK_SLOT_UNBOUND_ALERT_EN_LABELS: PackSlotUnboundAlertLabels = {
  title: "Required datasource not connected",
  bodyTemplate: "This pack requires connecting: {slots}.",
  genericBody: "A datasource required by this pack must be connected before execution.",
  connectSourcesCta: "Connect source in Sources →",
};
