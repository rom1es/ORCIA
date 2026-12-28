import type React from "react";
import { mathPlugin } from "./plugins/mathPlugin";
import { mermaidPlugin } from "./plugins/mermaidPlugin";

export type MarkdownPluginTier = "tier1" | "tier2";

export interface FencedBlockRenderContext {
  readonly language: string;
  readonly code: string;
  readonly blockIndex: number;
  readonly isStreaming: boolean;
  readonly isIncomplete: boolean;
  readonly renderRawFallback: () => React.ReactNode;
}

export interface FencedBlockPlugin {
  readonly id: string;
  readonly kind: "fenced-block";
  readonly tier?: MarkdownPluginTier;
  readonly priority?: number;
  readonly languages: readonly string[];
  readonly canHandle?: (language: string, code: string) => boolean;
  readonly render: (context: FencedBlockRenderContext) => React.ReactNode | null;
}

export interface InlineSyntaxMatch {
  readonly consumedLength: number;
  readonly value: string;
  readonly variant?: string;
  readonly raw?: string;
}

export interface InlineSyntaxRenderContext {
  readonly match: InlineSyntaxMatch;
  readonly key: string;
  readonly depth: number;
  readonly isStreaming: boolean;
}

export interface InlineSyntaxPlainTextResult {
  readonly plainText: string;
}

export interface InlineSyntaxPlugin {
  readonly id: string;
  readonly kind: "inline-syntax";
  readonly tier?: MarkdownPluginTier;
  readonly priority?: number;
  readonly triggerChars?: readonly string[];
  readonly match: (text: string, startIndex: number) => InlineSyntaxMatch | null;
  readonly render: (
    context: InlineSyntaxRenderContext,
  ) => React.ReactNode | InlineSyntaxPlainTextResult | null;
}

export type MarkdownPlugin = FencedBlockPlugin | InlineSyntaxPlugin;

export interface MarkdownPluginBundle {
  readonly id: string;
  readonly tier?: MarkdownPluginTier;
  readonly plugins: readonly MarkdownPlugin[];
}

export type MarkdownPluginRegistration = MarkdownPlugin | MarkdownPluginBundle;

const DEFAULT_PLUGIN_PRIORITY = 100;

interface RegisteredEntry {
  readonly plugin: MarkdownPlugin;
  readonly order: number;
  readonly bundleId?: string;
}

function isPluginBundle(
  registration: MarkdownPluginRegistration,
): registration is MarkdownPluginBundle {
  return "plugins" in registration && Array.isArray(registration.plugins);
}

function compareEntries(a: RegisteredEntry, b: RegisteredEntry): number {
  const priorityDiff =
    (a.plugin.priority ?? DEFAULT_PLUGIN_PRIORITY) -
    (b.plugin.priority ?? DEFAULT_PLUGIN_PRIORITY);
  if (priorityDiff !== 0) {
    return priorityDiff;
  }
  return a.order - b.order;
}

function normalizeLanguage(language: string): string {
  return language.trim().toLowerCase();
}

export function isInlinePlainTextResult(
  value: unknown,
): value is InlineSyntaxPlainTextResult {
  return (
    typeof value === "object" &&
    value !== null &&
    "plainText" in value &&
    typeof (value as { plainText: unknown }).plainText === "string"
  );
}

export class MarkdownPluginRegistry {
  private readonly entries = new Map<string, RegisteredEntry>();
  private nextOrder = 0;

  constructor(initialPlugins?: readonly MarkdownPluginRegistration[]) {
    if (initialPlugins) {
      for (const registration of initialPlugins) {
        this.register(registration);
      }
    }
  }

  register(registration: MarkdownPluginRegistration): this {
    if (isPluginBundle(registration)) {
      for (const plugin of registration.plugins) {
        this.registerSingle(plugin, registration.id, registration.tier);
      }
      return this;
    }
    this.registerSingle(registration);
    return this;
  }

  private registerSingle(
    plugin: MarkdownPlugin,
    bundleId?: string,
    bundleTier?: MarkdownPluginTier,
  ): void {
    const normalizedPlugin: MarkdownPlugin =
      plugin.tier === undefined && bundleTier !== undefined
        ? { ...plugin, tier: bundleTier }
        : plugin;
    const existing = this.entries.get(plugin.id);
    const order = existing ? existing.order : this.nextOrder++;
    this.entries.set(plugin.id, {
      plugin: normalizedPlugin,
      order,
      bundleId,
    });
  }

  unregister(id: string): boolean {
    if (this.entries.delete(id)) {
      return true;
    }
    let removed = false;
    for (const [pluginId, entry] of this.entries.entries()) {
      if (entry.bundleId === id) {
        this.entries.delete(pluginId);
        removed = true;
      }
    }
    return removed;
  }

  clone(): MarkdownPluginRegistry {
    const copy = new MarkdownPluginRegistry();
    const sorted = [...this.entries.values()].sort((a, b) => a.order - b.order);
    for (const entry of sorted) {
      copy.entries.set(entry.plugin.id, { ...entry });
    }
    copy.nextOrder = this.nextOrder;
    return copy;
  }

  has(id: string): boolean {
    if (this.entries.has(id)) {
      return true;
    }
    for (const entry of this.entries.values()) {
      if (entry.bundleId === id) {
        return true;
      }
    }
    return false;
  }

  listPluginIds(): readonly string[] {
    return [...this.entries.values()]
      .sort(compareEntries)
      .map((entry) => entry.plugin.id);
  }

  getFencedBlockPlugins(): readonly FencedBlockPlugin[] {
    return [...this.entries.values()]
      .filter((entry): entry is RegisteredEntry & { readonly plugin: FencedBlockPlugin } =>
        entry.plugin.kind === "fenced-block",
      )
      .sort(compareEntries)
      .map((entry) => entry.plugin);
  }

  getInlineSyntaxPlugins(): readonly InlineSyntaxPlugin[] {
    return [...this.entries.values()]
      .filter((entry): entry is RegisteredEntry & { readonly plugin: InlineSyntaxPlugin } =>
        entry.plugin.kind === "inline-syntax",
      )
      .sort(compareEntries)
      .map((entry) => entry.plugin);
  }

  findFencedBlockPlugin(language: string, code = ""): FencedBlockPlugin | undefined {
    const normalized = normalizeLanguage(language);
    for (const plugin of this.getFencedBlockPlugins()) {
      const matchesLanguage = plugin.languages.some(
        (candidate) => normalizeLanguage(candidate) === normalized,
      );
      if (!matchesLanguage) {
        continue;
      }
      if (!plugin.canHandle) {
        return plugin;
      }
      try {
        if (plugin.canHandle(normalized, code)) {
          return plugin;
        }
      } catch (err: unknown) {
        if (typeof console !== "undefined") {
          console.debug(
            "[orcia:markdown-plugin]",
            plugin.id,
            err instanceof Error ? err.message : String(err),
          );
        }
      }
    }
    return undefined;
  }
}

export function createDefaultMarkdownPluginRegistry(): MarkdownPluginRegistry {
  return new MarkdownPluginRegistry([mathPlugin, mermaidPlugin]);
}

export const defaultMarkdownPluginRegistry: MarkdownPluginRegistry =
  createDefaultMarkdownPluginRegistry();
