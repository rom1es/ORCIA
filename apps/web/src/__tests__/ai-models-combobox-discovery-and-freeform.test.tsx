import type { AiModelMappingItemResponse } from "@orcia/api-client";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AiModelConfigModal } from "../features/admin/ai-models/AiModelConfigModal";
import { AI_MODELS_HUB_FR } from "../i18n/locales/ai_models_hub_labels";
import * as presets from "../routes/settingsAiModelsPresets";

const mockTierLabels = {
  tierLabel: "Palier Cognitif",
  effortLabel: "Effort",
  simpleBadge: "Simple",
  mediumBadge: "Standard",
  complexBadge: "Approfondi",
  autoBadge: "Automatique",
  effortDefault: "Par défaut",
  effortFast: "Rapide",
  effortBalanced: "Équilibré",
  effortDeep: "Approfondi",
};

describe("Story 19.2 — AI Models Combobox Discovery, Filtering & Freeform Input (D2)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("allows freeform typing in primary and fallback model comboboxes without restrictions", async () => {
    const handleSubmitCreate = vi.fn().mockResolvedValue(true);
    const handleOpenChange = vi.fn();

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={handleOpenChange}
        mode="create"
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={handleSubmitCreate}
        onSubmitPatch={vi.fn()}
      />,
    );

    const primaryInput = screen.getByTestId("ai-model-primary-model-input") as HTMLInputElement;
    const fallbackInput = screen.getByTestId("ai-model-fallback-model-input") as HTMLInputElement;

    // Freeform typing in primary model
    fireEvent.change(primaryInput, { target: { value: "my-unlisted-custom-model:latest" } });
    expect(primaryInput.value).toBe("my-unlisted-custom-model:latest");

    // Freeform typing in fallback model
    fireEvent.change(fallbackInput, { target: { value: "backup-vllm-model" } });
    expect(fallbackInput.value).toBe("backup-vllm-model");
  });

  it("automatically discovers models on modal open and populates combobox suggestions", async () => {
    const discoverSpy = vi.spyOn(presets, "discoverProviderModelsViaApi").mockResolvedValue({
      ok: true,
      models: [
        { id: "gpt-4o", display_name: "GPT-4o Omnimodel", usage_hint: "chat" },
        { id: "gpt-4o-mini", display_name: "GPT-4o Mini", usage_hint: "chat" },
        { id: "text-embedding-3-small", display_name: "Embedding Small", usage_hint: "embedding" },
      ],
    });

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={vi.fn()}
        mode="create"
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={vi.fn()}
        onSubmitPatch={vi.fn()}
      />,
    );

    // Wait for the debounced discovery call (500ms)
    await waitFor(
      () => {
        expect(discoverSpy).toHaveBeenCalled();
      },
      { timeout: 1500 },
    );

    const primaryInput = screen.getByTestId("ai-model-primary-model-input");
    fireEvent.focus(primaryInput);

    // Verify discovered chat models appear in suggestions
    await waitFor(() => {
      expect(
        screen.getByTestId("ai-model-primary-model-input-option-gpt-4o"),
      ).toBeDefined();
    });

    // Selecting option fills the input
    const option = screen.getByTestId("ai-model-primary-model-input-option-gpt-4o");
    fireEvent.mouseDown(option);
    expect((primaryInput as HTMLInputElement).value).toBe("gpt-4o");
  });

  it("filters suggestions according to usage chat vs embedding", async () => {
    vi.spyOn(presets, "discoverProviderModelsViaApi").mockResolvedValue({
      ok: true,
      models: [
        { id: "gemini-1.5-pro", display_name: "Gemini 1.5 Pro", usage_hint: "chat" },
        { id: "text-embedding-004", display_name: "Text Embedding 004", usage_hint: "embedding" },
      ],
    });

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={vi.fn()}
        mode="create"
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={vi.fn()}
        onSubmitPatch={vi.fn()}
      />,
    );

    await waitFor(
      () => {
        expect(presets.discoverProviderModelsViaApi).toHaveBeenCalled();
      },
      { timeout: 1500 },
    );

    const primaryInput = screen.getByTestId("ai-model-primary-model-input");
    fireEvent.focus(primaryInput);

    // Default usage is chat: should show gemini-1.5-pro and NOT text-embedding-004
    expect(
      screen.getByTestId("ai-model-primary-model-input-option-gemini-1.5-pro"),
    ).toBeDefined();
    expect(
      screen.queryByTestId("ai-model-primary-model-input-option-text-embedding-004"),
    ).toBeNull();

    // Switch provider to Google Gemini so embedding button is enabled
    const geminiPresetBtn = screen.getByTestId("llm-provider-preset-google");
    fireEvent.click(geminiPresetBtn);

    // Switch to embedding usage
    const embeddingBtn = screen.getByTestId("ai-model-usage-embedding-btn");
    fireEvent.click(embeddingBtn);

    // Now should show text-embedding-004 and NOT gemini-1.5-pro
    fireEvent.focus(primaryInput);
    expect(
      screen.getByTestId("ai-model-primary-model-input-option-text-embedding-004"),
    ).toBeDefined();
    expect(
      screen.queryByTestId("ai-model-primary-model-input-option-gemini-1.5-pro"),
    ).toBeNull();
  });

  it("displays explicit error message when discovery fails without blocking manual input", async () => {
    vi.spyOn(presets, "discoverProviderModelsViaApi").mockResolvedValue({
      ok: false,
      models: [],
      error: "Clé d'API invalide ou expirée (HTTP 401)",
    });

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={vi.fn()}
        mode="create"
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={vi.fn()}
        onSubmitPatch={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByTestId("ai-model-primary-model-input-refresh-btn"));

    await waitFor(
      () => {
        expect(
          screen.getByTestId("ai-model-primary-model-input-error-msg"),
        ).toBeDefined();
      },
      { timeout: 1500 },
    );

    expect(screen.getByText("Clé d'API invalide ou expirée (HTTP 401)")).toBeDefined();

    // Manual input is still 100% possible
    const primaryInput = screen.getByTestId("ai-model-primary-model-input") as HTMLInputElement;
    fireEvent.change(primaryInput, { target: { value: "fallback-custom-model" } });
    expect(primaryInput.value).toBe("fallback-custom-model");
  });

  it("shows 25+ discovered Gemini 3.5/3.8/4 chat and gemini-embedding-2 models without silent truncation", async () => {
    const geminiModels = [
      ...Array.from({ length: 18 }, (_, i) => ({
        id: `gemini-2.0-flash-${String(i).padStart(2, "0")}`,
        display_name: `Gemini 2.0 ${i}`,
        usage_hint: "chat" as const,
      })),
      { id: "gemini-3.5-flash", display_name: "Gemini 3.5 Flash", usage_hint: "chat" as const },
      { id: "gemini-3.8-flash", display_name: "Gemini 3.8 Flash", usage_hint: "chat" as const },
      { id: "gemini-4-argon", display_name: "Gemini 4 Argon", usage_hint: "chat" as const },
      { id: "gemini-4-carbon", display_name: "Gemini 4 Carbon", usage_hint: "chat" as const },
      { id: "gemini-4-hydrogen", display_name: "Gemini 4 Hydrogen", usage_hint: "chat" as const },
      { id: "gemini-4-neon", display_name: "Gemini 4 Neon", usage_hint: "chat" as const },
      { id: "gemma-4-27b-it", display_name: "Gemma 4 27B IT", usage_hint: "chat" as const },
      { id: "gemini-embedding-2", display_name: "Gemini Embedding 2", usage_hint: "embedding" as const },
    ];
    vi.spyOn(presets, "discoverProviderModelsViaApi").mockResolvedValue({
      ok: true,
      models: geminiModels,
    });

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={vi.fn()}
        mode="create"
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={vi.fn()}
        onSubmitPatch={vi.fn()}
      />,
    );

    await waitFor(
      () => {
        expect(presets.discoverProviderModelsViaApi).toHaveBeenCalled();
      },
      { timeout: 1500 },
    );

    const primaryInput = screen.getByTestId("ai-model-primary-model-input") as HTMLInputElement;
    fireEvent.focus(primaryInput);

    expect(screen.getByTestId("ai-model-primary-model-input-option-gemini-3.8-flash")).toBeDefined();
    expect(screen.getByTestId("ai-model-primary-model-input-option-gemini-4-neon")).toBeDefined();
    expect(screen.getByTestId("ai-model-primary-model-input-option-gemma-4-27b-it")).toBeDefined();
    expect(screen.queryByTestId("ai-model-primary-model-input-truncated-hint")).toBeNull();

    fireEvent.mouseDown(screen.getByTestId("ai-model-primary-model-input-option-gemini-4-carbon"));
    expect(primaryInput.value).toBe("gemini-4-carbon");

    fireEvent.click(screen.getByTestId("llm-provider-preset-google"));
    fireEvent.click(screen.getByTestId("ai-model-usage-embedding-btn"));
    fireEvent.change(primaryInput, { target: { value: "" } });
    fireEvent.focus(primaryInput);
    expect(screen.getByTestId("ai-model-primary-model-input-option-gemini-embedding-2")).toBeDefined();
  });

  it("renders localized FR truncation footer when >200 models match and clears it when filtered", async () => {
    const manyChatModels = Array.from({ length: 205 }, (_, i) => ({
      id: `gemini-model-${String(i).padStart(3, "0")}`,
      display_name: `Gemini Model ${i}`,
      usage_hint: "chat" as const,
    }));
    vi.spyOn(presets, "discoverProviderModelsViaApi").mockResolvedValue({
      ok: true,
      models: manyChatModels,
    });

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={vi.fn()}
        mode="create"
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={vi.fn()}
        onSubmitPatch={vi.fn()}
      />,
    );

    await waitFor(
      () => {
        expect(presets.discoverProviderModelsViaApi).toHaveBeenCalled();
      },
      { timeout: 1500 },
    );

    const primaryInput = screen.getByTestId("ai-model-primary-model-input") as HTMLInputElement;
    fireEvent.focus(primaryInput);

    const footer = screen.getByTestId("ai-model-primary-model-input-truncated-hint");
    expect(footer.textContent).toBe("+5 modèles non affichés. Saisissez des lettres pour affiner.");

    fireEvent.change(primaryInput, { target: { value: "gemini-model-204" } });
    expect(screen.queryByTestId("ai-model-primary-model-input-truncated-hint")).toBeNull();
  });

  it("keeps primary model combobox and discovery enabled in edit mode and submits picked model_name", async () => {
    const discoverSpy = vi.spyOn(presets, "discoverProviderModelsViaApi").mockResolvedValue({
      ok: true,
      models: [
        { id: "gemini-2.5-flash", display_name: "Gemini 2.5 Flash", usage_hint: "chat" },
        { id: "gemini-4-neon", display_name: "Gemini 4 Neon", usage_hint: "chat" },
      ],
    });
    const onSubmitPatch = vi.fn().mockResolvedValue(true);
    const existing: AiModelMappingItemResponse = {
      id: "01932900-0001-7000-8000-000000000777",
      scope_level: "GLOBAL",
      scope_id: "",
      display_name: "Gemini Edit",
      inference_tier: "medium",
      effort: "balanced",
      provider_slug: "google",
      model_family: "Google Gemini",
      model_name: "gemini-2.5-flash",
      fallback_model_name: null,
      endpoint_uri: "https://generativelanguage.googleapis.com/v1beta",
      auth_mode: "api_key",
      protocol_mode: "gemini_native",
      env_var_name: null,
      fallback_order: 1,
      max_tokens_budget: 8192,
      max_cost_usd: 10,
      is_active: true,
      draining: false,
      health_status: "OPERATIONAL",
      last_tested_at: null,
      last_latency_ms: null,
      created_at: "2026-11-23T10:00:00Z",
      updated_at: "2026-11-23T10:00:00Z",
      secret_status: { configured: true, fingerprint: "sha256:x", masked_hint: "••••••••1234", updated_at: "2026-11-23T10:00:00Z", updated_by: "admin" },
    };

    render(
      <AiModelConfigModal
        open={true}
        onOpenChange={vi.fn()}
        mode="edit"
        initialMapping={existing}
        labels={AI_MODELS_HUB_FR}
        tierLabels={mockTierLabels}
        isFr={true}
        onSubmitCreate={vi.fn()}
        onSubmitPatch={onSubmitPatch}
      />,
    );

    await waitFor(() => expect(discoverSpy).toHaveBeenCalled(), { timeout: 1500 });
    const primaryInput = screen.getByTestId("ai-model-primary-model-input") as HTMLInputElement;
    expect(primaryInput.disabled).toBe(false);
    expect((screen.getByTestId("ai-model-primary-model-input-refresh-btn") as HTMLButtonElement).disabled).toBe(false);
    expect((screen.getByTestId("ai-model-primary-model-input-toggle-btn") as HTMLButtonElement).disabled).toBe(false);

    fireEvent.change(primaryInput, { target: { value: "" } });
    fireEvent.focus(primaryInput);
    await waitFor(() =>
      expect(screen.getByTestId("ai-model-primary-model-input-option-gemini-4-neon")).toBeDefined(),
    );
    fireEvent.mouseDown(screen.getByTestId("ai-model-primary-model-input-option-gemini-4-neon"));
    expect(primaryInput.value).toBe("gemini-4-neon");

    fireEvent.click(screen.getByTestId("save-ai-model-btn"));
    await waitFor(() => expect(onSubmitPatch).toHaveBeenCalledTimes(1));
    expect(onSubmitPatch.mock.calls[0]?.[1]?.model_name).toBe("gemini-4-neon");
  });
});
