import { OrciaPageHeader, StatusBadge } from "@orcia/ui";
import React from "react";
import { GatesFeaturePanel } from "../features/gates";
import { useI18n } from "../i18n";

export interface SpaceReviewsRouteViewProps {
  readonly workspaceId: string;
}

export function SpaceReviewsRouteView({
  workspaceId,
}: SpaceReviewsRouteViewProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.spaceSecondaryViews;

  return (
    <div data-testid="space-reviews-route-view" className="flex flex-col gap-5">
      <OrciaPageHeader
        testId="space-reviews-header"
        icon="processes"
        title={copy.reviewsTitle}
        subtitle={copy.reviewsSubtitle}
        contextBadge={
          <StatusBadge testId="space-reviews-badge" label={copy.reviewsTitle} tone="cobalt" />
        }
      />
      <GatesFeaturePanel workspaceId={workspaceId} />
    </div>
  );
}
