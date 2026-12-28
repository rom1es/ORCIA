import type { SpaceScopedCapabilitiesLabels } from "./space_scoped_capabilities_labels";

export const SPACE_SCOPED_CAPABILITIES_FR: SpaceScopedCapabilitiesLabels = {
  emptyPacks: {
    agentsTitle: "Aucun pack activé dans cet espace",
    agentsDescriptionManager:
      "Activez un ou plusieurs packs métiers pour débloquer les agents de cet espace, ou créez un agent personnalisé.",
    agentsDescriptionNonManager:
      "Cet espace n'a pas encore de pack actif. Demandez à un responsable d'espace ou à un administrateur d'activer les packs nécessaires.",
    processesTitle: "Aucun pack activé dans cet espace",
    processesDescriptionManager:
      "Activez un ou plusieurs packs métiers pour débloquer ses processus et chaînes de valeur, ou créez un processus personnalisé.",
    processesDescriptionNonManager:
      "Cet espace n'a pas encore de pack actif. Demandez à un responsable d'espace ou à un administrateur d'activer les packs nécessaires.",
    activatePacksCta: "Activer des packs →",
    copyRequestCta: "Copier la demande",
    copiedRequestFeedback: "Demande copiée dans le presse-papiers.",
    copyRequestTemplate:
      "Bonjour, pourriez-vous activer un pack métier sur l'espace « {spaceName} » dans ORCIA ? Merci.",
    spaceHydratingTitle: "Chargement des processus de l'espace…",
    spaceHydratingSubtitle: "Vérification des packs actifs et des workflows de cet espace.",
    spaceEmptyVsmTitle: "Aucune Value Stream Map active pour les packs de cet espace",
    spaceEmptyVsmDescription:
      "Les packs actuellement activés dans cet espace ne déclarent pas encore de Value Stream Map.",
  },
  processDeepLinkGuard: {
    hydratingLabel: "Vérification de l'accès à l'espace…",
    runAccessDeniedTitle: "Accès refusé à cette exécution (403)",
    runAccessDeniedBody:
      "Vos habilitations actuelles ne permettent pas d'ouvrir cette exécution.",
    runNotFoundTitle: "Exécution introuvable (404)",
    runNotFoundBody:
      "Cette exécution n'existe pas ou n'est pas visible avec votre session actuelle.",
    spaceAccessDeniedTitle: "Accès refusé à cet espace (403)",
    spaceAccessDeniedBody:
      "Vos habilitations actuelles ne permettent pas d'ouvrir cette ressource dans cet espace.",
    spaceNotFoundTitle: "Ressource introuvable (404)",
    spaceNotFoundBody:
      "Cette ressource ou cet espace n'existe pas ou n'est pas visible avec votre session actuelle.",
    probeErrorTitle: "Impossible de vérifier l'accès à la ressource",
    retryCta: "Réessayer",
    backToCockpitCta: "Retour au Cockpit",
  },
  lot2: {
    adminForbiddenTitle: "Accès interdit à cette section (403)",
    adminForbiddenBodyTemplate:
      "Votre rôle actuel ({role}) ne permet pas d'accéder à la section demandée ({tab}).",
    adminForbiddenUnknownTab: "section non autorisée",
    adminOpenAllowedTabCta: "Ouvrir une section autorisée",
    adminBackToCockpitCta: "← Retour au Cockpit",
    adminConnectorsNoSpaceHint:
      "Créez d'abord un Espace pour rattacher et gérer des sources documentaires.",
    adminMcpActivatedBanner:
      "Connecteur externe vérifié et validé pour la gouvernance de la plateforme.",
    orgTabStructure: "Équipes & Structure",
    orgTabGlossary: "Glossaire d'organisation",
    orgTabsAriaLabel: "Sections de Mon Organisation",
    orgGlossaryRoleSummaryTemplate:
      "Glossaire d'organisation L1–L3 & file de promotion L4 → L3 · Rôle référent : {role}",
    catalogDisclosureTitle: "Catalogue des ressources fédérées",
    catalogSpaceSourcesCta: "Gérer les Sources de l'Espace",
    catalogSpacePacksCta: "Gérer les Packs de l'Espace",
    catalogAdminConnectorsCta: "Gérer les Connecteurs",
    catalogAdminPacksCta: "Gérer les Packs Plateforme",
    catalogEmptySpaceHint:
      "Aucune ressource fédérée supplémentaire rattachée à cet espace pour le moment.",
    catalogEmptyAdminHint:
      "Aucune ressource fédérée globale enregistrée pour le moment.",
  },
};
