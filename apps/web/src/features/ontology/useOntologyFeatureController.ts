import type {
  UiOntologyConceptView,
  UiOntologyLevel,
  UiStaleAlertView,
  UiTripartiteEdgeView,
} from "@orcia/ui";
import { useCallback, useEffect, useState } from "react";
import { useShellNavigation } from "../../components/shellNavigationContext";
import {
  auditDocVsCodeToApi,
  decideOntologyPromotionToApi,
  fetchOntologyConceptsFromApi,
  fetchOntologyPromotionsFromApi,
  fetchOntologyRagStateFromApi,
  proposeOntologyPromotionToApi,
  slugifyScopedConceptKey,
  upsertOntologyConceptToApi,
  type OntologyPromotionProposalDetailItem,
  type WritableScopeOptionItem,
} from "../../components/ontologyApiBridge";
import type { OntologyGlossaryCopy } from "../../i18n/locales/ontology_glossary_labels";
import { formatI18nTemplate } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { mergeProfileTranslationsOnEdit } from "../../lib/ontologyProfileTranslations";
import { normalizeOntologyTier } from "./platformGlossaryHelpers";

export type PlatformGlossaryTabKey = "EXPLORER" | "PROPOSALS" | "TRIPARTITE";

const TIER_SORT_ORDER = { L1: 1, L2: 2, L3: 3, L4: 4 } as const;

