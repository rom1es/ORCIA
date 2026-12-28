import {
  createOrciaApiClient,
  type AutonomousRunSupervisionItemSchema,
  type TaskNotificationItemResponse,
} from "@orcia/api-client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useWorkspaceEventsSse } from "./useWorkspaceEventsSse";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function isValidWorkspaceUuid(id: string): boolean {
  return UUID_RE.test(id);
}

export function useShellAutonomousSupervision({
  isAuthenticated,
  isHydrated = true,
  selectedScope,
  workspaces,
  currentUserEmail,
}: {
  isAuthenticated: boolean;
  isHydrated?: boolean;
  selectedScope: { id: string; level: string };
  workspaces: readonly { workspaceId: string; slug?: string; ownerUserId?: string }[];
  currentUserEmail?: string | null;
}) {
  const scopeWs = selectedScope.id.trim();
  const activeWsUuid = useMemo(() => {
    if (!isAuthenticated || !isHydrated || !scopeWs) return null;
    const callerEmail = currentUserEmail?.trim().toLowerCase() ?? "";
    const matched = workspaces.find(
      (w) =>
        (w.workspaceId === scopeWs || w.slug === scopeWs) &&
        (!w.ownerUserId || !callerEmail || w.ownerUserId.toLowerCase() === callerEmail),
    );
    return matched && isValidWorkspaceUuid(matched.workspaceId) ? matched.workspaceId : null;
  }, [isAuthenticated, isHydrated, scopeWs, workspaces, currentUserEmail]);

  const { lastClaimEvent } = useWorkspaceEventsSse(
    isAuthenticated && isHydrated ? (activeWsUuid ?? undefined) : undefined,
  );
  const [autonomousRuns, setAutonomousRuns] = useState<AutonomousRunSupervisionItemSchema[]>([]);
  const [inboxNotifications, setInboxNotifications] = useState<TaskNotificationItemResponse[]>([]);
  const [refreshRevision, setRefreshRevision] = useState(0);
  const shellApiClient = useMemo(() => createOrciaApiClient({ baseUrl: "" }), []);

  const refreshNotifications = useCallback(() => {
    setRefreshRevision((rev) => rev + 1);
  }, []);

  useEffect(() => {
    if (!isAuthenticated || !isHydrated || (scopeWs.length > 0 && !activeWsUuid)) {
      setAutonomousRuns([]);
      setInboxNotifications([]);
      return;
    }
    let cancelled = false;
    void (async () => {
      try {
        const autoPromise = activeWsUuid
          ? shellApiClient.listWorkspaceAutonomousRuns(activeWsUuid)
          : shellApiClient.listAutonomousRuns();
        const inboxPromise = activeWsUuid
          ? shellApiClient.listInboxNotifications({ workspaceId: activeWsUuid })
          : Promise.resolve({ items: [] as TaskNotificationItemResponse[] });
        const [autoRes, inboxRes] = await Promise.all([autoPromise, inboxPromise]);
        if (!cancelled) {
          setAutonomousRuns(Array.isArray(autoRes?.runs) ? autoRes.runs : []);
          setInboxNotifications(Array.isArray(inboxRes?.items) ? inboxRes.items : []);
        }
      } catch (err: unknown) {
        console.warn(
          "[orcia:shell.autonomousSupervision]",
          err instanceof Error ? err.message : String(err),
        );
        if (!cancelled) {
          setAutonomousRuns([]);
          setInboxNotifications([]);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [
    activeWsUuid,
    isAuthenticated,
    isHydrated,
    lastClaimEvent?.eventId,
    refreshRevision,
    scopeWs,
    shellApiClient,
  ]);

  return { lastClaimEvent, autonomousRuns, inboxNotifications, refreshNotifications };
}
