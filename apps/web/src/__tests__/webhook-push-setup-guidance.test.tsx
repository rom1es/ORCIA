import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { WorkspaceDatasourceItemResponse } from "@orcia/api-client";
import { WorkspaceSourceAttachModal } from "../features/workspaces/sources/WorkspaceSourceAttachModal";
import { I18nProvider, type SupportedWebLocale } from "../i18n";
import { EPIC18_SOURCES_LABELS_EN } from "../i18n/locales/workspace_sources_labels_en";
import { EPIC18_SOURCES_LABELS_FR } from "../i18n/locales/workspace_sources_labels_fr";

function renderAttachModal(opts?: {
  locale?: SupportedWebLocale;
  editingDatasource?: WorkspaceDatasourceItemResponse | null;
}) {
  return render(
    <I18nProvider initialLocale={opts?.locale ?? "fr"}>
      <WorkspaceSourceAttachModal
        isOpen={true}
        editingDatasource={opts?.editingDatasource ?? null}
        connectors={[]}
        isWorkspaceLead={true}
        onClose={() => undefined}
        onSubmit={async () => undefined}
      />
    </I18nProvider>,
  );
}

describe("Story 3 — WEBHOOK_PUSH setup guidance inside WorkspaceSourceAttachModal", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("shows unsaved <datasource-id> placeholder and copyable URL only when WEBHOOK_PUSH is selected", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });

    renderAttachModal({ locale: "fr" });

    expect(screen.queryByTestId("modal-webhook-push-guidance")).toBeNull();

    fireEvent.change(screen.getByTestId("modal-source-sync-mode-select"), {
      target: { value: "WEBHOOK_PUSH" },
    });

    const guidance = await screen.findByTestId("modal-webhook-push-guidance");
    expect(guidance.textContent).toContain(EPIC18_SOURCES_LABELS_FR.modal.webhookGuidance.title);
    expect(screen.getByTestId("modal-webhook-endpoint-url").textContent).toContain(
      "/api/v1/webhooks/datasources/<datasource-id>",
    );
    expect(screen.getByTestId("modal-webhook-unsaved-hint").textContent).toBe(
      EPIC18_SOURCES_LABELS_FR.modal.webhookGuidance.unsavedPlaceholderHint,
    );
    expect(guidance.textContent).toContain("X-Hub-Signature-256");

    fireEvent.click(screen.getByTestId("modal-webhook-copy-url-btn"));
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId("modal-webhook-copy-url-btn").textContent).toBe(
        EPIC18_SOURCES_LABELS_FR.modal.webhookGuidance.copiedUrlBtn,
      );
    });

    fireEvent.change(screen.getByTestId("modal-source-sync-mode-select"), {
      target: { value: "POLLING_24H" },
    });
    expect(screen.queryByTestId("modal-webhook-push-guidance")).toBeNull();
  });

  it("renders concrete datasource endpoint URL in edit mode with EN copy and safe clipboard rejection", async () => {
    const writeText = vi.fn().mockRejectedValue(new Error("Clipboard blocked"));
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });

    const editingDatasource: WorkspaceDatasourceItemResponse = {
      id: "ds-webhook-42",
      workspace_id: "ws-1",
      alias: "core-repo",
      scheme: "https",
      uri: "https://github.com/org/core.git",
      connector_id: null,
      sync_identity_mode: "SERVICE_ACCOUNT",
      service_account_id: null,
      referent_user_id: null,
      source_nature: "SOURCE_CODE",
      sync_mode: "WEBHOOK_PUSH",
      target_scope: null,
      target_ref: "main",
      codegraph_enabled: true,
      codegraph_auth_mode: "SERVICE_ACCOUNT",
      codegraph_owner_user_id: null,
      codegraph_status: "READY",
      freshness_status: "SYNCED",
      last_sync_at_iso: null,
      created_at_iso: "2026-12-13T00:00:00Z",
    };

    renderAttachModal({ locale: "en", editingDatasource });

    const endpoint = screen.getByTestId("modal-webhook-endpoint-url").textContent ?? "";
    expect(endpoint).toContain("/api/v1/webhooks/datasources/ds-webhook-42");
    expect(screen.queryByTestId("modal-webhook-unsaved-hint")).toBeNull();
    expect(screen.getByTestId("modal-webhook-push-guidance").textContent).toContain(
      EPIC18_SOURCES_LABELS_EN.modal.webhookGuidance.title,
    );

    fireEvent.click(screen.getByTestId("modal-webhook-copy-url-btn"));
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith(endpoint);
    });
    expect(screen.getByTestId("modal-webhook-copy-url-btn").textContent).toBe(
      EPIC18_SOURCES_LABELS_EN.modal.webhookGuidance.copyUrlBtn,
    );

    Object.defineProperty(navigator, "clipboard", { configurable: true, value: undefined });
    fireEvent.click(screen.getByTestId("modal-webhook-copy-url-btn"));
    expect(screen.getByTestId("modal-webhook-copy-url-btn").textContent).toBe(
      EPIC18_SOURCES_LABELS_EN.modal.webhookGuidance.copyUrlBtn,
    );
  });
});
