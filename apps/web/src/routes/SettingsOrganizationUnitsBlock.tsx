import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaDataCard,
  OrciaIcon,
  OrciaIntegratedPageHeader,
  TemporaryPasswordInvitationModal,
  type ControlCenterWorkspaceGovItem,
} from "@orcia/ui";
import React, { useState } from "react";
import type { ConfiguredOrgUnit } from "../components/platformSetupStore";
import { resolveGlobalScopeLabel } from "../components/platformSetupWorkspaces";
import { useShellNavigation } from "../components/ShellContainer";
import {
  buildIndentedOrgTree,
  filterIndentedOrgTree,
  resolveReadOnlyAncestorUnitIds,
} from "../features/admin/organization/orgTreeHelpers";
import { SettingsOrganizationModalsGroup } from "../features/admin/organization/SettingsOrganizationModalsGroup";
import { formatI18nTemplate, useI18n } from "../i18n";
import { SettingsOrganizationUnitRow } from "./SettingsOrganizationUnitRow";
import { type OrgUnitAuditMeta, useOrgUnitsBlockActions } from "./useOrgUnitsBlockActions";

export interface SettingsOrganizationUnitsBlockProps {
  readonly isFr: boolean;
  readonly canMutate?: boolean;
  readonly showPageHeader?: boolean;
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
  readOnlyAccessNotice,
  orgUnits,
  workspaces = [],
  syncOrgUnitsFromServer,
}: SettingsOrganizationUnitsBlockProps): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const { navigateToRoute } = useShellNavigation();
  const labels = dictionary.settingsHub.organizationTab;
  const [searchQuery, setSearchQuery] = useState("");

  const s = useOrgUnitsBlockActions({
    locale,
    orgUnits,
    syncOrgUnitsFromServer,
  });

  const allTreeRows = buildIndentedOrgTree(orgUnits, workspaces);
  const filteredRows = filterIndentedOrgTree({
    rows: allTreeRows,
    query: searchQuery,
    knownUsers: s.knownUsers,
    kindLabels: {
      rootBu: labels.badges.rootBu,
      subBu: labels.badges.subBu,
      team: labels.badges.team,
    },
  });
  const countLabel =
    filteredRows.length === 0
      ? labels.search.countZero
      : formatI18nTemplate(
          filteredRows.length === 1 ? labels.search.countSingular : labels.search.countPlural,
          { count: filteredRows.length },
        );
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
        size="sm"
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
        size="sm"
        testId="open-invite-org-user-modal-btn"
        disabled={!canMutate || invitableUnits.length === 0}
        onClick={() => {
          s.setModalError(null);
          s.setOrgDeleteFeedback(null);
          s.setInviteModalOpen(true);
        }}
      >
        <OrciaIcon name="userPlus" size={14} />
        <span>{labels.openInviteModalCta}</span>
      </OrciaButton>
    </>
  );

  const primaryHeaderAction = (
    <OrciaButton
      variant="primary"
      size="sm"
      testId="open-create-org-unit-modal-btn"
      disabled={!canCreateUnit}
      onClick={() => {
        s.setModalError(null);
        s.setOrgDeleteFeedback(null);
        s.setCreateModalOpen(true);
      }}
    >
      <OrciaIcon name="plus" size={14} />
      <span>{labels.openCreateModalCta}</span>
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

  const searchToolbar = (
    <div
      data-testid="organization-search-toolbar"
      className={
        showPageHeader
          ? "flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
          : "flex flex-wrap items-center justify-between gap-3"
      }
    >
      <div className="relative min-w-[220px] max-w-md flex-1">
        <OrciaIcon
          name="search"
          size={14}
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
        />
        <input
          type="text"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          data-testid="organization-search-input"
          aria-label={labels.search.ariaLabel}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder={labels.search.placeholder}
          className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
        />
        {searchQuery.length > 0 ? (
          <button
            type="button"
            data-testid="organization-search-clear-btn"
            onClick={() => setSearchQuery("")}
            title={labels.search.clearLabel}
            aria-label={labels.search.clearLabel}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={14} />
          </button>
        ) : null}
      </div>

      <span
        data-testid="organization-search-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {countLabel}
      </span>
    </div>
  );

  const dataCard = (
    <OrciaDataCard
      testId="settings-organization-section"
      title={labels.sectionTitle}
      subtitle={labels.cardHeaderSubtitle}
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
      {!showPageHeader && allTreeRows.length > 0 ? searchToolbar : null}

      {allTreeRows.length === 0 ? (
        <p
          data-testid="iam-org-units-empty-state"
          className="m-0 text-xs text-[var(--color-muted-foreground)]"
        >
          {labels.emptyStateText}
        </p>
      ) : filteredRows.length === 0 ? (
        <p
          data-testid="organization-search-empty-state"
          className="m-0 py-8 text-center text-sm text-[var(--color-muted-foreground)]"
        >
          {labels.search.emptySearchText}
        </p>
      ) : (
        <div data-testid="settings-organization-tree" className="flex flex-col gap-2.5">
          {filteredRows.map((rowItem) => (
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
  );

  if (!showPageHeader) {
    return dataCard;
  }

  return (
    <>
      <OrciaIntegratedPageHeader
        testId="organization-page-header"
        icon="organizationBu"
        title={labels.pageTitle}
        subtitle={labels.pageSubtitle}
        secondaryActions={secondaryHeaderActions}
        primaryAction={primaryHeaderAction}
        alertSlot={alertsBlock}
      />
      {searchToolbar}
      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto max-w-7xl">{dataCard}</div>
      </div>
    </>
  );
}
