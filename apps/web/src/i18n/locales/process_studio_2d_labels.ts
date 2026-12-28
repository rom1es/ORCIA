export interface ProcessStudio2dCatalogLabels {
  readonly headerTitle: string;
  readonly headerSubtitle: string;
  readonly newProcessBtn: string;
  readonly tabsAriaLabel: string;
  readonly tabPublished: string;
  readonly tabDrafts: string;
  readonly tabDisabled: string;
  readonly searchPlaceholder: string;
  readonly searchAriaLabel: string;
  readonly clearSearchLabel: string;
  readonly categoryFilterAriaLabel: string;
  readonly allCategoriesOption: string;
  readonly countSingularTemplate: string;
  readonly countPluralTemplate: string;
  readonly colProcess: string;
  readonly colVersion: string;
  readonly colStatus: string;
  readonly colSteps: string;
  readonly colActions: string;
  readonly statusPublished: string;
  readonly statusDraft: string;
  readonly statusDisabled: string;
  readonly openStudioBtn: string;
  readonly emptyPublished: string;
  readonly emptyDrafts: string;
  readonly emptyDisabled: string;
  readonly emptyDraftCta: string;
  readonly loadingLabel: string;
  readonly readOnlyReason: string;
  readonly catalogResourceLabel: string;
  readonly noActivePacksTitle: string;
}

export interface ProcessStudio2dBrickLabels {
  readonly fixedAction: string;
  readonly aiAction: string;
  readonly fixedRule: string;
  readonly aiJudge: string;
  readonly humanAction: string;
  readonly trialZone: string;
}

export interface ProcessStudio2dCanvasLabels {
  readonly tabCanvas2d: string;
  readonly tabHistory: string;
  readonly paletteTitle: string;
  readonly paletteHint: string;
  readonly addBrickAriaPrefix: string;
  readonly zoomInLabel: string;
  readonly zoomOutLabel: string;
  readonly resetViewLabel: string;
  readonly autoLayoutLabel: string;
  readonly readOnlyBadge: string;
  readonly cycleRejectedWarning: string;
  readonly loopSuboptimalOrderWarning: string;
  readonly loopLimitUnwiredWarning: string;
  readonly loopMaxAttemptsInvalidWarning: string;
  readonly publishBlockedSummaryTemplate: string;
  readonly edgeDeleteAriaLabel: string;
  readonly connectPortHint: string;
  readonly emptyCanvasLabel: string;
  readonly externalDelegatedBadge: string;
  readonly goalDrivenBadge: string;
  readonly trialZoneAttemptsTemplate: string;
  readonly strategyFailFast: string;
  readonly strategyAggregated: string;
  readonly rememberRejectionsBadge: string;
  readonly trialZoneEmptyMembers: string;
  readonly loopLimitRequiredTag: string;
}

export interface ProcessStudio2dInspectorLabels {
  readonly title: string;
  readonly emptyTitle: string;
  readonly emptyDescription: string;
  readonly closeAriaLabel: string;
  readonly deleteNodeBtn: string;
  readonly labelField: string;
  readonly summaryField: string;
  readonly sourceSystemField: string;
  readonly operationSummaryField: string;
  readonly aiObjectiveField: string;
  readonly autonomyLevelField: string;
  readonly autonomyPrudent: string;
  readonly autonomyBalanced: string;
  readonly autonomyCreative: string;
  readonly ruleModeField: string;
  readonly conditionTextField: string;
  readonly judgeInstructionField: string;
  readonly criteriaField: string;
  readonly humanQueueField: string;
  readonly humanSlaField: string;
  readonly checkpointQuestionField: string;
  readonly loopMaxAttemptsField: string;
  readonly loopStrategyField: string;
  readonly loopRememberRejectionsField: string;
  readonly loopMembersTitle: string;
  readonly outgoingPortsTitle: string;
  readonly targetUnassignedOption: string;
  readonly readOnlyNotice: string;
}

export interface ProcessStudio2dHistoryLabels {
  readonly title: string;
  readonly emptyTitle: string;
  readonly emptyDescription: string;
  readonly replayDataToggleShow: string;
  readonly replayDataToggleHide: string;
  readonly stepsCountTemplate: string;
  readonly statusSuccess: string;
  readonly statusError: string;
  readonly statusWarning: string;
  readonly timelineTitle: string;
  readonly noTimelineEntries: string;
  readonly whatIfDetailTemplate: string;
}

