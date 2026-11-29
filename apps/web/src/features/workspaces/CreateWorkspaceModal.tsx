import {
  OrciaAlertBanner,
  OrciaButton,
  OrciaDialog,
  OrciaInput,
  OrciaSelect,
  type ProductLifecyclePhaseType,
  type WorkspaceVisibilityMode,
} from "@orcia/ui";
import React, { useEffect, useMemo, useState } from "react";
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

  useEffect(() => {
    if (!open) {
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

  const handleSubmit = async (e: React.FormEvent): Promise<void> => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) {
      setNameError(copy.nameRequiredError);
      return;
    }
    if (teamUnits.length === 0 || !ownerOrgUnitId) {
      setSubmitError(copy.noBillingTeamHint);
      return;
    }
    setNameError(null);
    setSubmitError(null);
    setIsSubmitting(true);
    try {
      const created = await onCreateWorkspace({
        name: trimmed,
        slug: toWorkspaceSlug(trimmed),
        visibilityMode: "STANDARD",
        lifecyclePhase: "BUILD",
        ownerOrgUnitId,
      });
      clearTransientSpaceState();
      onOpenChange(false);
      onNavigateToSpace(created.workspaceId);
    } catch (err: unknown) {
      setSubmitError(
        formatRfc9457ErrorToBanner(err, locale, copy.errorContext).fullText,
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <OrciaDialog
      open={open}
      onOpenChange={onOpenChange}
      title={copy.title}
      testId="create-workspace-modal"
      closeLabel={copy.closeLabel}
    >
      <form
        data-testid="create-space-modal-form"
        autoComplete="off"
        data-lpignore="true"
        data-1p-ignore="true"
        data-bwignore="true"
        data-form-type="other"
        onSubmit={(e) => void handleSubmit(e)}
        className="flex flex-col gap-4 p-4"
      >
        {submitError && (
          <OrciaAlertBanner tone="crimson" role="alert" testId="create-space-error-banner">
            {submitError}
          </OrciaAlertBanner>
        )}

        <label className="flex flex-col gap-1 text-xs font-medium">
          <span>{copy.nameLabel}</span>
          <OrciaInput
            id="space-name-input"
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

        <label className="flex flex-col gap-1 text-xs font-medium">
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

        <div className="flex items-center justify-end gap-2">
          <OrciaButton
            variant="secondary"
            size="sm"
            testId="create-space-cancel-btn"
            onClick={() => onOpenChange(false)}
          >
            {copy.cancelCta}
          </OrciaButton>
          <OrciaButton
            type="submit"
            variant="primary"
            size="sm"
            testId="create-space-submit-btn"
            disabled={isSubmitting || teamUnits.length === 0}
            disabledReason={teamUnits.length === 0 ? copy.noBillingTeamHint : undefined}
          >
            {isSubmitting ? copy.submittingCta : copy.submitCta}
          </OrciaButton>
        </div>
      </form>
    </OrciaDialog>
  );
}
