import React from "react";
import { WorkspacePacksTabSection } from "../features/workspaces/WorkspacePacksTabSection";
import { useI18n } from "../i18n";

export interface SpacePacksRouteViewProps {
  readonly workspaceId: string;
}

export function SpacePacksRouteView({
  workspaceId,
}: SpacePacksRouteViewProps): React.ReactElement {
  const { dictionary, isFr } = useI18n();
  const copy = dictionary.spacePacksHeader;

  return (
    <div
      data-testid="space-packs-route-view"
      className="flex h-full min-h-0 flex-1 flex-col"
    >
      <WorkspacePacksTabSection
        workspaceId={workspaceId}
        layoutMode="integrated"
        headerTitle={copy.title}
        headerSubtitle={copy.subtitle}
        isFr={isFr}
      />
    </div>
  );
}