export interface ProcessStudio2dLabels {
  readonly catalog: ProcessStudio2dCatalogLabels;
  readonly bricks: ProcessStudio2dBrickLabels;
  readonly ports: {
    readonly out: string;
    readonly error: string;
    readonly pass: string;
    readonly fail: string;
    readonly loopValid: string;
    readonly loopLimit: string;
  };
  readonly canvas: ProcessStudio2dCanvasLabels;
  readonly inspector: ProcessStudio2dInspectorLabels;
  readonly history: ProcessStudio2dHistoryLabels;
}

export const PROCESS_STUDIO_2D_FR_LABELS: ProcessStudio2dLabels = {
  catalog: {
    headerTitle: "Processus",
    headerSubtitle:
      "Conception des processus, gestion des brouillons et gouvernance des versions",
    newProcessBtn: "Nouveau processus",
    tabsAriaLabel: "Statuts des processus",
    tabPublished: "Publiés",
    tabDrafts: "Brouillons",
    tabDisabled: "Désactivés",
    searchPlaceholder: "Rechercher un processus, une catégorie, une version…",
    searchAriaLabel: "Rechercher un processus",
    clearSearchLabel: "Effacer la recherche",
    categoryFilterAriaLabel: "Filtrer par catégorie",
    allCategoriesOption: "Toutes catégories",
    countSingularTemplate: "{count} processus affiché",
    countPluralTemplate: "{count} processus affichés",
    colProcess: "Processus",
    colVersion: "Version",
    colStatus: "Statut",
    colSteps: "Étapes",
    colActions: "Actions",
    statusPublished: "Publié",
    statusDraft: "Brouillon",
    statusDisabled: "Désactivé",
    openStudioBtn: "Ouvrir dans le Studio",
    emptyPublished: "Aucun processus publié ne correspond à vos filtres.",
    emptyDrafts: "Aucun brouillon en cours.",
    emptyDisabled: "Aucun processus désactivé.",
    emptyDraftCta: "Créer un nouveau brouillon",
    loadingLabel: "Chargement du catalogue de processus…",
    readOnlyReason: "Mode observateur en lecture seule",
    catalogResourceLabel: "Catalogue Process Studio",
    noActivePacksTitle: "Aucun pack actif dans cet espace",
  },
  bricks: {
    fixedAction: "Action fixe",
    aiAction: "Action IA",
    fixedRule: "Règle fixe",
    aiJudge: "Jugement IA",
    humanAction: "Action humaine",
    trialZone: "Zone d'essai",
  },
  ports: {
    out: "Suite",
    error: "Erreur",
    pass: "Conforme",
    fail: "Non conforme",
    loopValid: "Validé",
    loopLimit: "Limite atteinte",
  },
  canvas: {
    tabCanvas2d: "Canevas 2D",
    tabHistory: "Historique",
    paletteTitle: "Briques",
    paletteHint: "Cliquez pour ajouter une brique sur le canevas 2D.",
    addBrickAriaPrefix: "Ajouter une brique",
    zoomInLabel: "Zoomer",
    zoomOutLabel: "Dézoomer",
    resetViewLabel: "Réinitialiser la vue",
    autoLayoutLabel: "Réorganiser",
    readOnlyBadge: "Lecture seule",
    cycleRejectedWarning: "Connexion refusée : ce lien créerait une boucle libre (cycle) hors Zone d'essai.",
    loopSuboptimalOrderWarning: "Ordre sous-optimal : placez les règles fixes avant le jugement IA pour économiser les appels.",
    loopLimitUnwiredWarning: "Port « Limite atteinte » non relié sur une Zone d'essai.",
    loopMaxAttemptsInvalidWarning: "Le nombre maximal d'essais d'une Zone d'essai doit être compris entre 1 et 10.",
    publishBlockedSummaryTemplate: "Publication bloquée : {reasons}",
    edgeDeleteAriaLabel: "Supprimer la liaison",
    connectPortHint: "Sélectionnez un nœud cible pour relier ce port (Échap pour annuler).",
    emptyCanvasLabel: "Aucune brique sur ce canevas. Ajoutez-en depuis la palette.",
    externalDelegatedBadge: "Délégué externe",
    goalDrivenBadge: "Piloté par objectif",
    trialZoneAttemptsTemplate: "{count} essais max",
    strategyFailFast: "Arrêt rapide",
    strategyAggregated: "Agrégation",
    rememberRejectionsBadge: "Mémoire des rejets",
    trialZoneEmptyMembers: "Aucune étape interne rattachée.",
    loopLimitRequiredTag: "Obligatoire",
  },
  inspector: {
    title: "Inspecteur",
    emptyTitle: "Aucune brique sélectionnée",
    emptyDescription: "Sélectionnez une brique sur le canevas 2D pour inspecter ses réglages et ses sorties.",
    closeAriaLabel: "Fermer l'inspecteur",
    deleteNodeBtn: "Supprimer la brique",
    labelField: "Libellé",
    summaryField: "Description",
    sourceSystemField: "Système source",
    operationSummaryField: "Opération attendue",
    aiObjectiveField: "Objectif IA",
    autonomyLevelField: "Niveau d'autonomie",
    autonomyPrudent: "Prudent",
    autonomyBalanced: "Équilibré",
    autonomyCreative: "Créatif",
    ruleModeField: "Mode de règle",
    conditionTextField: "Condition",
    judgeInstructionField: "Consigne de jugement",
    criteriaField: "Critères d'évaluation",
    humanQueueField: "File humaine",
    humanSlaField: "SLA cible",
    checkpointQuestionField: "Question de validation",
    loopMaxAttemptsField: "Essais max (1–10)",
    loopStrategyField: "Stratégie de contrôle",
    loopRememberRejectionsField: "Mémoriser les rejets précédents",
    loopMembersTitle: "Étapes et contrôles inclus",
    outgoingPortsTitle: "Liaisons de sortie",
    targetUnassignedOption: "— Non relié —",
    readOnlyNotice: "Mode lecture seule : les paramètres sont consultables sans modification.",
  },
  history: {
    title: "Exécutions simulées",
    emptyTitle: "Aucune simulation archivée pour le moment",
    emptyDescription: "Lancez une simulation d'impact ou un test interactif pour consulter ici l'historique lisible des décisions.",
    replayDataToggleShow: "Afficher les données techniques",
    replayDataToggleHide: "Masquer les données techniques",
    stepsCountTemplate: "{count} étape(s)",
    statusSuccess: "Terminé avec succès",
    statusError: "Arrêt sur erreur",
    statusWarning: "Action requise",
    timelineTitle: "Journal des décisions",
    noTimelineEntries: "Aucune décision détaillée disponible.",
    whatIfDetailTemplate: "{steps} étape(s) · {writes} écriture(s)",
  },
};

