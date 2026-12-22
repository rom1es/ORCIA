import { OrciaIcon, OrciaTooltip, StatusBadge, type UiOntologyConceptView } from "@orcia/ui";
import React, { useMemo } from "react";
import type { WritableScopeOptionItem } from "../../components/ontologyApiBridge";
import type { OntologyGlossaryCopy } from "../../i18n/locales/ontology_glossary_labels";
import type { PlatformGlossaryCopy } from "../../i18n/locales/platform_glossary_labels";
import {
  formatConceptBadgeLabel,
  formatWritableScopeLabel,
  getTierBadgeTone,
  groupEntitiesByTier,
  groupWritableScopesByTier,
  normalizeOntologyTier,
  type GlossaryEntityOption,
  type GlossaryLevelFilter,
  type GlossaryTierCode,
} from "./platformGlossaryHelpers";

const TIER_CODES: readonly GlossaryTierCode[] = ["L1", "L2", "L3", "L4"];
const LEVEL_FILTERS: readonly GlossaryLevelFilter[] = ["all", "L1", "L2", "L3", "L4"];
const OPTGROUP_LABEL_KEY: Record<GlossaryTierCode, keyof PlatformGlossaryCopy> = {
  L1: "optgroupL1",
  L2: "optgroupL2",
  L3: "optgroupL3",
  L4: "optgroupL4",
};

export interface PlatformGlossaryToolbarProps {
  readonly activeTab: "EXPLORER" | "PROPOSALS" | "TRIPARTITE";
  readonly searchQuery: string;
  readonly onSearchQueryChange: (value: string) => void;
  readonly entityFilter: string;
  readonly onSelectEntity: (key: string) => void;
  readonly levelFilter: GlossaryLevelFilter;
  readonly onSelectLevel: (level: GlossaryLevelFilter) => void;
  readonly onResetFilters: () => void;
  readonly entityOptions: readonly GlossaryEntityOption[];
  readonly totalAccessibleCount: number;
  readonly countsByEntity: Readonly<Record<string, number>>;
  readonly countsByTier: Readonly<Record<GlossaryLevelFilter, number>>;
  readonly displayedCount: number;
  readonly pCopy: PlatformGlossaryCopy;
  readonly copy: OntologyGlossaryCopy;
}

