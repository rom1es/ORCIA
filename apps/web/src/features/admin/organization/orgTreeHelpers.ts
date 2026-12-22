import type { ControlCenterWorkspaceGovItem, KnownUserOption } from "@orcia/ui";
import type { ConfiguredOrgUnit } from "../../../components/platformSetupStorageHelpers";
import {
  formatI18nTemplate,
  resolveDictionaryForFlag,
  resolveLocaleForFlag,
} from "../../../i18n";
import { formatCountNoun } from "../../../stores/authSessionStore";

export interface OrgTreeRowItem {
  readonly unit: ConfiguredOrgUnit;
  readonly depth: number;
  readonly isSubBu: boolean;
  readonly parentNode: ConfiguredOrgUnit | undefined;
  readonly childrenCount: number;
  readonly attachedTeamsCount: number;
  readonly attachedWorkspacesCount: number;
  readonly childUnits: readonly { readonly id: string; readonly slug: string; readonly name: string }[];
  readonly attachedWorkspaces: readonly { readonly id: string; readonly slug: string; readonly name: string }[];
}

export function buildIndentedOrgTree(
  orgUnits: readonly ConfiguredOrgUnit[],
  workspaces: readonly ControlCenterWorkspaceGovItem[] = [],
): readonly OrgTreeRowItem[] {
  const byId = new Map<string, ConfiguredOrgUnit>();
  for (const unit of orgUnits) {
    byId.set(unit.id, unit);
  }

  const childrenByParent = new Map<string, ConfiguredOrgUnit[]>();
  for (const unit of orgUnits) {
    const rawParent = unit.parentId;
    const effectiveParent =
      rawParent && rawParent !== "scope-global" && byId.has(rawParent)
        ? rawParent
        : "scope-global";
    const list = childrenByParent.get(effectiveParent) ?? [];
    list.push(unit);
    childrenByParent.set(effectiveParent, list);
  }

  for (const siblings of childrenByParent.values()) {
    siblings.sort((a, b) => {
      const rankA = a.level === "BU" ? 0 : 1;
      const rankB = b.level === "BU" ? 0 : 1;
      return rankA - rankB;
    });
  }

  const wsCountByOwner = new Map<string, number>();
  for (const ws of workspaces) {
    if (ws.ownerOrgUnitId) {
      wsCountByOwner.set(ws.ownerOrgUnitId, (wsCountByOwner.get(ws.ownerOrgUnitId) ?? 0) + 1);
    }
  }

  const rows: OrgTreeRowItem[] = [];
  const visited = new Set<string>();

  const visit = (parentKey: string, depth: number) => {
    const children = childrenByParent.get(parentKey) ?? [];
    for (const unit of children) {
      if (visited.has(unit.id)) {
        continue;
      }
      visited.add(unit.id);
      const parentNode =
        unit.parentId && unit.parentId !== "scope-global"
          ? byId.get(unit.parentId)
          : undefined;
      const directChildren = childrenByParent.get(unit.id) ?? [];
      const childUnits = directChildren.map((c) => ({ id: c.id, slug: c.slug, name: c.name }));
      const attachedTeamsCount = directChildren.filter((c) => c.level === "TEAM").length;
      const localWsCount = wsCountByOwner.get(unit.id) ?? 0;
      const fallbackWorkspaces = workspaces
        .filter((w) => w.ownerOrgUnitId === unit.id)
        .map((w) => {
          const wsAny = w as unknown as Record<string, unknown>;
          return {
            id: w.workspaceId,
            slug: String(wsAny.slug || w.workspaceId),
            name: w.name,
          };
        });
      const rowAttachedWs =
        unit.attachedWorkspaces && unit.attachedWorkspaces.length > 0
          ? unit.attachedWorkspaces
          : fallbackWorkspaces;
      const attachedWorkspacesCount = Math.max(
        unit.attachedWorkspacesCount ?? 0,
        localWsCount,
        rowAttachedWs.length,
      );
      rows.push({
        unit,
        depth,
        isSubBu: unit.level === "BU" && parentNode?.level === "BU",
        parentNode,
        childrenCount: directChildren.length,
        attachedTeamsCount,
        attachedWorkspacesCount,
        childUnits,
        attachedWorkspaces: rowAttachedWs,
      });
      visit(unit.id, depth + 1);
    }
  };

  visit("scope-global", 0);

  for (const unit of orgUnits) {
    if (!visited.has(unit.id)) {
      const directChildren = childrenByParent.get(unit.id) ?? [];
      const childUnits = directChildren.map((c) => ({ id: c.id, slug: c.slug, name: c.name }));
      const localWsCount = wsCountByOwner.get(unit.id) ?? 0;
      const fallbackWorkspaces = workspaces
        .filter((w) => w.ownerOrgUnitId === unit.id)
        .map((w) => {
          const wsAny = w as unknown as Record<string, unknown>;
          return {
            id: w.workspaceId,
            slug: String(wsAny.slug || w.workspaceId),
            name: w.name,
          };
        });
      const rowAttachedWs =
        unit.attachedWorkspaces && unit.attachedWorkspaces.length > 0
          ? unit.attachedWorkspaces
          : fallbackWorkspaces;
      rows.push({
        unit,
        depth: 0,
        isSubBu: false,
        parentNode: undefined,
        childrenCount: directChildren.length,
        attachedTeamsCount: directChildren.filter((c) => c.level === "TEAM").length,
        attachedWorkspacesCount: Math.max(
          unit.attachedWorkspacesCount ?? 0,
          localWsCount,
          rowAttachedWs.length,
        ),
        childUnits,
        attachedWorkspaces: rowAttachedWs,
      });
    }
  }

  return rows;
}

