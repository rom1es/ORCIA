import { OrciaIcon, OrciaTooltip, StatusBadge, type KnownUserOption } from "@orcia/ui";
import React from "react";
import type { ConfiguredOrgUnit } from "../components/platformSetupStore";
import {
  formatOrgUnitLeadBadgeLabel,
  formatOrgUnitOntologyLeadBadgeLabel,
  type OrgTreeRowItem,
} from "../features/admin/organization/orgTreeHelpers";
import type { OrgUnitServerCapabilities } from "../features/admin/organization/orgUnitsApiBridge";
import { formatI18nTemplate, resolveLocaleForFlag } from "../i18n";
import type { AdminAndStudioDictionarySection } from "../i18n/locales/admin_and_studio_labels";
import { formatCountNoun } from "../stores/authSessionStore";

export interface SettingsOrganizationUnitRowProps {
  readonly rowItem: OrgTreeRowItem;
  readonly isFr: boolean;
  readonly canMutate: boolean;
  readonly isAncestorContext?: boolean;
  readonly isScopedActiveView?: boolean;
  readonly capabilities?: OrgUnitServerCapabilities;
  readonly knownUsers?: readonly KnownUserOption[];
  readonly labels: AdminAndStudioDictionarySection["settingsHub"]["organizationTab"];
  readonly onEdit: (unit: ConfiguredOrgUnit) => void;
  readonly onManageMembers: (unit: ConfiguredOrgUnit) => void;
  readonly onRequestDelete: (rowItem: OrgTreeRowItem) => void;
}

