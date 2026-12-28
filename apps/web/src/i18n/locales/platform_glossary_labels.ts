export interface PlatformGlossaryCopy {
  readonly pageTitle: string;
  readonly pageSubtitle: string;
  readonly tabsAriaLabel: string;
  readonly tabTerms: string;
  readonly tabTripartite: string;
  readonly searchTermsPlaceholder: string;
  readonly searchPromotionsPlaceholder: string;
  readonly entityFilterAriaLabel: string;
  readonly allEntitiesOption: string;
  readonly optgroupL1: string;
  readonly optgroupL2: string;
  readonly optgroupL3: string;
  readonly optgroupL4: string;
  readonly levelFilterAriaLabel: string;
  readonly levelAll: string;
  readonly resetFiltersLabel: string;
  readonly termCountSingular: string;
  readonly termCountPlural: string;
  readonly proposalCountSingular: string;
  readonly proposalCountPlural: string;
  readonly quickAddScopeAriaLabel: string;
  readonly tableTermColumn: string;
  readonly tableEntityColumn: string;
  readonly tableActionsColumn: string;
  readonly emptyFilteredTerms: string;
  readonly emptyFilteredPromotions: string;
  readonly proposalTableTermColumn: string;
  readonly proposalTableTransitionColumn: string;
  readonly proposalTableAuthorColumn: string;
  readonly proposalTableStatusColumn: string;
  readonly proposalTableActionsColumn: string;
  readonly pendingTooltip: string;
  readonly promoteAriaPrefix: string;
  readonly tripartiteTabTitle: string;
  readonly tripartiteTabSubtitle: string;
  readonly enterpriseShortLabel: string;
  readonly domainShortFallback: string;
  readonly teamShortFallback: string;
  readonly workspaceShortFallback: string;
  readonly awaitingArbitrationLabel: string;
}

export const PLATFORM_GLOSSARY_FR: PlatformGlossaryCopy = {
  pageTitle: "Mon Glossaire",
  pageSubtitle:
    "Tous les glossaires accessibles (Entreprise, Directions, Équipes, Espaces), filtrables par entité de rattachement",
  tabsAriaLabel: "Sections Mon Glossaire",
  tabTerms: "Référentiel des termes",
  tabTripartite: "Audit tripartite & Doc/Code",
  searchTermsPlaceholder: "Rechercher un terme, une définition ou une entité…",
  searchPromotionsPlaceholder: "Rechercher une demande, une cible, un auteur…",
  entityFilterAriaLabel: "Filtrer par entité de rattachement",
  allEntitiesOption: "Toutes les entités",
  optgroupL1: "Entreprise (L1)",
  optgroupL2: "Directions (L2)",
  optgroupL3: "Équipes (L3)",
  optgroupL4: "Espaces accessibles (L4)",
  levelFilterAriaLabel: "Filtrer par niveau hiérarchique",
  levelAll: "Tous",
  resetFiltersLabel: "Réinitialiser",
  termCountSingular: "terme affiché",
  termCountPlural: "termes affichés",
  proposalCountSingular: "demande affichée",
  proposalCountPlural: "demandes affichées",
  quickAddScopeAriaLabel: "Entité de rattachement du nouveau terme",
  tableTermColumn: "Terme & Règle métier",
  tableEntityColumn: "Entité de rattachement",
  tableActionsColumn: "Actions",
  emptyFilteredTerms: "Aucun terme ne correspond à vos filtres.",
  emptyFilteredPromotions: "Aucune demande de promotion ne correspond à votre recherche.",
  proposalTableTermColumn: "Terme & Définition",
  proposalTableTransitionColumn: "Transition & Cible",
  proposalTableAuthorColumn: "Proposé par",
  proposalTableStatusColumn: "Statut",
  proposalTableActionsColumn: "Actions",
  pendingTooltip: "Promotion en attente de validation",
  promoteAriaPrefix: "Proposer la promotion de",
  tripartiteTabTitle: "Audit tripartite & cohérence Doc-vs-Code",
  tripartiteTabSubtitle:
    "Reliez Confluence, Git et Jira pour détecter les documentations obsolètes ou divergentes.",
  enterpriseShortLabel: "Entreprise (Global)",
  domainShortFallback: "Direction",
  teamShortFallback: "Équipe",
  workspaceShortFallback: "Espace",
  awaitingArbitrationLabel: "Arbitrage",
};

export const PLATFORM_GLOSSARY_EN: PlatformGlossaryCopy = {
  pageTitle: "My Glossary",
  pageSubtitle:
    "All accessible glossaries (Enterprise, Divisions, Teams, Spaces), filterable by owning entity",
  tabsAriaLabel: "My Glossary sections",
  tabTerms: "Terms Registry",
  tabTripartite: "Tripartite Audit & Doc/Code",
  searchTermsPlaceholder: "Search a term, definition, or entity…",
  searchPromotionsPlaceholder: "Search a request, target, or author…",
  entityFilterAriaLabel: "Filter by owning entity",
  allEntitiesOption: "All entities",
  optgroupL1: "Enterprise (L1)",
  optgroupL2: "Divisions (L2)",
  optgroupL3: "Teams (L3)",
  optgroupL4: "Accessible spaces (L4)",
  levelFilterAriaLabel: "Filter by hierarchy level",
  levelAll: "All",
  resetFiltersLabel: "Reset",
  termCountSingular: "term shown",
  termCountPlural: "terms shown",
  proposalCountSingular: "request shown",
  proposalCountPlural: "requests shown",
  quickAddScopeAriaLabel: "Owning entity for the new term",
  tableTermColumn: "Term & Business rule",
  tableEntityColumn: "Owning entity",
  tableActionsColumn: "Actions",
  emptyFilteredTerms: "No term matches your filters.",
  emptyFilteredPromotions: "No promotion request matches your search.",
  proposalTableTermColumn: "Term & Definition",
  proposalTableTransitionColumn: "Transition & Target",
  proposalTableAuthorColumn: "Proposed by",
  proposalTableStatusColumn: "Status",
  proposalTableActionsColumn: "Actions",
  pendingTooltip: "Promotion awaiting review",
  promoteAriaPrefix: "Propose promotion for",
  tripartiteTabTitle: "Tripartite Audit & Doc-vs-Code Consistency",
  tripartiteTabSubtitle:
    "Link Confluence, Git, and Jira to detect outdated or diverging documentation.",
  enterpriseShortLabel: "Enterprise (Global)",
  domainShortFallback: "Division",
  teamShortFallback: "Team",
  workspaceShortFallback: "Space",
  awaitingArbitrationLabel: "Arbitration",
};

export function getPlatformGlossaryCopy(locale: "fr" | "en"): PlatformGlossaryCopy {
  return locale === "fr" ? PLATFORM_GLOSSARY_FR : PLATFORM_GLOSSARY_EN;
}