export function getDescendantOrgUnitIds(
  orgUnits: readonly ConfiguredOrgUnit[],
  targetId: string,
): ReadonlySet<string> {
  const excluded = new Set<string>([targetId]);
  let changed = true;
  while (changed) {
    changed = false;
    for (const unit of orgUnits) {
      if (!excluded.has(unit.id) && excluded.has(unit.parentId)) {
        excluded.add(unit.id);
        changed = true;
      }
    }
  }
  return excluded;
}

export function getEligibleParentBuUnits(
  orgUnits: readonly ConfiguredOrgUnit[],
  editingUnitId?: string,
): readonly ConfiguredOrgUnit[] {
  const excluded = editingUnitId
    ? getDescendantOrgUnitIds(orgUnits, editingUnitId)
    : new Set<string>();
  return orgUnits.filter((u) => u.level === "BU" && !excluded.has(u.id));
}

export function resolveReadOnlyAncestorUnitIds(
  orgUnits: readonly ConfiguredOrgUnit[],
  capabilitiesById: Readonly<Record<string, { readonly canEdit: boolean; readonly canManageMembers?: boolean; readonly canCreateChild?: boolean }>>,
): ReadonlySet<string> {
  const byId = new Map(orgUnits.map((u) => [u.id, u]));
  const ancestors = new Set<string>();
  for (const unit of orgUnits) {
    const cap = capabilitiesById[unit.id];
    if (!cap || (!cap.canEdit && !cap.canManageMembers && !cap.canCreateChild)) {
      continue;
    }
    let currentParentId = unit.parentId;
    let guard = 0;
    while (currentParentId && currentParentId !== "scope-global" && guard < orgUnits.length) {
      const parent = byId.get(currentParentId);
      if (!parent) break;
      const parentCap = capabilitiesById[parent.id];
      if (!parentCap || !parentCap.canEdit) {
        ancestors.add(parent.id);
      }
      currentParentId = parent.parentId;
      guard += 1;
    }
  }
  return ancestors;
}

function findKnownUserDisplayName(knownUsers: readonly KnownUserOption[], userId: string): KnownUserOption | undefined {
  const lower = userId.toLowerCase();
  return knownUsers.find(
    (u) => u.principalId.toLowerCase() === lower || (u.email && u.email.toLowerCase() === lower),
  );
}

export function formatOrgUnitLeadBadgeLabel(params: {
  readonly unit: ConfiguredOrgUnit;
  readonly knownUsers: readonly KnownUserOption[];
  readonly leadPrefix: string;
  readonly leadsPluralPrefix: string;
}): string | null {
  const { unit, knownUsers, leadPrefix, leadsPluralPrefix } = params;
  const effectiveLeads =
    Array.isArray(unit.leadUserIds) && unit.leadUserIds.length > 0
      ? unit.leadUserIds
      : unit.leadUserId
        ? [unit.leadUserId]
        : [];
  if (effectiveLeads.length === 0) return null;
  if (effectiveLeads.length === 1) {
    const leadId = effectiveLeads[0]!;
    const leadUser = findKnownUserDisplayName(knownUsers, leadId);
    return leadUser && leadUser.displayName && leadUser.displayName !== leadId
      ? `${leadPrefix} ${leadUser.displayName} (${leadId})`
      : `${leadPrefix} ${leadId}`;
  }
  const leadNames = effectiveLeads.map((lid) => findKnownUserDisplayName(knownUsers, lid)?.displayName || lid);
  return `${leadsPluralPrefix} ${leadNames.join(", ")}`;
}

