import { OrciaAlertBanner } from "@orcia/ui";
import React, { useEffect, useMemo, useState } from "react";
import { useShellNavigation } from "../../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../../components/shellScopeOptions";
import { useOptionalPlatformSetup } from "../../../components/platformSetupStore";
import { useI18n } from "../../../i18n";
import { formatRfc9457ErrorToBanner } from "../../../lib/formatRfc9457ErrorToBanner";
import { useAuthSessionStore } from "../../../stores/authSessionStore";
import { buildProcessRouteWithWorkspace } from "../../spaces/spacePackScopeHelpers";
import { getInitialVsmSpec } from "../processStudioV2Data";
import { createProcessesApiClient } from "../studio/studioLabelsAndMappers";
import { mapApiVsmToUiSpec, type UiVsmSpec } from "./mapApiVsmToUiSpec";
import { ReturnLoopsSvgOverlay, type VsmReturnLoopItem } from "./ReturnLoopsSvgOverlay";
import { StepDetailSheet } from "./StepDetailSheet";
import {
  ValueStreamMapBannerAndDrawer,
  ValueStreamMapHeaderAndDrawer,
  type VsmComparisonMode,
} from "./ValueStreamMapHeaderAndDrawer";
import { ValueStreamMapPhaseGrid } from "./ValueStreamMapPhaseGrid";

export type { VsmComparisonMode };

