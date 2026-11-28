import React from "react";
import type { AiModelsHubDictionary } from "../../../i18n/locales/ai_models_hub_labels";

export interface AiModelSupportsToolsFieldProps {
  readonly labels: AiModelsHubDictionary;
  readonly effectiveSupportsTools: boolean;
  readonly supportsToolsOverride: boolean | null;
  readonly onToggleOverride: (next: boolean) => void;
  readonly onResetToAuto: () => void;
}

export function AiModelSupportsToolsField({
  labels,
  effectiveSupportsTools,
  supportsToolsOverride,
  onToggleOverride,
  onResetToAuto,
}: AiModelSupportsToolsFieldProps): React.ReactElement {
  const isOverridden = supportsToolsOverride !== null;
  return (
    <div
      data-testid="ai-model-supports-tools-field"
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "6px",
        padding: "8px 10px",
        borderRadius: "var(--radius-sm)",
        border: "1px solid var(--color-border)",
        backgroundColor: "var(--color-bg-elevated)",
        fontSize: "12px",
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span style={{ fontWeight: 600 }}>{labels.supportsToolsLabel}</span>
        <div className="flex items-center gap-2">
          <span
            data-testid="ai-model-supports-tools-mode"
            className="rounded px-2 py-0.5 text-[11px] font-medium"
            style={{
              backgroundColor: isOverridden
                ? "var(--color-action-primary-subtle)"
                : "var(--color-surface-card)",
              color: isOverridden
                ? "var(--color-primary-cobalt)"
                : "var(--color-muted-foreground)",
              border: "1px solid var(--color-border)",
            }}
          >
            {isOverridden ? labels.supportsToolsModeOverride : labels.supportsToolsModeAuto}
          </span>
          {isOverridden && (
            <button
              type="button"
              data-testid="ai-model-supports-tools-reset-btn"
              onClick={onResetToAuto}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {labels.supportsToolsResetAutoBtn}
            </button>
          )}
        </div>
      </div>

      <label className="flex cursor-pointer items-center gap-2 text-xs">
        <input
          type="checkbox"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          data-testid="ai-model-supports-tools-toggle"
          checked={effectiveSupportsTools}
          onChange={(e) => onToggleOverride(e.target.checked)}
        />
        <span>{labels.supportsToolsToggleLabel}</span>
      </label>

      <span style={{ fontSize: "11px", color: "var(--color-muted-foreground)" }}>
        {effectiveSupportsTools ? labels.supportsToolsEnabledHint : labels.supportsToolsDisabledHint}
      </span>
    </div>
  );
}