export function formatOrgUnitOntologyLeadBadgeLabel(params: {
  readonly unit: ConfiguredOrgUnit;
  readonly knownUsers: readonly KnownUserOption[];
  readonly singularPrefix: string;
  readonly pluralPrefix: string;
}): string | null {
  const { unit, knownUsers, singularPrefix, pluralPrefix } = params;
  const ontoLeads = unit.level === "BU" && Array.isArray(unit.ontologyLeadUserIds) ? unit.ontologyLeadUserIds : [];
  if (ontoLeads.length === 0) return null;
  const names = ontoLeads.map((lid) => findKnownUserDisplayName(knownUsers, lid)?.displayName || lid);
  return `${ontoLeads.length === 1 ? singularPrefix : pluralPrefix} ${names.join(", ")}`;
}

export function buildNonEmptyDeleteSummary(params: {
  readonly unitName: string;
  readonly childrenCount: number;
  readonly attachedWorkspacesCount: number;
  readonly isFr: boolean;
}): string {
  const { unitName, childrenCount, attachedWorkspacesCount, isFr } = params;
  const resolvedLocale = resolveLocaleForFlag(isFr);
  const orgCopy = resolveDictionaryForFlag(isFr, resolvedLocale).featureAdminCatalogSettings.orgTree;
  const parts: string[] = [];
  if (childrenCount > 0) {
    parts.push(
      formatCountNoun(
        childrenCount,
        orgCopy.subUnitSingular,
        orgCopy.subUnitPlural,
        resolvedLocale,
      ),
    );
  }
  if (attachedWorkspacesCount > 0) {
    parts.push(
      formatCountNoun(
        attachedWorkspacesCount,
        orgCopy.workspaceSingular,
        orgCopy.workspacePlural,
        resolvedLocale,
      ),
    );
  }
  const summary = parts.join(orgCopy.joinAnd);
  return formatI18nTemplate(orgCopy.deleteRefusedTemplate, {
    unitName,
    summary,
  });
}

function collectUnitLeadSearchTokens(
  unit: ConfiguredOrgUnit,
  knownUsers: readonly KnownUserOption[],
): readonly string[] {
  const ids = new Set<string>();
  if (unit.leadUserId) ids.add(unit.leadUserId);
  for (const id of unit.leadUserIds ?? []) {
    if (id) ids.add(id);
  }
  for (const id of unit.ontologyLeadUserIds ?? []) {
    if (id) ids.add(id);
  }
  const tokens: string[] = [];
  for (const id of ids) {
    tokens.push(id.toLowerCase());
    const user = findKnownUserDisplayName(knownUsers, id);
    if (user?.displayName) tokens.push(user.displayName.toLowerCase());
    if (user?.email) tokens.push(user.email.toLowerCase());
  }
  return tokens;
}

export function filterIndentedOrgTree(params: {
  readonly rows: readonly OrgTreeRowItem[];
  readonly query: string;
  readonly knownUsers?: readonly KnownUserOption[];
  readonly kindLabels: {
    readonly rootBu: string;
    readonly subBu: string;
    readonly team: string;
  };
}): readonly OrgTreeRowItem[] {
  const { rows, query, knownUsers = [], kindLabels } = params;
  const q = query.trim().toLowerCase();
  if (!q) return rows;

  const byId = new Map<string, ConfiguredOrgUnit>(rows.map((r) => [r.unit.id, r.unit]));
  const visibleIds = new Set<string>();

  for (const row of rows) {
    const { unit, isSubBu } = row;
    const kindLabel =
      unit.level === "TEAM" ? kindLabels.team : isSubBu ? kindLabels.subBu : kindLabels.rootBu;
    const matches =
      unit.name.toLowerCase().includes(q) ||
      unit.slug.toLowerCase().includes(q) ||
      kindLabel.toLowerCase().includes(q) ||
      collectUnitLeadSearchTokens(unit, knownUsers).some((t) => t.includes(q));
    if (matches) {
      let cursor: ConfiguredOrgUnit | undefined = unit;
      let guard = 0;
      while (cursor && guard <= rows.length) {
        visibleIds.add(cursor.id);
        const parentId: string = cursor.parentId;
        cursor = parentId && parentId !== "scope-global" ? byId.get(parentId) : undefined;
        guard += 1;
      }
    }
  }

  return rows.filter((row) => visibleIds.has(row.unit.id));
}
