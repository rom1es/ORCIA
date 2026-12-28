import { OrciaAlertBanner, OrciaIntegratedPageHeader, StatusBadge } from "@orcia/ui";
import React from "react";
import { useI18n } from "../../../i18n";
import { ProcessStudioAndPackAuthoringSection } from "../../processes/ProcessStudioAndPackAuthoringSection";
import { DeclarativePacksRegistrySection } from "./DeclarativePacksRegistrySection";
import { usePacksRegistryHealthchecks } from "./usePacksRegistryHealthchecks";

export interface PacksRegistryPageProps {
  readonly embedded?: boolean;
}

export function PacksRegistryPage({ embedded = false }: PacksRegistryPageProps = {}) {
  const { dictionary, locale } = useI18n();
  const packsCopy = dictionary.featureAdminCatalogSettings.packsRegistry;
  const {
    packs,
    isLoading,
    selectedWorkspaceId,
    setSelectedWorkspaceId,
    selectedPackId,
    setSelectedPackId,
    statusMessage,
    errorMessage,
    setStatusMessage,
    setErrorMessage,
    exportedArchiveName,
    workspaceOptions,
    reloadPacksFromServer,
    handleRefreshHealthchecks,
    handleExportWorkspaceZip,
    handleExportPackBundleZip,
  } = usePacksRegistryHealthchecks(locale);

  const alertSlot =
    errorMessage || statusMessage ? (
      <>
        {errorMessage ? (
          <OrciaAlertBanner tone="crimson" role="alert" testId="packs-registry-error-banner">
            {errorMessage}
          </OrciaAlertBanner>
        ) : null}
        {statusMessage ? (
          <OrciaAlertBanner tone="emerald" role="status" testId="packs-registry-status-banner">
            <span>{statusMessage}</span>
            {exportedArchiveName ? (
              <span
                data-testid="exported-pack-zip-filename"
                style={{ marginLeft: "8px", fontFamily: "var(--font-mono)", fontWeight: 700 }}
              >
                [{exportedArchiveName}]
              </span>
            ) : null}
          </OrciaAlertBanner>
        ) : null}
      </>
    ) : undefined;

  const secondaryActionsNode = (
    <>
      <button
        type="button"
        data-testid="refresh-pack-connectors-health-btn"
        onClick={handleRefreshHealthchecks}
        disabled={isLoading}
        className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
      >
        {packsCopy.checkConnectorsBtn}
      </button>

      <select
        aria-label={packsCopy.selectWorkspaceAriaLabel}
        data-testid="pack-export-workspace-select"
        value={selectedWorkspaceId}
        onChange={(e) => setSelectedWorkspaceId(e.target.value)}
        disabled={workspaceOptions.length === 0}
        className="orcia-ds-select"
      >
        {workspaceOptions.length === 0 ? (
          <option value="">{packsCopy.noWorkspaceOption}</option>
        ) : (
          workspaceOptions.map((opt) => (
            <option key={opt.id} value={opt.id}>
              {opt.label}
            </option>
          ))
        )}
      </select>
    </>
  );

  const primaryActionNode = (
    <button
      type="button"
      data-testid="export-workspace-pack-zip-btn"
      onClick={() => void handleExportWorkspaceZip(selectedPackId)}
      className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
    >
      {packsCopy.exportWorkspaceBtn}
    </button>
  );

  const bodyContent = (
    <>
      <DeclarativePacksRegistrySection
        packs={packs}
        selectedWorkspaceId={selectedWorkspaceId}
        onRefreshPacks={reloadPacksFromServer}
        onExportPackZip={(packId) => {
          setSelectedPackId(packId);
          void handleExportPackBundleZip(packId);
        }}
        onStatusMessage={setStatusMessage}
        onErrorMessage={setErrorMessage}
      />

      <ProcessStudioAndPackAuthoringSection />
    </>
  );

  return (
    <section
      data-testid="packs-registry-v2-page"
      className={
        embedded
          ? "orcia-ds-page"
          : "flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
      }
    >
      {embedded ? (
        <>
          <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 style={{ margin: 0, fontSize: "var(--font-size-h3)" }}>{packsCopy.title}</h3>
              <div className="flex flex-wrap items-center gap-2">
                {secondaryActionsNode}
                {primaryActionNode}
              </div>
            </div>
            {alertSlot}
          </div>
          {bodyContent}
        </>
      ) : (
        <>
          <OrciaIntegratedPageHeader
            testId="packs-registry-page-header"
            icon="pack"
            title={packsCopy.title}
            subtitle={packsCopy.subtitle}
            contextBadge={<StatusBadge label={packsCopy.declarativeBadge} tone="emerald" />}
            secondaryActions={secondaryActionsNode}
            primaryAction={primaryActionNode}
            alertSlot={alertSlot}
          />
          <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
            <div className="flex flex-col gap-4">{bodyContent}</div>
          </div>
        </>
      )}
    </section>
  );
}
