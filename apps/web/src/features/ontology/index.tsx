import {
  GlossaryTermEditDialog,
  OntologyTripartiteAndStaleSection,
  OrciaAlertBanner,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  type UiOntologyConceptView,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { formatI18nTemplate, normalizeWebLocale, useI18n } from "../../i18n";
import { getPlatformGlossaryCopy } from "../../i18n/locales/platform_glossary_labels";
import { OntologyPromotionProposalsTab } from "./OntologyPromotionProposalsTab";
import {
  buildConceptSiblingsMap,
  buildGlossaryEntityOptions,
  countConceptsByEntity,
  countConceptsByTier,
  filterPlatformGlossaryConcepts,
  filterPlatformGlossaryProposals,
  formatConceptBadgeLabel,
  type GlossaryLevelFilter,
} from "./platformGlossaryHelpers";
import {
  PlatformGlossaryTermsSection,
  PlatformGlossaryToolbar,
} from "./PlatformGlossaryTermsSection";
import {
  useOntologyFeatureController,
  type PlatformGlossaryTabKey,
} from "./useOntologyFeatureController";

export interface OntologyFeaturePanelProps {
  readonly embeddedInOrganization?: boolean;
}

export function OntologyFeaturePanel({
  embeddedInOrganization = false,
}: OntologyFeaturePanelProps = {}): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const typedLocale = normalizeWebLocale(locale);
  const copy = dictionary.ontologyGlossary;
  const pCopy = getPlatformGlossaryCopy(typedLocale);
  const lot2Copy = dictionary.spaceScopedCapabilities.lot2;
  const { orgUnits, workspaces } = usePlatformSetup();

  const {
    activeTab, setActiveTab, concepts, writableScopes, proposals, pendingCount,
    tripartiteEdges, staleAlerts, conceptName, setConceptName, conceptDef, setConceptDef,
    selectedScopeIdx, setSelectedScopeIdx, isSaving, isUpdating, isAuditingTripartite,
    busyProposalId, feedbackBanner, errorBanner, handleAddConcept, handleUpdateConcept,
    handleAuditDocVsCode, handleProposePromotion, handleDecideProposal,
  } = useOntologyFeatureController(typedLocale, copy);

  const [searchQuery, setSearchQuery] = useState("");
  const [levelFilter, setLevelFilter] = useState<GlossaryLevelFilter>("all");
  const [entityFilter, setEntityFilter] = useState("all");
  const [ragQuery, setRagQuery] = useState("");
  const [tripartiteStatus, setTripartiteStatus] = useState<string | null>(null);
  const [editingConcept, setEditingConcept] = useState<UiOntologyConceptView | null>(null);

  const entityOptions = useMemo(
    () => buildGlossaryEntityOptions({ orgUnits, workspaces, concepts, writableScopes, copy: pCopy }),
    [orgUnits, workspaces, concepts, writableScopes, pCopy],
  );
  const entityByKey = useMemo(
    () => new Map(entityOptions.map((o) => [o.key, o])),
    [entityOptions],
  );
  const countsByEntity = useMemo(() => countConceptsByEntity(concepts), [concepts]);
  const countsByTier = useMemo(() => countConceptsByTier(concepts), [concepts]);
  const siblingsByTerm = useMemo(() => buildConceptSiblingsMap(concepts), [concepts]);
  const pendingConceptKeys = useMemo(
    () =>
      new Set(
        proposals.filter((p) => p.status === "PENDING_REVIEW").map((p) => p.concept_key),
      ),
    [proposals],
  );

  const filteredConcepts = useMemo(
    () =>
      filterPlatformGlossaryConcepts({
        concepts,
        levelFilter,
        entityFilter,
        searchQuery,
        entityByKey,
      }),
    [concepts, levelFilter, entityFilter, searchQuery, entityByKey],
  );

  const filteredProposals = useMemo(
    () => filterPlatformGlossaryProposals(proposals, searchQuery),
    [proposals, searchQuery],
  );

  const normalizedRagQuery = ragQuery.trim().toLowerCase();
  const filteredEdges = useMemo(
    () =>
      normalizedRagQuery
        ? tripartiteEdges.filter(
            (e) =>
              e.sourceUri.toLowerCase().includes(normalizedRagQuery) ||
              e.targetUri.toLowerCase().includes(normalizedRagQuery) ||
              e.relationType.toLowerCase().includes(normalizedRagQuery),
          )
        : tripartiteEdges,
    [tripartiteEdges, normalizedRagQuery],
  );

  const handleSelectLevel = (nextLevel: GlossaryLevelFilter) => {
    setLevelFilter(nextLevel);
    if (
      nextLevel !== "all" &&
      entityFilter !== "all" &&
      entityByKey.get(entityFilter)?.tier !== nextLevel
    ) {
      setEntityFilter("all");
    }
  };

  const handleSelectEntity = (nextKey: string) => {
    setEntityFilter(nextKey);
    if (nextKey === "all") return;
    const entity = entityByKey.get(nextKey);
    if (entity && levelFilter !== "all" && levelFilter !== entity.tier) {
      setLevelFilter(entity.tier);
    }
  };

  const proposalsTabLabel =
    pendingCount > 0
      ? `${copy.tabProposalsPrefix} (${pendingCount})`
      : copy.tabProposalsPrefix;

  const hasAlerts = Boolean(embeddedInOrganization || errorBanner || feedbackBanner || tripartiteStatus);
  const alertSlot = hasAlerts ? (
    <div className="flex flex-col gap-2">
      {embeddedInOrganization ? (
        <OrciaAlertBanner tone="cobalt" role="status" testId="organization-glossary-role-banner">
          {formatI18nTemplate(lot2Copy.orgGlossaryRoleSummaryTemplate, {
            role: dictionary.roleDisplayLabels.ontologyLead,
          })}
        </OrciaAlertBanner>
      ) : null}
      {errorBanner ? (
        <OrciaAlertBanner tone="crimson" role="alert" testId="ontology-error-banner">
          {errorBanner}
        </OrciaAlertBanner>
      ) : null}
      {feedbackBanner ? (
        <OrciaAlertBanner tone="emerald" testId="ontology-feedback-banner">
          {feedbackBanner}
        </OrciaAlertBanner>
      ) : null}
      {tripartiteStatus ? (
        <OrciaAlertBanner tone="cobalt" testId="ontology-action-banner">
          {tripartiteStatus}
        </OrciaAlertBanner>
      ) : null}
    </div>
  ) : undefined;

  return (
    <div
      data-testid="platform-glossary-view"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="platform-glossary-header"
        icon="vocabulary"
        title={pCopy.pageTitle}
        subtitle={pCopy.pageSubtitle}
        tabs={
          <OrciaTabStrip<PlatformGlossaryTabKey>
            ariaLabel={pCopy.tabsAriaLabel}
            variant="underline"
            activeTabId={activeTab}
            onSelectTab={(tab) => {
              setActiveTab(tab);
              setSearchQuery("");
              setTripartiteStatus(null);
            }}
            testId="platform-glossary-tabs"
            tabs={[
              {
                key: "EXPLORER",
                label: pCopy.tabTerms,
                icon: "vocabulary",
                count: concepts.length,
                testId: "ontology-tab-explorer",
              },
              {
                key: "PROPOSALS",
                label: proposalsTabLabel,
                icon: "promoteUp",
                testId: "ontology-tab-proposals",
              },
              {
                key: "TRIPARTITE",
                label: pCopy.tabTripartite,
                icon: "dna",
                count: staleAlerts.length || undefined,
                testId: "ontology-tab-tripartite",
              },
            ]}
          />
        }
        alertSlot={alertSlot}
      />

      <PlatformGlossaryToolbar
        activeTab={activeTab}
        searchQuery={searchQuery}
        onSearchQueryChange={setSearchQuery}
        entityFilter={entityFilter}
        onSelectEntity={handleSelectEntity}
        levelFilter={levelFilter}
        onSelectLevel={handleSelectLevel}
        onResetFilters={() => {
          setEntityFilter("all");
          setLevelFilter("all");
        }}
        entityOptions={entityOptions}
        totalAccessibleCount={concepts.length}
        countsByEntity={countsByEntity}
        countsByTier={countsByTier}
        displayedCount={activeTab === "EXPLORER" ? filteredConcepts.length : filteredProposals.length}
        pCopy={pCopy}
        copy={copy}
      />

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto max-w-7xl space-y-4">
          {activeTab === "EXPLORER" ? (
            <PlatformGlossaryTermsSection
              writableScopes={writableScopes}
              selectedScopeIdx={selectedScopeIdx}
              onSelectScopeIdx={setSelectedScopeIdx}
              conceptName={conceptName}
              onConceptNameChange={setConceptName}
              conceptDef={conceptDef}
              onConceptDefChange={setConceptDef}
              isSaving={isSaving}
              onAddConcept={handleAddConcept}
              concepts={filteredConcepts}
              siblingsByTerm={siblingsByTerm}
              entityByKey={entityByKey}
              pendingConceptKeys={pendingConceptKeys}
              onEditConcept={setEditingConcept}
              onProposePromotion={(c) => void handleProposePromotion(c)}
              copy={copy}
              pCopy={pCopy}
            />
          ) : activeTab === "PROPOSALS" ? (
            <OntologyPromotionProposalsTab
              proposals={filteredProposals}
              copy={copy}
              pCopy={pCopy}
              hasSearchQuery={searchQuery.trim().length > 0}
              busyProposalId={busyProposalId}
              onDecideProposal={(id, decision, comment) =>
                void handleDecideProposal(id, decision, comment)
              }
            />
          ) : (
            <section
              data-testid="ontology-tripartite-tab-panel"
              className="space-y-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-4 shadow-[var(--shadow-card)]"
            >
              <div>
                <h2 className="m-0 text-sm font-semibold text-[var(--color-foreground)]">
                  {pCopy.tripartiteTabTitle}
                </h2>
                <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
                  {pCopy.tripartiteTabSubtitle}
                </p>
              </div>
              <OntologyTripartiteAndStaleSection
                ragQuery={ragQuery}
                onRagQueryChange={setRagQuery}
                filteredEdges={filteredEdges}
                staleAlerts={staleAlerts}
                labels={dictionary.ontologyExplorer}
                auditing={isAuditingTripartite}
                onAuditDocVsCode={(draft) => {
                  setTripartiteStatus(null);
                  return handleAuditDocVsCode(draft);
                }}
                onReplayAlert={(alert) =>
                  setTripartiteStatus(
                    `${dictionary.ontologyExplorer.docObsoleteBadgeLabel} -> ${alert.sourceUri}`,
                  )
                }
              />
            </section>
          )}
        </div>
      </div>

      <GlossaryTermEditDialog
        open={editingConcept !== null}
        onOpenChange={(open) => {
          if (!open) setEditingConcept(null);
        }}
        concept={editingConcept}
        scopeLabel={
          editingConcept ? formatConceptBadgeLabel(editingConcept, entityByKey, pCopy) : ""
        }
        submitting={isUpdating}
        labels={{
          title: copy.editDialogTitle,
          descriptionPrefix: copy.editDialogDescriptionPrefix,
          closeLabel: copy.editDialogCloseLabel,
          termLabel: copy.editDialogTermLabel,
          termPlaceholder: copy.termPlaceholder,
          definitionLabel: copy.editDialogDefLabel,
          definitionPlaceholder: copy.defPlaceholder,
          cancelLabel: copy.editDialogCancelLabel,
          saveLabel: copy.editDialogSaveLabel,
          savingLabel: copy.editDialogSavingLabel,
        }}
        onSubmit={(concept, updates) => {
          void handleUpdateConcept(concept, updates).then((ok) => {
            if (ok) setEditingConcept(null);
          });
        }}
      />
    </div>
  );
}
