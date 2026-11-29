import React from "react";
import { OrciaDataCard } from "./OrciaDataCard";

export interface SpaceGovernedMcpExposureLabels {
  readonly mcpExposureHeading: string;
  readonly exposeMcpToggleLabel: string;
  readonly mcpIdeBadge: string;
  readonly ipProtectionNotice: string;
  readonly exposedCapabilityLabels?: Readonly<Record<string, string>>;
  readonly exposedAgentCapabilityPrefix?: string;
}

export interface SpaceGovernedMcpExposureCardProps {
  readonly mcpExposed: boolean;
  readonly exposedToolNames: readonly string[];
  readonly labels: SpaceGovernedMcpExposureLabels;
  readonly isSavingMcp?: boolean;
  readonly disabled?: boolean;
  readonly onToggleMcpExposure?: (nextExposed: boolean) => void;
}

function formatReadableCapability(
  toolName: string,
  labels: SpaceGovernedMcpExposureLabels,
): string {
  const mapped = labels.exposedCapabilityLabels?.[toolName];
  if (mapped) return mapped;
  if (toolName.startsWith("agent.") && labels.exposedAgentCapabilityPrefix) {
    return `${labels.exposedAgentCapabilityPrefix} ${toolName.slice("agent.".length)}`;
  }
  return toolName;
}

export const SpaceGovernedMcpExposureCard: React.FC<SpaceGovernedMcpExposureCardProps> = ({
  mcpExposed,
  exposedToolNames,
  labels,
  isSavingMcp = false,
  disabled = false,
  onToggleMcpExposure,
}) => {
  return (
    <OrciaDataCard
      testId="governed-mcp-exposure-panel"
      icon="desktop"
      title={labels.mcpExposureHeading}
      metaBadge={
        <span className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] px-2 py-0.5 text-[11px]">
          {labels.mcpIdeBadge}
        </span>
      }
    >
      <label className="inline-flex items-center gap-2 text-xs font-medium">
        <input
          type="checkbox"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          disabled={isSavingMcp || disabled}
          checked={mcpExposed}
          data-testid="toggle-mcp-exposure-checkbox"
          onChange={(e) => onToggleMcpExposure?.(e.target.checked)}
        />
        <span>{labels.exposeMcpToggleLabel}</span>
      </label>
      <p className="text-[11px] text-[var(--orcia-text-secondary)]">
        {labels.ipProtectionNotice}
      </p>
      <div className="flex flex-wrap gap-1.5">
        {exposedToolNames.map((t) => (
          <span
            key={t}
            data-testid={`exposed-mcp-tool-${t}`}
            className="rounded-full border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-secondary)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--orcia-text-primary)]"
          >
            {formatReadableCapability(t, labels)}
          </span>
        ))}
      </div>
    </OrciaDataCard>
  );
};
