import type {
  ContextualShellLabels,
  CreateSpaceModalLabels,
  SpacePacksPageHeaderLabels,
  SpaceRouteGuardLabels,
} from "./shell_space_mode_labels";

export const CONTEXTUAL_SHELL_EN_LABELS: ContextualShellLabels = {
  platformGroupLabel: "Platform",
  mySpacesGroupLabel: "My Spaces",
  personalSpaceLabel: "My Personal Space",
  backToPlatformLabel: "Back to Platform",
  newSpaceLabel: "New space",
  filterSpacesPlaceholder: "Filter spaces…",
  noSpacesMatchLabel: "No matching spaces.",
  spaceWorkGroupLabel: "WORK",
  spaceConfigGroupLabel: "CONFIGURATION",
  switchSpaceAriaLabel: "Switch space",
  platformSections: {
    cockpit: "Cockpit",
    organization: "My Organization",
    finops: "FinOps",
    admin: "Administration",
    help: "Help",
  },
  spaceSections: {
    assistant: "Assistant",
    processes: "Processes",
    reviews: "Reviews",
    deliverables: "Deliverables",
    sources: "Sources",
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
  subtitle: "Activate business packs and bind their datasources.",
  badgeLabel: "Packs",
};
