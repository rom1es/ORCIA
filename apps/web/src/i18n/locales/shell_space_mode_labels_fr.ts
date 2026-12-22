import type {
  ContextualShellLabels,
  CreateSpaceModalLabels,
  PackSlotUnboundAlertLabels,
  SpacePacksPageHeaderLabels,
  SpaceRouteGuardLabels,
  SpaceSecondaryViewsLabels,
} from "./shell_space_mode_labels";

export const CONTEXTUAL_SHELL_FR_LABELS: ContextualShellLabels = {
  platformGroupLabel: "Plateforme",
  mySpacesGroupLabel: "Mes Espaces",
  personalSpaceLabel: "Mon espace personnel",
  backToPlatformLabel: "Retour Plateforme",
  newSpaceLabel: "Nouvel espace",
  filterSpacesPlaceholder: "Filtrer les espaces…",
  noSpacesMatchLabel: "Aucun espace correspondant.",
  spaceWorkGroupLabel: "MON TRAVAIL",
  spaceConfigGroupLabel: "CONFIGURATION",
  switchSpaceAriaLabel: "Changer d'espace",
  platformSections: {
    cockpit: "Cockpit",
    organization: "Mon Organisation",
    glossary: "Mon Glossaire",
    finops: "FinOps",
    admin: "Administration",
    help: "Aide",
  },
  spaceSections: {
    assistant: "Mon Assistant",
    processes: "Mes Processus",
    reviews: "Mes Revues",
    deliverables: "Mes Livrables",
    sources: "Mes Sources",
    "process-studio": "Processus",
    agents: "Agents",
    glossary: "Glossaire",
    packs: "Packs",
    settings: "Paramètres",
  },
};

export const SPACE_ROUTE_GUARD_FR_LABELS: SpaceRouteGuardLabels = {
  accessDeniedTitle: "Accès refusé à cet espace (403)",
  accessDeniedBody:
    "Vos habilitations actuelles ne permettent pas d'ouvrir cet espace.",
  notFoundTitle: "Espace introuvable (404)",
  notFoundBody:
    "Cet espace n'existe pas ou n'est pas visible avec votre session actuelle.",
  probeErrorTitle: "Impossible de vérifier l'accès à l'espace",
  retryCta: "Réessayer",
  backToCockpitCta: "Retour au Cockpit",
};

export const CREATE_SPACE_MODAL_FR_LABELS: CreateSpaceModalLabels = {
  title: "Nouvel espace",
  closeLabel: "Fermer",
  nameLabel: "Nom de l'espace",
  namePlaceholder: "Ex. : Portail Paiement",
  nameRequiredError: "Veuillez saisir un nom d'espace.",
  billingTeamLabel: "Équipe de facturation",
  billingTeamPlaceholder: "Sélectionner une équipe",
  noBillingTeamHint:
    "Aucune équipe disponible. Créez d'abord une équipe dans Mon Organisation.",
  configureTeamCta: "Ouvrir Mon Organisation",
  zeroPacksHint:
    "L'espace est créé en visibilité Standard avec 0 pack actif.",
  cancelCta: "Annuler",
  submitCta: "Créer l'espace",
  submittingCta: "Création…",
  errorContext: "Création d'espace",
};

export const SPACE_PACKS_HEADER_FR_LABELS: SpacePacksPageHeaderLabels = {
  title: "Packs de l'espace",
  subtitle: "Activez des packs métiers pour débloquer instantanément leurs agents et processus dans cet espace.",
  badgeLabel: "Packs",
  copyRequestTemplate:
    "Bonjour, pourriez-vous activer un pack supplémentaire sur l'espace « {spaceName} » dans ORCIA ? Merci.",
};

export const SPACE_SECONDARY_VIEWS_FR_LABELS: SpaceSecondaryViewsLabels = {
  sourcesTitle: "Sources",
  sourcesSubtitle: "Connectez les dépôts et espaces documentaires accessibles aux agents de cet espace.",
  sourcesMissingPackPrereqPrefix: "Prérequis de packs actifs : reliez",
  sourcesMissingPackPrereqSuffix: "pour lever l’indicateur « Sources à relier » sur l’écran Packs.",
  sourcesViewPacksCta: "Voir les Packs →",
  deliverablesTitle: "Livrables",
  deliverablesSubtitle: "Documents structurés produits par les processus de cet espace.",
  reviewsTitle: "Revues",
  reviewsSubtitle: "Jalons de validation humaine déclenchés par les processus à impact de cet espace.",
  glossaryTitle: "Glossaire",
  glossarySubtitle: "Définitions héritées et vocabulaire métier propre à cet espace.",
  settingsTitle: "Paramètres",
  settingsSubtitle: "Identité, visibilité, consignes et gouvernance de cet espace.",
  settingsBadgeTeam: "Espace d’équipe",
  settingsBadgePersonal: "Espace personnel",
  settingsTabsAriaLabel: "Sections de paramètres",
  settingsTabGeneral: "Général",
  settingsTabMembers: "Membres",
};

export const PACK_SLOT_UNBOUND_ALERT_FR_LABELS: PackSlotUnboundAlertLabels = {
  title: "Source de données requise non reliée",
  bodyTemplate: "Ce pack nécessite de relier : {slots}.",
  genericBody: "Une source de données requise par ce pack doit être reliée avant l'exécution.",
  connectSourcesCta: "Relier la source dans Sources →",
};
