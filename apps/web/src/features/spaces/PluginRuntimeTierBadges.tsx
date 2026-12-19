import { StatusBadge } from "@orcia/ui";
import React from "react";
import { getPluginGovernanceLabels } from "../../i18n/locales/plugin_governance_labels";

export interface PluginRuntimeTierBadgeItem {
  readonly pluginId: string;
  readonly runtimeTier: "TIER_1_REACT" | "TIER_2_WEBVIEW" | "MCP_APP_UI";
  readonly pinnedSha256?: string | null;
  readonly declaredScopes?: readonly string[];
}

export interface PluginRuntimeTierBadgesProps {
  readonly isFr: boolean;
  readonly plugins?: readonly PluginRuntimeTierBadgeItem[];
  readonly testId?: string;
}

const DEFAULT_BUILTIN_PLUGINS: readonly PluginRuntimeTierBadgeItem[] = [
  { pluginId: "orcia.builtin.mathml", runtimeTier: "TIER_1_REACT", declaredScopes: ["read"] },
  { pluginId: "orcia.builtin.mermaid", runtimeTier: "TIER_2_WEBVIEW", declaredScopes: ["read"] },
];

function tierTone(tier: PluginRuntimeTierBadgeItem["runtimeTier"]): "emerald" | "cobalt" | "amber" {
  if (tier === "TIER_1_REACT") return "emerald";
  if (tier === "MCP_APP_UI") return "cobalt";
  return "amber";
}

export function PluginRuntimeTierBadges({
  isFr,
  plugins,
  testId = "space-plugin-runtime-tier-badges",
}: PluginRuntimeTierBadgesProps): React.JSX.Element {
  const copy = getPluginGovernanceLabels(isFr);
  const items = plugins && plugins.length > 0 ? plugins : DEFAULT_BUILTIN_PLUGINS;

  return (
    <div
      data-testid={testId}
      className="flex flex-wrap items-center gap-2 rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-card)] px-3 py-2"
    >
      {items.map((plugin) => {
        const shortSha = plugin.pinnedSha256
          ? plugin.pinnedSha256.replace(/^sha256:/i, "").slice(0, 10)
          : null;
        return (
          <div
            key={plugin.pluginId}
            data-testid={`plugin-tier-badge-${plugin.pluginId}`}
            className="flex flex-wrap items-center gap-1.5 text-[11px]"
          >
            <StatusBadge label={plugin.runtimeTier} tone={tierTone(plugin.runtimeTier)} />
            <span className="font-medium text-[var(--orcia-text-primary)]">{plugin.pluginId}</span>
            {shortSha ? (
              <span
                className="text-[var(--orcia-text-secondary)]"
                style={{ fontFamily: "var(--font-mono)" }}
              >
                {copy.shaLabel}: {shortSha}
              </span>
            ) : null}
            {plugin.declaredScopes && plugin.declaredScopes.length > 0 ? (
              <span className="text-[var(--orcia-text-secondary)]">
                {copy.scopesLabel}: {plugin.declaredScopes.join(", ")}
              </span>
            ) : null}
          </div>
        );
      })}
    </div>
  );
}
