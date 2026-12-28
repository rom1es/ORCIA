import type { ProcessLaunchMetadataSpec, ProcessLaunchMilestoneSpec } from "@orcia/api-client";
import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaDialog,
  OrciaIcon,
  OrciaInput,
  OrciaSelect,
  OrciaTextarea,
  StatusBadge,
} from "@orcia/ui";
import React, { useEffect, useMemo, useState } from "react";
import { useI18n } from "../../i18n";
import type { WorkflowDefinitionV2Item } from "./processStudioV2Data";

interface MilestoneDraftRow {
  readonly rowId: string;
  readonly nodeId: string;
  readonly dueDate: string;
}

export interface LaunchProcessModalProps {
  readonly workflow: WorkflowDefinitionV2Item | null;
  readonly isSubmitting?: boolean;
  readonly onClose: () => void;
  readonly onConfirmLaunch: (
    workflowId: string,
    metadata: ProcessLaunchMetadataSpec,
  ) => void | Promise<boolean | void>;
}

function defaultEndDateIso(): string {
  const date = new Date();
  date.setDate(date.getDate() + 7);
  return date.toISOString().slice(0, 10);
}

function isValidHttpUrl(raw: string): boolean {
  const cleaned = raw.trim();
  if (!cleaned) return true;
  if (!/^https?:\/\/[^/\s?#]+/i.test(cleaned)) return false;
  if (typeof URL.canParse === "function") return URL.canParse(cleaned);
  return true;
}

export function LaunchProcessModal({
  workflow,
  isSubmitting = false,
  onClose,
  onConfirmLaunch,
}: LaunchProcessModalProps): React.ReactElement {
  const { dictionary } = useI18n();
  const c = dictionary.processStudioUi.hub.s54;
  const [instanceTitle, setInstanceTitle] = useState("");
  const [context, setContext] = useState("");
  const [ticketUrl, setTicketUrl] = useState("");
  const [documentationUrl, setDocumentationUrl] = useState("");
  const [targetEndDate, setTargetEndDate] = useState("");
  const [milestones, setMilestones] = useState<MilestoneDraftRow[]>([]);
  const [touchedDate, setTouchedDate] = useState(false);

  const availableSteps = useMemo(() => {
    if (!workflow) return [];
    const active = workflow.sub_steps.filter((s) => s.enabled);
    if (active.length > 0) {
      return active.map((s, idx) => ({ id: s.id, title: s.name, label: `${idx + 1}. ${s.name}` }));
    }
    return [{ id: workflow.id, title: workflow.title, label: `1. ${workflow.title}` }];
  }, [workflow]);

  useEffect(() => {
    if (workflow) {
      setInstanceTitle("");
      setContext("");
      setTicketUrl("");
      setDocumentationUrl("");
      setTargetEndDate(defaultEndDateIso());
      setMilestones([]);
      setTouchedDate(false);
    }
  }, [workflow]);

  const isEndDateValid = targetEndDate.trim().length > 0;
  const hasInvalidUrl = !isValidHttpUrl(ticketUrl) || !isValidHttpUrl(documentationUrl);
  const hasMilestoneAfterEndDate = useMemo(() => {
    if (!isEndDateValid) return false;
    return milestones.some((m) => m.dueDate.trim().length > 0 && m.dueDate > targetEndDate);
  }, [isEndDateValid, milestones, targetEndDate]);

  const canSubmit = isEndDateValid && !hasInvalidUrl && !hasMilestoneAfterEndDate && !isSubmitting;

  const handleAddMilestone = () => {
    const used = new Set(milestones.map((m) => m.nodeId));
    const nextStep = availableSteps.find((s) => !used.has(s.id)) ?? availableSteps[0];
    if (!nextStep) return;
    setMilestones((prev) => [
      ...prev,
      {
        rowId: `ms-${Date.now()}-${prev.length}`,
        nodeId: nextStep.id,
        dueDate: targetEndDate || defaultEndDateIso(),
      },
    ]);
  };

  const handleUpdateMilestone = (rowId: string, patch: Partial<Pick<MilestoneDraftRow, "nodeId" | "dueDate">>) => {
    setMilestones((prev) => prev.map((m) => (m.rowId === rowId ? { ...m, ...patch } : m)));
  };

  const handleRemoveMilestone = (rowId: string) => {
    setMilestones((prev) => prev.filter((m) => m.rowId !== rowId));
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setTouchedDate(true);
    if (!workflow || !canSubmit) return;
    const stepMap = new Map(availableSteps.map((s) => [s.id, s.title]));
    const stepMilestones: ProcessLaunchMilestoneSpec[] = milestones
      .filter((m) => m.nodeId && m.dueDate.trim().length > 0)
      .map((m) => ({
        node_id: m.nodeId,
        step_title: stepMap.get(m.nodeId) ?? c.defaultStepLabel,
        due_date: m.dueDate.trim(),
      }));
    const result = await onConfirmLaunch(workflow.id, {
      instance_title: instanceTitle.trim() || null,
      context: context.trim(),
      ticket_url: ticketUrl.trim() || null,
      documentation_url: documentationUrl.trim() || null,
      target_end_date: targetEndDate.trim(),
      step_milestones: stepMilestones,
    });
    if (result !== false) {
      onClose();
    }
  };

  return (
    <OrciaDialog
      open={workflow !== null}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={workflow ? `${c.launchTitlePrefix} « ${workflow.title} »` : c.launchTitlePrefix}
      description={c.launchDescription}
      closeLabel={c.close}
      testId="orcia-launch-process-dialog"
      headerExtra={
        workflow ? (
          <StatusBadge label={`v${workflow.version.replace(/^v/i, "")}`} tone="cyan" monospace />
        ) : undefined
      }
    >
      {workflow ? (
        <form
          autoComplete="off"
          data-lpignore="true"
          data-form-type="other"
          onSubmit={(e) => void handleSubmit(e)}
          className="mt-2 flex flex-col gap-3"
        >
          <div className="space-y-1">
            <label htmlFor="launch-instance-title" className="text-xs font-medium text-[var(--color-foreground)]">
              {c.instanceTitleLabel}
            </label>
            <OrciaInput
              id="launch-instance-title"
              testId="launch-instance-title-input"
              value={instanceTitle}
              onChange={(e) => setInstanceTitle(e.target.value)}
              placeholder={c.instanceTitlePlaceholder}
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="launch-context" className="text-xs font-medium text-[var(--color-foreground)]">
              {c.contextLabel}
            </label>
            <OrciaTextarea
              id="launch-context"
              testId="launch-context-input"
              value={context}
              onChange={(e) => setContext(e.target.value)}
              placeholder={c.contextPlaceholder}
              rows={2}
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor="launch-ticket-url" className="text-xs font-medium text-[var(--color-foreground)]">
                {c.ticketUrlLabel}
              </label>
              <OrciaInput
                id="launch-ticket-url"
                testId="launch-ticket-url-input"
                type="url"
                value={ticketUrl}
                onChange={(e) => setTicketUrl(e.target.value)}
                placeholder="https://..."
              />
            </div>
            <div className="space-y-1">
              <label htmlFor="launch-doc-url" className="text-xs font-medium text-[var(--color-foreground)]">
                {c.docUrlLabel}
              </label>
              <OrciaInput
                id="launch-doc-url"
                testId="launch-doc-url-input"
                type="url"
                value={documentationUrl}
                onChange={(e) => setDocumentationUrl(e.target.value)}
                placeholder="https://..."
              />
            </div>
          </div>

          {hasInvalidUrl ? (
            <OrciaAlertBanner tone="crimson" testId="launch-url-warning">
              {c.urlInvalidError}
            </OrciaAlertBanner>
          ) : null}

          <div className="space-y-1">
            <label htmlFor="launch-target-date" className="text-xs font-medium text-[var(--color-foreground)]">
              {c.targetDateLabel}
            </label>
            <OrciaInput
              id="launch-target-date"
              testId="launch-target-date-input"
              type="date"
              value={targetEndDate}
              onChange={(e) => setTargetEndDate(e.target.value)}
              required
            />
            {touchedDate && !isEndDateValid ? (
              <p className="m-0 text-xs text-[var(--color-stale-crimson)]">{c.endDateRequiredError}</p>
            ) : null}
          </div>

          <div className="space-y-2 rounded border border-[var(--color-border)] bg-[var(--color-bg-elevated)] p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--color-foreground)]">
                <OrciaIcon name="clock" size={14} />
                <span>{c.milestonesHeading}</span>
              </span>
              <OrciaButton
                type="button"
                variant="secondary"
                size="sm"
                testId="launch-add-milestone-btn"
                disabled={availableSteps.length === 0}
                onClick={handleAddMilestone}
              >
                <OrciaIcon name="plus" size={13} />
                <span>{c.addMilestoneBtn}</span>
              </OrciaButton>
            </div>

            {availableSteps.length === 0 ? (
              <p className="m-0 text-xs text-[var(--color-muted-foreground)]">{c.noStepsHint}</p>
            ) : null}

            {milestones.map((row, idx) => (
              <div key={row.rowId} className="flex flex-wrap items-center gap-2">
                <OrciaSelect
                  testId={`launch-milestone-step-${idx}`}
                  value={row.nodeId}
                  onChange={(e) => handleUpdateMilestone(row.rowId, { nodeId: e.target.value })}
                  className="min-w-[180px] flex-1"
                >
                  {availableSteps.map((step) => (
                    <option key={step.id} value={step.id}>
                      {step.label}
                    </option>
                  ))}
                </OrciaSelect>
                <OrciaInput
                  testId={`launch-milestone-date-${idx}`}
                  type="date"
                  value={row.dueDate}
                  onChange={(e) => handleUpdateMilestone(row.rowId, { dueDate: e.target.value })}
                  className="w-40"
                />
                <OrciaButton
                  type="button"
                  variant="ghost"
                  size="sm"
                  aria-label={c.removeMilestoneAria}
                  onClick={() => handleRemoveMilestone(row.rowId)}
                >
                  <OrciaIcon name="trash" size={14} />
                </OrciaButton>
              </div>
            ))}

            {hasMilestoneAfterEndDate ? (
              <OrciaAlertBanner tone="amber" testId="launch-milestone-warning">
                {c.milestoneAfterTargetWarning}
              </OrciaAlertBanner>
            ) : null}
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-[var(--color-border)] pt-3">
            <OrciaButton type="button" variant="secondary" onClick={onClose}>
              {c.launchCancelBtn}
            </OrciaButton>
            <OrciaButton type="submit" variant="primary" testId="launch-submit-btn" disabled={!canSubmit}>
              <OrciaIcon name="play" size={14} />
              <span>{c.launchSubmitBtn}</span>
            </OrciaButton>
          </div>
        </form>
      ) : null}
    </OrciaDialog>
  );
}
