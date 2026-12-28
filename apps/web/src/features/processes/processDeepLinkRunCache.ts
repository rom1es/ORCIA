import type { WorkflowV2RunResponse } from "@orcia/api-client";

type CachedRunState = WorkflowV2RunResponse["run"];

const deepLinkRunCache = new Map<string, CachedRunState>();

export function setProcessDeepLinkRunCache(
  runId: string,
  run: CachedRunState,
): void {
  const key = runId.trim();
  if (!key) return;
  deepLinkRunCache.set(key, run);
}

export function getProcessDeepLinkRunCache(
  runId: string,
): CachedRunState | undefined {
  const key = runId.trim();
  return key ? deepLinkRunCache.get(key) : undefined;
}

export function clearProcessDeepLinkRunCache(): void {
  deepLinkRunCache.clear();
}
