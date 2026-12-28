import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaInput,
  OrciaSelect,
  RgaaModalDialog,
  type ProductLifecyclePhaseType,
  type WorkspaceVisibilityMode,
} from "@orcia/ui";
import React, { useEffect, useMemo, useRef, useState } from "react";
import type { ConfiguredOrgUnit } from "../../components/platformSetupStore";
import { clearTransientSpaceState } from "../../components/sessionLastVisitedSpace";
import { useI18n } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";

export interface CreateWorkspaceModalProps {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly onCreateWorkspace: (input: {
    name: string;
    slug: string;
    visibilityMode: WorkspaceVisibilityMode;
    lifecyclePhase: ProductLifecyclePhaseType;
    ownerOrgUnitId: string;
  }) => Promise<{ readonly workspaceId: string }>;
  readonly onNavigateToSpace: (workspaceId: string) => void;
  readonly onNavigateToOrganization: () => void;
}

function toWorkspaceSlug(name: string): string {
  const base = name
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  if (base.length === 0) {
    return "ws";
  }
  return base;
}

export function CreateWorkspaceModal({
  open,
  onOpenChange,
  orgUnits,
  onCreateWorkspace,
  onNavigateToSpace,
  onNavigateToOrganization,
}: CreateWorkspaceModalProps): React.ReactElement {
  const { locale, dictionary } = useI18n();
  const copy = dictionary.createSpaceModal;

  const teamUnits = useMemo(
    () => orgUnits.filter((u) => u.level === "TEAM"),
    [orgUnits],
  );

  const [name, setName] = useState("");
  const [ownerOrgUnitId, setOwnerOrgUnitId] = useState("");
  const [nameError, setNameError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const isSubmittingRef = useRef<boolean>(false);
  const isOpenRef = useRef<boolean>(open);
  isOpenRef.current = open;

  useEffect(() => {
    if (!open) {
      isSubmittingRef.current = false;
      setName("");
      setNameError(null);
      setSubmitError(null);
      setIsSubmitting(false);
      return;
    }
    setOwnerOrgUnitId((prev) =>
      prev && teamUnits.some((t) => t.id === prev) ? prev : (teamUnits[0]?.id ?? ""),
    );
  }, [open, teamUnits]);

  const trimmedName = name.trim();

  const submitWorkspace = async (): Promise<void> => {
    if (isSubmittingRef.current) {
      return;
    }
    if (!trimmedName) {
      setNameError(copy.nameRequiredError);
      return;
    }
    if (teamUnits.length === 0 || !ownerOrgUnitId) {
      setSubmitError(copy.noBillingTeamHint);
      return;
    }
    setNameError(null);
    setSubmitError(null);
    isSubmittingRef.current = true;
    setIsSubmitting(true);
    try {
      const created = await onCreateWorkspace({
        name: trimmedName,
        slug: toWorkspaceSlug(trimmedName),
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        ownerOrgUnitId,
      });
      if (!isOpenRef.current) return;
      clearTransientSpaceState();
      onOpenChange(false);
      onNavigateToSpace(created.workspaceId);
    } catch (err: unknown) {
      if (!isOpenRef.current) return;
      setSubmitError(
        formatRfc9457ErrorToBanner(err, locale, copy.errorContext).fullText,
      );
    } finally {
      isSubmittingRef.current = false;
      if (isOpenRef.current) {
        setIsSubmitting(false);
      }
    }
  };

  const handleSubmit = (e: React.FormEvent): void => {
    e.preventDefault();
    void submitWorkspace();
  };

  return (
    <RgaaModalDialog
      testId="create-workspace-modal"
      testIdPrefix="create-space"
      isOpen={open}
      title={copy.title}
      isDirty={trimmedName.length > 0}
      isSubmitting={isSubmitting}
      submitDisabled={isSubmitting || teamUnits.length === 0}
      disabledReason={teamUnits.length === 0 ? copy.noBillingTeamHint : undefined}
      labels={{
        ...dictionary.rgaaModal,
        cancelButtonLabel: copy.cancelCta,
        cancelCta: copy.cancelCta,
        submitButtonLabel: isSubmitting ? copy.submittingCta : copy.submitCta,
        submitCta: isSubmitting ? copy.submittingCta : copy.submitCta,
        closeButtonLabel: copy.closeLabel,
      }}
      onClose={() => onOpenChange(false)}
      onDiscardChanges={() => {
        setName("");
        setNameError(null);
        setSubmitError(null);
      }}
      onSubmit={() => void submitWorkspace()}
    >
      <form
        data-testid="create-space-modal-form"
        autoComplete="off"
        data-lpignore="true"
        data-1p-ignore="true"
        data-bwignore="true"
        data-form-type="other"
        onSubmit={handleSubmit}
        className="flex flex-col gap-4"
      >
        {submitError && (
          <OrciaAlertBanner tone="crimson" role="alert" testId="create-space-error-banner">
            {submitError}
          </OrciaAlertBanner>
        )}

        <label className="flex flex-col gap-1 text-xs font-medium" htmlFor="space-name-input">
          <span>{copy.nameLabel}</span>
          <OrciaInput
            id="space-name-input"
            autoFocus
            testId="create-space-name-input"
            value={name}
            placeholder={copy.namePlaceholder}
            onChange={(e) => {
              setName(e.target.value);
              if (nameError) setNameError(null);
            }}
          />
          {nameError && (
            <span
              role="alert"
              data-testid="create-space-name-error"
              className="text-xs"
              style={{ color: "var(--color-stale-crimson)" }}
            >
              {nameError}
            </span>
          )}
        </label>

        <label className="flex flex-col gap-1 text-xs font-medium" htmlFor="space-billing-team">
          <span>{copy.billingTeamLabel}</span>
          {teamUnits.length > 0 ? (
            <OrciaSelect
              id="space-billing-team"
              testId="create-space-billing-team-select"
              value={ownerOrgUnitId}
              onChange={(e) => setOwnerOrgUnitId(e.target.value)}
            >
              {teamUnits.map((team) => (
                <option key={team.id} value={team.id}>
                  {team.name}
                </option>
              ))}
            </OrciaSelect>
          ) : (
            <div
              data-testid="create-space-no-team-alert"
              className="flex flex-col gap-2 rounded border p-2.5 text-xs"
              style={{
                backgroundColor: "var(--color-arbitration-bg)",
                borderColor: "var(--color-arbitration-amber)",
                color: "var(--color-text-primary)",
              }}
            >
              <span>{copy.noBillingTeamHint}</span>
              <div>
                <OrciaButton
                  variant="secondary"
                  size="sm"
                  testId="create-space-open-org-btn"
                  onClick={() => {
                    onOpenChange(false);
                    onNavigateToOrganization();
                  }}
                >
                  {copy.configureTeamCta}
                </OrciaButton>
              </div>
            </div>
          )}
        </label>

        <p className="m-0 text-xs" style={{ color: "var(--color-text-secondary)" }}>
          {copy.zeroPacksHint}
        </p>
      </form>
    </RgaaModalDialog>
  );
}
