import {
  CatalogExplorerPanel,
  type UiCatalogExplorerItemView,
  type UiPersonaKey,
} from "@orcia/ui";
import React from "react";
import { usePlatformSetup } from "../../components/platformSetupStore";
import { useShellNavigation } from "../../components/ShellContainer";
import { useI18n } from "../../i18n";
import { useAuthSessionStore } from "../../stores/authSessionStore";

export interface EmbeddedCatalogExplorerSectionProps {
  readonly mode: "space" | "admin";
  readonly workspaceId?: string;
  readonly items?: readonly UiCatalogExplorerItemView[];
}

export function resolveCatalogPersonaFromSession(
  roles: readonly string[],
  readOnlyObserver: boolean,
): UiPersonaKey {
  if (readOnlyObserver) return "nadia";
  const upper = roles.map((r) => r.trim().toUpperCase());
  if (upper.includes("PLATFORM_ADMIN")) return "karim";
  if (
    upper.includes("BU_DIRECTOR") ||
    upper.includes("BU_LEAD") ||
    upper.includes("ONTOLOGY_LEAD") ||
    upper.includes("SECOPS")
  ) {
    return "claire";
  }
  if (upper.includes("OBSERVER") || upper.includes("READ_ONLY_OBSERVER")) {
    return "nadia";
  }
  return "marc";
}

export function EmbeddedCatalogExplorerSection({
  mode,
  workspaceId = "",
  items,
}: EmbeddedCatalogExplorerSectionProps): React.ReactElement {
  const { dictionary } = useI18n();
  const { catalogItems } = usePlatformSetup();
  const { navigateToRoute } = useShellNavigation();
  const roles = useAuthSessionStore((s) => s.roles);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const lot2Copy = dictionary.spaceScopedCapabilities.lot2;

  const activePersona = resolveCatalogPersonaFromSession(roles, readOnlyObserver);
  const effectiveItems = items ?? catalogItems;

  return (
    <div
      data-testid={`embedded-catalog-explorer-${mode}`}
      className="flex flex-col gap-3"
    >
      <CatalogExplorerPanel
        activePersona={activePersona}
        items={[...effectiveItems]}
        runLockTriplets={[]}
        labels={dictionary.catalogExplorer}
      />

      <div
        data-testid={`embedded-catalog-actions-${mode}`}
        className="orcia-bento-card flex flex-wrap items-center justify-between gap-2"
      >
        <span className="text-xs text-[var(--color-muted-foreground)]">
          {effectiveItems.length === 0
            ? mode === "space"
              ? lot2Copy.catalogEmptySpaceHint
              : lot2Copy.catalogEmptyAdminHint
            : lot2Copy.catalogDisclosureTitle}
        </span>

        {mode === "space" && workspaceId ? (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              data-testid="embedded-catalog-space-sources-btn"
              onClick={() =>
                navigateToRoute(`/spaces/${encodeURIComponent(workspaceId)}/sources`)
              }
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {lot2Copy.catalogSpaceSourcesCta}
            </button>
            <button
              type="button"
              data-testid="embedded-catalog-space-packs-btn"
              onClick={() =>
                navigateToRoute(`/spaces/${encodeURIComponent(workspaceId)}/packs`)
              }
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {lot2Copy.catalogSpacePacksCta}
            </button>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              data-testid="embedded-catalog-admin-connectors-btn"
              onClick={() => navigateToRoute("/admin?tab=connectors")}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {lot2Copy.catalogAdminConnectorsCta}
            </button>
            <button
              type="button"
              data-testid="embedded-catalog-admin-packs-btn"
              onClick={() => navigateToRoute("/admin?tab=packs")}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              {lot2Copy.catalogAdminPacksCta}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
