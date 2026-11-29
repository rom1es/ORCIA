import {
  OrciaAlertBanner,
  PackSlotBindingDrawer,
  WorkspacePacksPanel,
} from "@orcia/ui";
import React, { useMemo, useState } from "react";
import {
  isPackSlotUnboundError,
  PackSlotUnboundInlineAlert,
} from "../../components/PackSlotUnboundInlineAlert";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { formatI18nTemplate, useI18n } from "../../i18n";
import { EmbeddedCatalogExplorerSection } from "../shared/EmbeddedCatalogExplorerSection";
import { mergeWorkspaceAndFallbackSlotCandidates } from "../settings/packs/packMappers";
import { useWorkspacePacksController } from "../settings/packs/useWorkspacePacksController";

export interface WorkspacePacksTabSectionProps {
  readonly workspaceId: string;
}

export function WorkspacePacksTabSection({
  workspaceId,
}: WorkspacePacksTabSectionProps): React.ReactElement {
  const { dictionary } = useI18n();
  const packsUi = dictionary.packsUi;
  const headerCopy = dictionary.spacePacksHeader;
  const { datasources, workspaces } = usePlatformSetup();
  const { navigateToRoute } = useShellNavigation();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [copyFeedback, setCopyFeedback] = useState<string | null>(null);

  const activeWorkspace = workspaces.find(
    (w) => w.workspaceId === workspaceId || w.slug === workspaceId,
  );
  const wsPacks = useWorkspacePacksController({
    workspaceId,
    activeWorkspace,
    onStatusMessage: setStatusMessage,
  });

  const activeWorkspaceName = activeWorkspace?.name;
  const slotCandidates = useMemo(
    () =>
      mergeWorkspaceAndFallbackSlotCandidates(
        wsPacks.workspaceDatasources,
        datasources,
        activeWorkspaceName,
      ),
    [wsPacks.workspaceDatasources, datasources, activeWorkspaceName],
  );

  const handleCopyRequest = () => {
    const requestText = formatI18nTemplate(headerCopy.copyRequestTemplate, {
      spaceName: activeWorkspaceName ?? workspaceId,
    });
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(requestText).catch((err: unknown) => {
        console.warn("[workspace_packs.copy_request] clipboard write failed:", err);
      });
    }
    setCopyFeedback(packsUi.workspacePanel.copiedRequestFeedback);
  };

  const problemSlot = isPackSlotUnboundError(wsPacks.problemError) ? (
    <PackSlotUnboundInlineAlert
      error={wsPacks.problemError}
      workspaceId={workspaceId}
      onNavigateToSources={(route) => navigateToRoute(route)}
      testId="workspace-packs-slot-unbound-alert"
    />
  ) : null;

  return (
    <div data-testid="workspace-packs-tab-section" className="flex flex-col gap-3">
      {statusMessage ? (
        <OrciaAlertBanner tone="emerald" role="status" testId="workspace-packs-status-banner">
          {statusMessage}
        </OrciaAlertBanner>
      ) : null}

      <WorkspacePacksPanel
        packs={wsPacks.packs}
        readOnlyObserver={wsPacks.readOnlyObserver}
        canManagePacks={wsPacks.canManagePacks}
        busySlug={wsPacks.busySlug}
        errorMessage={wsPacks.errorMessage}
        errorSlot={problemSlot}
        copyFeedback={copyFeedback}
        labels={packsUi.workspacePanel}
        onToggleActivate={(pack) => void wsPacks.handleToggleActivate(pack)}
        onMovePriority={(slug, dir) => void wsPacks.handleMovePriority(slug, dir)}
        onOpenSlotDrawer={wsPacks.openSlotDrawer}
        onNavigateToSources={() =>
          navigateToRoute(`/spaces/${encodeURIComponent(workspaceId)}/sources`)
        }
        onCopyRequest={handleCopyRequest}
      />

      <PackSlotBindingDrawer
        open={wsPacks.slotDrawerPack !== null}
        pack={wsPacks.slotDrawerPack}
        candidates={slotCandidates}
        highlightedMissingSlots={wsPacks.slotDrawerMissingSlots}
        readOnlyObserver={wsPacks.readOnlyObserver || !wsPacks.canManagePacks}
        isSaving={wsPacks.isSavingSlots}
        errorMessage={wsPacks.slotDrawerError}
        labels={packsUi.slotDrawer}
        onOpenChange={(nextOpen) => {
          if (!nextOpen) wsPacks.closeSlotDrawer();
        }}
        onSaveBindings={wsPacks.handleSaveSlotBindings}
      />

      <details
        data-testid="space-packs-catalog-explorer-disclosure"
        className="orcia-bento-card"
      >
        <summary
          data-testid="space-packs-catalog-explorer-summary"
          style={{ cursor: "pointer", fontSize: "13px", fontWeight: 600 }}
        >
          {dictionary.spaceScopedCapabilities.lot2.catalogDisclosureTitle}
        </summary>
        <div className="mt-3">
          <EmbeddedCatalogExplorerSection mode="space" workspaceId={workspaceId} />
        </div>
      </details>
    </div>
  );
}
