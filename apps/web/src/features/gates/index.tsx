import { OrciaAlertBanner } from "@orcia/ui";
import React, { useCallback, useState } from "react";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { resolveGlobalScopeLabel } from "../../components/platformSetupWorkspaces";
import { useShellNavigation } from "../../components/ShellContainer";
import { resolveEffectiveWorkspaceId } from "../../components/shellScopeOptions";
import { useI18n } from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";
import {
  type AlertFeedback,
  type AlertFeedbackInput,
  normalizeAlertFeedback,
} from "../shared/alertFeedback";
import { GatesAdaptiveHumanReviewSection } from "./GatesAdaptiveHumanReviewSection";

export interface GatesFeaturePanelProps {
  readonly workspaceId?: string;
}

export function GatesFeaturePanel({ workspaceId }: GatesFeaturePanelProps = {}) {
  const { dictionary, isFr } = useI18n();
  const gatesPanel = dictionary.featureCockpitGates.gates.panel;
  const { workspaces, scopes, isInitialLoading } = usePlatformSetup();
  const { activeScopeId, navigateToRoute } = useShellNavigation();
  const authEmail = useAuthSessionStore((s) => s.email);
  const activeScopeNode = scopes.find((s) => s.id === activeScopeId);
  const resolvedWsId =
    workspaceId?.trim() || resolveEffectiveWorkspaceId(activeScopeId, workspaces, authEmail);
  const activeWorkspace = workspaces.find(
    (w) => w.workspaceId === resolvedWsId || w.slug === resolvedWsId,
  );
  const scopeDisplayName = workspaceId
    ? activeWorkspace?.name ?? resolvedWsId
    : activeScopeNode?.name ?? resolveGlobalScopeLabel(isFr);
  const processesTargetRoute = workspaceId
    ? `/spaces/${encodeURIComponent(workspaceId)}/processes`
    : "/processes";

  const [actionFeedback, setActionFeedbackRaw] = useState<AlertFeedback | null>(null);
  const [pendingReviewsCount, setPendingReviewsCount] = useState<number>(0);
  const hasPendingReviews = pendingReviewsCount > 0;
  const setActionFeedback = useCallback((next: AlertFeedbackInput) => {
    setActionFeedbackRaw(normalizeAlertFeedback(next));
  }, []);

  return (
    <div
      data-testid="gates-dedicated-review-page"
      style={{ display: "flex", flexDirection: "column", gap: "16px" }}
    >
      {actionFeedback ? (
        <OrciaAlertBanner
          tone={actionFeedback.tone}
          role={actionFeedback.tone === "crimson" ? "alert" : "status"}
          testId="gates-action-feedback-banner"
        >
          {actionFeedback.message}
        </OrciaAlertBanner>
      ) : null}

      <div
        data-testid="gates-active-scope-badge"
        className="flex flex-wrap items-center justify-between gap-2 rounded border px-3 py-1.5 text-xs"
        style={{
          backgroundColor: "var(--color-bg-elevated)",
          borderColor: "var(--color-border-subtle)",
          color: "var(--color-text-secondary)",
        }}
      >
        <span>
          {gatesPanel.activeScopeLabel}{" "}
          <strong style={{ color: "var(--color-text-primary)" }}>
            {scopeDisplayName}
          </strong>
        </span>
      </div>

      {/* Dedicated Focus View: 4-block briefing, chunk validation, <15s guard & staged Jira */}
      <GatesAdaptiveHumanReviewSection
        activeWorkspaceId={activeWorkspace?.workspaceId ?? (workspaceId?.trim() || undefined)}
        accessMode={activeWorkspace?.accessMode}
        isWorkspaceHydrating={isInitialLoading}
        isFr={isFr}
        onFeedback={setActionFeedback}
        onPendingCountChange={setPendingReviewsCount}
      />

      {!hasPendingReviews ? (
        <div
          data-testid="gates-empty-state-panel"
          className="orcia-bento-card"
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "12px",
          }}
        >
          <div>
            <strong>{gatesPanel.emptyTitle}</strong>
            <p
              style={{
                margin: "4px 0 0 0",
                fontSize: "13px",
                color: "var(--color-muted-foreground)",
              }}
            >
              {gatesPanel.emptyDescription}
            </p>
          </div>
          <button
            type="button"
            data-testid="gates-open-settings-btn"
            onClick={() => navigateToRoute(processesTargetRoute)}
            style={{
              padding: "7px 14px",
              borderRadius: "var(--radius-sm)",
              border: "none",
              backgroundColor: "var(--color-primary-cobalt)",
              color: "var(--color-primary-foreground)",
              fontWeight: 600,
              cursor: "pointer",
            }}
          >
            {gatesPanel.openProcessesBtn}
          </button>
        </div>
      ) : null}
    </div>
  );
}
