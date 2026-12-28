import { OrciaAlertBanner, OrciaButton } from "@orcia/ui";
import React from "react";
import { useShellNavigation } from "../../components/ShellContainer";
import { useI18n } from "../../i18n";
import {
  type ProcessDeepLinkKind,
  useProcessDeepLinkSpaceGuard,
} from "./useProcessDeepLinkSpaceGuard";

export interface ProcessDeepLinkGuardViewProps {
  readonly kind: ProcessDeepLinkKind;
  readonly resourceId: string;
  readonly searchWorkspaceId?: string;
  readonly children: (resolvedWorkspaceId: string) => React.ReactNode;
}

export function ProcessDeepLinkGuardView({
  kind,
  resourceId,
  searchWorkspaceId,
  children,
}: ProcessDeepLinkGuardViewProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.spaceScopedCapabilities.processDeepLinkGuard;
  const { navigateToRoute } = useShellNavigation();
  const { state, retry } = useProcessDeepLinkSpaceGuard({
    kind,
    resourceId,
    searchWorkspaceId,
  });

  const goCockpit = () => navigateToRoute("/cockpit");

  if (state.status === "hydrating") {
    return (
      <div
        data-testid="process-deep-link-hydrating"
        className="flex items-center justify-center p-8 text-sm"
        style={{ color: "var(--color-text-secondary)" }}
      >
        {copy.hydratingLabel}
      </div>
    );
  }

  if (state.status === "forbidden") {
    const isRun = state.scopeKind === "run";
    return (
      <div
        data-testid="process-deep-link-403"
        data-http-status="403"
        className="mx-auto max-w-xl p-6"
      >
        <OrciaAlertBanner tone="crimson" role="alert" testId="process-deep-link-403-banner">
          <div className="flex flex-col gap-2">
            <strong className="text-sm">
              {isRun ? copy.runAccessDeniedTitle : copy.spaceAccessDeniedTitle}
            </strong>
            <p className="m-0 text-xs">
              {isRun ? copy.runAccessDeniedBody : copy.spaceAccessDeniedBody}
            </p>
            <div>
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="process-deep-link-back-to-cockpit"
                onClick={goCockpit}
              >
                {`← ${copy.backToCockpitCta}`}
              </OrciaButton>
            </div>
          </div>
        </OrciaAlertBanner>
      </div>
    );
  }

  if (state.status === "not_found") {
    const isRun = state.scopeKind === "run";
    return (
      <div
        data-testid="process-deep-link-404"
        data-http-status="404"
        className="mx-auto max-w-xl p-6"
      >
        <OrciaAlertBanner tone="amber" role="alert" testId="process-deep-link-404-banner">
          <div className="flex flex-col gap-2">
            <strong className="text-sm">
              {isRun ? copy.runNotFoundTitle : copy.spaceNotFoundTitle}
            </strong>
            <p className="m-0 text-xs">
              {isRun ? copy.runNotFoundBody : copy.spaceNotFoundBody}
            </p>
            <div>
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="process-deep-link-back-to-cockpit"
                onClick={goCockpit}
              >
                {`← ${copy.backToCockpitCta}`}
              </OrciaButton>
            </div>
          </div>
        </OrciaAlertBanner>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div data-testid="process-deep-link-error" className="mx-auto max-w-xl p-6">
        <OrciaAlertBanner tone="crimson" role="alert" testId="process-deep-link-error-banner">
          <div className="flex flex-col gap-2">
            <strong className="text-sm">{copy.probeErrorTitle}</strong>
            <p className="m-0 text-xs">{state.message}</p>
            <div className="flex flex-wrap gap-2">
              <OrciaButton
                variant="primary"
                size="sm"
                testId="process-deep-link-retry-btn"
                onClick={retry}
              >
                {copy.retryCta}
              </OrciaButton>
              <OrciaButton
                variant="secondary"
                size="sm"
                testId="process-deep-link-back-to-cockpit"
                onClick={goCockpit}
              >
                {`← ${copy.backToCockpitCta}`}
              </OrciaButton>
            </div>
          </div>
        </OrciaAlertBanner>
      </div>
    );
  }

  return <>{children(state.resolvedWorkspaceId)}</>;
}

export function renderGuardedProcessDeepLink(params: {
  readonly kind: ProcessDeepLinkKind;
  readonly resourceId: string;
  readonly searchWorkspaceId?: string;
  readonly renderGranted: (resolvedWorkspaceId: string) => React.ReactNode;
}): React.ReactElement {
  return (
    <ProcessDeepLinkGuardView
      kind={params.kind}
      resourceId={params.resourceId}
      searchWorkspaceId={params.searchWorkspaceId}
    >
      {params.renderGranted}
    </ProcessDeepLinkGuardView>
  );
}
