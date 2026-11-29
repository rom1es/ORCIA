import type { UiWorkspacePackItem } from "@orcia/ui";

const probeCache = new Map<string, readonly UiWorkspacePackItem[]>();
const listeners = new Set<() => void>();

function notifyListeners(): void {
  for (const listener of listeners) {
    listener();
  }
}

export function getSpacePacksProbeCache(
  workspaceId: string,
): readonly UiWorkspacePackItem[] | undefined {
  const key = workspaceId.trim();
  return key ? probeCache.get(key) : undefined;
}

export function setSpacePacksProbeCache(
  workspaceId: string,
  packs: readonly UiWorkspacePackItem[],
): void {
  const key = workspaceId.trim();
  if (!key) return;
  probeCache.set(key, packs);
  notifyListeners();
}

export function invalidateSpacePacksProbeCache(workspaceId?: string): void {
  if (workspaceId && workspaceId.trim()) {
    probeCache.delete(workspaceId.trim());
  } else {
    probeCache.clear();
  }
  notifyListeners();
}

export function clearSpacePacksProbeCache(): void {
  if (probeCache.size === 0) return;
  probeCache.clear();
  notifyListeners();
}

export function subscribeSpacePacksProbeCache(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
