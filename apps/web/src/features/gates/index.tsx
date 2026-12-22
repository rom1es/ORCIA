import { OrciaAlertBanner, OrciaTabStrip } from "@orcia/ui";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { resolveGlobalScopeLabel } from "../../components/platformSetupWorkspaces";
import { useShellNavigation } from "../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import {
  type AlertFeedback,
  type AlertFeedbackInput,
  normalizeAlertFeedback,
} from "../shared/alertFeedback";
import { GatesAdaptiveHumanReviewContent } from "./GatesAdaptiveHumanReviewSection";
import {
  countReviewsByStatus,
  filterReviewsByTabAndQuery,
  GatesReviewsMasterTable,
  GatesReviewsSearchToolbar,
  type ReviewsStatusTab,
  type ReviewsTabCounts,
} from "./GatesReviewsMasterTable";
import { useGatesAdaptiveHumanReview } from "./useGatesAdaptiveHumanReview";

export type { ReviewsStatusTab, ReviewsTabCounts } from "./GatesReviewsMasterTable";

export interface GatesFeaturePanelProps {
  readonly workspaceId?: string;
  readonly layoutMode?: "embedded" | "integrated";
  readonly activeTab?: ReviewsStatusTab;
  readonly onActiveTabChange?: (tab: ReviewsStatusTab) => void;
  readonly searchQuery?: string;
  readonly onSearchQueryChange?: (query: string) => void;
  readonly onCountsChange?: (counts: ReviewsTabCounts) => void;
  readonly onFeedback?: (feedback: AlertFeedback | null) => void;
}

