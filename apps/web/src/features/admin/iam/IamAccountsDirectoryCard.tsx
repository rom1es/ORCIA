import type { IamAccountResponse } from "@orcia/api-client";
import { OrciaAlertBanner, OrciaButton, OrciaIcon, OrciaTooltip, StatusBadge } from "@orcia/ui";
import React, { useEffect, useMemo } from "react";
import type { ConfiguredOrgUnit } from "../../../components/platformSetupStorageHelpers";
import { resolveDictionaryForFlag } from "../../../i18n";
import type { IamTabDictionarySection } from "../../../i18n/locales/iam_accounts_labels";
import { resolveAccountTopology } from "./iamAccountTopology";
import type { OfficialIamRoleKey } from "./iamApiBridge";

export interface IamAccountsDirectoryCardProps {
  readonly isFr?: boolean;
  readonly canMutate: boolean;
  readonly searchQuery?: string;
  readonly onVisibleCountChange?: (count: number) => void;
  readonly accounts: readonly IamAccountResponse[];
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly labels: IamTabDictionarySection;
  readonly errorMessage: string | null;
  readonly authMode?: "LOCAL" | "SSO";
  readonly onOpenRoleMatrix: () => void;
  readonly onOpenCreateModal: () => void;
  readonly onOpenEditModal: (account: IamAccountResponse) => void;
  readonly onDeleteAccount: (account: IamAccountResponse) => void;
  readonly onResetTemporaryPassword?: (account: IamAccountResponse) => void;
}

