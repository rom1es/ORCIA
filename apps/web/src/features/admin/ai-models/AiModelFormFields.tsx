import {
  EffortSelector,
  type DiscoveredModelOption,
  type InferenceTierAndEffortLabels,
  type UiInferenceEffort,
  type UiInferenceTier,
} from "@orcia/ui";
import React from "react";
import type { AiModelsHubDictionary } from "../../../i18n/locales/ai_models_hub_labels";
import {
  AI_PROVIDER_PRESETS,
  GOOGLE_GEMINI_NATIVE_ENDPOINT,
  GOOGLE_GEMINI_OPENAI_ENDPOINT,
  detectGoogleGeminiProtocolMode,
} from "../../../routes/settingsAiModelsPresets";
import {
  AiModelAuthAndEndpointFields,
  aiModelInputStyle,
} from "./AiModelAuthAndEndpointFields";
import { AiModelSupportsToolsField } from "./AiModelSupportsToolsField";

export { aiModelInputStyle };

export interface AiModelFormFieldsProps {
  readonly mode: "create" | "edit" | "rotate-key";
  readonly labels: AiModelsHubDictionary;
  readonly tierLabels: InferenceTierAndEffortLabels;
  readonly modelFamily: string;
  readonly setModelFamily: (val: string) => void;
  readonly displayName: string;
  readonly setDisplayName: (val: string) => void;
  readonly primaryModel: string;
  readonly setPrimaryModel: (val: string) => void;
  readonly fallbackModel: string;
  readonly setFallbackModel: (val: string) => void;
  readonly endpointUri: string;
  readonly setEndpointUri: (val: string) => void;
  readonly authMode: "api_key" | "env_var" | "none_local";
  readonly setAuthMode: (val: "api_key" | "env_var" | "none_local") => void;
  readonly envVarName: string;
  readonly setEnvVarName: (val: string) => void;
  readonly rawApiKey: string;
  readonly setRawApiKey: (val: string) => void;
  readonly selectedTier: UiInferenceTier;
  readonly setSelectedTier: (val: UiInferenceTier) => void;
  readonly selectedEffort: UiInferenceEffort;
  readonly setSelectedEffort: (val: UiInferenceEffort) => void;
  readonly isGemini: boolean;
  readonly usage: "chat" | "embedding";
  readonly setUsage: (val: "chat" | "embedding") => void;
  readonly discoveredModels?: readonly DiscoveredModelOption[];
  readonly isDiscovering?: boolean;
  readonly discoveryError?: string | null;
  readonly onRefreshDiscovery?: () => void;
  readonly effectiveSupportsTools: boolean;
  readonly supportsToolsOverride: boolean | null;
  readonly onToggleSupportsToolsOverride: (next: boolean) => void;
  readonly onResetSupportsToolsOverride: () => void;
}

