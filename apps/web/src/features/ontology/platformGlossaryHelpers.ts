import type {
  ControlCenterWorkspaceGovItem,
  StatusBadgeTone,
  UiOntologyConceptView,
  UiOntologyLevel,
} from "@orcia/ui";
import type { OntologyPromotionProposalDetailItem, WritableScopeOptionItem } from "../../components/ontologyApiBridge";
import type { ConfiguredOrgUnit } from "../../components/platformSetupStorageHelpers";
import type { PlatformGlossaryCopy } from "../../i18n/locales/platform_glossary_labels";

export type GlossaryTierCode = "L1" | "L2" | "L3" | "L4";
export type GlossaryLevelFilter = "all" | GlossaryTierCode;

export interface GlossaryEntityOption {
  readonly key: string;
  readonly tier: GlossaryTierCode;
  readonly scopeId: string;
  readonly shortLabel: string;
}

export interface GroupedByTier<T> {
  readonly L1: readonly T[];
  readonly L2: readonly T[];
  readonly L3: readonly T[];
  readonly L4: readonly T[];
}

export function normalizeOntologyTier(level: string): GlossaryTierCode {
  if (level === "1_ENTERPRISE") return "L1";
  if (level === "2_DOMAIN") return "L2";
  if (level === "3_TEAM") return "L3";
  return "L4";
}

export function resolveEntityKey(level: string, scopeId: string): string {
  const tier = normalizeOntologyTier(level);
  if (tier === "L1") return "L1:scope-global";
  return `${tier}:${scopeId}`;
}

export function getTierBadgeTone(tier: GlossaryTierCode): StatusBadgeTone {
  if (tier === "L1") return "neutral";
  if (tier === "L2") return "cyan";
  if (tier === "L3") return "cobalt";
  return "emerald";
}

export function buildGlossaryEntityOptions(params: {
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly concepts: readonly UiOntologyConceptView[];
  readonly writableScopes: readonly WritableScopeOptionItem[];
  readonly copy: PlatformGlossaryCopy;
}): GlossaryEntityOption[] {
  const { orgUnits, workspaces, concepts, writableScopes, copy } = params;
  const seen = new Set<string>();
  const out: GlossaryEntityOption[] = [];

  const pushUnique = (tier: GlossaryTierCode, scopeId: string, shortLabel: string) => {
    const key = tier === "L1" ? "L1:scope-global" : `${tier}:${scopeId}`;
    if (!scopeId || seen.has(key)) return;
    seen.add(key);
    out.push({ key, tier, scopeId, shortLabel });
  };

  pushUnique("L1", "scope-global", copy.enterpriseShortLabel);

  for (const unit of orgUnits) {
    if (unit.level === "BU") {
      pushUnique("L2", unit.id, unit.name || copy.domainShortFallback);
    } else if (unit.level === "TEAM") {
      pushUnique("L3", unit.id, unit.name || copy.teamShortFallback);
    }
  }
  for (const ws of workspaces) {
    pushUnique("L4", ws.workspaceId, ws.name || copy.workspaceShortFallback);
  }
  for (const scope of writableScopes) {
    const tier = normalizeOntologyTier(scope.level);
    pushUnique(tier, scope.scope_id, scope.label || scope.scope_id);
  }
  for (const concept of concepts) {
    const tier = normalizeOntologyTier(concept.level);
    const fallback =
      tier === "L1"
        ? copy.enterpriseShortLabel
        : tier === "L2"
          ? `${copy.domainShortFallback} · ${concept.scopeId}`
          : tier === "L3"
            ? `${copy.teamShortFallback} · ${concept.scopeId}`
            : `${copy.workspaceShortFallback} · ${concept.scopeId}`;
    pushUnique(tier, concept.scopeId, fallback);
  }
  return out;
}

export function groupEntitiesByTier(
  options: readonly GlossaryEntityOption[],
): GroupedByTier<GlossaryEntityOption> {
  return {
    L1: options.filter((o) => o.tier === "L1"),
    L2: options.filter((o) => o.tier === "L2"),
    L3: options.filter((o) => o.tier === "L3"),
    L4: options.filter((o) => o.tier === "L4"),
  };
}

export interface IndexedWritableScope {
  readonly scope: WritableScopeOptionItem;
  readonly index: number;
  readonly tier: GlossaryTierCode;
}