export function useOntologyFeatureController(
  typedLocale: "fr" | "en",
  copy: OntologyGlossaryCopy,
) {
  const { activeScopeId } = useShellNavigation();
  const [activeTab, setActiveTab] = useState<PlatformGlossaryTabKey>("EXPLORER");
  const [concepts, setConcepts] = useState<UiOntologyConceptView[]>([]);
  const [writableScopes, setWritableScopes] = useState<WritableScopeOptionItem[]>([]);
  const [proposals, setProposals] = useState<OntologyPromotionProposalDetailItem[]>([]);
  const [pendingCount, setPendingCount] = useState<number>(0);
  const [tripartiteEdges, setTripartiteEdges] = useState<UiTripartiteEdgeView[]>([]);
  const [staleAlerts, setStaleAlerts] = useState<UiStaleAlertView[]>([]);
  const [conceptName, setConceptName] = useState("");
  const [conceptDef, setConceptDef] = useState("");
  const [selectedScopeIdx, setSelectedScopeIdx] = useState<number>(0);
  const [isSaving, setIsSaving] = useState(false);
  const [isUpdating, setIsUpdating] = useState(false);
  const [isAuditingTripartite, setIsAuditingTripartite] = useState(false);
  const [busyProposalId, setBusyProposalId] = useState<string | null>(null);
  const [feedbackBanner, setFeedbackBanner] = useState<string | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  const loadOntologyData = useCallback(async () => {
    try {
      const [conceptsRes, promosRes, ragStateRes] = await Promise.all([
        fetchOntologyConceptsFromApi(typedLocale),
        fetchOntologyPromotionsFromApi(typedLocale),
        fetchOntologyRagStateFromApi(typedLocale),
      ]);
      setConcepts(conceptsRes.concepts);
      const sortedScopes = [...conceptsRes.writableScopes].sort(
        (a, b) => TIER_SORT_ORDER[normalizeOntologyTier(a.level)] - TIER_SORT_ORDER[normalizeOntologyTier(b.level)],
      );
      setWritableScopes(sortedScopes);
      setProposals(promosRes.proposals);
      setPendingCount(promosRes.pendingCount);
      setTripartiteEdges(ragStateRes.tripartiteEdges);
      setStaleAlerts(ragStateRes.staleAlerts);
      setSelectedScopeIdx(0);
    } catch (err: unknown) {
      setErrorBanner(
        formatRfc9457ErrorToBanner(err, typedLocale, copy.glossaryErrorResourceLabel).fullText,
      );
    }
  }, [typedLocale, copy.glossaryErrorResourceLabel]);

  useEffect(() => {
    void loadOntologyData();
  }, [loadOntologyData]);

  const activeScopeOption = writableScopes[selectedScopeIdx] ?? writableScopes[0] ?? null;

  const handleAddConcept = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!conceptName.trim() || !activeScopeOption) return;
    setIsSaving(true);
    setErrorBanner(null);
    setFeedbackBanner(null);
    try {
      const term = conceptName.trim();
      const def = conceptDef.trim() || term;
      const targetLevel = activeScopeOption.level as UiOntologyLevel;
      await upsertOntologyConceptToApi(typedLocale, {
        conceptKey: slugifyScopedConceptKey(term, targetLevel, activeScopeOption.scope_id),
        canonicalTerm: term,
        level: targetLevel,
        scopeId: activeScopeOption.scope_id,
        definitionText: def,
        profileTranslations: { EXECUTIVE: def, PM_BUSINESS: def, ARCHITECT: def, TECH_LEAD: def, DEVELOPER: def, SECOPS: def },
      });
      setConceptName("");
      setConceptDef("");
      setFeedbackBanner(`${copy.createdSuccessPrefix} ${term}`);
      await loadOntologyData();
    } catch (err: unknown) {
      setErrorBanner(
        formatRfc9457ErrorToBanner(err, typedLocale, copy.glossaryTermResourceLabel).fullText,
      );
    } finally {
      setIsSaving(false);
    }
  };

  const handleAuditDocVsCode = async (draft: { confluenceUri: string; gitRepoUri: string; gitSymbol: string; jiraKey: string }) => {
    setIsAuditingTripartite(true);
    setErrorBanner(null);
    setFeedbackBanner(null);
    try {
      const workspaceScopes = writableScopes.filter(
        (s) => s.level === "3_WORKSPACE" || s.level === "4_WORKSPACE",
      );
      const wsScope =
        activeScopeOption &&
        (activeScopeOption.level === "3_WORKSPACE" || activeScopeOption.level === "4_WORKSPACE")
          ? activeScopeOption
          : workspaceScopes.find((s) => s.scope_id === activeScopeId) ??
            workspaceScopes.find((s) => !s.scope_id.startsWith("personal-")) ??
            workspaceScopes[0];
      const res = await auditDocVsCodeToApi(typedLocale, {
        workspace_id: wsScope?.scope_id ?? null,
        confluence_uri: draft.confluenceUri,
        git_repo_uri: draft.gitRepoUri,
        git_symbol: draft.gitSymbol || "main",
        doc_rule_summary: draft.confluenceUri,
        code_rule_summary: draft.gitRepoUri,
        newer_done_jira_key: draft.jiraKey || null,
      });
      setFeedbackBanner(res.explanation);
      await loadOntologyData();
    } catch (err: unknown) {
      setErrorBanner(
        formatRfc9457ErrorToBanner(err, typedLocale, copy.tripartiteGraphResourceLabel).fullText,
      );
    } finally {
      setIsAuditingTripartite(false);
    }
  };

  const handleProposePromotion = async (concept: UiOntologyConceptView) => {
    setErrorBanner(null);
    setFeedbackBanner(null);
    try {
      await proposeOntologyPromotionToApi(typedLocale, {
        concept_key: concept.conceptKey,
        target_level: concept.nextPromotionLevel ?? undefined,
        target_scope_id: concept.nextPromotionScopeId ?? undefined,
      });
      setFeedbackBanner(`${copy.proposedSuccessPrefix} ${concept.canonicalTerm}`);
      await loadOntologyData();
    } catch (err: unknown) {
      setErrorBanner(
        formatRfc9457ErrorToBanner(err, typedLocale, copy.promotionProposalResourceLabel).fullText,
      );
    }
  };

  const handleDecideProposal = async (proposalId: string, decision: "APPROVE" | "REJECT", comment?: string) => {
    setBusyProposalId(proposalId);
    setErrorBanner(null);
    setFeedbackBanner(null);
    try {
      await decideOntologyPromotionToApi(typedLocale, proposalId, { decision, review_comment: comment?.trim() || undefined });
      setFeedbackBanner(decision === "APPROVE" ? copy.decisionSuccessApproved : copy.decisionSuccessRejected);
      await loadOntologyData();
    } catch (err: unknown) {
      setErrorBanner(
        formatRfc9457ErrorToBanner(err, typedLocale, copy.glossaryTermResourceLabel).fullText,
      );
    } finally {
      setBusyProposalId(null);
    }
  };

  const handleUpdateConcept = async (
    concept: UiOntologyConceptView,
    updates: { readonly canonicalTerm: string; readonly definitionText: string },
  ): Promise<boolean> => {
    setIsUpdating(true);
    setErrorBanner(null);
    setFeedbackBanner(null);
    try {
      await upsertOntologyConceptToApi(typedLocale, {
        conceptKey: concept.conceptKey,
        canonicalTerm: updates.canonicalTerm,
        level: concept.level,
        scopeId: concept.scopeId,
        definitionText: updates.definitionText,
        synonyms: concept.synonyms,
        profileTranslations: mergeProfileTranslationsOnEdit(
          concept.profileTranslations,
          concept.definitionText,
          updates.definitionText,
        ),
      });
      setFeedbackBanner(
        formatI18nTemplate(copy.workspaceGlossaryUpdatedTemplate, { term: updates.canonicalTerm }),
      );
      await loadOntologyData();
      return true;
    } catch (err: unknown) {
      setErrorBanner(
        formatRfc9457ErrorToBanner(err, typedLocale, copy.glossaryTermResourceLabel).fullText,
      );
      return false;
    } finally {
      setIsUpdating(false);
    }
  };

  return {
    activeTab, setActiveTab, concepts, writableScopes, proposals, pendingCount,
    tripartiteEdges, staleAlerts, conceptName, setConceptName, conceptDef, setConceptDef,
    selectedScopeIdx, setSelectedScopeIdx, isSaving, isUpdating, isAuditingTripartite, busyProposalId,
    feedbackBanner, errorBanner, handleAddConcept, handleUpdateConcept, handleAuditDocVsCode,
    handleProposePromotion, handleDecideProposal,
  };
}
