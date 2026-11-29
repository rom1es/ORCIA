import { OrciaDataCard, OrciaIcon } from "@orcia/ui";
import React from "react";
import {
  formatI18nTemplate,
  resolveDictionaryForFlag,
  resolveLocaleForFlag,
} from "../../i18n";
import { getInitialVsmSpec } from "./processStudioV2Data";

export interface ProcessesValueStreamOverviewCardProps {
  readonly isFr: boolean;
  readonly onOpenInteractiveVsm: (vsmId: string) => void;
  readonly workspaceId?: string;
  readonly vsmSummary?: {
    readonly id: string;
    readonly title: string;
    readonly subtitle: string;
  } | null;
  readonly vsmId?: string;
  readonly vsmTitle?: string;
  readonly vsmSubtitle?: string;
}

function sanitizeVsmDisplayLabel(raw: string | undefined, fallback: string): string {
  const cleaned = (raw ?? "").trim();
  if (!cleaned || /mon compte/i.test(cleaned)) {
    return fallback;
  }
  return cleaned;
}

export function ProcessesValueStreamOverviewCard({
  isFr,
  onOpenInteractiveVsm,
  workspaceId,
  vsmSummary,
  vsmId,
  vsmTitle,
  vsmSubtitle,
}: ProcessesValueStreamOverviewCardProps): React.ReactElement | null {
  if (workspaceId && vsmSummary === null) {
    return null;
  }
  const locale = resolveLocaleForFlag(isFr);
  const copy = resolveDictionaryForFlag(isFr).processStudioUi.hub;
  const vsmSpec = getInitialVsmSpec(locale);
  const effectiveVsmId = vsmSummary?.id ?? vsmId;
  const resolvedTitle = sanitizeVsmDisplayLabel(vsmSummary?.title ?? vsmTitle, vsmSpec.title);
  const resolvedSubtitle = sanitizeVsmDisplayLabel(
    vsmSummary?.subtitle ?? vsmSubtitle,
    vsmSpec.subtitle,
  );

  return (
    <OrciaDataCard
      testId="processes-hub-vsm-hero-card"
      title={`${resolvedTitle} — ${resolvedSubtitle}`}
      subtitle={copy.vsmOverviewSubtitle}
      metaBadge={
        <span
          style={{
            fontSize: "11px",
            fontWeight: 700,
            color: "var(--color-primary-cobalt)",
          }}
        >
          {copy.vsmOverviewEyebrow}
        </span>
      }
      actions={
        <button
          type="button"
          data-testid="open-interactive-vsm-btn"
          onClick={() => onOpenInteractiveVsm(effectiveVsmId ?? vsmSpec.id)}
          className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap"
        >
          <OrciaIcon name="compass" size={14} />
          <span>{copy.exploreFullVsmBtn}</span>
        </button>
      }
    >

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
          gap: "10px",
        }}
      >
        {vsmSpec.phases.map((phase) => (
          <div
            key={phase.num}
            data-testid={`vsm-hero-phase-${phase.num}`}
            className="rounded border p-2.5"
            style={{
              backgroundColor: "var(--color-bg-elevated)",
              borderColor: "var(--color-border-subtle)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span
                style={{
                  fontSize: "11px",
                  fontWeight: 700,
                  color: "var(--color-primary-cobalt)",
                }}
              >
                {formatI18nTemplate(copy.vsmPhaseStepsRangeTemplate, {
                  num: phase.num,
                  range: phase.steps_range,
                })}
              </span>
              <span style={{ fontSize: "11px", color: "var(--color-text-secondary)" }}>
                {phase.steps.length} {copy.vsmStepsCountUnit}
              </span>
            </div>
            <div style={{ fontWeight: 700, fontSize: "13.5px", marginTop: "2px" }}>
              {phase.name}
            </div>
            <div style={{ fontSize: "11.5px", color: "var(--color-text-secondary)", marginTop: "2px" }}>
              {phase.goal}
            </div>
          </div>
        ))}
      </div>
    </OrciaDataCard>
  );
}
