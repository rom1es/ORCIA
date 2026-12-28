import type { ControlCenterWorkspaceGovItem, SpaceSectionKey } from "@orcia/ui";
import { clearProcessDeepLinkRunCache } from "../features/processes/processDeepLinkRunCache";
import { clearSpacePacksProbeCache } from "../features/spaces/spacePacksProbeCache";
import { ignoreBenignStorageError } from "../utils/benignBrowserError";

export const LAST_VISITED_WORKSPACE_SESSION_KEY = "orcia.shell.last_visited_workspace_id.v1";

const TRANSIENT_SPACE_KEYS = [
  "orcia.assistant.active_conversation_id.v1",
  "orcia.assistant_active_folder_id.v1",
  "orcia.assistant_prefill_prompt.v1",
] as const;

let memoryLastVisitedWorkspaceId: string | null = null;

export function isPersonalSpace(
  ws: Pick<ControlCenterWorkspaceGovItem, "visibilityMode" | "isPersonal">,
): boolean {
  return Boolean(ws.isPersonal || ws.visibilityMode === "PRIVATE_USER");
}

export function getLastVisitedWorkspaceId(): string | null {
  try {
    if (typeof window !== "undefined" && window.sessionStorage) {
      const stored = window.sessionStorage.getItem(LAST_VISITED_WORKSPACE_SESSION_KEY);
      if (stored && stored.trim()) {
        memoryLastVisitedWorkspaceId = stored.trim();
        return memoryLastVisitedWorkspaceId;
      }
    }
  } catch (err: unknown) {
    ignoreBenignStorageError("session_last_visited_space.read", err);
    return memoryLastVisitedWorkspaceId;
  }
  return memoryLastVisitedWorkspaceId;
}

export function setLastVisitedWorkspaceId(workspaceId: string | null | undefined): void {
  const clean = (workspaceId ?? "").trim();
  memoryLastVisitedWorkspaceId = clean || null;
  try {
    if (typeof window !== "undefined" && window.sessionStorage) {
      if (clean) {
        window.sessionStorage.setItem(LAST_VISITED_WORKSPACE_SESSION_KEY, clean);
      } else {
        window.sessionStorage.removeItem(LAST_VISITED_WORKSPACE_SESSION_KEY);
      }
    }
  } catch (err: unknown) {
    ignoreBenignStorageError("session_last_visited_space.write", err);
  }
}

export function clearLastVisitedWorkspaceId(): void {
  setLastVisitedWorkspaceId(null);
}

export function clearTransientSpaceState(): void {
  clearSpacePacksProbeCache();
  clearProcessDeepLinkRunCache();
  try {
    if (typeof window === "undefined") return;
    for (const key of TRANSIENT_SPACE_KEYS) {
      window.localStorage?.removeItem(key);
      window.sessionStorage?.removeItem(key);
    }
  } catch (err: unknown) {
    ignoreBenignStorageError("session_last_visited_space.clear", err);
  }
}

export function resolveShimTargetWorkspaceId(
  workspaces: readonly ControlCenterWorkspaceGovItem[],
  lastVisitedId: string | null = getLastVisitedWorkspaceId(),
): string | null {
  if (workspaces.length === 0) return null;
  if (lastVisitedId) {
    const matchedLast = workspaces.find(
      (ws) => ws.workspaceId === lastVisitedId || ws.slug === lastVisitedId,
    );
    if (matchedLast) return matchedLast.workspaceId;
  }
  const firstTeamSpace = workspaces.find((ws) => !isPersonalSpace(ws));
  if (firstTeamSpace) return firstTeamSpace.workspaceId;
  const personalSpace = workspaces.find((ws) => isPersonalSpace(ws));
  return personalSpace?.workspaceId ?? workspaces[0]?.workspaceId ?? null;
}

const VALID_SPACE_SECTIONS = new Set<SpaceSectionKey>([
  "assistant",
  "processes",
  "process-studio",
  "reviews",
  "deliverables",
  "sources",
  "agents",
  "glossary",
  "packs",
  "settings",
]);

export function parseSpaceRouteFromPathname(pathname: string | null | undefined): {
  readonly workspaceId: string;
  readonly section: SpaceSectionKey;
} | null {
  if (!pathname) return null;
  const match = pathname.match(/^\/spaces\/([^/?#]+)(?:\/([^/?#]+))?/);
  if (!match || !match[1]) return null;
  const workspaceId = decodeURIComponent(match[1]);
  const rawSection = (match[2] ?? "assistant").toLowerCase() as SpaceSectionKey;
  const section: SpaceSectionKey = VALID_SPACE_SECTIONS.has(rawSection)
    ? rawSection
    : "assistant";
  return { workspaceId, section };
}
