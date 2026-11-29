import {
  AgentExecutionTrace,
  CatalogExplorerPanel,
  OrciaAlertBanner,
  type UiCatalogExplorerItemView,
  type UiCatalogExplorerLabels,
} from "@orcia/ui";
import React from "react";
import {
  isPackSlotUnboundError,
  PackSlotUnboundInlineAlert,
} from "../../components/PackSlotUnboundInlineAlert";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import type { AlertFeedback } from "../shared/alertFeedback";
import { resolveCatalogPersonaFromSession } from "./EmbeddedCatalogExplorerSection";

export function CatalogFeedbackBanner({
  problemError,
  feedback,
  workspaceId,
  onNavigateToSources,
}: {
  readonly problemError: unknown | null;
  readonly feedback: AlertFeedback | null;
  readonly workspaceId: string;
  readonly onNavigateToSources: (route: string) => void;
}): React.ReactElement | null {
  if (isPackSlotUnboundError(problemError)) {
    return (
      <PackSlotUnboundInlineAlert
        error={problemError}
        workspaceId={workspaceId}
        onNavigateToSources={onNavigateToSources}
        testId="catalog-pack-slot-unbound-alert"
      />
    );
  }
  if (!feedback) return null;
  return (
    <OrciaAlertBanner
      testId="catalog-action-feedback-banner"
      tone={feedback.tone}
      role={feedback.tone === "crimson" ? "alert" : "status"}
    >
      {feedback.message}
    </OrciaAlertBanner>
  );
}

export function CatalogExplorerModeSection({
  catalogItems,
  labels,
  emptySetupTitle,
  openAdminBtn,
  onOpenSettings,
}: {
  readonly catalogItems: readonly UiCatalogExplorerItemView[];
  readonly labels: UiCatalogExplorerLabels;
  readonly emptySetupTitle: string;
  readonly openAdminBtn: string;
  readonly onOpenSettings: () => void;
}): React.ReactElement {
  const roles = useAuthSessionStore((s) => s.roles);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const activePersona = resolveCatalogPersonaFromSession(roles, readOnlyObserver);
  return (
    <>
      <CatalogExplorerPanel
        activePersona={activePersona}
        items={[...catalogItems]}
        runLockTriplets={[]}
        labels={labels}
      />
      {catalogItems.length === 0 && (
        <div
          data-testid="catalog-setup-guidance-card"
          className="orcia-bento-card flex flex-wrap items-center justify-between gap-3"
        >
          <div>
            <strong>{emptySetupTitle}</strong>
          </div>
          <button
            type="button"
            data-testid="catalog-go-settings-btn"
            onClick={onOpenSettings}
            className="orcia-ds-btn orcia-ds-btn-secondary"
          >
            {openAdminBtn}
          </button>
        </div>
      )}
    </>
  );
}

export function CatalogSandboxTraceSlot({
  reflexive,
  labels,
  onInspectLines,
}: {
  readonly reflexive: {
    readonly status: React.ComponentProps<typeof AgentExecutionTrace>["status"] | null;
    readonly events: React.ComponentProps<typeof AgentExecutionTrace>["events"];
    readonly pendingWritePreview: React.ComponentProps<
      typeof AgentExecutionTrace
    >["pendingWritePreview"];
    readonly synthesizeNow: () => Promise<unknown>;
    readonly approveWrite: (previewId: string) => Promise<unknown>;
    readonly rejectWrite: (previewId: string) => Promise<unknown>;
  };
  readonly labels: React.ComponentProps<typeof AgentExecutionTrace>["labels"];
  readonly onInspectLines: React.ComponentProps<typeof AgentExecutionTrace>["onInspectLines"];
}): React.ReactElement | null {
  if (
    !reflexive.status ||
    (reflexive.events.length === 0 && !reflexive.pendingWritePreview)
  ) {
    return null;
  }
  return (
    <AgentExecutionTrace
      status={reflexive.status}
      events={reflexive.events}
      pendingWritePreview={reflexive.pendingWritePreview}
      labels={labels}
      defaultCollapsedWhenCompleted={false}
      onInspectLines={onInspectLines}
      onSynthesizeNow={() => {
        void reflexive.synthesizeNow();
      }}
      onApproveWrite={(previewId) => {
        void reflexive.approveWrite(previewId);
      }}
      onRejectWrite={(previewId) => {
        void reflexive.rejectWrite(previewId);
      }}
    />
  );
}
