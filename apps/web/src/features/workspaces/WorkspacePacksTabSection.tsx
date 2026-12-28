import {
  OrciaAlertBanner,
  OrciaIcon,
  PackSlotBindingDrawer,
  StatusBadge,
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
import { mergeWorkspaceAndFallbackSlotCandidates } from "../settings/packs/packMappers";
import { useWorkspacePacksController } from "../settings/packs/useWorkspacePacksController";
import { EmbeddedCatalogExplorerSection } from "../shared/EmbeddedCatalogExplorerSection";
import { PluginRuntimeTierBadges } from "../spaces/PluginRuntimeTierBadges";

export interface WorkspacePacksTabSectionProps {
  readonly workspaceId: string;
  readonly layoutMode?: "card" | "integrated";
  readonly headerTitle?: string;
  readonly headerSubtitle?: string;
  readonly isFr?: boolean;
}

export function WorkspacePacksTabSection({
  workspaceId,
  layoutMode = "card",
  headerTitle,
  headerSubtitle,
  isFr: isFrProp,
}: WorkspacePacksTabSectionProps): React.ReactElement {
  const { dictionary, isFr: contextIsFr } = useI18n();
  const isFr = isFrProp ?? contextIsFr;
  const packsUi = dictionary.packsUi;
  const headerCopy = dictionary.spacePacksHeader;
  const { catalogItems, datasources, workspaces } = usePlatformSetup();
  const { navigateToRoute } = useShellNavigation();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [copyFeedback, setCopyFeedback] = useState<string | null>(null);
  const [catalogOpen, setCatalogOpen] = useState(false);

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

  const statusBanner = statusMessage ? (
    <OrciaAlertBanner tone="emerald" role="status" testId="workspace-packs-status-banner">
      {statusMessage}
    </OrciaAlertBanner>
  ) : null;

  const catalogDisclosure = (
    <section
      data-testid="space-packs-catalog-explorer-disclosure"
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      <button
        type="button"
        data-testid="space-packs-catalog-explorer-summary"
        aria-expanded={catalogOpen}
        aria-controls="space-packs-catalog-explorer-body"
        onClick={() => setCatalogOpen((prev) => !prev)}
        className="flex w-full items-center justify-between gap-3 px-5 py-3.5 text-left transition-colors hover:bg-[var(--color-surface-hover)]"
      >
        <div className="inline-flex items-center gap-2">
          <OrciaIcon name={catalogOpen ? "chevronDown" : "chevronRight"} size={15} />
          <span className="text-xs font-semibold text-[var(--color-foreground)]">
            {dictionary.spaceScopedCapabilities.lot2.catalogDisclosureTitle}
          </span>
          <StatusBadge label={String(catalogItems.length)} tone="neutral" monospace />
        </div>
        <span className="text-xs font-medium text-[var(--color-primary-cobalt)]">
          {catalogOpen
            ? packsUi.workspacePanel.collapseCatalogLabel
            : packsUi.workspacePanel.expandCatalogLabel}
        </span>
      </button>
      <div
        id="space-packs-catalog-explorer-body"
        hidden={!catalogOpen}
        className="border-t border-[var(--color-border)] p-4"
      >
        <EmbeddedCatalogExplorerSection mode="space" workspaceId={workspaceId} />
      </div>
    </section>
  );

  return (
    <div
      data-testid="workspace-packs-tab-section"
      className={
        layoutMode === "integrated"
          ? "flex h-full min-h-0 flex-1 flex-col"
          : "flex flex-col gap-3"
      }
    >
      {layoutMode !== "integrated" ? statusBanner : null}

      <WorkspacePacksPanel
        layoutMode={layoutMode}
        integratedHeader={
          layoutMode === "integrated"
            ? {
                testId: "space-packs-header",
                icon: "pack",
                title: headerTitle ?? headerCopy.title,
                subtitle: headerSubtitle ?? headerCopy.subtitle,
              }
            : undefined
        }
        alertSlot={layoutMode === "integrated" ? statusBanner : null}
        aboveContent={
          layoutMode === "integrated" ? (
            <PluginRuntimeTierBadges isFr={isFr} testId="space-packs-plugin-tier-badges" />
          ) : null
        }
        belowContent={layoutMode === "integrated" ? catalogDisclosure : null}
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

      {layoutMode !== "integrated" ? catalogDisclosure : null}
    </div>
  );
}
