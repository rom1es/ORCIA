import {
  DisabledButtonAlertIndicator,
  GlossaryTermEditDialog,
  OrciaAlertBanner,
  type ControlCenterWorkspaceGovItem,
  type UiOntologyConceptView,
  type UiOntologyLevel,
} from "@orcia/ui";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchOntologyConceptsFromApi,
  fetchOntologyPromotionsFromApi,
  proposeOntologyPromotionToApi,
  slugifyScopedConceptKey,
  upsertOntologyConceptToApi,
  type WritableScopeOptionItem,
} from "../../components/ontologyApiBridge";
import type { ConfiguredOrgUnit } from "../../components/platformSetupStore";
import { formatI18nTemplate, normalizeWebLocale, useI18n } from "../../i18n";
import {
  type GlossaryScopeTier,
  resolveGlossaryScopeId,
  WorkspaceGlossaryCascadeGrid,
  WorkspaceGlossaryCascadeSummaryBar,
} from "./WorkspaceGlossaryCascadeGrid";
import {
  buildUpperLevelSiblingsMap,
  filterWorkspaceL4Concepts,
  mergeProfileTranslationsOnEdit,
  WorkspaceGlossaryL4Table,
  WorkspaceGlossarySearchToolbar,
} from "./WorkspaceGlossaryL4Table";
import type { WorkspaceFeedbackInput } from "./workspaceFeedbackTypes";
import {
  buildWorkspaceGlossaryCascadeModel,
  resolveGlossaryPromotionLevel,
} from "./workspaceGlossaryHelpers";

export type SpaceGlossarySubTab = "l4" | "cascade";

export interface WorkspaceGlossaryAndOntologyTabProps {
  readonly isFr: boolean;
  readonly selectedWorkspace: ControlCenterWorkspaceGovItem | null;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly ontologyConcepts: readonly UiOntologyConceptView[];
  readonly refreshNonce?: number;
  readonly layoutMode?: "embedded" | "integrated";
  readonly activeTab?: SpaceGlossarySubTab;
  readonly searchQuery?: string;
  readonly onSearchQueryChange?: (value: string) => void;
  readonly onCountsChange?: (counts: { readonly l4: number; readonly cascade: number }) => void;
  readonly openHelpSection: (sectionId: string) => void;
  readonly onAddConcept: (input: UiOntologyConceptView) => void;
  readonly onPromoteConcept: (
    conceptKey: string,
    targetLevel: UiOntologyLevel,
    targetScopeId?: string,
  ) => void;
  readonly onPromotionsChanged?: () => void;
  readonly onFeedback?: (feedback: WorkspaceFeedbackInput) => void;
}

const inputStyle: React.CSSProperties = {
  padding: "7px 10px",
  borderRadius: "var(--radius-sm)",
  border: "1px solid var(--color-border)",
  backgroundColor: "var(--color-surface-card)",
  color: "var(--color-foreground)",
};

