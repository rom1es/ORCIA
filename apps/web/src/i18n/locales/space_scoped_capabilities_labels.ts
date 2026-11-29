export interface SpaceScopedCapabilitiesLabels {
  readonly emptyPacks: {
    readonly agentsTitle: string;
    readonly agentsDescriptionManager: string;
    readonly agentsDescriptionNonManager: string;
    readonly processesTitle: string;
    readonly processesDescriptionManager: string;
    readonly processesDescriptionNonManager: string;
    readonly activatePacksCta: string;
    readonly copyRequestCta: string;
    readonly copiedRequestFeedback: string;
    readonly copyRequestTemplate: string;
    readonly spaceHydratingTitle: string;
    readonly spaceHydratingSubtitle: string;
    readonly spaceEmptyVsmTitle: string;
    readonly spaceEmptyVsmDescription: string;
  };
  readonly processDeepLinkGuard: {
    readonly hydratingLabel: string;
    readonly runAccessDeniedTitle: string;
    readonly runAccessDeniedBody: string;
    readonly runNotFoundTitle: string;
    readonly runNotFoundBody: string;
    readonly spaceAccessDeniedTitle: string;
    readonly spaceAccessDeniedBody: string;
    readonly spaceNotFoundTitle: string;
    readonly spaceNotFoundBody: string;
    readonly probeErrorTitle: string;
    readonly retryCta: string;
    readonly backToCockpitCta: string;
  };
  readonly lot2: {
    readonly adminForbiddenTitle: string;
    readonly adminForbiddenBodyTemplate: string;
    readonly adminForbiddenUnknownTab: string;
    readonly adminOpenAllowedTabCta: string;
    readonly adminBackToCockpitCta: string;
    readonly adminConnectorsNoSpaceHint: string;
    readonly adminMcpActivatedBanner: string;
    readonly orgTabStructure: string;
    readonly orgTabGlossary: string;
    readonly orgTabsAriaLabel: string;
    readonly orgGlossaryRoleSummaryTemplate: string;
    readonly catalogDisclosureTitle: string;
    readonly catalogSpaceSourcesCta: string;
    readonly catalogSpacePacksCta: string;
    readonly catalogAdminConnectorsCta: string;
    readonly catalogAdminPacksCta: string;
    readonly catalogEmptySpaceHint: string;
    readonly catalogEmptyAdminHint: string;
  };
}

export const SPACE_SCOPED_CAPABILITIES_EN: SpaceScopedCapabilitiesLabels = {
  emptyPacks: {
    agentsTitle: "No active pack in this space",
    agentsDescriptionManager:
      "Activate one or more business packs to unlock agents in this space, or create a custom agent.",
    agentsDescriptionNonManager:
      "This space does not have any active packs yet. Ask a space manager or administrator to activate the required packs.",
    processesTitle: "No active pack in this space",
    processesDescriptionManager:
      "Activate one or more business packs to unlock processes and value stream maps in this space, or create a custom process.",
    processesDescriptionNonManager:
      "This space does not have any active packs yet. Ask a space manager or administrator to activate the required packs.",
    activatePacksCta: "Activate packs →",
    copyRequestCta: "Copy request",
    copiedRequestFeedback: "Request copied to clipboard.",
    copyRequestTemplate:
      'Hello, could you activate a business pack on the "{spaceName}" space in ORCIA? Thank you.',
    spaceHydratingTitle: "Loading space processes…",
    spaceHydratingSubtitle: "Checking active packs and workflows in this space.",
    spaceEmptyVsmTitle: "No active Value Stream Map for this space's packs",
    spaceEmptyVsmDescription:
      "The active packs in this space do not define a Value Stream Map yet.",
  },
  processDeepLinkGuard: {
    hydratingLabel: "Checking space access…",
    runAccessDeniedTitle: "Access denied for this run (403)",
    runAccessDeniedBody:
      "Your current permissions do not allow opening this run.",
    runNotFoundTitle: "Run not found (404)",
    runNotFoundBody:
      "This run does not exist or is not visible in your current session.",
    spaceAccessDeniedTitle: "Space access denied (403)",
    spaceAccessDeniedBody:
      "Your current permissions do not allow opening this resource in this space.",
    spaceNotFoundTitle: "Resource not found (404)",
    spaceNotFoundBody:
      "This resource or space does not exist or is not visible in your current session.",
    probeErrorTitle: "Unable to verify resource access",
    retryCta: "Retry",
    backToCockpitCta: "Back to Cockpit",
  },
  lot2: {
    adminForbiddenTitle: "Access forbidden to this section (403)",
    adminForbiddenBodyTemplate:
      "Your current role ({role}) is not authorized to open the requested section ({tab}).",
    adminForbiddenUnknownTab: "restricted section",
    adminOpenAllowedTabCta: "Open allowed section",
    adminBackToCockpitCta: "← Back to Cockpit",
    adminConnectorsNoSpaceHint: "Create a Space first to attach and manage document sources.",
    adminMcpActivatedBanner: "External connector verified and validated for platform governance.",
    orgTabStructure: "Teams & Structure",
    orgTabGlossary: "Organization Glossary",
    orgTabsAriaLabel: "Organization sections",
    orgGlossaryRoleSummaryTemplate:
      "L1–L3 organization glossary & L4 → L3 promotion queue · Lead role: {role}",
    catalogDisclosureTitle: "Federated Resource Catalog",
    catalogSpaceSourcesCta: "Manage Space Sources",
    catalogSpacePacksCta: "Manage Space Packs",
    catalogAdminConnectorsCta: "Manage Connectors",
    catalogAdminPacksCta: "Manage Platform Packs",
    catalogEmptySpaceHint: "No additional federated resources attached to this space yet.",
    catalogEmptyAdminHint: "No global federated resources registered yet.",
  },
};
