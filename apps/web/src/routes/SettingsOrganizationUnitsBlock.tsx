import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaDataCard,
  OrciaIcon,
  OrciaPageHeader,
  TemporaryPasswordInvitationModal,
  type ControlCenterWorkspaceGovItem,
} from "@orcia/ui";
import React from "react";
import type { ConfiguredOrgUnit } from "../components/platformSetupStore";
import { resolveGlobalScopeLabel } from "../components/platformSetupWorkspaces";
import { useShellNavigation } from "../components/ShellContainer";
import {
  buildIndentedOrgTree,
  resolveReadOnlyAncestorUnitIds,
} from "../features/admin/organization/orgTreeHelpers";
import { SettingsOrganizationModalsGroup } from "../features/admin/organization/SettingsOrganizationModalsGroup";
import { useI18n } from "../i18n";
import { SettingsOrganizationUnitRow } from "./SettingsOrganizationUnitRow";
import { type OrgUnitAuditMeta, useOrgUnitsBlockActions } from "./useOrgUnitsBlockActions";

export interface SettingsOrganizationUnitsBlockProps {
  readonly isFr: boolean;
  readonly canMutate?: boolean;
  readonly showPageHeader?: boolean;
  readonly headerTabs?: React.ReactNode;
  readonly readOnlyAccessNotice?: React.ReactNode;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly workspaces?: readonly ControlCenterWorkspaceGovItem[];
  readonly openHelpSection: (sectionId: string) => void;
  readonly syncOrgUnitsFromServer: (
    units: readonly ConfiguredOrgUnit[],
    auditMeta?: OrgUnitAuditMeta,
  ) => void;
}