export function SettingsOrganizationUnitRow({
  rowItem,
  isFr,
  canMutate,
  isAncestorContext = false,
  isScopedActiveView = false,
  capabilities,
  knownUsers = [],
  labels,
  onEdit,
  onManageMembers,
  onRequestDelete,
}: SettingsOrganizationUnitRowProps): React.ReactElement {
  const {
    unit,
    depth,
    isSubBu,
    parentNode,
    attachedTeamsCount,
    attachedWorkspacesCount,
  } = rowItem;
  const locale = resolveLocaleForFlag(isFr);

  const kindLabel =
    unit.level === "TEAM"
      ? labels.badges.team
      : isSubBu
        ? labels.badges.subBu
        : labels.badges.rootBu;

  const kindTone = unit.level === "TEAM" ? "emerald" : "cobalt";
  const membersCount = (unit.memberUserIds ?? []).length;
  const membersBadgeText = formatCountNoun(
    membersCount,
    labels.nouns.memberSingular,
    labels.nouns.memberPlural,
    locale,
  );
  const workspacesBadgeText = formatCountNoun(
    attachedWorkspacesCount,
    labels.nouns.workspaceSingular,
    labels.nouns.workspacePlural,
    locale,
  );
  const attachedTeamsLabel = formatCountNoun(
    attachedTeamsCount,
    labels.nouns.childTeamSingular,
    labels.nouns.childTeamPlural,
    locale,
  );
  const billingActive = unit.billingEnabled !== false;
  const isReadOnlyContext = Boolean(capabilities && !capabilities.canEdit);
  const rowCanEdit = canMutate && (capabilities ? capabilities.canEdit : true);
  const rowCanManageMembers = canMutate && (capabilities ? capabilities.canManageMembers : true);
  const rowCanDelete = canMutate && (capabilities ? capabilities.canDelete : true);
  const isActivePerimeterRow = Boolean(isScopedActiveView && rowCanEdit);
  const leadBadgeLabel = formatOrgUnitLeadBadgeLabel({
    unit,
    knownUsers,
    leadPrefix: labels.badges.leadPrefix,
    leadsPluralPrefix: labels.badges.leadsPluralPrefix,
  });
  const ontologyLeadBadgeLabel = formatOrgUnitOntologyLeadBadgeLabel({
    unit,
    knownUsers,
    singularPrefix: labels.badges.ontologyLeadPrefix,
    pluralPrefix: labels.badges.ontologyLeadsPluralPrefix,
  });

  const hasChildren = rowItem.childrenCount > 0;
  const deleteTooltip = hasChildren
    ? labels.rowActions.deleteBlockedHasChildren
    : labels.rowActions.deleteTooltip;
  const cardSurfaceClass = isActivePerimeterRow
    ? "border-[var(--color-badge-cobalt-border)] bg-[var(--color-action-primary-subtle)]"
    : isReadOnlyContext
      ? "border-[var(--color-border)] bg-[var(--color-surface-secondary)] opacity-85"
      : "border-[var(--color-border)] bg-[var(--color-surface-card)] hover:bg-[var(--color-surface-hover)]/40";

  return (
    <div
      data-testid={`org-unit-row-${unit.id}`}
      data-depth={String(depth)}
      data-perimeter={isActivePerimeterRow ? "active" : isAncestorContext ? "ancestor" : "default"}
      className={`rounded-xl border px-4 py-3 transition-colors ${cardSurfaceClass}`}
      style={depth > 0 ? { marginLeft: `${Math.min(depth, 4) * 24}px` } : undefined}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          {depth > 0 ? (
            <span
              data-testid={`org-unit-tree-connector-${unit.id}`}
              role="presentation"
              className="inline-flex shrink-0 items-center text-[var(--color-primary-cobalt)]"
            >
              <OrciaIcon name="cornerDownRight" size={14} />
            </span>
          ) : null}

          <span
            aria-hidden="true"
            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[var(--color-badge-cobalt-bg)] text-[var(--color-primary-cobalt)]"
          >
            <OrciaIcon name={unit.level === "TEAM" ? "team" : "organizationBu"} size={14} />
          </span>

          <strong
            data-testid={`org-unit-name-${unit.id}`}
            className="text-base font-semibold tracking-tight text-[var(--color-foreground)]"
          >
            {unit.name}
          </strong>

          <StatusBadge
            testId={`org-unit-kind-badge-${unit.id}`}
            label={kindLabel}
            tone={kindTone}
          />

          <StatusBadge
            testId={`org-unit-slug-badge-${unit.id}`}
            label={unit.slug}
            tone="neutral"
            monospace
          />

          <span className="text-[11px] text-[var(--color-muted-foreground)]">
            {parentNode
              ? `↳ ${labels.badges.parentAttachmentPrefix} ${parentNode.name}`
              : `↳ ${labels.badges.rootAttachment}`}
          </span>

          {attachedTeamsCount > 0 ? (
            <span className="text-[11px] text-[var(--color-muted-foreground)]">
              {`(${attachedTeamsLabel})`}
            </span>
          ) : null}
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          {leadBadgeLabel ? (
            <StatusBadge testId={`org-unit-lead-badge-${unit.id}`} label={leadBadgeLabel} tone="neutral" />
          ) : null}

          {isActivePerimeterRow ? (
            <StatusBadge
              testId={`org-unit-active-perimeter-badge-${unit.id}`}
              label={labels.badges.activePerimeter}
              tone="cobalt"
            />
          ) : null}

          {isReadOnlyContext ? (
            <StatusBadge
              testId={`org-unit-readonly-badge-${unit.id}`}
              label={isAncestorContext ? labels.badges.readOnlyAncestor : labels.badges.readOnlySibling}
              tone="neutral"
            />
          ) : null}

          {ontologyLeadBadgeLabel ? (
            <StatusBadge
              testId={`org-unit-ontology-lead-badge-${unit.id}`}
              label={ontologyLeadBadgeLabel}
              tone="cobalt"
            />
          ) : null}

          {unit.level === "TEAM" ? (
            <StatusBadge
              testId={`org-unit-members-count-${unit.id}`}
              label={membersBadgeText}
              tone="neutral"
            />
          ) : null}

          <StatusBadge
            testId={`org-unit-workspaces-count-${unit.id}`}
            label={workspacesBadgeText}
            tone="neutral"
          />

          <StatusBadge
            testId={`org-unit-billing-badge-${unit.id}`}
            label={billingActive ? labels.badges.billingActive : labels.badges.billingDisabled}
            tone={billingActive ? "emerald" : "neutral"}
          />

          {(unit.level === "TEAM" && rowCanManageMembers) || rowCanEdit || rowCanDelete ? (
            <div className="inline-flex items-center gap-1 pl-1">
              {unit.level === "TEAM" && rowCanManageMembers ? (
                <OrciaTooltip content={labels.rowActions.membersTooltip}>
                  <button
                    type="button"
                    data-testid={`manage-members-org-unit-btn-${unit.id}`}
                    aria-label={formatI18nTemplate(labels.rowActions.membersAriaTemplate, {
                      name: unit.name,
                    })}
                    onClick={() => onManageMembers(unit)}
                    className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-primary-cobalt)] hover:text-[var(--color-primary-cobalt)]"
                  >
                    <OrciaIcon name="team" size={14} />
                  </button>
                </OrciaTooltip>
              ) : null}

              {rowCanEdit ? (
                <OrciaTooltip content={labels.rowActions.editTooltip}>
                  <button
                    type="button"
                    data-testid={`edit-org-unit-btn-${unit.id}`}
                    aria-label={formatI18nTemplate(labels.rowActions.editAriaTemplate, {
                      name: unit.name,
                    })}
                    onClick={() => onEdit(unit)}
                    className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-border-focus)] hover:text-[var(--color-foreground)]"
                  >
                    <OrciaIcon name="pen" size={14} />
                  </button>
                </OrciaTooltip>
              ) : null}

              {rowCanDelete ? (
                <OrciaTooltip
                  content={deleteTooltip}
                  testId={`delete-org-unit-tooltip-${unit.id}`}
                >
                  <span
                    className="inline-flex"
                    title={deleteTooltip}
                    tabIndex={hasChildren ? 0 : undefined}
                  >
                    <button
                      type="button"
                      data-testid={`delete-org-unit-btn-${unit.id}`}
                      aria-label={formatI18nTemplate(labels.rowActions.deleteAriaTemplate, {
                        name: unit.name,
                      })}
                      disabled={hasChildren}
                      onClick={() => onRequestDelete(rowItem)}
                      className={
                        hasChildren
                          ? "orcia-ds-btn-danger inline-flex h-8 w-8 cursor-not-allowed items-center justify-center rounded-lg opacity-50"
                          : "orcia-ds-btn-danger inline-flex h-8 w-8 items-center justify-center rounded-lg transition-colors"
                      }
                    >
                      <OrciaIcon name="trash" size={14} />
                    </button>
                  </span>
                </OrciaTooltip>
              ) : null}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
