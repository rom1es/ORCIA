import {
  ORGANIZATION_MODALS_EN_LABELS,
  ORGANIZATION_MODALS_FR_LABELS,
  type OrganizationCreateModalLabels,
  type OrganizationDeleteModalLabels,
  type OrganizationEditModalLabels,
  type OrganizationInviteModalLabels,
  type OrganizationMembersModalLabels,
  type OrganizationModalsSection,
} from "./organization_modals_labels";

export type {
  OrganizationCreateModalLabels,
  OrganizationDeleteModalLabels,
  OrganizationEditModalLabels,
  OrganizationInviteModalLabels,
  OrganizationMembersModalLabels,
  OrganizationModalsSection,
};

export interface OrganizationTabDictionarySection extends OrganizationModalsSection {
  readonly sectionTitle: string;
  readonly cardHeaderSubtitle: string;
  readonly pageTitle: string;
  readonly pageSubtitle: string;
  readonly helpTriggerLabel: string;
  readonly openCreateModalCta: string;
  readonly openInviteModalCta: string;
  readonly emptyStateText: string;
  readonly scopedViewNotice: string;
  readonly readOnlyChartNotice: string;
  readonly pedagogyTitle: string;
  readonly pedagogyBuSummary: string;
  readonly pedagogyTeamSummary: string;
  readonly pedagogyWorkspaceSummary: string;
  readonly openWorkspacesCta: string;
  readonly badges: {
    readonly rootBu: string;
    readonly subBu: string;
    readonly team: string;
    readonly billingActive: string;
    readonly billingDisabled: string;
    readonly leadPrefix: string;
    readonly leadsPluralPrefix: string;
    readonly ontologyLeadPrefix: string;
    readonly ontologyLeadsPluralPrefix: string;
    readonly readOnlyAncestor: string;
    readonly readOnlySibling: string;
    readonly activePerimeter: string;
    readonly rootAttachment: string;
    readonly parentAttachmentPrefix: string;
  };
  readonly nouns: {
    readonly memberSingular: string;
    readonly memberPlural: string;
    readonly workspaceSingular: string;
    readonly workspacePlural: string;
    readonly childUnitSingular: string;
    readonly childUnitPlural: string;
    readonly childTeamSingular: string;
    readonly childTeamPlural: string;
  };
  readonly search: {
    readonly placeholder: string;
    readonly ariaLabel: string;
    readonly clearLabel: string;
    readonly emptySearchText: string;
    readonly countZero: string;
    readonly countSingular: string;
    readonly countPlural: string;
  };
  readonly rowActions: {
    readonly edit: string;
    readonly members: string;
    readonly delete: string;
    readonly membersTooltip: string;
    readonly editTooltip: string;
    readonly deleteTooltip: string;
    readonly deleteBlockedHasChildren: string;
    readonly membersAriaTemplate: string;
    readonly editAriaTemplate: string;
    readonly deleteAriaTemplate: string;
  };
  readonly unknownUserError: string;
  readonly noMatchingKnownUser: string;
  readonly selectKnownUserHint: string;
}

export const ORGANIZATION_TAB_FR_LABELS: OrganizationTabDictionarySection = {
  ...ORGANIZATION_MODALS_FR_LABELS,
  sectionTitle: "Structure de l'Organisation (Directions / BU & Équipes)",
  cardHeaderSubtitle: "Hiérarchie multi-niveaux & périmètres FinOps",
  pageTitle: "Mon Organisation",
  pageSubtitle:
    "Pilotez les Directions (BU), sous-BU, équipes, co-responsables et référents glossaire de votre périmètre.",
  helpTriggerLabel: "Comprendre la structure Directions (BU), Pôles et Équipes",
  openCreateModalCta: "Nouvelle unité",
  openInviteModalCta: "Inviter un utilisateur",
  emptyStateText: "Aucune unité d'organisation (Direction / BU ou Équipe) configurée.",
  scopedViewNotice:
    "Vue déléguée à votre périmètre : les unités parentes sont affichées à titre contextuel en lecture seule.",
  readOnlyChartNotice:
    "Consultation de l'organigramme en lecture seule. Seuls les Responsables de Direction (BU), Chefs d'équipe et Administrateurs peuvent modifier les unités ou inviter des membres.",
  pedagogyTitle: "Repères : Direction / Pôle, Équipe et Espace de travail",
  pedagogyBuSummary:
    "Direction / BU & Pôle (Sous-BU) : structure managériale et périmètre d'héritage des règles.",
  pedagogyTeamSummary:
    "Équipe : collectif humain de travail et centre d'imputation FinOps des appels IA.",
  pedagogyWorkspaceSummary:
    "Espace : dossier métier ou produit rattaché à une équipe, créé et administré dans Mes Espaces.",
  openWorkspacesCta: "Ouvrir Mes Espaces →",
  unknownUserError:
    "L'identifiant saisi ne correspond à aucun utilisateur actif et connu de la plateforme.",
  noMatchingKnownUser: "Aucun utilisateur correspondant trouvé.",
  selectKnownUserHint:
    "Recherchez par nom, identifiant ou adresse e-mail pour sélectionner un compte actif.",
  badges: {
    rootBu: "Direction / BU",
    subBu: "Pôle / Sous-BU",
    team: "ÉQUIPE",
    billingActive: "Facturation FinOps active",
    billingDisabled: "Sans imputation FinOps",
    leadPrefix: "Responsable :",
    leadsPluralPrefix: "Responsables :",
    ontologyLeadPrefix: "Référent Glossaire :",
    ontologyLeadsPluralPrefix: "Référents Glossaire :",
    readOnlyAncestor: "Contexte parent",
    readOnlySibling: "Autre équipe — lecture seule",
    activePerimeter: "Périmètre actif",
    rootAttachment: "Racine — Plateforme entière",
    parentAttachmentPrefix: "Rattaché à :",
  },
  nouns: {
    memberSingular: "membre",
    memberPlural: "membres",
    workspaceSingular: "espace",
    workspacePlural: "espaces",
    childUnitSingular: "sous-unité",
    childUnitPlural: "sous-unités",
    childTeamSingular: "Équipe rattachée",
    childTeamPlural: "Équipes rattachées",
  },
  search: {
    placeholder: "Rechercher une direction, une équipe, un slug ou un responsable…",
    ariaLabel: "Rechercher dans l'organigramme",
    clearLabel: "Effacer la recherche",
    emptySearchText: "Aucune unité organisationnelle ne correspond à votre recherche.",
    countZero: "0 unité affichée",
    countSingular: "{count} unité affichée",
    countPlural: "{count} unités affichées",
  },
  rowActions: {
    edit: "Modifier",
    members: "Membres",
    delete: "Supprimer",
    membersTooltip: "Gérer les membres de l'équipe",
    editTooltip: "Modifier l'unité",
    deleteTooltip: "Supprimer l'unité",
    deleteBlockedHasChildren: "Suppression indisponible (des sous-unités sont rattachées)",
    membersAriaTemplate: "Membres de {name}",
    editAriaTemplate: "Modifier {name}",
    deleteAriaTemplate: "Supprimer {name}",
  },
};

