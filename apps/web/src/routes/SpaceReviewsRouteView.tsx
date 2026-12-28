import {
  OrciaAlertBanner,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  StatusBadge,
} from "@orcia/ui";
import React, { useEffect, useState } from "react";
import {
  GatesFeaturePanel,
  type ReviewsStatusTab,
  type ReviewsTabCounts,
} from "../features/gates";
import type { AlertFeedback } from "../features/shared/alertFeedback";
import { useI18n } from "../i18n";

export interface SpaceReviewsRouteViewProps {
  readonly workspaceId: string;
}

export function SpaceReviewsRouteView({
  workspaceId,
}: SpaceReviewsRouteViewProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.spaceSecondaryViews;
  const tableCopy = dictionary.featureCockpitGates.gates.masterTable;

  const [activeTab, setActiveTab] = useState<ReviewsStatusTab>("pending");
  const [searchQuery, setSearchQuery] = useState("");
  const [counts, setCounts] = useState<ReviewsTabCounts>({ pending: 0, decided: 0, all: 0 });
  const [feedback, setFeedback] = useState<AlertFeedback | null>(null);

  useEffect(() => {
    setActiveTab("pending");
    setSearchQuery("");
    setCounts({ pending: 0, decided: 0, all: 0 });
    setFeedback(null);
  }, [workspaceId]);

  const tabItems = [
    { key: "pending" as const, label: tableCopy.tabPending, icon: "clock" as const, count: counts.pending },
    { key: "decided" as const, label: tableCopy.tabDecided, icon: "check" as const, count: counts.decided },
    { key: "all" as const, label: tableCopy.tabAll, icon: "scale" as const, count: counts.all },
  ];

  return (
    <div
      data-testid="space-reviews-route-view"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="space-reviews-header"
        icon="scale"
        title={copy.reviewsTitle}
        subtitle={copy.reviewsSubtitle}
        contextBadge={
          <StatusBadge testId="space-reviews-badge" label={copy.reviewsTitle} tone="cobalt" />
        }
        tabs={
          <OrciaTabStrip<ReviewsStatusTab>
            ariaLabel={tableCopy.tabsAriaLabel}
            variant="underline"
            activeTabId={activeTab}
            onSelectTab={setActiveTab}
            testId="space-reviews-tabs"
            testIdPrefix="space-reviews-tab"
            tabs={tabItems}
          />
        }
        alertSlot={
          feedback ? (
            <OrciaAlertBanner
              tone={feedback.tone}
              role={feedback.tone === "crimson" ? "alert" : "status"}
              testId="gates-action-feedback-banner"
            >
              {feedback.message}
            </OrciaAlertBanner>
          ) : undefined
        }
      />
      <GatesFeaturePanel
        workspaceId={workspaceId}
        layoutMode="integrated"
        activeTab={activeTab}
        onActiveTabChange={setActiveTab}
        searchQuery={searchQuery}
        onSearchQueryChange={setSearchQuery}
        onCountsChange={setCounts}
        onFeedback={setFeedback}
      />
    </div>
  );
}
