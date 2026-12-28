import {
  createOrciaApiClient,
  type TaskNotificationItemResponse,
} from "@orcia/api-client";
import { useCallback } from "react";
import { resolveWebApiBaseUrl, useAuthSessionStore } from "../stores/authSessionStore";

export interface UseShellNotificationClaimActionsParams {
  readonly locale: "fr" | "en";
  readonly activeScopeId: string;
  readonly inboxNotifications: readonly TaskNotificationItemResponse[];
  readonly fallbackWorkspaceId?: string;
  readonly onRefresh: () => void;
}

export function useShellNotificationClaimActions({
  locale,
  activeScopeId,
  inboxNotifications,
  fallbackWorkspaceId,
  onRefresh,
}: UseShellNotificationClaimActionsParams) {
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);

  const handleClaimNotification = useCallback(
    async (notificationId: string) => {
      if (readOnlyObserver) return;
      const target = inboxNotifications.find((item) => item.id === notificationId);
      const workspaceId =
        target?.workspace_id ||
        (activeScopeId && activeScopeId !== "scope-global" ? activeScopeId : "") ||
        fallbackWorkspaceId ||
        "";
      if (!workspaceId) return;
      try {
        const client = createOrciaApiClient({
          baseUrl: resolveWebApiBaseUrl(),
          locale,
        });
        await client.claimTaskNotification(notificationId, {
          workspace_id: workspaceId,
          ttl_seconds: 900,
          force: false,
        });
        onRefresh();
      } catch (err: unknown) {
        console.warn(
          "[orcia:shell.claimNotification]",
          err instanceof Error ? err.message : String(err),
        );
      }
    },
    [
      activeScopeId,
      fallbackWorkspaceId,
      inboxNotifications,
      locale,
      onRefresh,
      readOnlyObserver,
    ],
  );

  const handleReleaseNotification = useCallback(
    async (notificationId: string, force: boolean) => {
      if (readOnlyObserver) return;
      try {
        const client = createOrciaApiClient({
          baseUrl: resolveWebApiBaseUrl(),
          locale,
        });
        await client.releaseTaskNotificationClaim(notificationId, { force });
        onRefresh();
      } catch (err: unknown) {
        console.warn(
          "[orcia:shell.releaseNotification]",
          err instanceof Error ? err.message : String(err),
        );
      }
    },
    [locale, onRefresh, readOnlyObserver],
  );

  return {
    claimNotification: (notificationId: string) => {
      void handleClaimNotification(notificationId);
    },
    releaseNotification: (notificationId: string, force: boolean) => {
      void handleReleaseNotification(notificationId, force);
    },
  };
}