export const ORGANIZATION_TAB_EN_LABELS: OrganizationTabDictionarySection = {
  ...ORGANIZATION_MODALS_EN_LABELS,
  sectionTitle: "Organization Structure (Divisions / BUs & Teams)",
  cardHeaderSubtitle: "Multi-level hierarchy & FinOps scopes",
  pageTitle: "My Organization",
  pageSubtitle:
    "Manage Divisions (BUs), sub-BUs, teams, co-leads, and glossary leads within your delegated scope.",
  helpTriggerLabel: "Understand Divisions (BUs), Sub-Divisions, and Teams structure",
  openCreateModalCta: "New unit",
  openInviteModalCta: "Invite user",
  emptyStateText: "No organization unit (Division / BU or Team) configured yet.",
  scopedViewNotice:
    "Delegated scope view: ancestor units are displayed for context in read-only mode.",
  readOnlyChartNotice:
    "Read-only organization chart view. Only Division Leads, Team Leads, and Administrators can edit units or invite members.",
  pedagogyTitle: "Reference: Division / Sub-BU, Team, and Workspace",
  pedagogyBuSummary:
    "Division / BU & Sub-BU: management hierarchy and rule inheritance scope.",
  pedagogyTeamSummary:
    "Team: human working collective and FinOps billing center for AI calls.",
  pedagogyWorkspaceSummary:
    "Workspace: business or product space attached to a team, created and managed in My Spaces.",
  openWorkspacesCta: "Open My Spaces →",
  unknownUserError:
    "The entered identifier does not match any active known user on the platform.",
  noMatchingKnownUser: "No matching user found.",
  selectKnownUserHint:
    "Search by name, principal ID, or email address to select an active account.",
  badges: {
    rootBu: "Division / BU",
    subBu: "Sub-Division / Sub-BU",
    team: "TEAM",
    billingActive: "FinOps billing active",
    billingDisabled: "FinOps billing disabled",
    leadPrefix: "Lead:",
    leadsPluralPrefix: "Leads:",
    ontologyLeadPrefix: "Glossary Lead:",
    ontologyLeadsPluralPrefix: "Glossary Leads:",
    readOnlyAncestor: "Parent context",
    readOnlySibling: "Other team — read-only",
    activePerimeter: "Active scope",
    rootAttachment: "Root — Entire platform",
    parentAttachmentPrefix: "Attached to:",
  },
  nouns: {
    memberSingular: "member",
    memberPlural: "members",
    workspaceSingular: "workspace",
    workspacePlural: "workspaces",
    childUnitSingular: "sub-unit",
    childUnitPlural: "sub-units",
    childTeamSingular: "attached Team",
    childTeamPlural: "attached Teams",
  },
  search: {
    placeholder: "Search a division, team, slug, or lead…",
    ariaLabel: "Search organization structure",
    clearLabel: "Clear search",
    emptySearchText: "No organization unit matches your search.",
    countZero: "0 units displayed",
    countSingular: "{count} unit displayed",
    countPlural: "{count} units displayed",
  },
  rowActions: {
    edit: "Edit",
    members: "Members",
    delete: "Delete",
    membersTooltip: "Manage team members",
    editTooltip: "Edit unit",
    deleteTooltip: "Delete unit",
    deleteBlockedHasChildren: "Deletion unavailable (sub-units are attached)",
    membersAriaTemplate: "Members of {name}",
    editAriaTemplate: "Edit {name}",
    deleteAriaTemplate: "Delete {name}",
  },
};
