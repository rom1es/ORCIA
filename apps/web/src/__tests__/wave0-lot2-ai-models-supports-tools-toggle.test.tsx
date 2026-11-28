import type { AiModelMappingItemResponse } from "@orcia/api-client";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AiModelConfigModal } from "../features/admin/ai-models/AiModelConfigModal";
import { I18nProvider } from "../i18n";
import { AI_MODELS_HUB_EN, AI_MODELS_HUB_FR } from "../i18n/locales/ai_models_hub_labels";
import { inferFrontendSupportsToolsDefault } from "../routes/settingsAiModelsPresets";

afterEach(() => {
  cleanup();
});

const tierLabels = {
  tierLabel: "Tier",
  effortLabel: "Effort",
  simpleBadge: "Simple",
  mediumBadge: "Standard",
  complexBadge: "Deep",
  autoBadge: "Auto",
  effortDefault: "Default",
  effortFast: "Fast",
  effortBalanced: "Balanced",
  effortDeep: "Deep",
};

const baseGeminiMapping: AiModelMappingItemResponse = {
  id: "0195f000-0000-7000-8300-000000000101",
  scope_level: "GLOBAL",
  scope_id: "",
  display_name: "Google Gemini",
  inference_tier: "medium",
  effort: "balanced",
  provider_slug: "google gemini",
  model_family: "Google Gemini",
  model_name: "gemini-2.5-flash",
  fallback_model_name: null,
  endpoint_uri: "https://generativelanguage.googleapis.com/v1beta",
  auth_mode: "api_key",
  protocol_mode: "gemini_native",
  usage: "chat",
  supports_tools: true,
  supports_tools_override: true,
  env_var_name: null,
  fallback_order: 1,
  max_tokens_budget: 4096,
  max_cost_usd: 10,
  is_active: true,
  draining: false,
  health_status: "OPERATIONAL",
  last_tested_at: null,
  last_latency_ms: 42,
  created_at: "2026-11-28T10:00:00Z",
  updated_at: "2026-11-28T10:00:00Z",
  secret_status: { configured: true, fingerprint: "sha256:aa", masked_hint: "••••1234", updated_at: "2026-11-28T10:00:00Z", updated_by: "admin" },
};

describe("Wave 0 Lot 0.2 (D8) — AI Tool-Calling Inference & Admin Toggle", () => {
  it("infers true for Gemini native & Ollama /v1 or bare host, false for /api/chat, embeddings, and interactions-only models", () => {
    expect(
      inferFrontendSupportsToolsDefault({
        usage: "chat",
        modelFamily: "Google Gemini",
        endpointUri: "https://generativelanguage.googleapis.com/v1beta",
        protocolMode: "gemini_native",
        modelName: "gemini-2.5-flash",
      }),
    ).toBe(true);
    expect(
      inferFrontendSupportsToolsDefault({
        usage: "chat",
        modelFamily: "Ollama",
        endpointUri: "http://localhost:11434",
        protocolMode: "openai_compatible",
        modelName: "llama3.2",
      }),
    ).toBe(true);
    expect(
      inferFrontendSupportsToolsDefault({
        usage: "chat",
        modelFamily: "Ollama",
        endpointUri: "http://localhost:11434/api/chat",
        protocolMode: "openai_compatible",
        modelName: "llama3.2",
      }),
    ).toBe(false);
    expect(
      inferFrontendSupportsToolsDefault({
        usage: "chat",
        modelFamily: "Google Gemini",
        endpointUri: "https://generativelanguage.googleapis.com/v1beta",
        protocolMode: "gemini_native",
        modelName: "deep-research-pro-preview",
      }),
    ).toBe(false);
    expect(
      inferFrontendSupportsToolsDefault({
        usage: "embedding",
        modelFamily: "OpenAI",
        endpointUri: "https://api.openai.com/v1",
        protocolMode: "openai_compatible",
        modelName: "text-embedding-3-large",
      }),
    ).toBe(false);
  });

  it("exposes supports_tools_override toggle in create & edit modes (including explicit null reset and EN labels)", async () => {
    const onSubmitCreate = vi.fn().mockResolvedValue(true);
    const onSubmitPatch = vi.fn().mockResolvedValue(true);

    const { rerender } = render(
      <I18nProvider initialLocale="fr">
        <AiModelConfigModal
          open={true}
          onOpenChange={vi.fn()}
          mode="create"
          initialMapping={null}
          labels={AI_MODELS_HUB_FR}
          tierLabels={tierLabels}
          isFr={true}
          onSubmitCreate={onSubmitCreate}
          onSubmitPatch={onSubmitPatch}
        />
      </I18nProvider>,
    );

    fireEvent.click(screen.getByTestId("llm-provider-preset-google"));
    const toggle = screen.getByTestId("ai-model-supports-tools-toggle") as HTMLInputElement;
    expect(toggle.checked).toBe(true);
    expect(screen.getByTestId("ai-model-supports-tools-mode").textContent).toBe("Détection auto");

    // Admin forces supports_tools_override=false on create
    fireEvent.click(toggle);
    expect(toggle.checked).toBe(false);
    expect(screen.getByTestId("ai-model-supports-tools-mode").textContent).toBe("Forcé admin");
    fireEvent.change(screen.getByTestId("ai-model-primary-model-input"), { target: { value: "gemini-2.5-flash" } });
    fireEvent.click(screen.getByTestId("save-ai-model-btn"));

    await waitFor(() => expect(onSubmitCreate).toHaveBeenCalledTimes(1));
    expect(onSubmitCreate.mock.calls[0]?.[0]?.supports_tools_override).toBe(false);

    // Edit mode in EN: starts overridden=true, reset to auto -> PATCH sends explicit null
    rerender(
      <I18nProvider initialLocale="en">
        <AiModelConfigModal
          open={true}
          onOpenChange={vi.fn()}
          mode="edit"
          initialMapping={baseGeminiMapping}
          labels={AI_MODELS_HUB_EN}
          tierLabels={tierLabels}
          isFr={false}
          onSubmitCreate={onSubmitCreate}
          onSubmitPatch={onSubmitPatch}
        />
      </I18nProvider>,
    );

    expect(screen.getByTestId("ai-model-supports-tools-mode").textContent).toBe("Admin override");
    const resetBtn = screen.getByTestId("ai-model-supports-tools-reset-btn");
    fireEvent.click(resetBtn);
    expect(screen.getByTestId("ai-model-supports-tools-mode").textContent).toBe("Auto-detected");
    expect((screen.getByTestId("ai-model-supports-tools-toggle") as HTMLInputElement).checked).toBe(true);
    fireEvent.click(screen.getByTestId("save-ai-model-btn"));

    await waitFor(() => expect(onSubmitPatch).toHaveBeenCalledTimes(1));
    const patchPayload = onSubmitPatch.mock.calls[0]?.[1];
    expect(patchPayload).toHaveProperty("supports_tools_override", null);

    // Switching to embedding hides the chat tool-calling field
    fireEvent.click(screen.getByTestId("ai-model-usage-embedding-btn"));
    expect(screen.queryByTestId("ai-model-supports-tools-field")).toBeNull();
  });
});
