import { OrciaDialog, OrciaIcon } from "@orcia/ui";
import React, { useEffect, useMemo, useRef, useState } from "react";
import type {
  CreateWorkspaceDatasourceRequest,
  EnterpriseConnectorItemResponse,
  GitProbeResponse,
  SshDeployKeyResponse,
  UpdateWorkspaceDatasourceRequest,
  WorkspaceDatasourceItemResponse,
} from "@orcia/api-client";
import { useI18n } from "../../../i18n";
import { formatRfc9457ErrorToBanner } from "../../../lib/formatRfc9457ErrorToBanner";
import {
  applyNatureChangeToForm,
  applyUriChangeToForm,
  buildDatasourceAttachPayload,
  buildInitialAttachFormState,
  DEFAULT_ATTACH_FORM,
  filterCompatibleGitConnectors,
  inferInitialGitAccessMode,
  parseGitRepositoryUrl,
  validateGitRepositoryUriClient,
  type GitAccessMode,
  type WorkspaceSourceAttachFormState,
} from "./gitSourceOnboardingHelpers";
import { WorkspaceSourceAttachBaseFields } from "./WorkspaceSourceAttachBaseFields";
import { WorkspaceSourceAttachCodegraphFields } from "./WorkspaceSourceAttachCodegraphFields";
import { WorkspaceSourceAttachGitAccessSection } from "./WorkspaceSourceAttachGitAccessSection";
import { WorkspaceSourceAttachSyncFields } from "./WorkspaceSourceAttachSyncFields";

export interface WorkspaceSourceAttachModalProps {
  readonly isOpen: boolean;
  readonly editingDatasource: WorkspaceDatasourceItemResponse | null;
  readonly connectors: readonly EnterpriseConnectorItemResponse[];
  readonly isWorkspaceLead: boolean;
  readonly hasActiveEmbeddingModel?: boolean;
  readonly onNavigateToAiModels?: () => void;
  readonly onClose: () => void;
  readonly onSubmit: (
    payload: CreateWorkspaceDatasourceRequest | UpdateWorkspaceDatasourceRequest,
    isEdit: boolean,
    explicitDatasourceId?: string,
  ) => Promise<void>;
  readonly onEnsureDatasourceForGitAction?: (
    payload: CreateWorkspaceDatasourceRequest | UpdateWorkspaceDatasourceRequest,
    existingDatasourceId: string | null,
  ) => Promise<WorkspaceDatasourceItemResponse | null>;
  readonly onGenerateSshKey?: (datasourceId: string) => Promise<SshDeployKeyResponse>;
  readonly onProbeGit?: (
    datasourceId: string,
    repositoryUri: string,
    targetRef?: string | null,
  ) => Promise<GitProbeResponse>;
}