export function WorkspaceGlossaryAndOntologyTab({
  selectedWorkspace,
  orgUnits,
  ontologyConcepts,
  refreshNonce = 0,
  layoutMode = "embedded",
  activeTab = "l4",
  searchQuery: controlledSearchQuery,
  onSearchQueryChange,
  onCountsChange,
  onAddConcept,
  onPromotionsChanged,
  onFeedback,
}: WorkspaceGlossaryAndOntologyTabProps): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const copy = dictionary.ontologyGlossary;
  const glossaryTabCopy = dictionary.featureWorkspaces.glossaryTab;
  const typedLocale = normalizeWebLocale(locale);

  const onFeedbackRef = useRef(onFeedback);
  onFeedbackRef.current = onFeedback;
  const [termName, setTermName] = useState("");
  const [termDefinition, setTermDefinition] = useState("");
  const [localSearchQuery, setLocalSearchQuery] = useState("");
  const [selectedScopeTier, setSelectedScopeTier] = useState<GlossaryScopeTier>(
    selectedWorkspace ? "WORKSPACE" : "ENTERPRISE",
  );
  const [serverConcepts, setServerConcepts] = useState<readonly UiOntologyConceptView[]>([]);
  const [pendingConceptKeys, setPendingConceptKeys] = useState<readonly string[]>([]);
  const [writableLevels, setWritableLevels] = useState<readonly UiOntologyLevel[] | null>(null);
  const [writableScopes, setWritableScopes] = useState<readonly WritableScopeOptionItem[]>([]);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [editingConcept, setEditingConcept] = useState<UiOntologyConceptView | null>(null);
  const [isSavingEdit, setIsSavingEdit] = useState(false);

  const searchQuery = controlledSearchQuery ?? localSearchQuery;
  const setSearchQuery = onSearchQueryChange ?? setLocalSearchQuery;

  const reportError = useCallback((message: string) => {
    if (onFeedbackRef.current) { setErrorBanner(null); onFeedbackRef.current({ tone: "crimson", message }); }
    else setErrorBanner(message);
  }, []);

  const loadFromServer = useCallback(async () => {
    try {
      const [cRes, pRes] = await Promise.all([fetchOntologyConceptsFromApi(typedLocale), fetchOntologyPromotionsFromApi(typedLocale)]);
      setServerConcepts(cRes.concepts);
      setWritableLevels(cRes.writableLevels);
      setWritableScopes(cRes.writableScopes);
      setPendingConceptKeys(pRes.proposals.filter((p) => p.status === "PENDING_REVIEW").map((p) => p.concept_key));
    } catch (err: unknown) {
      reportError(err instanceof Error ? err.message : copy.errorFallback);
    }
  }, [typedLocale, copy.errorFallback, reportError]);

  useEffect(() => {
    void loadFromServer();
  }, [loadFromServer, refreshNonce]);

  useEffect(() => {
    setSelectedScopeTier(selectedWorkspace ? "WORKSPACE" : "ENTERPRISE");
    setTermName(""); setTermDefinition(""); setEditingConcept(null); setErrorBanner(null);
  }, [selectedWorkspace?.workspaceId]);

  const displayedConcepts = serverConcepts.length > 0 ? serverConcepts : ontologyConcepts;
  const model = useMemo(
    () =>
      buildWorkspaceGlossaryCascadeModel({
        selectedWorkspace,
        orgUnits,
        displayedConcepts,
        copy,
        glossaryTabCopy,
      }),
    [selectedWorkspace, orgUnits, displayedConcepts, copy, glossaryTabCopy],
  );

  const filteredL4Terms = useMemo(
    () => filterWorkspaceL4Concepts(displayedConcepts, searchQuery),
    [displayedConcepts, searchQuery],
  );
  const upperSiblingsByName = useMemo(
    () => buildUpperLevelSiblingsMap(displayedConcepts),
    [displayedConcepts],
  );
  const totalL4Count = useMemo(
    () => filterWorkspaceL4Concepts(displayedConcepts, "").length,
    [displayedConcepts],
  );
  const totalCascadeCount = useMemo(
    () => model.cascadeTiers.reduce((sum, tier) => sum + tier.items.length, 0),
    [model.cascadeTiers],
  );

  useEffect(() => {
    onCountsChange?.({ l4: totalL4Count, cascade: totalCascadeCount });
  }, [onCountsChange, totalL4Count, totalCascadeCount]);

  const canTier = useCallback(
    (lvl: UiOntologyLevel) =>
      writableLevels === null || writableLevels.includes(lvl) || (lvl === "4_WORKSPACE" && writableLevels.includes("3_WORKSPACE")),
    [writableLevels],
  );

  const canEditConcept = (concept: UiOntologyConceptView): boolean => {
    if (concept.canEdit === false) return false;
    if (concept.canEdit === true) return true;
    return canTier(concept.level);
  };

  const handleCreateConcept = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!termName.trim()) return;
    setErrorBanner(null);
    const mappedLevel: UiOntologyLevel =
      selectedScopeTier === "ENTERPRISE"
        ? "1_ENTERPRISE"
        : selectedScopeTier === "BU"
          ? "2_DOMAIN"
          : selectedScopeTier === "TEAM" && model.hasTeamTier
            ? "3_TEAM"
            : "4_WORKSPACE";
    const resolvedScopeId = resolveGlossaryScopeId({
      selectedScopeTier: mappedLevel === "4_WORKSPACE" ? "WORKSPACE" : selectedScopeTier,
      writableScopes,
      parentBuUnit: model.parentBuUnit,
      preferredTeamId: selectedWorkspace?.ownerOrgUnitId ?? model.ownerTeamUnit?.id,
      hasSelectedWorkspace: Boolean(selectedWorkspace),
      wsId: model.wsId,
    });
    if (!resolvedScopeId) {
      reportError(copy.errorFallback);
      return;
    }
    const cleanDef = termDefinition.trim() || termName.trim();
    const conceptKey = slugifyScopedConceptKey(termName, mappedLevel, resolvedScopeId);
    const payload: UiOntologyConceptView = {
      conceptKey,
      canonicalTerm: termName.trim(),
      level: mappedLevel,
      scopeId: resolvedScopeId,
      definitionText: cleanDef,
      immutable: mappedLevel === "1_ENTERPRISE",
      synonyms: [],
      profileTranslations: mergeProfileTranslationsOnEdit(undefined, "", cleanDef),
      impactedTemplates: [],
      impactedWorkflows: [],
      impactedRuns: [],
    };
    try {
      await upsertOntologyConceptToApi(typedLocale, payload);
      onAddConcept(payload);
      setTermName("");
      setTermDefinition("");
      await loadFromServer();
    } catch (err: unknown) {
      reportError(err instanceof Error ? err.message : copy.errorFallback);
    }
  };

  const handleEditSubmit = async (
    concept: UiOntologyConceptView,
    updates: { readonly canonicalTerm: string; readonly definitionText: string },
  ) => {
    setIsSavingEdit(true);
    setErrorBanner(null);
    try {
      const updatedPayload: UiOntologyConceptView = {
        ...concept,
        canonicalTerm: updates.canonicalTerm,
        definitionText: updates.definitionText,
        profileTranslations: mergeProfileTranslationsOnEdit(
          concept.profileTranslations,
          concept.definitionText,
          updates.definitionText,
        ),
      };
      await upsertOntologyConceptToApi(typedLocale, updatedPayload);
      setEditingConcept(null);
      await loadFromServer();
      onFeedbackRef.current?.({
        tone: "emerald",
        message: formatI18nTemplate(copy.workspaceGlossaryUpdatedTemplate, {
          term: updates.canonicalTerm,
        }),
      });
    } catch (err: unknown) {
      reportError(err instanceof Error ? err.message : copy.errorFallback);
    } finally {
      setIsSavingEdit(false);
    }
  };

  const handlePromote = async (concept: UiOntologyConceptView) => {
    setErrorBanner(null);
    const targetLevel = resolveGlossaryPromotionLevel({
      concept,
      hasTeamTier: model.hasTeamTier,
      hasTeamScopeId: Boolean(selectedWorkspace?.ownerOrgUnitId || model.ownerTeamUnit?.id),
    });
    try {
      await proposeOntologyPromotionToApi(typedLocale, {
        concept_key: concept.conceptKey,
        target_level: targetLevel,
        target_scope_id: concept.nextPromotionScopeId ?? undefined,
      });
      await loadFromServer();
      onPromotionsChanged?.();
    } catch (err: unknown) {
      reportError(err instanceof Error ? err.message : copy.errorFallback);
    }
  };

  const isSubmitDisabled = !termName.trim();
  const getLevelBadgeLabel = (level: UiOntologyLevel): string => {
    if (level === "1_ENTERPRISE") return copy.workspaceGlossaryEnterpriseTitle;
    if (level === "2_DOMAIN") return model.domainText;
    if (level === "3_TEAM" && model.hasTeamTier) return model.teamText;
    return model.wsText;
  };

  const cascadeSummaryBar = <WorkspaceGlossaryCascadeSummaryBar wsName={model.wsName} domainText={model.domainText} teamText={model.teamText} wsText={model.wsText} hasTeamTier={model.hasTeamTier} copy={copy} />;

  const editDialog = (
    <GlossaryTermEditDialog
      open={editingConcept !== null}
      onOpenChange={(open) => { if (!open && !isSavingEdit) setEditingConcept(null); }}
      concept={editingConcept}
      scopeLabel={editingConcept ? getLevelBadgeLabel(editingConcept.level) : model.wsText}
      submitting={isSavingEdit}
      labels={{
        title: copy.editDialogTitle, descriptionPrefix: copy.editDialogDescriptionPrefix,
        closeLabel: copy.editDialogCloseLabel, termLabel: copy.editDialogTermLabel,
        termPlaceholder: copy.workspaceGlossaryTermPlaceholder, definitionLabel: copy.editDialogDefLabel,
        definitionPlaceholder: copy.workspaceGlossaryDefPlaceholder, cancelLabel: copy.editDialogCancelLabel,
        saveLabel: copy.editDialogSaveLabel, savingLabel: copy.editDialogSavingLabel,
      }}
      onSubmit={(concept, updates) => void handleEditSubmit(concept, updates)}
    />
  );

  const quickAddForm = (
    <form
      data-testid="workspace-inline-add-glossary-form"
      autoComplete="off"
      data-lpignore="true"
      data-form-type="other"
      onSubmit={(e) => void handleCreateConcept(e)}
      className="flex flex-wrap items-center gap-2.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-3 shadow-[var(--shadow-card)]"
    >
      <input type="text" autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other" data-testid="workspace-glossary-term-input" value={termName} onChange={(e) => setTermName(e.target.value)} placeholder={copy.workspaceGlossaryTermPlaceholder} style={{ ...inputStyle, flex: 1, minWidth: "180px" }} />
      <input type="text" autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other" data-testid="workspace-glossary-definition-input" value={termDefinition} onChange={(e) => setTermDefinition(e.target.value)} placeholder={copy.workspaceGlossaryDefPlaceholder} style={{ ...inputStyle, flex: 2, minWidth: "220px" }} />
      <select data-testid="workspace-glossary-scope-select" aria-label={copy.workspaceGlossaryScopeLabel} value={selectedScopeTier} onChange={(e) => setSelectedScopeTier(e.target.value as GlossaryScopeTier)} style={inputStyle}>
        {canTier("4_WORKSPACE") && <option value="WORKSPACE">{model.wsText}</option>}
        {model.hasTeamTier && canTier("3_TEAM") && <option value="TEAM">{model.teamText}</option>}
        {canTier("2_DOMAIN") && <option value="BU">{model.domainText}</option>}
        {canTier("1_ENTERPRISE") && <option value="ENTERPRISE">{copy.workspaceGlossaryEnterpriseTitle}</option>}
      </select>
      <button type="submit" data-testid="workspace-glossary-submit-btn" disabled={isSubmitDisabled} title={isSubmitDisabled ? copy.workspaceGlossarySubmitDisabledReason : undefined} className="orcia-ds-btn orcia-ds-btn-primary">
        <span>{copy.workspaceGlossarySubmitLabel}</span>
        <DisabledButtonAlertIndicator disabled={isSubmitDisabled} reason={copy.workspaceGlossarySubmitDisabledReason} testIdSuffix="workspace-glossary-submit-btn" />
      </button>
    </form>
  );

  if (layoutMode === "integrated") {
    return (
      <div data-testid="workspace-glossary-and-ontology-tab" className="flex min-h-0 flex-1 flex-col">
        {!onFeedback && errorBanner ? (
          <div className="px-6 pt-3">
            <OrciaAlertBanner tone="crimson" testId="workspace-glossary-error-banner">{errorBanner}</OrciaAlertBanner>
          </div>
        ) : null}
        {activeTab === "l4" ? (
          <>
            <WorkspaceGlossarySearchToolbar searchQuery={searchQuery} onSearchQueryChange={setSearchQuery} filteredCount={filteredL4Terms.length} copy={copy} />
            <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
              <div className="mx-auto flex max-w-7xl flex-col gap-4">
                {quickAddForm}
                <WorkspaceGlossaryL4Table
                  terms={filteredL4Terms} upperSiblingsByName={upperSiblingsByName} pendingConceptKeys={pendingConceptKeys}
                  hasSearchQuery={searchQuery.trim().length > 0} hasTeamTier={model.hasTeamTier} isPersonal={model.isPersonal}
                  copy={copy} getLevelBadgeLabel={getLevelBadgeLabel} canEditConcept={canEditConcept}
                  onEdit={setEditingConcept} onPromote={(concept) => void handlePromote(concept)}
                />
              </div>
            </div>
          </>
        ) : (
          <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
            <div className="mx-auto flex max-w-7xl flex-col gap-4">
              {cascadeSummaryBar}
              <WorkspaceGlossaryCascadeGrid cascadeTiers={model.cascadeTiers} pendingConceptKeys={pendingConceptKeys} hasTeamTier={model.hasTeamTier} isPersonal={model.isPersonal} copy={copy} getLevelBadgeLabel={getLevelBadgeLabel} canEditConcept={canEditConcept} onEdit={setEditingConcept} onPromote={(concept) => void handlePromote(concept)} />
            </div>
          </div>
        )}
        {editDialog}
      </div>
    );
  }

  return (
    <div data-testid="workspace-glossary-and-ontology-tab" className="flex flex-col gap-3.5">
      {!onFeedback && errorBanner ? (
        <OrciaAlertBanner tone="crimson" testId="workspace-glossary-error-banner">{errorBanner}</OrciaAlertBanner>
      ) : null}
      {cascadeSummaryBar}
      {quickAddForm}
      <WorkspaceGlossaryCascadeGrid cascadeTiers={model.cascadeTiers} pendingConceptKeys={pendingConceptKeys} hasTeamTier={model.hasTeamTier} isPersonal={model.isPersonal} copy={copy} getLevelBadgeLabel={getLevelBadgeLabel} canEditConcept={canEditConcept} onEdit={setEditingConcept} onPromote={(concept) => void handlePromote(concept)} />
      {editDialog}
    </div>
  );
}
