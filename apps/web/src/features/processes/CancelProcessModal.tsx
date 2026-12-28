import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaDialog,
  OrciaInput,
  StatusBadge,
} from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { useI18n } from "../../i18n";
import type { HubRunSummaryItem } from "./useProcessesHubData";

export interface CancelProcessModalProps {
  readonly run: HubRunSummaryItem | null;
  readonly isSubmitting?: boolean;
  readonly onClose: () => void;
  readonly onConfirmCancel: (
    runId: string,
    confirmationToken: "ANNULER" | "CANCEL",
    reason?: string,
  ) => void | Promise<boolean>;
}

export function CancelProcessModal({
  run,
  isSubmitting = false,
  onClose,
  onConfirmCancel,
}: CancelProcessModalProps): React.ReactElement {
  const { dictionary } = useI18n();
  const c = dictionary.processStudioUi.hub.s54;
  const [confirmInput, setConfirmInput] = useState("");
  const [reason, setReason] = useState("");

  useEffect(() => {
    if (!run) {
      setConfirmInput("");
      setReason("");
    }
  }, [run]);

  const isValid = confirmInput.trim() === c.cancelToken;
  const runLabel = run?.instance_title || run?.workflow_title || run?.run_id || "";

  const handleClose = () => {
    setConfirmInput("");
    setReason("");
    onClose();
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!run || !isValid || isSubmitting) return;
    const result = await onConfirmCancel(run.run_id, c.cancelToken, reason.trim() || undefined);
    if (result !== false) {
      handleClose();
    }
  };

  return (
    <OrciaDialog
      open={run !== null}
      onOpenChange={(open) => {
        if (!open) handleClose();
      }}
      title={c.cancelTitle}
      description={c.cancelDescription}
      closeLabel={c.close}
      testId="orcia-cancel-process-dialog"
      headerExtra={
        run?.workflow_version ? (
          <StatusBadge label={`v${run.workflow_version.replace(/^v/i, "")}`} tone="cyan" monospace />
        ) : undefined
      }
    >
      {run ? (
        <form
          autoComplete="off"
          data-lpignore="true"
          data-form-type="other"
          onSubmit={(e) => void handleSubmit(e)}
          className="mt-2 flex flex-col gap-4"
        >
          <OrciaAlertBanner tone="crimson" title={c.cancelAlertTitle}>
            {c.cancelAlertBodyPrefix} <strong>« {runLabel} »</strong>
            {c.cancelAlertBodySuffix}
          </OrciaAlertBanner>

          <div className="space-y-1.5">
            <label
              htmlFor="cancel-process-confirm-input"
              className="block text-xs font-medium text-[var(--color-foreground)]"
            >
              {c.cancelConfirmLabelPrefix}{" "}
              <code className="rounded bg-[var(--color-stale-bg)] px-1.5 py-0.5 font-mono font-semibold text-[var(--color-stale-crimson)]">
                {c.cancelToken}
              </code>{" "}
              {c.cancelConfirmLabelSuffix}
            </label>
            <OrciaInput
              id="cancel-process-confirm-input"
              testId="cancel-process-confirm-input"
              value={confirmInput}
              onChange={(e) => setConfirmInput(e.target.value)}
              placeholder={c.cancelConfirmPlaceholder}
              autoComplete="off"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="cancel-process-reason-input"
              className="block text-xs font-medium text-[var(--color-muted-foreground)]"
            >
              {c.cancelReasonLabel}
            </label>
            <OrciaInput
              id="cancel-process-reason-input"
              testId="cancel-process-reason-input"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder={c.cancelReasonPlaceholder}
              maxLength={500}
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-[var(--color-border)] pt-3">
            <OrciaButton type="button" variant="secondary" onClick={handleClose}>
              {c.cancelKeepBtn}
            </OrciaButton>
            <OrciaButton
              type="submit"
              variant="danger"
              testId="cancel-process-submit-btn"
              disabled={!isValid || isSubmitting}
            >
              {c.cancelSubmitBtn}
            </OrciaButton>
          </div>
        </form>
      ) : null}
    </OrciaDialog>
  );
}