export function groupWritableScopesByTier(
  writableScopes: readonly WritableScopeOptionItem[],
): GroupedByTier<IndexedWritableScope> {
  const indexed = writableScopes.map((scope, index) => ({
    scope,
    index,
    tier: normalizeOntologyTier(scope.level),
  }));
  return {
    L1: indexed.filter((x) => x.tier === "L1"),
    L2: indexed.filter((x) => x.tier === "L2"),
    L3: indexed.filter((x) => x.tier === "L3"),
    L4: indexed.filter((x) => x.tier === "L4"),
  };
}

export function formatWritableScopeLabel(
  scope: WritableScopeOptionItem,
  levelLabels: Readonly<Record<UiOntologyLevel, string>>,
): string {
  const levelLabel = levelLabels[scope.level as UiOntologyLevel] ?? scope.level;
  if (scope.label.trim().toLowerCase() === levelLabel.trim().toLowerCase()) {
    return levelLabel;
  }
  return `${levelLabel} · ${scope.label}`;
}

export function buildConceptSiblingsMap(
  concepts: readonly UiOntologyConceptView[],
): Map<string, UiOntologyConceptView[]> {
  const map = new Map<string, UiOntologyConceptView[]>();
  for (const concept of concepts) {
    const key = concept.canonicalTerm.trim().toLowerCase();
    if (!key) continue;
    const list = map.get(key) ?? [];
    list.push(concept);
    map.set(key, list);
  }
  return map;
}

export function countConceptsByEntity(
  concepts: readonly UiOntologyConceptView[],
): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const c of concepts) {
    const key = resolveEntityKey(c.level, c.scopeId);
    counts[key] = (counts[key] ?? 0) + 1;
  }
  return counts;
}

export function countConceptsByTier(
  concepts: readonly UiOntologyConceptView[],
): Record<GlossaryLevelFilter, number> {
  const out: Record<GlossaryLevelFilter, number> = { all: concepts.length, L1: 0, L2: 0, L3: 0, L4: 0 };
  for (const c of concepts) {
    out[normalizeOntologyTier(c.level)] += 1;
  }
  return out;
}

export function filterPlatformGlossaryConcepts(params: {
  readonly concepts: readonly UiOntologyConceptView[];
  readonly levelFilter: GlossaryLevelFilter;
  readonly entityFilter: string;
  readonly searchQuery: string;
  readonly entityByKey: ReadonlyMap<string, GlossaryEntityOption>;
}): UiOntologyConceptView[] {
  const { concepts, levelFilter, entityFilter, searchQuery, entityByKey } = params;
  const q = searchQuery.trim().toLowerCase();
  return concepts.filter((concept) => {
    const tier = normalizeOntologyTier(concept.level);
    const entityKey = resolveEntityKey(concept.level, concept.scopeId);
    if (levelFilter !== "all" && tier !== levelFilter) return false;
    if (entityFilter !== "all" && entityKey !== entityFilter) return false;
    if (!q) return true;
    const entityLabel = entityByKey.get(entityKey)?.shortLabel ?? "";
    return (
      concept.canonicalTerm.toLowerCase().includes(q) ||
      concept.definitionText.toLowerCase().includes(q) ||
      tier.toLowerCase().includes(q) ||
      concept.scopeId.toLowerCase().includes(q) ||
      entityLabel.toLowerCase().includes(q)
    );
  });
}

export function filterPlatformGlossaryProposals(
  proposals: readonly OntologyPromotionProposalDetailItem[],
  searchQuery: string,
): OntologyPromotionProposalDetailItem[] {
  const q = searchQuery.trim().toLowerCase();
  if (!q) return [...proposals];
  return proposals.filter(
    (p) =>
      p.canonical_term.toLowerCase().includes(q) ||
      (p.definition_text ?? "").toLowerCase().includes(q) ||
      p.target_scope_id.toLowerCase().includes(q) ||
      p.proposed_by_user_id.toLowerCase().includes(q),
  );
}

export function formatConceptBadgeLabel(
  concept: UiOntologyConceptView,
  entityByKey: ReadonlyMap<string, GlossaryEntityOption>,
  copy: PlatformGlossaryCopy,
): string {
  const tier = normalizeOntologyTier(concept.level);
  const key = resolveEntityKey(concept.level, concept.scopeId);
  const entity = entityByKey.get(key);
  if (tier === "L1") return `L1 · ${copy.enterpriseShortLabel}`;
  if (entity) return `${tier} · ${entity.shortLabel}`;
  return `${tier} · ${concept.scopeId}`;
}