export function SettingsOrganizationUnitsBlock({
  isFr,
  canMutate = true,
  showPageHeader = false,
  headerTabs,
  readOnlyAccessNotice,
  orgUnits,
  workspaces = [],
  syncOrgUnitsFromServer,
}: SettingsOrganizationUnitsBlockProps): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const { navigateToRoute } = useShellNavigation();
  const labels = dictionary.settingsHub.organizationTab;

  const s = useOrgUnitsBlockActions({
    locale,
    orgUnits,
    syncOrgUnitsFromServer,
  });

  const treeRows = buildIndentedOrgTree(orgUnits, workspaces);
  const hasServerCaps = Object.keys(s.capabilitiesById).length > 0;
  const creatableParentUnits = orgUnits.filter((u) =>
    hasServerCaps ? Boolean(s.capabilitiesById[u.id]?.canCreateChild) : u.level === "BU",
  );
  const canCreateUnit =
    canMutate && (s.isPlatformAdmin || creatableParentUnits.length > 0 || !hasServerCaps);
  const scopedInvitableUnits = orgUnits.filter((u) =>
    hasServerCaps ? Boolean(s.capabilitiesById[u.id]?.canInviteUsers) : s.isPlatformAdmin,
  );
  const rootEnterpriseFallbackUnit: ConfiguredOrgUnit = {
    id: "0192c4e0-0000-7000-8000-000000000001",
    name: `${resolveGlobalScopeLabel(isFr)} (${dictionary.routesAndWizards.settingsHubExtra.rootSuffix})`,
    slug: "orcia-root",
    level: "TEAM",
    parentId: "",
    billingEnabled: true,
  };
  const invitableUnits =
    scopedInvitableUnits.length > 0
      ? scopedInvitableUnits
      : s.isPlatformAdmin
        ? [rootEnterpriseFallbackUnit]
        : [];
  const hasReadOnlyAncestor =
    canMutate && orgUnits.some((u) => s.capabilitiesById[u.id]?.canEdit === false);
  const readOnlyAncestorIds = resolveReadOnlyAncestorUnitIds(orgUnits, s.capabilitiesById);

  const secondaryHeaderActions = (
    <>
      <OrciaButton
        variant="secondary"
        testId="organization-open-workspaces-btn"
        onClick={() => {
          const firstWsId = workspaces[0]?.workspaceId;
          navigateToRoute(firstWsId ? `/spaces/${encodeURIComponent(firstWsId)}/settings` : "/cockpit");
        }}
      >
        <OrciaIcon name="spaces" size={14} />
        <span>{labels.openWorkspacesCta}</span>
      </OrciaButton>

      <OrciaButton
        variant="secondary"
        testId="open-invite-org-user-modal-btn"
        disabled={!canMutate || invitableUnits.length === 0}
        onClick={() => {
          s.setModalError(null);
          s.setOrgDeleteFeedback(null);
          s.setInviteModalOpen(true);
        }}
      >
        {labels.openInviteModalCta}
      </OrciaButton>
    </>
  );

  const primaryHeaderAction = (
    <OrciaButton
      variant="primary"
      testId="open-create-org-unit-modal-btn"
      disabled={!canCreateUnit}
      onClick={() => {
        s.setModalError(null);
        s.setOrgDeleteFeedback(null);
        s.setCreateModalOpen(true);
      }}
    >
      {labels.openCreateModalCta}
    </OrciaButton>
  );

  const alertsBlock =
    readOnlyAccessNotice || hasReadOnlyAncestor || s.orgDeleteFeedback ? (
      <>
        {readOnlyAccessNotice}
        {hasReadOnlyAncestor ? (
          <OrciaAlertBanner tone="cobalt" testId="org-scoped-view-notice">
            {labels.scopedViewNotice}
          </OrciaAlertBanner>
        ) : null}
        {s.orgDeleteFeedback ? (
          <OrciaAlertBanner tone="crimson" role="alert" testId="org-unit-delete-feedback">
            {s.orgDeleteFeedback}
          </OrciaAlertBanner>
        ) : null}
      </>
    ) : undefined;

  return (
    <>
      {showPageHeader ? (
        <OrciaPageHeader
          testId="organization-page-header"
          icon="organizationBu"
          title={labels.pageTitle}
          subtitle={labels.pageSubtitle}
          tabs={headerTabs}
          secondaryActions={secondaryHeaderActions}
          primaryAction={primaryHeaderAction}
          alertSlot={alertsBlock}
        />
      ) : null}

      <OrciaDataCard
        testId="settings-organization-section"
        title={labels.sectionTitle}
        actions={
          !showPageHeader ? (
            <>
              {secondaryHeaderActions}
              {primaryHeaderAction}
            </>
          ) : undefined
        }
      >
        {!showPageHeader ? alertsBlock : null}

        {treeRows.length === 0 ? (
          <p
            data-testid="iam-org-units-empty-state"
            style={{ margin: 0, fontSize: "13px", color: "var(--color-muted-foreground)" }}
          >
            {labels.emptyStateText}
          </p>
        ) : (
          <div data-testid="settings-organization-tree" style={{ display: "grid", gap: "6px" }}>
            {treeRows.map((rowItem) => (
              <SettingsOrganizationUnitRow
                key={rowItem.unit.id}
                rowItem={rowItem}
                isFr={isFr}
                canMutate={canMutate}
                isAncestorContext={readOnlyAncestorIds.has(rowItem.unit.id)}
                isScopedActiveView={hasReadOnlyAncestor}
                capabilities={s.capabilitiesById[rowItem.unit.id]}
                labels={labels}
                knownUsers={s.knownUsers}
                onEdit={(unit) => {
                  s.setModalError(null);
                  s.setEditingUnit(unit);
                }}
                onManageMembers={(unit) => {
                  s.setModalError(null);
                  s.setManagingMembersUnit(unit);
                }}
                onRequestDelete={(item) => {
                  s.setModalError(null);
                  s.setOrgDeleteFeedback(null);
                  s.setDeletingRowItem(item);
                }}
              />
            ))}
          </div>
        )}

        <SettingsOrganizationModalsGroup
          isFr={isFr}
          canMutate={canMutate}
          canCreateAtRoot={s.isPlatformAdmin}
          creatableParentUnits={creatableParentUnits}
          invitableUnits={invitableUnits}
          capabilitiesById={s.capabilitiesById}
          orgUnits={orgUnits}
          knownUsers={s.knownUsers}
          labels={labels}
          modalError={s.modalError}
          isSubmitting={s.isSubmitting}
          createModalOpen={s.createModalOpen}
          onOpenChangeCreate={s.setCreateModalOpen}
          onCreateSubmit={(values) => void s.handleCreateSubmit(values)}
          inviteModalOpen={s.inviteModalOpen}
          onOpenChangeInvite={s.setInviteModalOpen}
          onInviteSubmit={(values) => void s.handleInviteSubmit(values)}
          editingUnit={s.editingUnit}
          onOpenChangeEdit={(open) => !open && s.setEditingUnit(null)}
          onEditSave={(orgUnitId, values) => void s.handleEditSave(orgUnitId, values)}
          managingMembersUnit={s.managingMembersUnit}
          onOpenChangeMembers={(open) => !open && s.setManagingMembersUnit(null)}
          onMembersSave={(orgUnitId, values) => void s.handleMembersSave(orgUnitId, values)}
          deletingRowItem={s.deletingRowItem}
          onOpenChangeDelete={(open) => !open && s.setDeletingRowItem(null)}
          onOpenWorkspaces={() => {
            const firstWsId = workspaces[0]?.workspaceId;
            navigateToRoute(firstWsId ? `/spaces/${encodeURIComponent(firstWsId)}/settings` : "/cockpit");
          }}
          onConfirmDelete={(orgUnitId) => void s.handleConfirmDelete(orgUnitId)}
        />

        {s.inviteTempPasswordData ? (
          <TemporaryPasswordInvitationModal
            isOpen={true}
            labels={dictionary.tempPasswordModal}
            displayName={s.inviteTempPasswordData.displayName}
            email={s.inviteTempPasswordData.email}
            temporaryPassword={s.inviteTempPasswordData.temporaryPassword}
            orciaUrl={
              typeof window !== "undefined" ? window.location.origin : "http://localhost:3100"
            }
            onClose={() => s.setInviteTempPasswordData(null)}
          />
        ) : null}
      </OrciaDataCard>
    </>
  );
}