export function AiModelFormFields({
  mode,
  labels,
  tierLabels,
  modelFamily,
  setModelFamily,
  displayName,
  setDisplayName,
  primaryModel,
  setPrimaryModel,
  fallbackModel,
  setFallbackModel,
  endpointUri,
  setEndpointUri,
  authMode,
  setAuthMode,
  envVarName,
  setEnvVarName,
  rawApiKey,
  setRawApiKey,
  selectedTier,
  setSelectedTier,
  selectedEffort,
  setSelectedEffort,
  isGemini,
  usage,
  setUsage,
  discoveredModels = [],
  isDiscovering = false,
  discoveryError = null,
  onRefreshDiscovery,
  effectiveSupportsTools,
  supportsToolsOverride,
  onToggleSupportsToolsOverride,
  onResetSupportsToolsOverride,
}: AiModelFormFieldsProps): React.ReactElement {
  const tierDisplayNames: Record<UiInferenceTier, string> = {
    simple: tierLabels.simpleBadge,
    medium: tierLabels.mediumBadge,
    complex: tierLabels.complexBadge,
    auto: tierLabels.autoBadge,
  };

  const geminiProtocolMode = isGemini
    ? detectGoogleGeminiProtocolMode(endpointUri)
    : null;

  return (
    <>
      {mode === "create" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <span style={{ fontSize: "12px", fontWeight: 600 }}>{labels.providerLabel} :</span>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
            {AI_PROVIDER_PRESETS.map((preset) => (
              <button
                key={preset.id}
                type="button"
                data-testid={`llm-provider-preset-${preset.id}`}
                onClick={() => {
                  setModelFamily(preset.familyValue);
                  setEndpointUri(preset.defaultEndpointUrl);
                  setAuthMode(preset.defaultAuthMode as "api_key" | "env_var" | "none_local");
                  setDisplayName(`${preset.label} (${tierDisplayNames[selectedTier] ?? selectedTier})`);
                }}
                style={{
                  padding: "3px 9px",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--color-border)",
                  backgroundColor:
                    modelFamily.toLowerCase() === preset.familyValue.toLowerCase()
                      ? "var(--color-action-primary-subtle)"
                      : "var(--color-surface-card)",
                  color: "var(--color-foreground)",
                  fontSize: "11px",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {isGemini && (
        <div
          data-testid="google-gemini-protocol-mode-selector"
          style={{
            display: "flex",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "8px",
            padding: "8px 10px",
            borderRadius: "var(--radius-sm)",
            border: "1px solid var(--color-border)",
            backgroundColor: "var(--color-bg-elevated)",
            fontSize: "12px",
          }}
        >
          <span style={{ fontWeight: 600 }}>{labels.geminiProtocolLabel} :</span>
          <button
            type="button"
            data-testid="google-gemini-mode-native-btn"
            aria-pressed={geminiProtocolMode === "native"}
            onClick={() => setEndpointUri(GOOGLE_GEMINI_NATIVE_ENDPOINT)}
            className="orcia-ds-btn orcia-ds-btn-secondary"
          >
            {labels.geminiModeB}
          </button>
          <button
            type="button"
            data-testid="google-gemini-mode-openai-btn"
            aria-pressed={geminiProtocolMode === "openai"}
            onClick={() => setEndpointUri(GOOGLE_GEMINI_OPENAI_ENDPOINT)}
            className="orcia-ds-btn orcia-ds-btn-secondary"
          >
            {labels.geminiModeA}
          </button>
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
        <span style={{ fontSize: "12px", fontWeight: 600 }}>{labels.usageLabel} :</span>
        <div style={{ display: "flex", gap: "8px" }}>
          <button
            type="button"
            data-testid="ai-model-usage-chat-btn"
            onClick={() => setUsage("chat")}
            style={{
              padding: "6px 12px",
              borderRadius: "var(--radius-sm)",
              border: `1px solid ${usage === "chat" ? "var(--color-primary-cobalt)" : "var(--color-border)"}`,
              backgroundColor:
                usage === "chat" ? "var(--color-action-primary-subtle)" : "var(--color-surface-card)",
              color: usage === "chat" ? "var(--color-primary-cobalt)" : "var(--color-foreground)",
              fontWeight: usage === "chat" ? 600 : 400,
              cursor: "pointer",
              fontSize: "12px",
            }}
          >
            {labels.usageChat}
          </button>
          <button
            type="button"
            data-testid="ai-model-usage-embedding-btn"
            disabled={modelFamily.toLowerCase() === "anthropic"}
            onClick={() => {
              if (modelFamily.toLowerCase() !== "anthropic") {
                setUsage("embedding");
              }
            }}
            style={{
              padding: "6px 12px",
              borderRadius: "var(--radius-sm)",
              border: `1px solid ${usage === "embedding" ? "var(--color-primary-cobalt)" : "var(--color-border)"}`,
              backgroundColor:
                usage === "embedding"
                  ? "var(--color-action-primary-subtle)"
                  : "var(--color-surface-card)",
              color:
                usage === "embedding" ? "var(--color-primary-cobalt)" : "var(--color-foreground)",
              fontWeight: usage === "embedding" ? 600 : 400,
              cursor: modelFamily.toLowerCase() === "anthropic" ? "not-allowed" : "pointer",
              opacity: modelFamily.toLowerCase() === "anthropic" ? 0.5 : 1,
              fontSize: "12px",
            }}
          >
            {labels.usageEmbedding}
          </button>
        </div>
        {modelFamily.toLowerCase() === "anthropic" && (
          <span
            data-testid="anthropic-no-embedding-warning"
            style={{ fontSize: "11px", color: "var(--color-muted-foreground)" }}
          >
            {labels.anthropicNoEmbeddingWarning}
          </span>
        )}
      </div>

      {usage === "chat" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <EffortSelector
            selectedTier={selectedTier}
            selectedEffort={selectedEffort}
            labels={tierLabels}
            onTierChange={setSelectedTier}
            onEffortChange={setSelectedEffort}
          />
          <p
            data-testid="ai-model-tier-effort-helper"
            style={{
              margin: 0,
              fontSize: "11px",
              lineHeight: 1.4,
              color: "var(--color-muted-foreground)",
            }}
          >
            {labels.tierEffortHelper}
          </p>
        </div>
      )}

      <label style={{ display: "flex", flexDirection: "column", gap: "4px", fontSize: "12px" }}>
        <span style={{ fontWeight: 600 }}>{labels.displayNameLabel}</span>
        <input
          type="text"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          data-testid="ai-model-display-name-input"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
          placeholder={labels.displayNamePlaceholder}
          style={aiModelInputStyle}
        />
      </label>

      <AiModelAuthAndEndpointFields
        mode={mode}
        labels={labels}
        modelFamily={modelFamily}
        primaryModel={primaryModel}
        setPrimaryModel={setPrimaryModel}
        fallbackModel={fallbackModel}
        setFallbackModel={setFallbackModel}
        endpointUri={endpointUri}
        setEndpointUri={setEndpointUri}
        authMode={authMode}
        setAuthMode={setAuthMode}
        envVarName={envVarName}
        setEnvVarName={setEnvVarName}
        rawApiKey={rawApiKey}
        setRawApiKey={setRawApiKey}
        usage={usage}
        discoveredModels={discoveredModels}
        isDiscovering={isDiscovering}
        discoveryError={discoveryError}
        onRefreshDiscovery={onRefreshDiscovery}
      />

      {usage === "chat" && (
        <AiModelSupportsToolsField
          labels={labels}
          effectiveSupportsTools={effectiveSupportsTools}
          supportsToolsOverride={supportsToolsOverride}
          onToggleOverride={onToggleSupportsToolsOverride}
          onResetToAuto={onResetSupportsToolsOverride}
        />
      )}
    </>
  );
}