export function IamAccountsDirectoryCard({
  isFr,
  canMutate,
  searchQuery = "",
  onVisibleCountChange,
  accounts,
  orgUnits,
  labels,
  errorMessage,
  authMode,
  onOpenRoleMatrix,
  onOpenCreateModal,
  onOpenEditModal,
  onDeleteAccount,
  onResetTemporaryPassword,
}: IamAccountsDirectoryCardProps): React.ReactElement {
  const dir = labels.directory;
  const effectiveIsFr = isFr ?? dir.statusActive === "Actif";
  const extra = resolveDictionaryForFlag(effectiveIsFr).routesAndWizards.settingsHubExtra;

  const formatStatus = (
    status: IamAccountResponse["status"],
  ): { readonly label: string; readonly tone: "emerald" | "amber" | "crimson" } => {
    if (status === "ACTIVE") return { label: dir.statusActive, tone: "emerald" };
    if (status === "INVITED") return { label: dir.statusInvited, tone: "amber" };
    return { label: dir.statusDisabled, tone: "crimson" };
  };

  const rows = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return accounts
      .map((acc) => ({ acc, topology: resolveAccountTopology(acc, orgUnits) }))
      .filter(({ acc, topology }) => {
        if (!q) return true;
        const unitNames = [
          ...topology.ledBus,
          ...topology.ontologyLedBus,
          ...topology.ledTeams,
          ...topology.memberTeams,
        ].map((u) => u.name.toLowerCase());
        const roleLabels = acc.roles.map((r) =>
          (labels.roles[r as OfficialIamRoleKey] ?? r).toLowerCase(),
        );
        return (
          acc.display_name.toLowerCase().includes(q) ||
          (acc.email ?? "").toLowerCase().includes(q) ||
          acc.principal_id.toLowerCase().includes(q) ||
          acc.roles.some((r) => r.toLowerCase().includes(q)) ||
          roleLabels.some((lbl) => lbl.includes(q)) ||
          unitNames.some((n) => n.includes(q))
        );
      });
  }, [accounts, orgUnits, searchQuery, labels.roles]);

  useEffect(() => {
    onVisibleCountChange?.(rows.length);
  }, [rows.length, onVisibleCountChange]);

  return (
    <section
      data-testid="iam-accounts-directory-card"
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-5 py-3.5">
        <div className="flex flex-col gap-0.5">
          <h2 className="m-0 text-sm font-semibold text-[var(--color-foreground)]">
            {dir.sectionTitle}
          </h2>
          <p className="m-0 text-[11px] text-[var(--color-muted-foreground)]">
            {dir.sectionSubtitle}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <OrciaButton
            variant="secondary"
            size="sm"
            testId="iam-open-role-matrix-modal-btn"
            onClick={onOpenRoleMatrix}
          >
            <OrciaIcon name="document" size={14} />
            <span>{labels.directory.openRoleMatrixCta || labels.matrix.openRoleMatrixCta}</span>
          </OrciaButton>
          <button
            type="button"
            data-testid="iam-open-create-account-btn"
            disabled={!canMutate}
            onClick={onOpenCreateModal}
            className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
          >
            <OrciaIcon name="userPlus" size={14} />
            <span>{dir.createAccountCta}</span>
          </button>
        </div>
      </div>

      {errorMessage ? (
        <div className="px-5 pt-3">
          <OrciaAlertBanner tone="crimson" testId="iam-accounts-error-banner">
            {errorMessage}
          </OrciaAlertBanner>
        </div>
      ) : null}

      {accounts.length === 0 ? (
        <p
          data-testid="iam-accounts-empty-state"
          className="m-0 px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
        >
          {dir.emptyText}
        </p>
      ) : rows.length === 0 ? (
        <p
          data-testid="iam-accounts-no-search-results"
          className="m-0 px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
        >
          {extra.accountsNoSearchResults}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table
            data-testid="iam-accounts-table"
            className="w-full border-collapse text-left"
          >
            <thead>
              <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                <th scope="col" className="px-4 py-3">{extra.accountsTableColAccount}</th>
                <th scope="col" className="whitespace-nowrap px-3 py-3">{extra.accountsTableColStatus}</th>
                <th scope="col" className="px-4 py-3">{extra.accountsTableColRolesAndScope}</th>
                <th scope="col" className="whitespace-nowrap px-4 py-3 text-right">
                  {extra.accountsTableColActions}
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)] text-xs">
              {rows.map(({ acc, topology }) => {
                const statusInfo = formatStatus(acc.status);
                const { ledBus, ontologyLedBus, ledTeams, memberTeams } = topology;
                const hasBuLeadRole = acc.roles.includes("BU_LEAD");
                const hasTeamLeadRole = acc.roles.includes("TEAM_LEAD");
                const hasOntologyLeadRole = acc.roles.includes("ONTOLOGY_LEAD");
                const showFallbackNoTeams =
                  acc.account_kind === "HUMAN" &&
                  ledBus.length === 0 &&
                  ontologyLedBus.length === 0 &&
                  ledTeams.length === 0 &&
                  memberTeams.length === 0 &&
                  !hasBuLeadRole &&
                  !hasTeamLeadRole &&
                  !hasOntologyLeadRole &&
                  acc.roles.some((r) => r !== "PLATFORM_ADMIN" && r !== "SECOPS");

                return (
                  <tr
                    key={acc.id}
                    data-testid={`iam-account-row-${acc.id}`}
                    data-principal-id={acc.principal_id}
                    className="transition-colors hover:bg-[var(--color-surface-hover)]"
                  >
                    <td className="px-4 py-3 align-top">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-[var(--color-foreground)]">
                          {acc.display_name}
                        </span>
                        <StatusBadge
                          label={acc.email ?? acc.principal_id}
                          tone="neutral"
                          monospace
                        />
                        {acc.account_kind === "SERVICE_PRINCIPAL" ? (
                          <StatusBadge label={dir.servicePrincipalBadge} tone="neutral" />
                        ) : null}
                      </div>
                    </td>

                    <td className="whitespace-nowrap px-3 py-3 align-top">
                      <StatusBadge label={statusInfo.label} tone={statusInfo.tone} />
                    </td>

                    <td className="px-4 py-3 align-top">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {acc.roles.map((roleKey) => (
                          <StatusBadge
                            key={roleKey}
                            label={labels.roles[roleKey as OfficialIamRoleKey] ?? roleKey}
                            tone={
                              roleKey === "PLATFORM_ADMIN" || roleKey === "SECOPS"
                                ? "cobalt"
                                : "emerald"
                            }
                          />
                        ))}

                        {ledBus.length > 0 ? (
                          <span
                            data-testid={`iam-account-led-bus-${acc.id}`}
                            className="ml-1 text-[11px]"
                            style={{ color: "var(--color-foreground)", fontWeight: 600 }}
                          >
                            · {ledBus.length > 1 ? dir.ledBusPluralPrefix : dir.ledBusPrefix}{" "}
                            {ledBus.map((u) => u.name).join(", ")}
                          </span>
                        ) : hasBuLeadRole ? (
                          <span
                            data-testid={`iam-account-led-bus-unassigned-${acc.id}`}
                            className="ml-1 text-[11px] font-medium"
                            style={{ color: "var(--color-arbitration-amber)" }}
                          >
                            · {dir.ledBusPrefix} {dir.noLedBusAssigned}
                          </span>
                        ) : null}

                        {ontologyLedBus.length > 0 ? (
                          <span
                            data-testid={`iam-account-ontology-led-bus-${acc.id}`}
                            className="ml-1 text-[11px]"
                            style={{ color: "var(--color-foreground)", fontWeight: 600 }}
                          >
                            ·{" "}
                            {ontologyLedBus.length > 1
                              ? dir.ontologyLedBusPluralPrefix
                              : dir.ontologyLedBusPrefix}{" "}
                            {ontologyLedBus.map((u) => u.name).join(", ")}
                          </span>
                        ) : hasOntologyLeadRole ? (
                          <span
                            data-testid={`iam-account-ontology-led-bus-unassigned-${acc.id}`}
                            className="ml-1 text-[11px] font-medium"
                            style={{ color: "var(--color-arbitration-amber)" }}
                          >
                            · {dir.ontologyLedBusPrefix} {dir.noOntologyLedBusAssigned}
                          </span>
                        ) : null}

                        {ledTeams.length > 0 ? (
                          <span
                            data-testid={`iam-account-led-teams-${acc.id}`}
                            className="ml-1 text-[11px]"
                            style={{ color: "var(--color-foreground)", fontWeight: 600 }}
                          >
                            ·{" "}
                            {ledTeams.length > 1
                              ? dir.ledTeamsPluralPrefix
                              : dir.ledTeamSingularPrefix}{" "}
                            {ledTeams.map((u) => u.name).join(", ")}
                          </span>
                        ) : hasTeamLeadRole ? (
                          <span
                            data-testid={`iam-account-led-teams-unassigned-${acc.id}`}
                            className="ml-1 text-[11px] font-medium"
                            style={{ color: "var(--color-arbitration-amber)" }}
                          >
                            · {dir.ledTeamSingularPrefix} {dir.noLedTeamsAssigned}
                          </span>
                        ) : null}

                        {memberTeams.length > 0 ? (
                          <span
                            data-testid={`iam-account-member-teams-${acc.id}`}
                            className="ml-1 text-[11px]"
                            style={{ color: "var(--color-foreground)", fontWeight: 600 }}
                          >
                            ·{" "}
                            {memberTeams.length > 1
                              ? dir.memberTeamsPluralPrefix
                              : dir.memberTeamSingularPrefix}{" "}
                            {memberTeams.map((u) => u.name).join(", ")}
                          </span>
                        ) : null}

                        {showFallbackNoTeams ? (
                          <span
                            data-testid={`iam-account-no-teams-${acc.id}`}
                            className="ml-1 text-[11px] text-[var(--color-muted-foreground)]"
                          >
                            · {dir.noTeamsAssigned}
                          </span>
                        ) : null}
                      </div>
                    </td>

                    <td className="whitespace-nowrap px-4 py-3 text-right align-top">
                      <div className="inline-flex items-center justify-end gap-1">
                        {acc.account_kind === "HUMAN" &&
                        authMode !== "SSO" &&
                        onResetTemporaryPassword ? (
                          <OrciaTooltip content={dir.resetPasswordButton}>
                            <button
                              type="button"
                              data-testid={`iam-reset-password-account-btn-${acc.id}`}
                              aria-label={`${dir.resetPasswordButton} — ${acc.display_name}`}
                              title={dir.resetPasswordButton}
                              disabled={!canMutate}
                              onClick={() => onResetTemporaryPassword(acc)}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)] disabled:opacity-50"
                            >
                              <OrciaIcon name="keyLock" size={14} />
                            </button>
                          </OrciaTooltip>
                        ) : null}
                        <OrciaTooltip content={dir.editButton}>
                          <button
                            type="button"
                            data-testid={`iam-edit-account-btn-${acc.id}`}
                            aria-label={`${dir.editButton} — ${acc.display_name}`}
                            title={dir.editButton}
                            disabled={!canMutate}
                            onClick={() => onOpenEditModal(acc)}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-border-focus)] hover:text-[var(--color-foreground)] disabled:opacity-50"
                          >
                            <OrciaIcon name="pen" size={14} />
                          </button>
                        </OrciaTooltip>
                        <OrciaTooltip content={dir.deleteButton}>
                          <button
                            type="button"
                            data-testid={`iam-delete-account-btn-${acc.id}`}
                            aria-label={`${dir.deleteButton} — ${acc.display_name}`}
                            title={dir.deleteButton}
                            disabled={!canMutate}
                            onClick={() => onDeleteAccount(acc)}
                            className="orcia-ds-btn-danger inline-flex h-8 w-8 items-center justify-center rounded-lg transition-colors disabled:opacity-50"
                          >
                            <OrciaIcon name="trash" size={14} />
                          </button>
                        </OrciaTooltip>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
