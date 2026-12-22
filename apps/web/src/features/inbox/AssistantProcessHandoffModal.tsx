import { createOrciaApiClient } from "@orcia/api-client";
import { OrciaDialog, OrciaIcon, OrciaSpinner, type UiWorkspacePackItem } from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { useI18n } from "../../i18n";
import { formatRfc9457ErrorToBanner } from "../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl } from "../../stores/authSessionStore";
import { mapWorkspacePackDtoToUi } from "../settings/packs/packMappers";
import { createProcessesApiClient, mapApiWorkflowV2ToUiItem } from "../processes/studio/studioLabelsAndMappers";
import type { WorkflowDefinitionV2Item } from "../processes/processStudioV2Types";
import { filterWorkflowsByActiveSpacePacks } from "../spaces/spacePackScopeHelpers";
import { getSpacePacksProbeCache, setSpacePacksProbeCache } from "../spaces/spacePacksProbeCache";

export const ASSISTANT_PROCESS_HANDOFF_CONTEXT_KEY =
  "orcia.assistant_process_handoff_context.v1";

export interface ProcessHandoffOption {
  readonly id: string;
  readonly slug: string;
  readonly title: string;
  readonly version: string;
  readonly executionMode: WorkflowDefinitionV2Item["execution_mode"];
  readonly requiresHumanGate: boolean;
}

export interface AssistantProcessHandoffModalProps {
  readonly open: boolean;
  readonly onOpenChange: (open: boolean) => void;
  readonly workspaceId: string;
  readonly contextText: string;
  readonly activePacksCount?: number;
  readonly canManagePacks: boolean;
  readonly onSelectProcess: (process: ProcessHandoffOption, contextText: string) => void;
  readonly onNavigatePacks: () => void;
}

export function AssistantProcessHandoffModal({
  open,
  onOpenChange,
  workspaceId,
  contextText,
  activePacksCount,
  canManagePacks,
  onSelectProcess,
  onNavigatePacks,
}: AssistantProcessHandoffModalProps): React.JSX.Element {
  const { dictionary, locale } = useI18n();
  const pickerCopy = dictionary.featureInboxAssistant.processPicker;
  const [items, setItems] = useState<readonly ProcessHandoffOption[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      setItems([]);
      setErrorBanner(null);
      return;
    }
    if (activePacksCount === 0) {
      setItems([]);
      setErrorBanner(null);
      setIsLoading(false);
      return;
    }
    let cancelled = false;
    setIsLoading(true);
    setErrorBanner(null);
    setItems([]);

    const cachedPacks = workspaceId ? getSpacePacksProbeCache(workspaceId) : undefined;
    const packsPromise: Promise<readonly UiWorkspacePackItem[]> =
      cachedPacks !== undefined
        ? Promise.resolve(cachedPacks)
        : workspaceId
          ? createOrciaApiClient({ baseUrl: resolveWebApiBaseUrl(), locale })
              .listWorkspacePacks(workspaceId)
              .then((packRes) => {
                const mapped = (packRes.packs ?? []).map((dto) => mapWorkspacePackDtoToUi(dto));
                setSpacePacksProbeCache(workspaceId, mapped);
                return mapped;
              })
          : Promise.resolve([]);

    Promise.all([createProcessesApiClient(locale).listWorkflowsV2(), packsPromise])
      .then(([res, resolvedPacks]) => {
        if (cancelled) return;
        const apiItems = Array.isArray(res?.items) ? res.items : [];
        const uiItems = apiItems
          .map((wf) => mapApiWorkflowV2ToUiItem(wf, undefined, locale))
          .filter((wf) => wf.status !== "archived");

        const scoped = filterWorkflowsByActiveSpacePacks(uiItems, resolvedPacks);

        setItems(
          scoped.map((wf) => ({
            id: wf.id,
            slug: wf.slug,
            title: wf.title,
            version: wf.version,
            executionMode: wf.execution_mode,
            requiresHumanGate: Boolean(
              wf.human_authored_required ||
                wf.sub_steps.some((sub) => sub.requires_human_checkpoint),
            ),
          })),
        );
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setErrorBanner(formatRfc9457ErrorToBanner(err, locale, pickerCopy.errorContext).fullText);
        setItems([]);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [open, locale, workspaceId, activePacksCount, pickerCopy.errorContext]);

  const noPacks = activePacksCount === 0;
  const showEmpty = !isLoading && !errorBanner && (noPacks || items.length === 0);

  return (
    <OrciaDialog
      open={open}
      onOpenChange={onOpenChange}
      title={pickerCopy.title}
      description={pickerCopy.description}
      closeLabel={pickerCopy.closeLabel}
      testId="assistant-process-handoff-modal"
      contentClassName="max-w-md"
    >
      <div className="pt-2 space-y-3">
        {isLoading ? (
          <div
            role="status"
            data-testid="assistant-process-handoff-loading"
            className="flex items-center gap-2 rounded-lg border px-3 py-4 text-xs text-text-secondary"
            style={{
              borderColor: "var(--color-border)",
              backgroundColor: "var(--color-surface-base)",
            }}
          >
            <OrciaSpinner size="xs" />
            <span>{pickerCopy.loadingLabel}</span>
          </div>
        ) : errorBanner ? (
          <div
            role="alert"
            data-testid="assistant-process-handoff-error"
            className="orcia-ds-alert orcia-ds-alert-error text-xs"
          >
            {errorBanner}
          </div>
        ) : showEmpty ? (
          <div
            data-testid="assistant-process-handoff-empty"
            className="space-y-2.5 rounded-lg border p-4 text-xs text-text-secondary"
            style={{
              borderColor: "var(--color-border)",
              backgroundColor: "var(--color-surface-base)",
            }}
          >
            <p className="m-0 leading-relaxed">
              {noPacks ? pickerCopy.emptyNoPacksBody : pickerCopy.emptyNoProcessesBody}
            </p>
            {noPacks && canManagePacks ? (
              <button
                type="button"
                data-testid="assistant-process-handoff-activate-packs-btn"
                onClick={() => {
                  onOpenChange(false);
                  onNavigatePacks();
                }}
                className="inline-flex items-center gap-1 font-medium text-action-primary hover:underline"
              >
                <span>{pickerCopy.activatePacksCta}</span>
              </button>
            ) : null}
          </div>
        ) : (
          <div className="max-h-72 space-y-2 overflow-y-auto pr-0.5">
            {items.map((proc) => (
              <button
                key={proc.id}
                type="button"
                data-testid={`assistant-process-handoff-item-${proc.slug || proc.id}`}
                onClick={() => {
                  onSelectProcess(proc, contextText.slice(0, 140));
                  onOpenChange(false);
                }}
                className="flex w-full items-center justify-between gap-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] p-3 text-left transition-colors hover:border-[var(--color-badge-cobalt-border)] hover:bg-[var(--color-badge-cobalt-bg)]"
              >
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-text-primary">
                    {proc.title}
                  </div>
                  <div className="mt-0.5 text-[11px] text-text-secondary">
                    v{proc.version}
                    {proc.requiresHumanGate ? ` · ${pickerCopy.humanGateLabel}` : ""}
                  </div>
                </div>
                <span className="shrink-0 text-action-primary">
                  <OrciaIcon name="arrowRight" size={14} />
                </span>
              </button>
            ))}
          </div>
        )}
      </div>
    </OrciaDialog>
  );
}