export function WorkspaceSourceAttachModal({
  isOpen,
  editingDatasource,
  connectors,
  isWorkspaceLead,
  hasActiveEmbeddingModel = true,
  onNavigateToAiModels,
  onClose,
  onSubmit,
  onEnsureDatasourceForGitAction,
  onGenerateSshKey,
  onProbeGit,
}: WorkspaceSourceAttachModalProps): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const copy = dictionary.epic18Sources.modal;

  const [form, setForm] = useState<WorkspaceSourceAttachFormState>(DEFAULT_ATTACH_FORM);
  const [aliasManuallyEdited, setAliasManuallyEdited] = useState(false);
  const [gitAccessMode, setGitAccessMode] = useState<GitAccessMode>("PUBLIC");
  const [accessModeManuallySelected, setAccessModeManuallySelected] = useState(false);
  const [activeDatasourceId, setActiveDatasourceId] = useState<string | null>(null);
  const [sshPublicKey, setSshPublicKey] = useState<string | null>(null);
  const [sshKeyFingerprint, setSshKeyFingerprint] = useState<string | null>(null);
  const [isGeneratingSshKey, setIsGeneratingSshKey] = useState(false);
  const [isCopiedSshKey, setIsCopiedSshKey] = useState(false);
  const [isProbing, setIsProbing] = useState(false);
  const [probeResult, setProbeResult] = useState<GitProbeResponse | null>(null);
  const [gitActionError, setGitActionError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const isGitSource = form.nature === "SOURCE_CODE";
  const uriGuardError = useMemo(
    () => (isGitSource ? validateGitRepositoryUriClient(form.uri) : null),
    [isGitSource, form.uri],
  );
  const parsedGitUrl = useMemo(
    () => (isGitSource ? parseGitRepositoryUrl(form.uri) : null),
    [isGitSource, form.uri],
  );
  const compatibleGitConnectors = useMemo(
    () => filterCompatibleGitConnectors(connectors, parsedGitUrl?.provider ?? null),
    [connectors, parsedGitUrl?.provider],
  );

  const updateField = <K extends keyof WorkspaceSourceAttachFormState>(
    key: K,
    value: WorkspaceSourceAttachFormState[K],
  ) => {
    setSubmitError(null);
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const hasActiveEmbeddingModelRef = useRef(hasActiveEmbeddingModel);
  hasActiveEmbeddingModelRef.current = hasActiveEmbeddingModel;
  useEffect(() => {
    setSubmitError(null); setGitActionError(null); setProbeResult(null);
    setIsCopiedSshKey(false); setAccessModeManuallySelected(false);
    setActiveDatasourceId(editingDatasource?.id ?? null);
    setAliasManuallyEdited(Boolean(editingDatasource));
    setGitAccessMode(inferInitialGitAccessMode(editingDatasource));
    setSshPublicKey(editingDatasource?.ssh_public_key ?? null);
    setSshKeyFingerprint(editingDatasource?.ssh_key_fingerprint ?? null);
    setForm(buildInitialAttachFormState(editingDatasource, hasActiveEmbeddingModelRef.current));
  }, [editingDatasource, isOpen]);
  useEffect(() => {
    if (isOpen && !editingDatasource && !hasActiveEmbeddingModel) {
      setForm((prev) =>
        prev.nature === "SOURCE_CODE"
          ? prev
          : { ...prev, nature: "SOURCE_CODE", scheme: "git", cgEnabled: false },
      );
    }
  }, [editingDatasource, hasActiveEmbeddingModel, isOpen]);

  const handleNatureChange = (newNature: WorkspaceSourceAttachFormState["nature"]) => {
    const { nextForm, parsed } = applyNatureChangeToForm(form, newNature, Boolean(editingDatasource), aliasManuallyEdited);
    setForm(nextForm);
    if (newNature === "SOURCE_CODE" && parsed?.isSshUri && !accessModeManuallySelected) {
      setGitAccessMode("SSH_DEPLOY_KEY");
    }
  };

  const handleAliasChange = (val: string) => {
    setAliasManuallyEdited(val.trim().length > 0);
    updateField("alias", val);
  };

  const handleUriChange = (val: string) => {
    setSubmitError(null);
    setGitActionError(null);
    setProbeResult(null);
    const { nextForm, parsed } = applyUriChangeToForm(form, val, aliasManuallyEdited);
    setForm(nextForm);
    if (isGitSource && parsed && !accessModeManuallySelected && !form.connectorId) {
      setGitAccessMode(parsed.isSshUri ? "SSH_DEPLOY_KEY" : "PUBLIC");
    }
  };

  const handleAccessModeChange = (mode: GitAccessMode) => {
    setAccessModeManuallySelected(true);
    setGitAccessMode(mode);
    setGitActionError(null);
    setProbeResult(null);
    if (mode !== "PLATFORM_CONNECTOR" && form.connectorId) {
      updateField("connectorId", "");
    }
  };

  const buildPayload = () =>
    buildDatasourceAttachPayload(form, gitAccessMode, parsedGitUrl?.scheme ?? null);

  const ensureDatasourceId = async (): Promise<string | null> => {
    if (!form.alias.trim() || !form.uri.trim() || uriGuardError) {
      return null;
    }
    if (!onEnsureDatasourceForGitAction) return activeDatasourceId;
    const saved = await onEnsureDatasourceForGitAction(buildPayload(), activeDatasourceId);
    if (saved?.id) {
      setActiveDatasourceId(saved.id);
      return saved.id;
    }
    return activeDatasourceId;
  };

  const handleGenerateSshKey = async () => {
    if (!onGenerateSshKey) return;
    setIsGeneratingSshKey(true);
    setGitActionError(null);
    try {
      const dsId = await ensureDatasourceId();
      if (!dsId) return;
      const res = await onGenerateSshKey(dsId);
      setSshPublicKey(res.ssh_public_key);
      setSshKeyFingerprint(res.ssh_key_fingerprint);
    } catch (err: unknown) {
      setGitActionError(formatRfc9457ErrorToBanner(err, locale).fullText);
    } finally {
      setIsGeneratingSshKey(false);
    }
  };

  const handleCopySshKey = () => {
    if (!sshPublicKey) return;
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(sshPublicKey);
    }
    setIsCopiedSshKey(true);
  };

  const handleProbeGit = async () => {
    if (!onProbeGit || !form.uri.trim() || uriGuardError) return;
    setIsProbing(true);
    setGitActionError(null);
    try {
      const dsId = await ensureDatasourceId();
      if (!dsId) return;
      const res = await onProbeGit(dsId, form.uri.trim(), form.targetRef.trim() || null);
      setProbeResult(res);
    } catch (err: unknown) {
      setGitActionError(formatRfc9457ErrorToBanner(err, locale).fullText);
    } finally {
      setIsProbing(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.alias.trim() || !form.uri.trim() || uriGuardError) return;

    setIsSubmitting(true);
    setSubmitError(null);
    try {
      const targetId = activeDatasourceId ?? editingDatasource?.id ?? undefined;
      await onSubmit(buildPayload(), Boolean(targetId), targetId);
      onClose();
    } catch (err: unknown) {
      setSubmitError(formatRfc9457ErrorToBanner(err, locale).fullText);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <OrciaDialog
      open={isOpen}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={editingDatasource ? copy.editTitle : copy.createTitle}
      description={copy.description}
      testId="workspace-source-attach-modal"
      hideHeaderCloseButton
    >
      <form
        autoComplete="off"
        data-lpignore="true"
        data-form-type="other"
        onSubmit={handleSave}
        style={{ display: "flex", flexDirection: "column", gap: "10px", marginTop: "8px" }}
      >
        {!hasActiveEmbeddingModel ? (
          <div
            role="status"
            data-testid="datasource-rag-embedding-required-notice"
            className="rounded-lg border border-status-warning/40 bg-status-warning/10 p-2.5 text-xs text-text-primary"
            style={{ display: "flex", flexDirection: "column", gap: "4px" }}
          >
            <strong className="inline-flex items-center gap-1.5 text-status-warning"><OrciaIcon name="warning" size={14} /><span>{copy.ragEmbeddingRequiredTitle}</span></strong>
            <span className="text-text-secondary">{copy.ragEmbeddingRequiredDescription}</span>
            {onNavigateToAiModels ? (
              <a
                href="/admin?tab=models"
                data-testid="datasource-configure-embedding-link"
                onClick={(e) => {
                  e.preventDefault();
                  onClose();
                  onNavigateToAiModels();
                }}
                className="font-medium text-action-primary underline hover:opacity-80"
              >
                {copy.ragEmbeddingRequiredCta}
              </a>
            ) : null}
          </div>
        ) : null}

        {submitError ? (
          <div
            role="alert"
            data-testid="modal-source-error-alert"
            className="rounded-lg border border-status-danger/40 bg-status-danger/10 p-2.5 text-xs text-status-danger"
          >
            {submitError}
          </div>
        ) : null}

        <WorkspaceSourceAttachBaseFields
          nature={form.nature}
          connectorId={form.connectorId}
          alias={form.alias}
          scheme={form.scheme}
          uri={form.uri}
          connectors={connectors}
          hasActiveEmbeddingModel={hasActiveEmbeddingModel}
          detectedProvider={parsedGitUrl?.provider ?? null}
          uriGuardError={uriGuardError}
          copy={copy}
          onNatureChange={handleNatureChange}
          onConnectorIdChange={(val) => updateField("connectorId", val)}
          onAliasChange={handleAliasChange}
          onSchemeChange={(val) => updateField("scheme", val)}
          onUriChange={handleUriChange}
        />

        {isGitSource ? (
          <WorkspaceSourceAttachGitAccessSection
            accessMode={gitAccessMode}
            connectorId={form.connectorId}
            compatibleConnectors={compatibleGitConnectors}
            isWorkspaceLead={isWorkspaceLead}
            sshPublicKey={sshPublicKey}
            sshKeyFingerprint={sshKeyFingerprint}
            isGeneratingSshKey={isGeneratingSshKey}
            isCopiedSshKey={isCopiedSshKey}
            isProbing={isProbing}
            probeResult={probeResult}
            gitActionError={gitActionError}
            canProbe={Boolean(form.alias.trim() && form.uri.trim() && !uriGuardError)}
            copy={copy.gitOnboarding}
            onAccessModeChange={handleAccessModeChange}
            onConnectorIdChange={(val) => updateField("connectorId", val)}
            onGenerateSshKey={() => void handleGenerateSshKey()}
            onCopySshKey={handleCopySshKey}
            onProbeGit={() => void handleProbeGit()}
          />
        ) : null}

        <WorkspaceSourceAttachSyncFields
          datasourceId={editingDatasource?.id ?? activeDatasourceId}
          targetScope={form.targetScope}
          targetRef={form.targetRef}
          syncMode={form.syncMode}
          syncIdentityMode={form.syncIdentityMode}
          referentUserId={form.referentUserId}
          serviceAccountId={form.serviceAccountId}
          hideIdentityFields={isGitSource}
          {...(isGitSource
            ? {
                targetScopePlaceholder: copy.gitOnboarding.gitTargetScopePlaceholder,
                targetRefPlaceholder: copy.gitOnboarding.gitTargetRefPlaceholder,
              }
            : {})}
          copy={copy}
          onTargetScopeChange={(val) => updateField("targetScope", val)}
          onTargetRefChange={(val) => updateField("targetRef", val)}
          onSyncModeChange={(val) => updateField("syncMode", val)}
          onSyncIdentityModeChange={(val) => updateField("syncIdentityMode", val)}
          onReferentUserIdChange={(val) => updateField("referentUserId", val)}
          onServiceAccountIdChange={(val) => updateField("serviceAccountId", val)}
        />

        {/* GitNexus section reserved for SOURCE_CODE */}
        {form.nature === "SOURCE_CODE" ? (
          <WorkspaceSourceAttachCodegraphFields
            cgEnabled={form.cgEnabled}
            cgAuthMode={form.cgAuthMode}
            cgOwnerUserId={form.cgOwnerUserId}
            isWorkspaceLead={isWorkspaceLead}
            hideAuthFields={isGitSource}
            copy={copy}
            onCgEnabledChange={(val) => updateField("cgEnabled", val)}
            onCgAuthModeChange={(val) => updateField("cgAuthMode", val)}
            onCgOwnerUserIdChange={(val) => updateField("cgOwnerUserId", val)}
          />
        ) : null}

        <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px", marginTop: "6px" }}>
          <button
            type="button"
            data-testid="modal-source-cancel-btn"
            className="orcia-ds-btn orcia-ds-btn-secondary"
            onClick={onClose}
          >
            {copy.cancelBtn}
          </button>
          <button
            type="submit"
            data-testid="modal-source-save-btn"
            disabled={
              isSubmitting ||
              !form.alias.trim() ||
              !form.uri.trim() ||
              uriGuardError !== null ||
              (!hasActiveEmbeddingModel && form.nature !== "SOURCE_CODE")
            }
            className="orcia-ds-btn orcia-ds-btn-primary"
          >
            {editingDatasource || activeDatasourceId ? copy.updateBtn : copy.attachBtn}
          </button>
        </div>
      </form>
    </OrciaDialog>
  );
}
