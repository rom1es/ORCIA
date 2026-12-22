import {
  OrciaIcon,
  OrciaTooltip,
  StatusBadge,
  type UiOntologyConceptView,
  type UiOntologyLevel,
} from "@orcia/ui";
import React from "react";
import type { OntologyGlossaryCopy } from "../../i18n/locales/ontology_glossary_labels";

export const ONTOLOGY_PROFILE_KEYS = [
  "EXECUTIVE",
  "PM_BUSINESS",
  "ARCHITECT",
  "TECH_LEAD",
  "DEVELOPER",
  "SECOPS",
] as const;

export function isWorkspaceTierLevel(level: UiOntologyLevel): boolean {
  return level === "4_WORKSPACE" || level === "3_WORKSPACE" || level === "4_RUN_EPHEMERAL";
}

export function mergeProfileTranslationsOnEdit(
  existing: Readonly<Record<string, string>> | undefined,
  previousDefinition: string,
  nextDefinition: string,
): Record<string, string> {
  const prevTrimmed = previousDefinition.trim();
  const merged: Record<string, string> = {};
  for (const key of ONTOLOGY_PROFILE_KEYS) {
    const current = existing?.[key]?.trim() ?? "";
    const isCustomized = current.length > 0 && current !== prevTrimmed;
    merged[key] = isCustomized ? current : nextDefinition;
  }
  return merged;
}

export function filterWorkspaceL4Concepts(
  concepts: readonly UiOntologyConceptView[],
  searchQuery: string,
): UiOntologyConceptView[] {
  const workspaceTerms = concepts.filter((c) => isWorkspaceTierLevel(c.level));
  const q = searchQuery.trim().toLowerCase();
  if (!q) return workspaceTerms;
  return workspaceTerms.filter(
    (c) =>
      c.canonicalTerm.toLowerCase().includes(q) ||
      c.definitionText.toLowerCase().includes(q),
  );
}

export function buildUpperLevelSiblingsMap(
  concepts: readonly UiOntologyConceptView[],
): Map<string, UiOntologyConceptView[]> {
  const map = new Map<string, UiOntologyConceptView[]>();
  for (const concept of concepts) {
    if (isWorkspaceTierLevel(concept.level)) continue;
    const key = concept.canonicalTerm.trim().toLowerCase();
    if (!key) continue;
    const list = map.get(key) ?? [];
    list.push(concept);
    map.set(key, list);
  }
  return map;
}

export interface WorkspaceGlossarySearchToolbarProps {
  readonly searchQuery: string;
  readonly onSearchQueryChange: (value: string) => void;
  readonly filteredCount: number;
  readonly copy: OntologyGlossaryCopy;
}

export function WorkspaceGlossarySearchToolbar({
  searchQuery,
  onSearchQueryChange,
  filteredCount,
  copy,
}: WorkspaceGlossarySearchToolbarProps): React.ReactElement {
  const countLabel =
    filteredCount > 1 ? copy.spaceGlossaryCountPlural : copy.spaceGlossaryCountSingular;
  return (
    <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3">
      <div className="relative min-w-[220px] max-w-md flex-1">
        <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]">
          <OrciaIcon name="search" size={14} />
        </span>
        <input
          type="text"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          data-testid="workspace-glossary-search-input"
          value={searchQuery}
          onChange={(e) => onSearchQueryChange(e.target.value)}
          aria-label={copy.spaceGlossarySearchPlaceholder}
          placeholder={copy.spaceGlossarySearchPlaceholder}
          className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
        />
        {searchQuery.length > 0 ? (
          <button
            type="button"
            data-testid="workspace-glossary-search-clear-btn"
            onClick={() => onSearchQueryChange("")}
            title={copy.spaceGlossarySearchClearLabel}
            aria-label={copy.spaceGlossarySearchClearLabel}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={12} />
          </button>
        ) : null}
      </div>
      <span
        data-testid="workspace-glossary-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {`${filteredCount} ${countLabel}`}
      </span>
    </div>
  );
}

export interface WorkspaceGlossaryL4TableProps {
  readonly terms: readonly UiOntologyConceptView[];
  readonly upperSiblingsByName: ReadonlyMap<string, readonly UiOntologyConceptView[]>;
  readonly pendingConceptKeys: readonly string[];
  readonly hasSearchQuery: boolean;
  readonly hasTeamTier: boolean;
  readonly isPersonal: boolean;
  readonly copy: OntologyGlossaryCopy;
  readonly getLevelBadgeLabel: (level: UiOntologyLevel) => string;
  readonly canEditConcept: (concept: UiOntologyConceptView) => boolean;
  readonly onEdit: (concept: UiOntologyConceptView) => void;
  readonly onPromote: (concept: UiOntologyConceptView) => void;
}

