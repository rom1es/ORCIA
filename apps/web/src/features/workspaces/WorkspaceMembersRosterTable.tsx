import { type ControlCenterWorkspaceGovItem, OrciaIcon, StatusBadge } from "@orcia/ui";
import React from "react";
import type { ConfiguredOrgUnit } from "../../components/platformSetupStorageHelpers";
import { formatI18nTemplate } from "../../i18n";
import type { TranslationDictionary } from "../../i18n/types";

export function resolveSpaceOwnerTeam(
  workspace: ControlCenterWorkspaceGovItem | null,
  orgUnits: readonly ConfiguredOrgUnit[],
): ConfiguredOrgUnit | undefined {
  if (!workspace) return undefined;
  return orgUnits.find(
    (u) =>
      u.id === workspace.ownerOrgUnitId ||
      (workspace.ownerOrgUnitName && u.name === workspace.ownerOrgUnitName),
  );
}

export function countWorkspaceRosterMembers(
  workspace: ControlCenterWorkspaceGovItem | null,
  orgUnits: readonly ConfiguredOrgUnit[],
): number {
  const ownerTeam = resolveSpaceOwnerTeam(workspace, orgUnits);
  const leadIds = new Set([
    ...(ownerTeam?.leadUserIds ?? []),
    ...(ownerTeam?.leadUserId ? [ownerTeam.leadUserId] : []),
  ]);
  for (const id of ownerTeam?.memberUserIds ?? []) {
    leadIds.add(id);
  }
  return leadIds.size;
}

export type SpaceSettingsTab = "general" | "members";
export type WorkspaceRosterRole = "LEAD" | "MEMBER";

export interface WorkspaceRosterEntry {
  readonly id: string;
  readonly displayName: string;
  readonly initials: string;
  readonly email: string;
  readonly role: WorkspaceRosterRole;
  readonly roleLabel: string;
}

type DetailTabsLabels = TranslationDictionary["featureWorkspaces"]["detailTabs"];

function capitalizeSegment(segment: string): string {
  if (!segment) return "";
  return segment.charAt(0).toUpperCase() + segment.slice(1).toLowerCase();
}

export function deriveMemberIdentity(rawId: string): {
  readonly displayName: string;
  readonly initials: string;
  readonly email: string;
} {
  const trimmed = rawId.trim();
  if (!trimmed) {
    return { displayName: "—", initials: "?", email: "—" };
  }
  const atIdx = trimmed.indexOf("@");
  if (atIdx > 0) {
    const localPart = trimmed.slice(0, atIdx);
    const words = localPart
      .split(/[._+-]+/)
      .map(capitalizeSegment)
      .filter(Boolean);
    const displayName = words.length > 0 ? words.join(" ") : trimmed;
    const initials =
      words.length >= 2
        ? `${words[0]![0]}${words[1]![0]}`.toUpperCase()
        : (words[0] ?? trimmed).slice(0, 2).toUpperCase();
    return { displayName, initials, email: trimmed };
  }
  const words = trimmed
    .split(/[\s._-]+/)
    .filter(Boolean);
  const initials =
    words.length >= 2
      ? `${words[0]![0]}${words[1]![0]}`.toUpperCase()
      : trimmed.slice(0, 2).toUpperCase();
  return { displayName: trimmed, initials, email: "—" };
}

export function buildWorkspaceRosterEntries(
  ownerTeam: ConfiguredOrgUnit | undefined,
  leadRoleLabel: string,
  memberRoleLabel: string,
): readonly WorkspaceRosterEntry[] {
  const leadIds = Array.from(
    new Set([
      ...(ownerTeam?.leadUserIds ?? []),
      ...(ownerTeam?.leadUserId ? [ownerTeam.leadUserId] : []),
    ]),
  );
  const memberIds = Array.from(
    new Set((ownerTeam?.memberUserIds ?? []).filter((id) => !leadIds.includes(id))),
  );
  return [
    ...leadIds.map((id) => ({
      id,
      ...deriveMemberIdentity(id),
      role: "LEAD" as const,
      roleLabel: leadRoleLabel,
    })),
    ...memberIds.map((id) => ({
      id,
      ...deriveMemberIdentity(id),
      role: "MEMBER" as const,
      roleLabel: memberRoleLabel,
    })),
  ];
}

