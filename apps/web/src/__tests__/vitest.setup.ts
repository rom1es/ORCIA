import { cleanup, configure, screen, within } from "@testing-library/react";
import { afterAll, afterEach, beforeAll, beforeEach, vi } from "vitest";
import { resetCachedAgentsAndSkillsForTest } from "../components/agentsAndSkillsBridgeStore";
import { clearPlatformSetupStorage } from "../components/platformSetupStorageHelpers";
import { clearLastVisitedWorkspaceId, clearTransientSpaceState } from "../components/sessionLastVisitedSpace";
import { clearSavedActiveScopeId } from "../components/useShellContainerState";
import { resetBackgroundAssistantStreamForTests } from "../features/inbox/assistantBackgroundStreamStore";
import { clearAssistantFoldersAndPrefsStorage } from "../features/inbox/assistantFoldersAndPrefsStore";
import { clearSavedAssistantConversationsStorage } from "../features/inbox/savedConversationsStore";
import { resetPersistedWorkflowsV2 } from "../features/processes/processStudioV2Storage";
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
import { resetVitestEpic31PackState } from "./setup/vitestPacksMockState";
import { resetVitestUserSettingsMockState } from "./vitestUserSettingsMockHandlers";

class VitestResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

function bindEnvironmentGlobals(): void {
  const isCi = process.env.CI === "true" || process.env.CI === "1";
  configure({ asyncUtilTimeout: isCi ? 5000 : 2000 });
  if (typeof globalThis.ResizeObserver === "undefined") {
    globalThis.ResizeObserver = VitestResizeObserverMock as unknown as typeof ResizeObserver;
  }
  (globalThis as Record<string, unknown>).__ORCIA_RESET_VITEST_BACKEND__ = resetVitestApiBackend;
  if (typeof window !== "undefined") {
    window.scrollTo = () => undefined;
  }
  if (typeof document !== "undefined" && document.body) {
    Object.assign(screen, within(document.body));
  }
}

bindEnvironmentGlobals();
globalThis.fetch = vitestFetchTransport as typeof fetch;

beforeAll(() => {
  bindEnvironmentGlobals();
  globalThis.fetch = vitestFetchTransport as typeof fetch;
  const g = globalThis as Record<string, unknown>;
  delete g.__ORCIA_TEST_KEEP_STREAM_PENDING__;
  delete g.__ORCIA_TEST_CITATION_MAP__;
  delete g.__ORCIA_TEST_EMIT_APPROVAL__;
  clearPlatformSetupStorage();
  resetVitestApiBackend();
  resetVitestUserSettingsMockState();
  resetVitestEpic31PackState();
  resetCachedAgentsAndSkillsForTest();
  resetBackgroundAssistantStreamForTests();
  resetPersistedWorkflowsV2();
  clearLastVisitedWorkspaceId();
  clearTransientSpaceState();
  clearSavedActiveScopeId();
  clearAssistantFoldersAndPrefsStorage();
  clearSavedAssistantConversationsStorage();
  if (typeof window !== "undefined") {
    try {
      window.localStorage?.clear();
      window.sessionStorage?.clear();
    } catch {
      // Ignore storage access errors in non-DOM tests
    }
    if (window.innerWidth !== 1024) {
      Object.defineProperty(window, "innerWidth", {
        configurable: true,
        writable: true,
        value: 1024,
      });
    }
    if (
      window.location.pathname !== "/" ||
      window.location.search !== "" ||
      window.location.hash !== ""
    ) {
      try {
        window.history.replaceState(null, "", "/");
      } catch {
        // Ignore history errors in non-DOM environments
      }
    }
  }
});

beforeEach(() => {
  bindEnvironmentGlobals();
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

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

afterAll(() => {
  cleanup();
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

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