export function WorkspaceGlossaryL4Table({
  terms,
  upperSiblingsByName,
  pendingConceptKeys,
  hasSearchQuery,
  hasTeamTier,
  isPersonal,
  copy,
  getLevelBadgeLabel,
  canEditConcept,
  onEdit,
  onPromote,
}: WorkspaceGlossaryL4TableProps): React.ReactElement {
  return (
    <div
      data-testid="workspace-glossary-l4-table"
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      {terms.length === 0 ? (
        <div
          data-testid="workspace-glossary-l4-empty"
          className="px-6 py-12 text-center text-sm text-[var(--color-muted-foreground)]"
        >
          {hasSearchQuery ? copy.spaceGlossaryTableNoMatch : copy.spaceGlossaryTableEmpty}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                <th className="px-4 py-3">{copy.spaceGlossaryTableTermColumn}</th>
                <th className="whitespace-nowrap px-3 py-3">{copy.spaceGlossaryTableScopeColumn}</th>
                <th className="whitespace-nowrap px-4 py-3 text-right">{copy.spaceGlossaryTableActionsColumn}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)] text-xs">
              {terms.map((concept) => {
                const isPending = pendingConceptKeys.includes(concept.conceptKey);
                const isWorkspaceScoped =
                  concept.level === "4_WORKSPACE" || concept.level === "3_WORKSPACE";
                const canPromote =
                  !isPending &&
                  concept.level !== "1_ENTERPRISE" &&
                  !(isPersonal && isWorkspaceScoped) &&
                  (concept.canProposePromotion ?? true);
                const canEdit = canEditConcept(concept);
                const upperSiblings =
                  upperSiblingsByName.get(concept.canonicalTerm.trim().toLowerCase()) ?? [];
                const promoteLabel =
                  concept.level === "2_DOMAIN"
                    ? copy.workspaceGlossaryProposeOrg
                    : isWorkspaceScoped && hasTeamTier
                      ? copy.workspaceGlossaryProposeL4ToL3
                      : copy.workspaceGlossaryProposeTeamOrBu;

                return (
                  <tr
                    key={concept.conceptKey}
                    data-testid={`glossary-concept-card-${concept.conceptKey}`}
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
                      {upperSiblings.length > 0 ? (
                        <div className="mt-1.5 flex flex-wrap items-center gap-1.5 pl-6 text-[10px] text-[var(--color-muted-foreground)]">
                          <span>{copy.spaceGlossaryAlsoInLabel}</span>
                          {upperSiblings.map((sibling) => (
                            <StatusBadge
                              key={sibling.conceptKey}
                              label={getLevelBadgeLabel(sibling.level)}
                              tone="neutral"
                            />
                          ))}
                        </div>
                      ) : null}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">
                      <StatusBadge
                        testId={`glossary-concept-level-badge-${concept.conceptKey}`}
                        label={getLevelBadgeLabel(concept.level)}
                        tone="emerald"
                      />
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <div className="inline-flex items-center justify-end gap-1.5">
                        {canEdit ? (
                          <OrciaTooltip content={copy.spaceGlossaryEditTooltip}>
                            <button
                              type="button"
                              data-testid={`edit-glossary-concept-btn-${concept.conceptKey}`}
                              onClick={() => onEdit(concept)}
                              aria-label={`${copy.spaceGlossaryEditAriaPrefix} ${concept.canonicalTerm}`}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-border-focus)] hover:text-[var(--color-foreground)]"
                            >
                              <OrciaIcon name="pen" size={14} />
                            </button>
                          </OrciaTooltip>
                        ) : null}
                        {isPending ? (
                          <OrciaTooltip content={copy.workspaceGlossaryProposedBadge}>
                            <span
                              data-testid={`promoted-glossary-badge-${concept.conceptKey}`}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-arbitration-bg)] text-[var(--color-arbitration-amber)]"
                            >
                              <OrciaIcon name="hourglass" size={14} />
                              <span className="sr-only">{copy.workspaceGlossaryProposedBadge}</span>
                            </span>
                          </OrciaTooltip>
                        ) : null}
                        {canPromote ? (
                          <OrciaTooltip content={promoteLabel}>
                            <button
                              type="button"
                              data-testid={`promote-glossary-concept-btn-${concept.conceptKey}`}
                              onClick={() => onPromote(concept)}
                              aria-label={`${promoteLabel} — ${concept.canonicalTerm}`}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-primary-cobalt)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:bg-[var(--color-badge-cobalt-bg)]"
                            >
                              <OrciaIcon name="promoteUp" size={14} />
                              <span className="sr-only">{promoteLabel}</span>
                            </button>
                          </OrciaTooltip>
                        ) : null}
                        {!canEdit && !isPending && !canPromote ? (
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
  );
}
