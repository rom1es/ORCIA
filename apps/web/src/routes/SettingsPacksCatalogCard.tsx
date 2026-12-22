import type { InstalledBusinessPackItemResponse } from "@orcia/api-client";
import { OrciaIcon, OrciaTooltip, StatusBadge } from "@orcia/ui";
import React from "react";
import type { ConfiguredPackItem } from "../components/platformSetupStore";
import { formatI18nTemplate, type SupportedWebLocale } from "../i18n";
import type { RoutesAndWizardsDictionary } from "../i18n/locales/routes_and_wizards_labels";

type SettingsPacksCopy = RoutesAndWizardsDictionary["settingsPacks"];

const PACK_TITLE_FIELD: Readonly<Record<SupportedWebLocale, "title" | "title_en">> = {
  fr: "title",
  en: "title_en",
};

const PACK_DESC_FIELD: Readonly<Record<SupportedWebLocale, "description" | "description_en">> = {
  fr: "description",
  en: "description_en",
};

export interface SettingsPacksCatalogCardProps {
  readonly item: InstalledBusinessPackItemResponse;
  readonly locale: SupportedWebLocale;
  readonly copy: SettingsPacksCopy;
  readonly packs: readonly ConfiguredPackItem[];
  readonly selectedScopePath: string;
  readonly selectedScopeLabel: string;
  readonly formatScopeLabel: (scopePath: string) => string;
  readonly registerPack: (input: ConfiguredPackItem) => void;
  readonly removePack: (packKey: string, scopePath?: string) => void;
}

export function SettingsPacksCatalogCard({
  item,
  locale,
  copy,
  packs,
  selectedScopePath,
  selectedScopeLabel,
  formatScopeLabel,
  registerPack,
  removePack,
}: SettingsPacksCatalogCardProps): React.ReactElement {
  const activeScopesForPack = packs.filter((p) => p.packKey === item.pack_key);
  const isActiveGlobally = activeScopesForPack.some((p) => p.scopePath === "GLOBAL");
  const isActiveOnSelectedScope =
    isActiveGlobally || activeScopesForPack.some((p) => p.scopePath === selectedScopePath);
  const displayTitle = item[PACK_TITLE_FIELD[locale]];
  const displayDesc = item[PACK_DESC_FIELD[locale]];
  const deactivateLabel =
    isActiveGlobally && selectedScopePath !== "GLOBAL"
      ? copy.disableGlobalCta
      : copy.disableScopeCta;
  const activateLabel = formatI18nTemplate(copy.enableOnScopeTemplate, {
    scopeLabel: selectedScopeLabel,
  });

  return (
    <tr
      data-testid={`installed-pack-card-${item.pack_key}`}
      className="transition-colors hover:bg-[var(--color-surface-hover)]"
    >
      <td className="px-4 py-3 align-top">
        <div className="flex flex-col gap-1">
          <div className="flex flex-wrap items-center gap-2">
            <OrciaIcon
              name="pack"
              size={14}
              className="shrink-0 text-[var(--color-primary-cobalt)]"
            />
            <span className="font-semibold text-[var(--color-foreground)]">{displayTitle}</span>
            <StatusBadge label={`v${item.version}`} tone="cobalt" monospace />
          </div>
          <span className="text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
            {displayDesc}
          </span>
        </div>
      </td>

      <td className="whitespace-nowrap px-3 py-3 align-top tabular-nums text-[var(--color-muted-foreground)]">
        {formatI18nTemplate(copy.countsTemplate, {
          workflowsCount: item.workflows_count,
          agentsCount: item.agents_count,
        })}
      </td>

      <td className="px-3 py-3 align-top">
        {activeScopesForPack.length > 0 ? (
          <div
            data-testid={`pack-card-active-scopes-${item.pack_key}`}
            className="flex flex-wrap items-center gap-1.5"
          >
            {activeScopesForPack.map((activeEntry) => (
              <StatusBadge
                key={`${activeEntry.packKey}:${activeEntry.scopePath}`}
                label={`${copy.activeBadgePrefix} · ${formatScopeLabel(activeEntry.scopePath)}`}
                tone="emerald"
              />
            ))}
            {isActiveGlobally && selectedScopePath !== "GLOBAL" ? (
              <span className="text-[11px] text-[var(--color-muted-foreground)]">
                {copy.globalAlreadyCoveredNote}
              </span>
            ) : null}
          </div>
        ) : (
          <span className="text-[11px] text-[var(--color-muted-foreground)]">—</span>
        )}
      </td>

      <td className="whitespace-nowrap px-4 py-3 text-right align-top">
        {isActiveOnSelectedScope ? (
          <OrciaTooltip content={deactivateLabel}>
            <button
              type="button"
              data-testid={`deactivate-pack-btn-${item.pack_key}`}
              aria-label={`${deactivateLabel} — ${displayTitle}`}
              title={deactivateLabel}
              onClick={() =>
                removePack(item.pack_key, isActiveGlobally ? "GLOBAL" : selectedScopePath)
              }
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-border-focus)] hover:text-[var(--color-foreground)]"
            >
              <OrciaIcon name="powerOff" size={14} />
            </button>
          </OrciaTooltip>
        ) : (
          <OrciaTooltip content={activateLabel}>
            <button
              type="button"
              data-testid={`activate-pack-btn-${item.pack_key}`}
              aria-label={`${activateLabel} — ${displayTitle}`}
              title={activateLabel}
              onClick={() =>
                registerPack({
                  packKey: item.pack_key,
                  version: item.version,
                  scopePath: selectedScopePath,
                  status: "PUBLISHED",
                })
              }
              className="orcia-ds-btn-primary inline-flex h-8 w-8 items-center justify-center rounded-lg border border-transparent transition-colors"
            >
              <OrciaIcon name="power" size={14} />
            </button>
          </OrciaTooltip>
        )}
      </td>
    </tr>
  );
}