export function PlatformGlossaryToolbar({
  activeTab, searchQuery, onSearchQueryChange, entityFilter, onSelectEntity,
  levelFilter, onSelectLevel, onResetFilters, entityOptions, totalAccessibleCount,
  countsByEntity, countsByTier, displayedCount, pCopy, copy,
}: PlatformGlossaryToolbarProps): React.ReactElement | null {
  const groupedEntities = useMemo(() => groupEntitiesByTier(entityOptions), [entityOptions]);
  if (activeTab === "TRIPARTITE") return null;

  const placeholder =
    activeTab === "EXPLORER" ? pCopy.searchTermsPlaceholder : pCopy.searchPromotionsPlaceholder;
  const countLabel =
    activeTab === "EXPLORER"
      ? displayedCount > 1 ? pCopy.termCountPlural : pCopy.termCountSingular
      : displayedCount > 1 ? pCopy.proposalCountPlural : pCopy.proposalCountSingular;
  const hasFilters = entityFilter !== "all" || levelFilter !== "all";

  return (
    <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3">
      <div className="flex min-w-[240px] flex-1 flex-wrap items-center gap-2.5">
        <div className="relative min-w-[200px] max-w-sm flex-1">
          <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]">
            <OrciaIcon name="search" size={14} />
          </span>
          <input
            type="text"
            autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
            data-testid="glossary-search-input"
            value={searchQuery}
            onChange={(e) => onSearchQueryChange(e.target.value)}
            aria-label={placeholder}
            placeholder={placeholder}
            className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
          />
          {searchQuery.length > 0 ? (
            <button
              type="button"
              data-testid="glossary-search-clear-btn"
              onClick={() => onSearchQueryChange("")}
              title={copy.spaceGlossarySearchClearLabel}
              aria-label={copy.spaceGlossarySearchClearLabel}
              className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
            >
              <OrciaIcon name="close" size={12} />
            </button>
          ) : null}
        </div>

        {activeTab === "EXPLORER" ? (
          <>
            <select
              data-testid="glossary-entity-filter-select"
              aria-label={pCopy.entityFilterAriaLabel}
              value={entityFilter}
              onChange={(e) => onSelectEntity(e.target.value)}
              className="max-w-[280px] rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] px-2.5 py-1.5 text-xs font-medium text-[var(--color-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
            >
              <option value="all">{`${pCopy.allEntitiesOption} (${totalAccessibleCount})`}</option>
              {TIER_CODES.map((tier) =>
                groupedEntities[tier].length > 0 ? (
                  <optgroup key={tier} label={pCopy[OPTGROUP_LABEL_KEY[tier]]}>
                    {groupedEntities[tier].map((opt) => (
                      <option key={opt.key} value={opt.key}>
                        {`${opt.shortLabel} (${countsByEntity[opt.key] ?? 0})`}
                      </option>
                    ))}
                  </optgroup>
                ) : null,
              )}
            </select>

            <div
              data-testid="glossary-level-filter-group"
              role="group"
              aria-label={pCopy.levelFilterAriaLabel}
              className="inline-flex items-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] p-0.5 text-xs"
            >
              {LEVEL_FILTERS.map((lvl) => {
                const active = levelFilter === lvl;
                return (
                  <button
                    key={lvl}
                    type="button"
                    data-testid={`glossary-level-pill-${lvl}`}
                    aria-pressed={active}
                    onClick={() => onSelectLevel(lvl)}
                    className={`whitespace-nowrap rounded-md px-2 py-1 font-medium tabular-nums transition-colors ${
                      active
                        ? "bg-[var(--color-badge-cobalt-bg)] text-[var(--color-badge-cobalt-fg)]"
                        : "text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
                    }`}
                  >
                    {lvl === "all" ? pCopy.levelAll : lvl}{" "}
                    <span className="text-[10px] opacity-75">{`(${countsByTier[lvl]})`}</span>
                  </button>
                );
              })}
            </div>

            {hasFilters ? (
              <button
                type="button"
                data-testid="glossary-reset-filters-btn"
                onClick={onResetFilters}
                className="whitespace-nowrap text-xs font-medium text-[var(--color-primary-cobalt)] hover:underline"
              >
                {pCopy.resetFiltersLabel}
              </button>
            ) : null}
          </>
        ) : null}
      </div>

      <span
        data-testid="glossary-displayed-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {`${displayedCount} ${countLabel}`}
      </span>
    </div>
  );
}

export interface PlatformGlossaryTermsSectionProps {
  readonly writableScopes: readonly WritableScopeOptionItem[];
  readonly selectedScopeIdx: number;
  readonly onSelectScopeIdx: (idx: number) => void;
  readonly conceptName: string;
  readonly onConceptNameChange: (val: string) => void;
  readonly conceptDef: string;
  readonly onConceptDefChange: (val: string) => void;
  readonly isSaving: boolean;
  readonly onAddConcept: (e: React.FormEvent) => void;
  readonly concepts: readonly UiOntologyConceptView[];
  readonly siblingsByTerm: ReadonlyMap<string, readonly UiOntologyConceptView[]>;
  readonly entityByKey: ReadonlyMap<string, GlossaryEntityOption>;
  readonly pendingConceptKeys: ReadonlySet<string>;
  readonly onEditConcept: (concept: UiOntologyConceptView) => void;
  readonly onProposePromotion: (concept: UiOntologyConceptView) => void;
  readonly copy: OntologyGlossaryCopy;
  readonly pCopy: PlatformGlossaryCopy;
}