export const PROCESS_STUDIO_2D_EN_LABELS: ProcessStudio2dLabels = {
  catalog: {
    headerTitle: "Processes",
    headerSubtitle:
      "Process design, draft management, and version governance",
    newProcessBtn: "New process",
    tabsAriaLabel: "Process statuses",
    tabPublished: "Published",
    tabDrafts: "Drafts",
    tabDisabled: "Disabled",
    searchPlaceholder: "Search a process, category, or version…",
    searchAriaLabel: "Search processes",
    clearSearchLabel: "Clear search",
    categoryFilterAriaLabel: "Filter by category",
    allCategoriesOption: "All categories",
    countSingularTemplate: "{count} process displayed",
    countPluralTemplate: "{count} processes displayed",
    colProcess: "Process",
    colVersion: "Version",
    colStatus: "Status",
    colSteps: "Steps",
    colActions: "Actions",
    statusPublished: "Published",
    statusDraft: "Draft",
    statusDisabled: "Disabled",
    openStudioBtn: "Open in Studio",
    emptyPublished: "No published process matches your filters.",
    emptyDrafts: "No drafts in progress.",
    emptyDisabled: "No disabled processes.",
    emptyDraftCta: "Create a new draft",
    loadingLabel: "Loading process catalog…",
    readOnlyReason: "Read-only observer mode",
    catalogResourceLabel: "Process Studio Catalog",
    noActivePacksTitle: "No active packs in this space",
  },
  bricks: {
    fixedAction: "Fixed action",
    aiAction: "AI action",
    fixedRule: "Fixed rule",
    aiJudge: "AI judge",
    humanAction: "Human action",
    trialZone: "Trial zone",
  },
  ports: {
    out: "Next",
    error: "Error",
    pass: "Pass",
    fail: "Fail",
    loopValid: "Passed",
    loopLimit: "Limit reached",
  },
  canvas: {
    tabCanvas2d: "2D Canvas",
    tabHistory: "History",
    paletteTitle: "Bricks",
    paletteHint: "Click to add a brick onto the 2D canvas.",
    addBrickAriaPrefix: "Add brick",
    zoomInLabel: "Zoom in",
    zoomOutLabel: "Zoom out",
    resetViewLabel: "Reset view",
    autoLayoutLabel: "Auto-layout",
    readOnlyBadge: "Read-only",
    cycleRejectedWarning: "Connection rejected: this link would create a free cycle outside a Trial zone.",
    loopSuboptimalOrderWarning: "Sub-optimal order: place fixed rules before AI judge to avoid unnecessary calls.",
    loopLimitUnwiredWarning: "The 'Limit reached' port is unwired on a Trial zone.",
    loopMaxAttemptsInvalidWarning: "A Trial zone max attempts value must be between 1 and 10.",
    publishBlockedSummaryTemplate: "Publish blocked: {reasons}",
    edgeDeleteAriaLabel: "Delete connection",
    connectPortHint: "Select a target node to wire this port (Esc to cancel).",
    emptyCanvasLabel: "No bricks on this canvas. Add one from the palette.",
    externalDelegatedBadge: "External delegated",
    goalDrivenBadge: "Goal-driven",
    trialZoneAttemptsTemplate: "{count} max attempts",
    strategyFailFast: "Fail fast",
    strategyAggregated: "Aggregated",
    rememberRejectionsBadge: "Remembers rejections",
    trialZoneEmptyMembers: "No inner steps attached.",
    loopLimitRequiredTag: "Required",
  },
  inspector: {
    title: "Inspector",
    emptyTitle: "No brick selected",
    emptyDescription: "Select a brick on the 2D canvas to inspect its settings and outgoing ports.",
    closeAriaLabel: "Close inspector",
    deleteNodeBtn: "Delete brick",
    labelField: "Label",
    summaryField: "Description",
    sourceSystemField: "Source system",
    operationSummaryField: "Expected operation",
    aiObjectiveField: "AI objective",
    autonomyLevelField: "Autonomy level",
    autonomyPrudent: "Prudent",
    autonomyBalanced: "Balanced",
    autonomyCreative: "Creative",
    ruleModeField: "Rule mode",
    conditionTextField: "Condition",
    judgeInstructionField: "Judge instruction",
    criteriaField: "Evaluation criteria",
    humanQueueField: "Human queue",
    humanSlaField: "Target SLA",
    checkpointQuestionField: "Checkpoint question",
    loopMaxAttemptsField: "Max attempts (1–10)",
    loopStrategyField: "Control strategy",
    loopRememberRejectionsField: "Remember previous rejections",
    loopMembersTitle: "Included steps and controls",
    outgoingPortsTitle: "Outgoing connections",
    targetUnassignedOption: "— Unwired —",
    readOnlyNotice: "Read-only mode: settings can be inspected without editing.",
  },
  history: {
    title: "Simulated runs",
    emptyTitle: "No archived simulation yet",
    emptyDescription: "Run an impact simulation or an interactive test run to inspect the decision timeline here.",
    replayDataToggleShow: "Show technical replay data",
    replayDataToggleHide: "Hide technical replay data",
    stepsCountTemplate: "{count} step(s)",
    statusSuccess: "Completed successfully",
    statusError: "Stopped on error",
    statusWarning: "Action required",
    timelineTitle: "Decision timeline",
    noTimelineEntries: "No detailed decisions available.",
    whatIfDetailTemplate: "{steps} step(s) · {writes} write(s)",
  },
};