export function GatesFeaturePanel({
  workspaceId,
  layoutMode = "embedded",
  activeTab: controlledTab,
  onActiveTabChange,
  searchQuery: controlledSearch,
  onSearchQueryChange,
  onCountsChange,
  onFeedback: externalOnFeedback,
}: GatesFeaturePanelProps = {}) {
  const { dictionary, isFr } = useI18n();
  const gatesCopy = dictionary.featureCockpitGates.gates;
  const gatesPanel = gatesCopy.panel;
  const tableCopy = gatesCopy.masterTable;
  const { workspaces, scopes, isInitialLoading } = usePlatformSetup();
  const { activeScopeId, navigateToRoute } = useShellNavigation();
  const authEmail = useAuthSessionStore((s) => s.email);
  const activeScopeNode = scopes.find((s) => s.id === activeScopeId);
  const resolvedWsId =
    workspaceId?.trim() || resolveEffectiveWorkspaceId(activeScopeId, workspaces, authEmail);
  const activeWorkspace = workspaces.find(
    (w) => w.workspaceId === resolvedWsId || w.slug === resolvedWsId,
  );
  const scopeDisplayName = workspaceId
    ? (activeWorkspace?.name ?? resolvedWsId)
    : (activeScopeNode?.name ?? resolveGlobalScopeLabel(isFr));
  const processesTargetRoute = workspaceId
    ? `/spaces/${encodeURIComponent(workspaceId)}/processes`
    : "/processes";

  const [internalFeedback, setInternalFeedback] = useState<AlertFeedback | null>(null);
  const [internalTab, setInternalTab] = useState<ReviewsStatusTab>("pending");
  const [internalSearch, setInternalSearch] = useState("");
  const activeTab = controlledTab ?? internalTab;
  const searchQuery = controlledSearch ?? internalSearch;
  const setActiveTab = onActiveTabChange ?? setInternalTab;
  const setSearchQuery = onSearchQueryChange ?? setInternalSearch;

  useEffect(() => {
    setInternalTab("pending");
    setInternalSearch("");
  }, [resolvedWsId]);

  const externalFeedbackRef = useRef(externalOnFeedback);
  externalFeedbackRef.current = externalOnFeedback;
  const setActionFeedback = useCallback((next: AlertFeedbackInput) => {
    const normalized = normalizeAlertFeedback(next);
    if (externalFeedbackRef.current) externalFeedbackRef.current(normalized);
    else setInternalFeedback(normalized);
  }, []);

  const reviewState = useGatesAdaptiveHumanReview({
    activeWorkspaceId: activeWorkspace?.workspaceId ?? (workspaceId?.trim() || undefined),
    accessMode: activeWorkspace?.accessMode,
    isWorkspaceHydrating: isInitialLoading,
    isFr,
    onFeedback: setActionFeedback,
  });

  const counts = useMemo(
    () => countReviewsByStatus(reviewState.evaluations),
    [reviewState.evaluations],
  );
  const onCountsChangeRef = useRef(onCountsChange);
  onCountsChangeRef.current = onCountsChange;
  useEffect(() => {
    onCountsChangeRef.current?.(counts);
  }, [counts]);

  const filteredEvaluations = useMemo(
    () =>
      filterReviewsByTabAndQuery(
        reviewState.evaluations,
        reviewState.stagedActions,
        activeTab,
        searchQuery,
        gatesCopy.humanReview.defaultExecutiveSummary,
      ),
    [
      reviewState.evaluations,
      reviewState.stagedActions,
      activeTab,
      searchQuery,
      gatesCopy.humanReview.defaultExecutiveSummary,
    ],
  );

  const isIntegrated = layoutMode === "integrated";
  const tabItems = [
    { key: "pending" as const, label: tableCopy.tabPending, icon: "clock" as const, count: counts.pending },
    { key: "decided" as const, label: tableCopy.tabDecided, icon: "check" as const, count: counts.decided },
    { key: "all" as const, label: tableCopy.tabAll, icon: "scale" as const, count: counts.all },
  ];

  const bodyContent = (
    <>
      {!externalOnFeedback && internalFeedback ? (
        <OrciaAlertBanner
          tone={internalFeedback.tone}
          role={internalFeedback.tone === "crimson" ? "alert" : "status"}
          testId="gates-action-feedback-banner"
        >
          {internalFeedback.message}
        </OrciaAlertBanner>
      ) : null}

      <div
        data-testid="gates-active-scope-badge"
        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--color-border-subtle)] bg-[var(--color-bg-elevated)] px-3 py-1.5 text-xs text-[var(--color-text-secondary)]"
      >
        <span>
          {gatesPanel.activeScopeLabel}{" "}
          <strong className="text-[var(--color-text-primary)]">{scopeDisplayName}</strong>
        </span>
      </div>

      {!isIntegrated ? (
        <>
          <OrciaTabStrip<ReviewsStatusTab>
            ariaLabel={tableCopy.tabsAriaLabel}
            variant="underline"
            activeTabId={activeTab}
            onSelectTab={setActiveTab}
            testId="gates-reviews-tabs"
            testIdPrefix="gates-reviews-tab"
            tabs={tabItems}
          />
          <GatesReviewsSearchToolbar
            searchQuery={searchQuery}
            onSearchQueryChange={setSearchQuery}
            displayedCount={filteredEvaluations.length}
          />
        </>
      ) : null}

      {reviewState.evaluations.length > 0 ? (
        <GatesReviewsMasterTable
          evaluations={filteredEvaluations}
          stagedActions={reviewState.stagedActions}
          activeTab={activeTab}
          searchQuery={searchQuery}
          selectedEvaluationId={reviewState.selectedEvaluationId}
          loading={reviewState.loading}
          onSelectEvaluation={(id) => reviewState.setSelectedEvaluationId(id)}
        />
      ) : null}

      <GatesAdaptiveHumanReviewContent
        state={reviewState}
        isFr={isFr}
        onFeedback={setActionFeedback}
      />

      {!reviewState.hasPendingReviews ? (
        <div
          data-testid="gates-empty-state-panel"
          className="orcia-bento-card flex flex-wrap items-center justify-between gap-3"
        >
          <div>
            <strong>{gatesPanel.emptyTitle}</strong>
            <p className="mt-1 text-xs text-[var(--color-muted-foreground)]">
              {gatesPanel.emptyDescription}
            </p>
          </div>
          <button
            type="button"
            data-testid="gates-open-settings-btn"
            onClick={() => navigateToRoute(processesTargetRoute)}
            className="orcia-ds-btn orcia-ds-btn-primary"
          >
            {gatesPanel.openProcessesBtn}
          </button>
        </div>
      ) : null}
    </>
  );

  if (isIntegrated) {
    return (
      <div
        data-testid="gates-dedicated-review-page"
        className="flex min-h-0 flex-1 flex-col"
      >
        <GatesReviewsSearchToolbar
          searchQuery={searchQuery}
          onSearchQueryChange={setSearchQuery}
          displayedCount={filteredEvaluations.length}
          integrated={true}
        />
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
          <div className="mx-auto flex max-w-7xl flex-col gap-4">{bodyContent}</div>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="gates-dedicated-review-page" className="flex flex-col gap-4">
      {bodyContent}
    </div>
  );
}
