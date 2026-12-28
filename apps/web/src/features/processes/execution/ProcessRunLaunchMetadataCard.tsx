import type { ProcessLaunchMetadataSpec } from "@orcia/api-client";
import { OrciaAlertBanner, OrciaIcon, OrciaInput, OrciaTextarea } from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { resolveDictionaryForFlag } from "../../../i18n";

export interface ProcessRunLaunchMetadataCardProps {
  readonly isFr: boolean;
  readonly metadata: ProcessLaunchMetadataSpec | null;
  readonly isCancelled: boolean;
  readonly isLoading?: boolean;
  readonly isSaving: boolean;
  readonly onSaveMetadata: (patch: Partial<ProcessLaunchMetadataSpec>) => Promise<boolean>;
}

function isValidHttpUrl(raw: string): boolean {
  const cleaned = raw.trim();
  if (!cleaned) return true;
  if (!/^https?:\/\/[^/\s?#]+/i.test(cleaned)) return false;
  if (typeof URL.canParse === "function") return URL.canParse(cleaned);
  return true;
}

function defaultTargetDate(): string {
  const d = new Date();
  d.setDate(d.getDate() + 7);
  return d.toISOString().slice(0, 10);
}

export function ProcessRunLaunchMetadataCard({
  isFr,
  metadata,
  isCancelled,
  isLoading = false,
  isSaving,
  onSaveMetadata,
}: ProcessRunLaunchMetadataCardProps): React.JSX.Element {
  const execCopy = resolveDictionaryForFlag(isFr).processVsmExecutionUi.execution;
  const [expanded, setExpanded] = useState<boolean>(false);
  const [editing, setEditing] = useState<boolean>(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  const [instanceTitle, setInstanceTitle] = useState<string>(metadata?.instance_title ?? "");
  const [context, setContext] = useState<string>(metadata?.context ?? "");
  const [ticketUrl, setTicketUrl] = useState<string>(metadata?.ticket_url ?? "");
  const [docUrl, setDocUrl] = useState<string>(metadata?.documentation_url ?? "");
  const [targetEndDate, setTargetEndDate] = useState<string>(metadata?.target_end_date ?? "");

  useEffect(() => {
    if (!editing) {
      setInstanceTitle(metadata?.instance_title ?? "");
      setContext(metadata?.context ?? "");
      setTicketUrl(metadata?.ticket_url ?? "");
      setDocUrl(metadata?.documentation_url ?? "");
      setTargetEndDate(metadata?.target_end_date ?? "");
      setValidationError(null);
    }
  }, [metadata, editing]);

  const handleStartEdit = () => {
    if (isCancelled || isLoading) return;
    setExpanded(true);
    setEditing(true);
    if (!targetEndDate) {
      setTargetEndDate(metadata?.target_end_date || defaultTargetDate());
    }
    setValidationError(null);
  };

  const handleCancelEdit = () => {
    setEditing(false);
    setValidationError(null);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (isCancelled || isSaving) return;

    const trimmedDate = targetEndDate.trim();
    if (!trimmedDate) {
      setValidationError(execCopy.metadataTargetDateRequiredError);
      return;
    }
    if (!isValidHttpUrl(ticketUrl) || !isValidHttpUrl(docUrl)) {
      setValidationError(execCopy.metadataInvalidUrlError);
      return;
    }
    const milestones = metadata?.step_milestones ?? [];
    if (milestones.some((ms) => ms.due_date > trimmedDate)) {
      setValidationError(execCopy.metadataMilestoneAfterTargetError);
      return;
    }

    setValidationError(null);
    const ok = await onSaveMetadata({
      instance_title: instanceTitle.trim() || null,
      context: context.trim(),
      ticket_url: ticketUrl.trim() || null,
      documentation_url: docUrl.trim() || null,
      target_end_date: trimmedDate,
    });
    if (ok) {
      setEditing(false);
    }
  };

  const summaryTitle = metadata?.instance_title || execCopy.metadataCardTitle;

  return (
    <section
      data-testid="process-run-launch-metadata-card"
      className="rounded-lg border"
      style={{
        borderColor: "var(--color-border-subtle)",
        backgroundColor: "var(--color-bg-surface)",
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
        <button
          type="button"
          data-testid="launch-metadata-toggle-btn"
          aria-expanded={expanded}
          onClick={() => setExpanded((prev) => !prev)}
          className="inline-flex items-center gap-2 text-left text-xs font-semibold"
          style={{ color: "var(--color-text-primary)" }}
        >
          <OrciaIcon name={expanded ? "chevronDown" : "chevronRight"} size={14} />
          <span>{execCopy.metadataCardTitle}</span>
          {metadata?.instance_title ? (
            <span className="font-normal" style={{ color: "var(--color-text-secondary)" }}>
              {`· ${summaryTitle}`}
            </span>
          ) : null}
          <span className="sr-only">
            {expanded ? execCopy.metadataToggleCollapse : execCopy.metadataToggleExpand}
          </span>
        </button>

        <div className="flex items-center gap-2">
          {isCancelled ? (
            <span
              data-testid="launch-metadata-readonly-indicator"
              className="inline-flex items-center gap-1 text-xs"
              style={{ color: "var(--color-stale-crimson)" }}
            >
              <OrciaIcon name="lock" size={12} />
              {execCopy.metadataReadOnlyCancelled}
            </span>
          ) : !editing ? (
            <button
              type="button"
              data-testid="launch-metadata-edit-btn"
              disabled={isLoading}
              onClick={handleStartEdit}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm inline-flex items-center gap-1"
            >
              <OrciaIcon name="pen" size={12} />
              {execCopy.metadataEditBtn}
            </button>
          ) : null}
        </div>
      </div>

      {expanded ? (
        <div
          className="border-t px-3 py-3 text-xs"
          style={{ borderColor: "var(--color-border-subtle)" }}
        >
          {editing ? (
            <form
              data-testid="launch-metadata-edit-form"
              autoComplete="off"
              data-lpignore="true"
              data-form-type="other"
              onSubmit={(e) => void handleSubmit(e)}
              className="grid gap-3 md:grid-cols-2"
            >
              {validationError ? (
                <div className="md:col-span-2">
                  <OrciaAlertBanner tone="crimson" role="alert" testId="launch-metadata-error">
                    {validationError}
                  </OrciaAlertBanner>
                </div>
              ) : null}

              <label className="flex flex-col gap-1">
                <span style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataInstanceTitleLabel}
                </span>
                <OrciaInput
                  data-testid="launch-metadata-input-title"
                  value={instanceTitle}
                  onChange={(e) => setInstanceTitle(e.target.value)}
                />
              </label>

              <label className="flex flex-col gap-1">
                <span style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataTargetDateLabel}
                </span>
                <OrciaInput
                  type="date"
                  data-testid="launch-metadata-input-target-date"
                  value={targetEndDate}
                  onChange={(e) => setTargetEndDate(e.target.value)}
                />
              </label>

              <label className="flex flex-col gap-1">
                <span style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataTicketUrlLabel}
                </span>
                <OrciaInput
                  data-testid="launch-metadata-input-ticket-url"
                  placeholder="https://..."
                  value={ticketUrl}
                  onChange={(e) => setTicketUrl(e.target.value)}
                />
              </label>

              <label className="flex flex-col gap-1">
                <span style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataDocUrlLabel}
                </span>
                <OrciaInput
                  data-testid="launch-metadata-input-doc-url"
                  placeholder="https://..."
                  value={docUrl}
                  onChange={(e) => setDocUrl(e.target.value)}
                />
              </label>

              <label className="flex flex-col gap-1 md:col-span-2">
                <span style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataContextLabel}
                </span>
                <OrciaTextarea
                  rows={2}
                  data-testid="launch-metadata-input-context"
                  value={context}
                  onChange={(e) => setContext(e.target.value)}
                />
              </label>

              <div className="flex items-center justify-end gap-2 md:col-span-2">
                <button
                  type="button"
                  data-testid="launch-metadata-cancel-btn"
                  onClick={handleCancelEdit}
                  className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm inline-flex items-center gap-1"
                >
                  <OrciaIcon name="close" size={12} />
                  {execCopy.metadataCancelBtn}
                </button>
                <button
                  type="submit"
                  data-testid="launch-metadata-save-btn"
                  disabled={isSaving}
                  className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm inline-flex items-center gap-1"
                >
                  <OrciaIcon name="check" size={12} />
                  {execCopy.metadataSaveBtn}
                </button>
              </div>
            </form>
          ) : !metadata ? (
            <p style={{ color: "var(--color-text-secondary)" }}>{execCopy.metadataEmptyHint}</p>
          ) : (
            <dl className="grid gap-3 md:grid-cols-2">
              <div>
                <dt className="font-medium" style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataInstanceTitleLabel}
                </dt>
                <dd style={{ color: "var(--color-text-primary)" }}>
                  {metadata.instance_title || "—"}
                </dd>
              </div>
              <div>
                <dt className="font-medium" style={{ color: "var(--color-text-secondary)" }}>
                  {execCopy.metadataTargetDateLabel}
                </dt>
                <dd data-testid="launch-metadata-display-date" style={{ color: "var(--color-text-primary)" }}>
                  {metadata.target_end_date}
                </dd>
              </div>
              {metadata.ticket_url && isValidHttpUrl(metadata.ticket_url) ? (
                <div>
                  <dt className="font-medium" style={{ color: "var(--color-text-secondary)" }}>
                    {execCopy.metadataTicketUrlLabel}
                  </dt>
                  <dd>
                    <a
                      href={metadata.ticket_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 underline"
                      style={{ color: "var(--color-primary-cobalt)" }}
                    >
                      {metadata.ticket_url}
                      <OrciaIcon name="externalLink" size={12} />
                    </a>
                  </dd>
                </div>
              ) : null}
              {metadata.documentation_url && isValidHttpUrl(metadata.documentation_url) ? (
                <div>
                  <dt className="font-medium" style={{ color: "var(--color-text-secondary)" }}>
                    {execCopy.metadataDocUrlLabel}
                  </dt>
                  <dd>
                    <a
                      href={metadata.documentation_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 underline"
                      style={{ color: "var(--color-primary-cobalt)" }}
                    >
                      {metadata.documentation_url}
                      <OrciaIcon name="externalLink" size={12} />
                    </a>
                  </dd>
                </div>
              ) : null}
              {metadata.context ? (
                <div className="md:col-span-2">
                  <dt className="font-medium" style={{ color: "var(--color-text-secondary)" }}>
                    {execCopy.metadataContextLabel}
                  </dt>
                  <dd style={{ color: "var(--color-text-primary)" }}>{metadata.context}</dd>
                </div>
              ) : null}
              {metadata.step_milestones && metadata.step_milestones.length > 0 ? (
                <div className="md:col-span-2">
                  <dt className="mb-1 font-medium" style={{ color: "var(--color-text-secondary)" }}>
                    {execCopy.metadataMilestonesLabel}
                  </dt>
                  <dd className="flex flex-wrap gap-2">
                    {metadata.step_milestones.map((ms) => (
                      <span
                        key={`${ms.node_id}-${ms.due_date}`}
                        className="rounded border px-2 py-0.5 font-mono"
                        style={{
                          borderColor: "var(--color-border-subtle)",
                          backgroundColor: "var(--color-bg-elevated)",
                          color: "var(--color-text-primary)",
                        }}
                      >
                        {`${ms.step_title || ms.node_id}: ${ms.due_date}`}
                      </span>
                    ))}
                  </dd>
                </div>
              ) : null}
            </dl>
          )}
        </div>
      ) : null}
    </section>
  );
}
