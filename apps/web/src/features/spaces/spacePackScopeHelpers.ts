import type {
  UiManagedAgentItem,
  UiManagedSkillItem,
  UiWorkspacePackItem,
} from "@orcia/ui";

const CUSTOM_WORKFLOW_PACK_IDS = new Set([
  "",
  "custom",
  "workspace",
  "orcia-pack-custom",
]);

function normalizePackToken(raw: string | null | undefined): string {
  return (raw ?? "").trim().toLowerCase();
}

function addPackTokenAliases(tokens: Set<string>, raw: string | null | undefined): void {
  const normalized = normalizePackToken(raw);
  if (!normalized) return;
  tokens.add(normalized);
  if (normalized.startsWith("orcia-pack-")) {
    const stripped = normalized.slice("orcia-pack-".length);
    if (stripped) tokens.add(stripped);
  } else {
    tokens.add(`orcia-pack-${normalized}`);
  }
}

export function buildActiveSpacePackTokens(
  packs: readonly UiWorkspacePackItem[],
): Set<string> {
  const tokens = new Set<string>();
  for (const pack of packs) {
    if (!pack.isActive) continue;
    addPackTokenAliases(tokens, pack.packId);
    addPackTokenAliases(tokens, pack.slug);
    addPackTokenAliases(tokens, pack.bundleId);
  }
  return tokens;
}

export function isPackTokenActive(
  candidateTokens: readonly (string | null | undefined)[],
  activePackTokens: ReadonlySet<string>,
): boolean {
  for (const raw of candidateTokens) {
    const normalized = normalizePackToken(raw);
    if (!normalized) continue;
    if (activePackTokens.has(normalized)) return true;
    const stripped = normalized.startsWith("orcia-pack-")
      ? normalized.slice("orcia-pack-".length)
      : `orcia-pack-${normalized}`;
    if (activePackTokens.has(stripped)) return true;
  }
  return false;
}

export function isCustomSpaceLocalAgentOrSkill(item: {
  readonly visibilityScope?: string;
  readonly sourcePackKey?: string | null;
  readonly packSlug?: string | null;
  readonly resolutionTier?: string;
}): boolean {
  if (item.resolutionTier === "WORKSPACE_OVERRIDE") {
    return true;
  }
  return (
    item.visibilityScope !== "PACK" &&
    !normalizePackToken(item.sourcePackKey) &&
    !normalizePackToken(item.packSlug)
  );
}

export function filterAgentsByActiveSpacePacks(
  agents: readonly UiManagedAgentItem[],
  activePacks: readonly UiWorkspacePackItem[],
): UiManagedAgentItem[] {
  const activeTokens = buildActiveSpacePackTokens(activePacks);
  return agents.filter((agent) => {
    if (isCustomSpaceLocalAgentOrSkill(agent)) {
      return true;
    }
    return isPackTokenActive([agent.sourcePackKey, agent.packSlug], activeTokens);
  });
}

export function filterSkillsByActiveSpacePacks(
  skills: readonly UiManagedSkillItem[],
  activePacks: readonly UiWorkspacePackItem[],
): UiManagedSkillItem[] {
  const activeTokens = buildActiveSpacePackTokens(activePacks);
  return skills.filter((skill) => {
    if (isCustomSpaceLocalAgentOrSkill(skill)) {
      return true;
    }
    return isPackTokenActive([skill.sourcePackKey, skill.packSlug], activeTokens);
  });
}

export function isCustomSpaceLocalWorkflowPackId(
  packId: string | null | undefined,
): boolean {
  return CUSTOM_WORKFLOW_PACK_IDS.has(normalizePackToken(packId));
}

export function filterWorkflowsByActiveSpacePacks<
  T extends { readonly pack_id?: string | null },
>(
  workflows: readonly T[],
  activePacks: readonly UiWorkspacePackItem[],
): T[] {
  const activeTokens = buildActiveSpacePackTokens(activePacks);
  return workflows.filter((wf) => {
    if (isCustomSpaceLocalWorkflowPackId(wf.pack_id)) {
      return true;
    }
    return isPackTokenActive([wf.pack_id], activeTokens);
  });
}

export function filterVsmsByActiveSpacePacks<
  T extends { readonly pack_id?: string | null },
>(
  vsms: readonly T[],
  activePacks: readonly UiWorkspacePackItem[],
): T[] {
  const activeTokens = buildActiveSpacePackTokens(activePacks);
  return vsms.filter((vsm) => isPackTokenActive([vsm.pack_id], activeTokens));
}

export function buildProcessRouteWithWorkspace(
  basePath: string,
  workspaceId?: string | null,
): string {
  const cleanedWs = (workspaceId ?? "").trim();
  if (!cleanedWs || cleanedWs === "scope-global") {
    return basePath;
  }
  const sep = basePath.includes("?") ? "&" : "?";
  return `${basePath}${sep}workspaceId=${encodeURIComponent(cleanedWs)}`;
}
