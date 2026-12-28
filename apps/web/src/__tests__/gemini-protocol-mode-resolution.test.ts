import { describe, expect, it } from "vitest";
import {
  detectGoogleGeminiProtocolMode,
  resolveEffectiveLlmProtocolMode,
} from "../routes/settingsAiModelsPresets";

describe("resolveEffectiveLlmProtocolMode", () => {
  it("resolves Gemini Mode B (/v1beta, /v1, and bare host) to gemini_native", () => {
    expect(
      resolveEffectiveLlmProtocolMode(
        "Google Gemini",
        "https://generativelanguage.googleapis.com/v1beta",
      ),
    ).toBe("gemini_native");
    expect(
      resolveEffectiveLlmProtocolMode(
        "Google Gemini",
        "https://generativelanguage.googleapis.com/v1",
      ),
    ).toBe("gemini_native");
    expect(
      resolveEffectiveLlmProtocolMode(
        "Google Gemini",
        "https://generativelanguage.googleapis.com",
      ),
    ).toBe("gemini_native");
    expect(
      detectGoogleGeminiProtocolMode(
        "https://generativelanguage.googleapis.com/v1",
      ),
    ).toBe("native");
  });

  it("resolves Gemini Mode A (/v1beta/openai and /v1/openai) to openai_compatible", () => {
    expect(
      resolveEffectiveLlmProtocolMode(
        "Google Gemini",
        "https://generativelanguage.googleapis.com/v1beta/openai",
      ),
    ).toBe("openai_compatible");
    expect(
      resolveEffectiveLlmProtocolMode(
        "Google Gemini",
        "https://generativelanguage.googleapis.com/v1/openai",
      ),
    ).toBe("openai_compatible");
    expect(
      detectGoogleGeminiProtocolMode(
        "https://generativelanguage.googleapis.com/v1/openai",
      ),
    ).toBe("openai");
  });

  it("resolves Anthropic family or endpoint to anthropic_messages", () => {
    expect(
      resolveEffectiveLlmProtocolMode("Anthropic", "https://api.anthropic.com/v1"),
    ).toBe("anthropic_messages");
    expect(
      resolveEffectiveLlmProtocolMode("Custom", "https://proxy.example.com/v1/messages"),
    ).toBe("anthropic_messages");
  });

  it("falls back to provided mode for OpenAI-compatible providers", () => {
    expect(
      resolveEffectiveLlmProtocolMode("OpenAI", "https://api.openai.com/v1"),
    ).toBe("openai_compatible");
    expect(
      resolveEffectiveLlmProtocolMode("Custom", "http://localhost:11434/v1", "gemini_native"),
    ).toBe("gemini_native");
  });
});
