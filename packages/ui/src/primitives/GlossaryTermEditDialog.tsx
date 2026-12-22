import React, { useEffect, useId, useState } from "react";
import type { UiOntologyConceptView } from "../shell/ontologyAndOnboardingTypes";
import { OrciaDialog } from "./OrciaDialog";

export interface GlossaryTermEditDialogLabels {
  readonly title: string;
  readonly descriptionPrefix: string;
  readonly closeLabel: string;
  readonly termLabel: string;
  readonly termPlaceholder: string;
  readonly definitionLabel: string;
  readonly definitionPlaceholder: string;
  readonly cancelLabel: string;
  readonly saveLabel: string;
  readonly savingLabel: string;
}

export interface GlossaryTermEditDialogProps {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
  readonly concept: UiOntologyConceptView | null;
  readonly scopeLabel: string;
  readonly labels: GlossaryTermEditDialogLabels;
  readonly submitting?: boolean;
  readonly onSubmit: (
    concept: UiOntologyConceptView,
    updates: { readonly canonicalTerm: string; readonly definitionText: string },
  ) => void;
}

export function GlossaryTermEditDialog({
  open,
  onOpenChange,
  concept,
  scopeLabel,
  labels,
  submitting = false,
  onSubmit,
}: GlossaryTermEditDialogProps): React.ReactElement {
  const termInputId = useId();
  const defInputId = useId();
  const [editTerm, setEditTerm] = useState("");
  const [editDef, setEditDef] = useState("");

  useEffect(() => {
    if (open && concept) {
      setEditTerm(concept.canonicalTerm);
      setEditDef(concept.definitionText);
    }
  }, [open, concept]);

  const trimmedTerm = editTerm.trim();
  const trimmedDef = editDef.trim();
  const isSaveDisabled = submitting || !concept || !trimmedTerm || !trimmedDef;

  const handleConfirm = (event: React.FormEvent) => {
    event.preventDefault();
    if (!concept || isSaveDisabled) return;
    onSubmit(concept, {
      canonicalTerm: trimmedTerm,
      definitionText: trimmedDef,
    });
  };

  return (
    <OrciaDialog
      open={open && concept !== null}
      onOpenChange={onOpenChange}
      title={labels.title}
      description={concept ? `${labels.descriptionPrefix} ${scopeLabel}` : undefined}
      testId="glossary-term-edit-dialog"
      closeLabel={labels.closeLabel}
      contentClassName="max-w-lg"
    >
      <form
        autoComplete="off"
        data-lpignore="true"
        data-form-type="other"
        onSubmit={handleConfirm}
        className="flex flex-col gap-4 pt-2"
      >
        <div className="flex flex-col gap-1.5">
          <label
            htmlFor={termInputId}
            className="text-xs font-medium text-[var(--color-foreground)]"
          >
            {labels.termLabel}
          </label>
          <input
            id={termInputId}
            type="text"
            autoComplete="off"
            data-lpignore="true"
            data-1p-ignore="true"
            data-bwignore="true"
            data-form-type="other"
            data-testid="glossary-term-edit-name-input"
            value={editTerm}
            onChange={(event) => setEditTerm(event.target.value)}
            placeholder={labels.termPlaceholder}
            required
            className="w-full rounded-lg border border-[var(--color-border-strong)] bg-[var(--color-surface-card)] px-3 py-2 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
          />
        </div>

        <div className="flex flex-col gap-1.5">
          <label
            htmlFor={defInputId}
            className="text-xs font-medium text-[var(--color-foreground)]"
          >
            {labels.definitionLabel}
          </label>
          <textarea
            id={defInputId}
            rows={4}
            autoComplete="off"
            data-lpignore="true"
            data-1p-ignore="true"
            data-bwignore="true"
            data-form-type="other"
            data-testid="glossary-term-edit-def-input"
            value={editDef}
            onChange={(event) => setEditDef(event.target.value)}
            placeholder={labels.definitionPlaceholder}
            required
            className="w-full resize-y rounded-lg border border-[var(--color-border-strong)] bg-[var(--color-surface-card)] px-3 py-2 text-xs leading-relaxed text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
          />
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-[var(--color-border)] pt-3">
          <button
            type="button"
            data-testid="glossary-term-edit-cancel-btn"
            onClick={() => onOpenChange(false)}
            disabled={submitting}
            className="orcia-ds-btn orcia-ds-btn-secondary"
          >
            {labels.cancelLabel}
          </button>
          <button
            type="submit"
            data-testid="glossary-term-edit-save-btn"
            disabled={isSaveDisabled}
            aria-busy={submitting}
            className="orcia-ds-btn orcia-ds-btn-primary"
          >
            {submitting ? labels.savingLabel : labels.saveLabel}
          </button>
        </div>
      </form>
    </OrciaDialog>
  );
}
