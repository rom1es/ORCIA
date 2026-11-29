import { beforeEach } from "vitest";
import { clearLastVisitedWorkspaceId, clearTransientSpaceState } from "../components/sessionLastVisitedSpace";
import {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestInboxNotifications,
  seedVitestPermissionBrokerTickets,
  seedVitestPlatformSetupState,
  setVitestMockRefreshFails,
  setVitestMockReindexStatus,
  setVitestPublicAuthMode,
  type RecordedVitestApiCall,
} from "./setup/mockBackendState";
import { vitestFetchTransport } from "./setup/transportAndOpenApiValidator";

class VitestResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

if (typeof globalThis.ResizeObserver === "undefined") {
  globalThis.ResizeObserver = VitestResizeObserverMock as unknown as typeof ResizeObserver;
}

(globalThis as Record<string, unknown>).__ORCIA_RESET_VITEST_BACKEND__ = resetVitestApiBackend;

if (typeof window !== "undefined") {
  window.scrollTo = () => undefined;
}

beforeEach(() => {
  resetVitestApiBackend();
  clearLastVisitedWorkspaceId();
  clearTransientSpaceState();
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage?.clear();
    } catch {
      // Ignore storage access errors in non-DOM tests
    }
  }
});

globalThis.fetch = vitestFetchTransport as typeof fetch;

export {
  getRecordedVitestApiCalls,
  resetVitestApiBackend,
  seedVitestInboxNotifications,
  seedVitestPermissionBrokerTickets,
  seedVitestPlatformSetupState,
  setVitestMockRefreshFails,
  setVitestMockReindexStatus,
  setVitestPublicAuthMode,
  vitestFetchTransport,
  type RecordedVitestApiCall,
};
