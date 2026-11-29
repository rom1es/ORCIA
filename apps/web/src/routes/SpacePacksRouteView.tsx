import { OrciaPageHeader, StatusBadge } from "@orcia/ui";
import React from "react";
import { WorkspacePacksTabSection } from "../features/workspaces/WorkspacePacksTabSection";
import { useI18n } from "../i18n";

export interface SpacePacksRouteViewProps {
  readonly workspaceId: string;
}

export function SpacePacksRouteView({
  workspaceId,
}: SpacePacksRouteViewProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.spacePacksHeader;

  return (
    <div data-testid="space-packs-route-view" className="flex flex-col gap-5">
      <OrciaPageHeader
        testId="space-packs-header"
        icon="pack"
        title={copy.title}
        subtitle={copy.subtitle}
        contextBadge={
          <StatusBadge testId="space-packs-badge" label={copy.badgeLabel} tone="cobalt" />
        }
      />
      <WorkspacePacksTabSection workspaceId={workspaceId} />
    </div>
  );
}
