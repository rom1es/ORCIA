import React from "react";
import { OrciaIcon } from "../components/icons";
import type { EightFixedMenuKey } from "./FourZoneShellTypes";
import type { StreamlinedCockpitLabels } from "./StreamlinedCockpitView";

export interface CockpitOrientationCardsProps {
  readonly labels: StreamlinedCockpitLabels;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly onNavigateModule?: (moduleRoute: string) => void;
}

export function CockpitOrientationCards({
  labels,
}: CockpitOrientationCardsProps): React.ReactElement {
  const emptyTitle = labels.noPendingDecisionsEmptyState ?? "";

  return (
    <div
      data-testid="cockpit-calm-orientation-panel"
      className="flex flex-col gap-2 rounded-lg border p-4"
      style={{
        backgroundColor: "var(--color-bg-surface)",
        borderColor: "var(--color-border-subtle)",
      }}
    >
      <div
        data-testid="cockpit-decisions-empty-state"
        className="flex items-center gap-2.5 text-sm font-medium"
        style={{ color: "var(--color-text-primary)" }}
      >
        <span
          className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full"
          style={{
            backgroundColor: "var(--color-gate-pass-bg)",
            color: "var(--color-gate-pass)",
          }}
        >
          <OrciaIcon name="check" size={14} />
        </span>
        <span>{emptyTitle}</span>
      </div>
      {labels.noPendingDecisionsEmptySubtitle ? (
        <p
          className="m-0 pl-8 text-xs"
          style={{ color: "var(--color-text-secondary)" }}
        >
          {labels.noPendingDecisionsEmptySubtitle}
        </p>
      ) : null}
    </div>
  );
}