export function ValueStreamMapView({
  vsmId,
  resolvedWorkspaceId,
}: {
  readonly vsmId?: string;
  readonly resolvedWorkspaceId?: string;
}) {
  const { locale, isFr, dictionary } = useI18n();
  const { activeScopeId, navigateToRoute } = useShellNavigation();
  const setupCtx = useOptionalPlatformSetup();
  const authEmail = useAuthSessionStore((s) => s.email);
  const copy = dictionary.processVsmExecutionUi.vsm;
  const localizedBaseVsm = useMemo(() => getInitialVsmSpec(locale), [locale]);
  const effectiveWsId =
    (resolvedWorkspaceId ?? "").trim() ||
    resolveEffectiveWorkspaceId(activeScopeId, setupCtx?.workspaces ?? [], authEmail);

  const targetVsmId = vsmId ?? localizedBaseVsm.id;
  const [vsm, setVsm] = useState<UiVsmSpec | null>(null);
  const [isLoadingVsm, setIsLoadingVsm] = useState<boolean>(true);
  const [vsmErrorBanner, setVsmErrorBanner] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setIsLoadingVsm(true);
    setVsmErrorBanner(null);
    createProcessesApiClient(locale)
      .getValueStreamMap(targetVsmId)
      .then((apiVsm) => {
        if (cancelled) return;
        if (apiVsm?.id) {
          setVsm(mapApiVsmToUiSpec(apiVsm, localizedBaseVsm));
        } else {
          setVsm(null);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return;
        }
        setVsm(null);
        const formatted = formatRfc9457ErrorToBanner(err, locale, copy.resourceLabel);
        setVsmErrorBanner(formatted.fullText);
      })
      .finally(() => {
        if (!cancelled) setIsLoadingVsm(false);
      });
    return () => {
      cancelled = true;
    };
  }, [targetVsmId, locale, copy.resourceLabel, localizedBaseVsm]);

  const allSteps = useMemo(
    () => (vsm ? vsm.phases.flatMap((phase) => phase.steps.map((step) => ({ ...step, phase }))) : []),
    [vsm],
  );
  const allLoops = ((vsm?.return_loops ?? []) as unknown as VsmReturnLoopItem[]);

  const [mode, setMode] = useState<VsmComparisonMode>("compare");
  const [selectedStepNum, setSelectedStepNum] = useState<string | null>("01");
  const [highlightedStepNum, setHighlightedStepNum] = useState<string | null>(null);
  const [showOpportunitiesDrawer, setShowOpportunitiesDrawer] = useState<boolean>(false);
  const [presentationMode, setPresentationMode] = useState<boolean>(false);

  const selectedStep = useMemo(
    () => allSteps.find((s) => s.num === selectedStepNum) ?? null,
    [allSteps, selectedStepNum],
  );

  // Keyboard navigation in Presentation Mode (← / → / Escape)
  useEffect(() => {
    const onKeyDown = (ev: KeyboardEvent) => {
      if (!presentationMode && !selectedStepNum) return;
      if (ev.key === "Escape") {
        setPresentationMode(false);
        return;
      }
      if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") {
        const currentIndex = allSteps.findIndex((s) => s.num === (selectedStepNum ?? "01"));
        if (currentIndex < 0) return;
        const delta = ev.key === "ArrowRight" ? 1 : -1;
        const nextIndex = (currentIndex + delta + allSteps.length) % allSteps.length;
        const nextStep = allSteps[nextIndex];
        if (nextStep) {
          setSelectedStepNum(nextStep.num);
          setHighlightedStepNum(nextStep.num);
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [allSteps, presentationMode, selectedStepNum]);

  const processesHubRoute = effectiveWsId
    ? `/spaces/${encodeURIComponent(effectiveWsId)}/processes`
    : "/processes";

  if (isLoadingVsm) {
    return (
      <div
        data-testid="vsm-loading"
        className="flex h-full min-h-0 flex-1 items-center justify-center bg-[var(--color-surface-bg)] p-8 text-sm"
        style={{ color: "var(--color-text-secondary)" }}
      >
        {dictionary.spaceScopedCapabilities.processDeepLinkGuard.hydratingLabel}
      </div>
    );
  }

  if (!vsm) {
    return (
      <section
        data-testid="vsm-interactive-view"
        data-vsm-id={targetVsmId}
        className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)] p-6"
      >
        {vsmErrorBanner ? (
          <OrciaAlertBanner tone="crimson" role="alert" testId="vsm-error-banner">
            {vsmErrorBanner}
          </OrciaAlertBanner>
        ) : null}
      </section>
    );
  }

  return (
    <section
      data-testid="vsm-interactive-view"
      data-vsm-id={vsmId ?? vsm.id}
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <ValueStreamMapHeaderAndDrawer
        vsm={vsm}
        mode={mode}
        presentationMode={presentationMode}
        copy={copy}
        alertSlot={
          vsmErrorBanner ? (
            <OrciaAlertBanner tone="crimson" role="alert" testId="vsm-error-banner">
              {vsmErrorBanner}
            </OrciaAlertBanner>
          ) : undefined
        }
        onNavigateHub={() => navigateToRoute(processesHubRoute)}
        onChangeMode={setMode}
        onToggleOpportunities={() => setShowOpportunitiesDrawer((prev) => !prev)}
        onTogglePresentation={() => setPresentationMode((prev) => !prev)}
      />

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="flex flex-col gap-4">
          <ValueStreamMapBannerAndDrawer
            vsm={vsm}
            showOpportunitiesDrawer={showOpportunitiesDrawer}
            copy={copy}
            onToggleOpportunities={() => setShowOpportunitiesDrawer((prev) => !prev)}
          />

          <ReturnLoopsSvgOverlay
            loops={allLoops}
            highlightedStepNum={highlightedStepNum ?? selectedStepNum}
            onSelectLoopStep={(fromNum, toNum) => {
              setSelectedStepNum(fromNum);
              setHighlightedStepNum(toNum);
            }}
            isFr={isFr}
          />

          <ValueStreamMapPhaseGrid
            phases={vsm.phases}
            mode={mode}
            selectedStepNum={selectedStepNum}
            copy={copy}
            onSelectStep={setSelectedStepNum}
            onHighlightStep={setHighlightedStepNum}
            onNavigateStudio={(wfId) =>
              navigateToRoute(
                buildProcessRouteWithWorkspace(`/processes/studio/${wfId}`, effectiveWsId),
              )
            }
          />

          {selectedStep ? (
            <StepDetailSheet
              step={selectedStep}
              allLoops={allLoops}
              onClose={() => setSelectedStepNum(null)}
              onOpenStudio={(wfId) =>
                navigateToRoute(
                  buildProcessRouteWithWorkspace(`/processes/studio/${wfId}`, effectiveWsId),
                )
              }
              onExecuteWorkflow={(wfId) =>
                navigateToRoute(
                  buildProcessRouteWithWorkspace(`/processes/studio/${wfId}`, effectiveWsId),
                )
              }
              isFr={isFr}
            />
          ) : null}
        </div>
      </div>
    </section>
  );
}
