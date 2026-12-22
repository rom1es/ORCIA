import type {
  ControlCenterWorkspaceGovItem,
  ProductLifecyclePhaseType,
  UiCatalogExplorerItemView,
  UiOntologyConceptView,
  WorkspaceVisibilityMode,
} from "@orcia/ui";
import React from "react";
import { CreateWorkspaceModal } from "../features/workspaces/CreateWorkspaceModal";
import type { TranslationDictionary } from "../i18n/types";
import { FirstBootAdminSetupModal } from "./FirstBootAdminSetupModal";
import type { ConfiguredOrgUnit } from "./platformSetupStore";
import { ShellFederatedSearchModal } from "./ShellFederatedSearchModal";

export interface ShellContainerModalsProps {
  readonly isFr: boolean;
  readonly isAdminModalOpen: boolean;
  readonly searchModalOpen: boolean;
  readonly newSpaceModalOpen: boolean;
  readonly pathname?: string;
  readonly activeScopeId: string;
  readonly isPlatformAdmin?: boolean;
  readonly primaryWorkflowKey?: string;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly catalogItems: readonly UiCatalogExplorerItemView[];
  readonly ontologyConcepts: readonly UiOntologyConceptView[];
  readonly labels: TranslationDictionary["topHeaderSearch"];
  readonly disabledMenuKeys: { readonly assistant?: string };
  readonly onDismissAdminModal: () => void;
  readonly onCreatePlatformAdmin: (input: {
    displayName: string;
    email: string;
    password?: string;
  }) => void;
  readonly onCreateWorkspace: (input: {
    name: string;
    slug: string;
    visibilityMode: WorkspaceVisibilityMode;
    lifecyclePhase: ProductLifecyclePhaseType;
    ownerOrgUnitId: string;
  }) => Promise<{ readonly workspaceId: string }>;
  readonly onCloseNewSpaceModal: () => void;
  readonly onCloseSearchModal: () => void;
  readonly onDispatchNavigation: (href: string) => void;
  readonly onOpenAssistantFromSearch: (query: string) => void;
}

export function ShellContainerModals({
  isFr,
  isAdminModalOpen,
  searchModalOpen,
  newSpaceModalOpen,
  pathname,
  activeScopeId,
  isPlatformAdmin = false,
  primaryWorkflowKey,
  orgUnits,
  workspaces,
  catalogItems,
  ontologyConcepts,
  labels,
  disabledMenuKeys,
  onDismissAdminModal,
  onCreatePlatformAdmin,
  onCreateWorkspace,
  onCloseNewSpaceModal,
  onCloseSearchModal,
  onDispatchNavigation,
  onOpenAssistantFromSearch,
}: ShellContainerModalsProps): React.ReactElement {
  return (
    <>
      <FirstBootAdminSetupModal
        isOpen={isAdminModalOpen}
        isFr={isFr}
        onClose={onDismissAdminModal}
        onCreatePlatformAdmin={onCreatePlatformAdmin}
      />

      <CreateWorkspaceModal
        open={newSpaceModalOpen}
        onOpenChange={(open) => {
          if (!open) onCloseNewSpaceModal();
        }}
        orgUnits={orgUnits}
        onCreateWorkspace={onCreateWorkspace}
        onNavigateToSpace={(workspaceId) =>
          onDispatchNavigation(`/spaces/${encodeURIComponent(workspaceId)}/assistant`)
        }
        onNavigateToOrganization={() => onDispatchNavigation("/organization")}
      />

      <ShellFederatedSearchModal
        isOpen={searchModalOpen}
        isFr={isFr}
        pathname={pathname}
        activeScopeId={activeScopeId}
        isPlatformAdmin={isPlatformAdmin}
        primaryWorkflowKey={primaryWorkflowKey}
        workspaces={workspaces}
        catalogItems={catalogItems}
        ontologyConcepts={ontologyConcepts}
        labels={labels}
        onSelectDeepLink={(deepLinkUri) => {
          onCloseSearchModal();
          onDispatchNavigation(deepLinkUri);
        }}
        onAskAssistant={(query) => {
          onCloseSearchModal();
          if (!disabledMenuKeys.assistant) {
            onOpenAssistantFromSearch(query);
          }
        }}
        onClose={onCloseSearchModal}
      />
    </>
  );
}