export function PlatformGlossaryTermsSection({
  writableScopes, selectedScopeIdx, onSelectScopeIdx, conceptName, onConceptNameChange,
  conceptDef, onConceptDefChange, isSaving, onAddConcept, concepts, siblingsByTerm,
  entityByKey, pendingConceptKeys, onEditConcept, onProposePromotion, copy, pCopy,
}: PlatformGlossaryTermsSectionProps): React.ReactElement {
  const groupedScopes = useMemo(() => groupWritableScopesByTier(writableScopes), [writableScopes]);

  return (
    <div data-testid="ontology-kb-explorer-panel" className="space-y-4">
      <section
        data-testid="ontology-create-concept-card"
        className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-3 shadow-[var(--shadow-card)]"
      >
        {writableScopes.length === 0 ? (
          <p data-testid="ontology-readonly-notice" className="m-0 text-xs text-[var(--color-muted-foreground)]">
            {copy.noWritableLevelBanner}
          </p>
        ) : (
          <form
            data-testid="ontology-create-concept-form"
            autoComplete="off"
            data-lpignore="true"
            data-form-type="other"
            onSubmit={onAddConcept}
            className="flex flex-col items-stretch gap-2.5 lg:flex-row lg:items-center"
          >
            <input
              type="text"
              autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
              data-testid="ontology-concept-name-input"
              value={conceptName}
              onChange={(e) => onConceptNameChange(e.target.value)}
              placeholder={copy.termPlaceholder}
              className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-3 py-1.5 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:bg-[var(--color-surface-card)] focus:outline-none lg:w-56"
            />
            <input
              type="text"
              autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"
              data-testid="ontology-concept-def-input"
              value={conceptDef}
              onChange={(e) => onConceptDefChange(e.target.value)}
              placeholder={copy.defPlaceholder}
              className="flex-1 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-3 py-1.5 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:bg-[var(--color-surface-card)] focus:outline-none"
            />
            <div className="inline-flex shrink-0 flex-wrap items-center gap-2 sm:flex-nowrap">
              <select
                data-testid="ontology-level-select"
                aria-label={pCopy.quickAddScopeAriaLabel}
                value={String(selectedScopeIdx)}
                onChange={(e) => onSelectScopeIdx(Number(e.target.value))}
                className="max-w-[260px] rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2.5 py-1.5 text-xs font-medium text-[var(--color-foreground)] focus:border-[var(--color-border-focus)] focus:bg-[var(--color-surface-card)] focus:outline-none"
              >
                {TIER_CODES.map((tier) =>
                  groupedScopes[tier].length > 0 ? (
                    <optgroup key={tier} label={pCopy[OPTGROUP_LABEL_KEY[tier]]}>
                      {groupedScopes[tier].map((item) => (
                        <option key={`${item.scope.level}:${item.scope.scope_id}`} value={String(item.index)}>
                          {formatWritableScopeLabel(item.scope, copy.levelLabels)}
                        </option>
                      ))}
                    </optgroup>
                  ) : null,
                )}
              </select>
              <button
                type="submit"
                disabled={isSaving || !conceptName.trim()}
                data-testid="ontology-create-concept-btn"
                className="orcia-ds-btn orcia-ds-btn-primary inline-flex items-center gap-1.5 whitespace-nowrap"
              >
                <OrciaIcon name="plus" size={14} />
                <span>{isSaving ? copy.addingLabel : copy.addButtonLabel}</span>
              </button>
            </div>
          </form>
        )}
      </section>

      <div
        data-testid="platform-glossary-terms-table"
        className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
      >
        {concepts.length === 0 ? (
          <div data-testid="platform-glossary-terms-empty" className="px-6 py-12 text-center text-sm text-[var(--color-muted-foreground)]">
            {pCopy.emptyFilteredTerms}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                  <th className="px-4 py-3">{pCopy.tableTermColumn}</th>
                  <th className="whitespace-nowrap px-3 py-3">{pCopy.tableEntityColumn}</th>
                  <th className="whitespace-nowrap px-4 py-3 text-right">{pCopy.tableActionsColumn}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-xs">
                {concepts.map((concept) => {
                  const tier = normalizeOntologyTier(concept.level);
                  const badgeLabel = formatConceptBadgeLabel(concept, entityByKey, pCopy);
                  const siblings = (
                    siblingsByTerm.get(concept.canonicalTerm.trim().toLowerCase()) ?? []
                  ).filter((other) => other.conceptKey !== concept.conceptKey);
                  const isPending = pendingConceptKeys.has(concept.conceptKey);
                  const canPromote =
                    !isPending && Boolean(concept.canProposePromotion) && Boolean(concept.nextPromotionLevel);

                  return (
                    <tr
                      key={concept.conceptKey}
                      data-testid={`ontology-card-${concept.conceptKey}`}
                      className="transition-colors hover:bg-[var(--color-surface-hover)]"
                    >
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2 font-semibold text-[var(--color-foreground)]">
                          <span className="shrink-0 text-[var(--color-primary-cobalt)]">
                            <OrciaIcon name="bookOpen" size={14} />
                          </span>
                          <span>{concept.canonicalTerm}</span>
                        </div>
                        <p className="mt-0.5 pl-6 text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
                          {concept.definitionText}
                        </p>
                        {siblings.length > 0 ? (
                          <div
                            data-testid={`ontology-siblings-${concept.conceptKey}`}
                            className="mt-1.5 flex flex-wrap items-center gap-1.5 pl-6 text-[10px] text-[var(--color-muted-foreground)]"
                          >
                            <span>{copy.spaceGlossaryAlsoInLabel}</span>
                            {siblings.map((sib) => (
                              <StatusBadge
                                key={sib.conceptKey}
                                label={formatConceptBadgeLabel(sib, entityByKey, pCopy)}
                                tone="neutral"
                              />
                            ))}
                          </div>
                        ) : null}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        <StatusBadge label={badgeLabel} tone={getTierBadgeTone(tier)} />
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right">
                        <div className="inline-flex items-center justify-end gap-1.5">
                          {concept.canEdit ? (
                            <OrciaTooltip content={copy.spaceGlossaryEditTooltip}>
                              <button
                                type="button"
                                data-testid={`edit-ontology-concept-btn-${concept.conceptKey}`}
                                onClick={() => onEditConcept(concept)}
                                aria-label={`${copy.spaceGlossaryEditAriaPrefix} ${concept.canonicalTerm}`}
                                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-border-focus)] hover:text-[var(--color-foreground)]"
                              >
                                <OrciaIcon name="pen" size={14} />
                              </button>
                            </OrciaTooltip>
                          ) : null}
                          {isPending ? (
                            <OrciaTooltip content={pCopy.pendingTooltip}>
                              <span
                                data-testid={`ontology-pending-badge-${concept.conceptKey}`}
                                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-arbitration-bg)] text-[var(--color-arbitration-amber)]"
                              >
                                <OrciaIcon name="hourglass" size={14} />
                                <span className="sr-only">{pCopy.pendingTooltip}</span>
                              </span>
                            </OrciaTooltip>
                          ) : null}
                          {canPromote ? (
                            <OrciaTooltip content={copy.proposeUpButtonLabel}>
                              <button
                                type="button"
                                data-testid={`promote-btn-${concept.conceptKey}`}
                                onClick={() => onProposePromotion(concept)}
                                aria-label={`${pCopy.promoteAriaPrefix} ${concept.canonicalTerm}`}
                                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-primary-cobalt)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:bg-[var(--color-badge-cobalt-bg)]"
                              >
                                <OrciaIcon name="promoteUp" size={14} />
                              </button>
                            </OrciaTooltip>
                          ) : null}
                          {!concept.canEdit && !isPending && !canPromote ? (
                            <span className="text-[11px] text-[var(--color-muted-foreground)]">
                              {copy.spaceGlossaryNoActionsDash}
                            </span>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