export function filterWorkspaceRosterEntries(
  entries: readonly WorkspaceRosterEntry[],
  searchQuery: string,
): readonly WorkspaceRosterEntry[] {
  const q = searchQuery.trim().toLowerCase();
  if (!q) return entries;
  return entries.filter(
    (entry) =>
      entry.displayName.toLowerCase().includes(q) ||
      entry.email.toLowerCase().includes(q) ||
      entry.id.toLowerCase().includes(q) ||
      entry.roleLabel.toLowerCase().includes(q),
  );
}

export function formatWorkspaceMembersCount(
  count: number,
  labels: DetailTabsLabels,
): string {
  if (count === 0) return labels.membersFilteredCountZero;
  const template =
    count === 1
      ? labels.membersFilteredCountSingular
      : labels.membersFilteredCountPlural;
  return formatI18nTemplate(template, { count: String(count) });
}

export function WorkspaceMembersSearchToolbar({
  searchQuery,
  filteredCount,
  labels,
  onSearchChange,
}: {
  readonly searchQuery: string;
  readonly filteredCount: number;
  readonly labels: DetailTabsLabels;
  readonly onSearchChange: (next: string) => void;
}): React.ReactElement {
  return (
    <div
      data-testid="workspace-members-search-toolbar"
      className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
    >
      <div className="relative min-w-[220px] max-w-md flex-1">
        <span
          aria-hidden="true"
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
        >
          <OrciaIcon name="search" size={14} />
        </span>
        <input
          type="text"
          data-testid="workspace-members-search-input"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder={labels.membersSearchPlaceholder}
          aria-label={labels.membersSearchAriaLabel}
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
        />
        {searchQuery.length > 0 ? (
          <button
            type="button"
            data-testid="workspace-members-search-clear-btn"
            onClick={() => onSearchChange("")}
            title={labels.membersClearSearchAriaLabel}
            aria-label={labels.membersClearSearchAriaLabel}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
          >
            <OrciaIcon name="close" size={14} />
          </button>
        ) : null}
      </div>
      <span
        data-testid="workspace-members-count"
        className="shrink-0 text-xs tabular-nums text-[var(--color-muted-foreground)]"
      >
        {formatWorkspaceMembersCount(filteredCount, labels)}
      </span>
    </div>
  );
}

export function WorkspaceMembersRosterTable({
  totalCount,
  entries,
  labels,
}: {
  readonly totalCount: number;
  readonly entries: readonly WorkspaceRosterEntry[];
  readonly labels: DetailTabsLabels;
}): React.ReactElement {
  if (totalCount === 0) {
    return (
      <p
        data-testid="workspace-members-empty-hint"
        className="m-0 text-xs text-[var(--color-muted-foreground)]"
      >
        {labels.membersEmptyHint}
      </p>
    );
  }
  if (entries.length === 0) {
    return (
      <p
        data-testid="workspace-members-no-match-hint"
        className="m-0 py-6 text-center text-xs text-[var(--color-muted-foreground)]"
      >
        {labels.membersNoMatchHint}
      </p>
    );
  }
  return (
    <div className="overflow-x-auto">
      <table
        data-testid="workspace-members-roster-table"
        className="w-full border-collapse text-left"
      >
        <thead>
          <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
            <th className="px-4 py-3">{labels.membersColMember}</th>
            <th className="px-4 py-3">{labels.membersColEmail}</th>
            <th className="whitespace-nowrap px-4 py-3 text-right">{labels.membersColRole}</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--color-border)] text-xs">
          {entries.map((entry) => {
            const testId =
              entry.role === "LEAD"
                ? `workspace-member-lead-${entry.id}`
                : `workspace-member-item-${entry.id}`;
            return (
              <tr
                key={`${entry.role}-${entry.id}`}
                data-testid={testId}
                className="transition-colors hover:bg-[var(--color-surface-hover)]"
              >
                <td className="px-4 py-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <div
                      aria-hidden="true"
                      className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[var(--color-surface-muted)] text-[11px] font-semibold text-[var(--color-foreground)]"
                    >
                      {entry.initials}
                    </div>
                    <span className="truncate font-semibold text-[var(--color-foreground)]">
                      {entry.displayName}
                    </span>
                  </div>
                </td>
                <td className="px-4 py-3 text-[var(--color-muted-foreground)]">{entry.email}</td>
                <td className="whitespace-nowrap px-4 py-3 text-right">
                  <StatusBadge
                    label={entry.roleLabel}
                    tone={entry.role === "LEAD" ? "cobalt" : "neutral"}
                  />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
