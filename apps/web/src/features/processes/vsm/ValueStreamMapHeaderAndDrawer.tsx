import {
  OrciaIcon,
  OrciaIntegratedPageHeader,
  OrciaTabStrip,
  StatusBadge,
} from "@orcia/ui";
import React from "react";
import { formatI18nTemplate } from "../../../i18n";
import type { ProcessVsmExecutionUiDictionary } from "../../../i18n/locales/process_vsm_execution_ui_labels";
import type { UiVsmSpec } from "./mapApiVsmToUiSpec";

export type VsmComparisonMode = "today" | "tomorrow" | "compare";

export function ValueStreamMapHeaderAndDrawer({
  vsm,
  mode,
  presentationMode,
  copy,
  alertSlot,
  onNavigateHub,
  onChangeMode,
  onToggleOpportunities,
  onTogglePresentation,
}: {
  readonly vsm: UiVsmSpec;
  readonly mode: VsmComparisonMode;
  readonly presentationMode: boolean;
  readonly copy: ProcessVsmExecutionUiDictionary["vsm"];
  readonly alertSlot?: React.ReactNode;
  readonly onNavigateHub: () => void;
  readonly onChangeMode: (nextMode: VsmComparisonMode) => void;
  readonly onToggleOpportunities: () => void;
  readonly onTogglePresentation: () => void;
}): React.JSX.Element {
  return (
    <OrciaIntegratedPageHeader
      testId="vsm-page-header"
      icon="processes"
      title={`${vsm.title} — ${vsm.subtitle}`}
      contextBadge={
        <StatusBadge
          tone="cobalt"
          monospace
          label={`${vsm.id} · v${vsm.version}`}
        />
      }
      secondaryActions={
        <>
          <button
            type="button"
            data-testid="vsm-back-to-hub-btn"
            onClick={onNavigateHub}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap"
          >
            {copy.backToHubBtn}
          </button>
          <button
            type="button"
            data-testid="vsm-toggle-opportunities-drawer-btn"
            onClick={onToggleOpportunities}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap"
          >
            {formatI18nTemplate(copy.opportunitiesBtnTemplate, {
              count: vsm.opportunities.length,
            })}
          </button>
        </>
      }
      primaryAction={
        <button
          type="button"
          data-testid="vsm-toggle-presentation-mode-btn"
          onClick={onTogglePresentation}
          className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap"
        >
          {presentationMode ? copy.exitPresentationBtn : copy.enterPresentationBtn}
        </button>
      }
      tabs={
        <OrciaTabStrip<VsmComparisonMode>
          testId="vsm-comparison-mode-switcher"
          ariaLabel={copy.modeSwitcherAriaLabel}
          variant="underline"
          activeTabId={mode}
          onSelectTab={onChangeMode}
          tabs={[
            { key: "today", label: copy.modeToday, testId: "vsm-mode-today" },
            { key: "tomorrow", label: copy.modeTomorrow, testId: "vsm-mode-tomorrow" },
            { key: "compare", label: copy.modeCompare, testId: "vsm-mode-compare" },
          ]}
        />
      }
      alertSlot={alertSlot}
    />
  );
}

export function ValueStreamMapBannerAndDrawer({
  vsm,
  showOpportunitiesDrawer,
  copy,
  onToggleOpportunities,
}: {
  readonly vsm: UiVsmSpec;
  readonly showOpportunitiesDrawer: boolean;
  readonly copy: ProcessVsmExecutionUiDictionary["vsm"];
  readonly onToggleOpportunities: () => void;
}): React.JSX.Element {
  return (
    <>
      <div
        data-testid="vsm-knowledge-base-banner"
        className="rounded-xl border p-3"
        style={{
          backgroundColor: "var(--color-ontology-bg)",
          borderColor: "var(--color-ontology-cyan)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "8px",
        }}
      >
        <div>
          <strong style={{ fontSize: "13px", color: "var(--color-ontology-cyan)", display: "inline-flex", alignItems: "center", gap: "6px" }}>
            <OrciaIcon name="books" size={14} />
            <span>{vsm.knowledge_base.title}</span>
          </strong>
          <div style={{ fontSize: "12px", color: "var(--color-text-secondary)" }}>
            {vsm.knowledge_base.description}
          </div>
        </div>
        <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
          {vsm.knowledge_base.feeds_steps.map((stepNum) => (
            <span
              key={stepNum}
              className="rounded px-2 py-0.5 text-xs font-semibold"
              style={{
                backgroundColor: "var(--color-surface-card)",
                color: "var(--color-ontology-cyan)",
                fontFamily: "var(--font-mono)",
              }}
            >
              {formatI18nTemplate(copy.feedsStepTemplate, { step: stepNum })}
            </span>
          ))}
        </div>
      </div>

      {showOpportunitiesDrawer ? (
        <div
          data-testid="vsm-opportunities-drawer"
          className="rounded-xl border border-[var(--color-border-subtle)] bg-[var(--color-surface-card)] p-4"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "10px",
            borderLeft: "4px solid var(--color-arbitration-amber)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 style={{ margin: 0, fontSize: "15px" }}>{copy.opportunitiesDrawerTitle}</h3>
            <button
              type="button"
              data-testid="vsm-close-opportunities-drawer-btn"
              onClick={onToggleOpportunities}
              className="orcia-ds-btn-secondary"
            >
              {copy.closeBtn}
            </button>
          </div>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
              gap: "10px",
            }}
          >
            {vsm.opportunities.map((opp, idx) => (
              <div
                key={`${opp.priority}-${idx}`}
                data-testid={`vsm-opportunity-card-${idx}`}
                className="rounded border p-2.5 text-xs"
                style={{
                  backgroundColor: "var(--color-bg-elevated)",
                  borderColor: "var(--color-border-subtle)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span
                    className="rounded px-1.5 py-0.5 font-bold"
                    style={{
                      backgroundColor: "var(--color-arbitration-bg)",
                      color: "var(--color-arbitration-amber)",
                      fontFamily: "var(--font-mono)",
                    }}
                  >
                    {opp.priority} · {opp.target_steps}
                  </span>
                </div>
                <div style={{ fontWeight: 700, marginTop: "4px", fontSize: "13px" }}>
                  {opp.title}
                </div>
                <div style={{ color: "var(--color-text-secondary)", marginTop: "3px" }}>
                  {opp.description}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </>
  );
}
