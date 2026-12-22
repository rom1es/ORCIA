import {
  createOrciaApiClient,
  type InstalledBusinessPackItemResponse,
} from "@orcia/api-client";
import {
  OrciaAlertBanner,
  OrciaIcon,
  type ControlCenterWorkspaceGovItem,
} from "@orcia/ui";
import React, { useEffect, useMemo, useState } from "react";
import type {
  ConfiguredOrgUnit,
  ConfiguredPackItem,
} from "../components/platformSetupStore";
import { DICTIONARIES, resolveLocaleForFlag } from "../i18n";
import { EmbeddedCatalogExplorerSection } from "../features/catalog/EmbeddedCatalogExplorerSection";
import { PacksRegistryPage } from "../features/settings/packs/PacksRegistryPage";
import { Tier2PluginGovernancePanel } from "../features/settings/packs/Tier2PluginGovernancePanel";
import { formatRfc9457ErrorToBanner } from "../lib/formatRfc9457ErrorToBanner";
import { SettingsPacksCatalogCard } from "./SettingsPacksCatalogCard";

export interface SettingsPacksSectionProps {
  readonly isFr: boolean;
  readonly searchQuery?: string;
  readonly onVisiblePacksCountChange?: (count: number) => void;
  readonly packs: readonly ConfiguredPackItem[];
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly workspaces: readonly ControlCenterWorkspaceGovItem[];
  readonly registerPack: (input: ConfiguredPackItem) => void;
  readonly removePack: (packKey: string, scopePath?: string) => void;
  readonly openHelpSection: (sectionId: string) => void;
}

interface CollapsibleSubSectionProps {
  readonly title: string;
  readonly testId: string;
  readonly expanded: boolean;
  readonly onToggle: () => void;
  readonly collapseLabel: string;
  readonly expandLabel: string;
  readonly children: React.ReactNode;
}

function CollapsiblePacksSubSection({
  title,
  testId,
  expanded,
  onToggle,
  collapseLabel,
  expandLabel,
  children,
}: CollapsibleSubSectionProps): React.ReactElement {
  return (
    <section className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]">
      <button
        type="button"
        data-testid={testId}
        aria-expanded={expanded}
        onClick={onToggle}
        className="flex w-full items-center justify-between gap-3 px-5 py-3.5 text-left transition-colors hover:bg-[var(--color-surface-hover)]"
      >
        <span className="inline-flex items-center gap-2 text-sm font-semibold text-[var(--color-foreground)]">
          <OrciaIcon
            name={expanded ? "chevronDown" : "chevronRight"}
            size={15}
            className="shrink-0 text-[var(--color-muted-foreground)]"
          />
          <span>{title}</span>
        </span>
        <span className="shrink-0 text-xs font-medium text-[var(--color-primary-cobalt)]">
          {expanded ? collapseLabel : expandLabel}
        </span>
      </button>
      {expanded ? (
        <div className="border-t border-[var(--color-border)] p-4">{children}</div>
      ) : null}
    </section>
  );
}

export function SettingsPacksSection({
  isFr,
  searchQuery = "",
  onVisiblePacksCountChange,
  packs,
  orgUnits,
  workspaces,
  registerPack,
  removePack,
}: SettingsPacksSectionProps) {
  const locale = resolveLocaleForFlag(isFr);
  const copy = DICTIONARIES[locale].routesAndWizards.settingsPacks;
  const extra = DICTIONARIES[locale].routesAndWizards.settingsHubExtra;
  const [installedPacks, setInstalledPacks] = useState<
    readonly InstalledBusinessPackItemResponse[]
  >([]);
  const [selectedScopePath, setSelectedScopePath] = useState<string>("GLOBAL");
  const [packsLoadError, setPacksLoadError] = useState<string | null>(null);
  const [registryExpanded, setRegistryExpanded] = useState(true);
  const [tier2Expanded, setTier2Expanded] = useState(true);
  const [explorerExpanded, setExplorerExpanded] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const client = createOrciaApiClient({ baseUrl: "", locale });
    void client
      .listInstalledBusinessPacks()
      .then((res) => {
        if (!cancelled && Array.isArray(res.packs) && res.packs.length > 0) {
          setInstalledPacks(res.packs);
          setPacksLoadError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setPacksLoadError(
            formatRfc9457ErrorToBanner(err, locale, copy.catalogErrorContext).fullText,
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [locale, copy.catalogErrorContext]);

  const filteredPacks = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return installedPacks;
    return installedPacks.filter(
      (item) =>
        item.pack_key.toLowerCase().includes(q) ||
        item.title.toLowerCase().includes(q) ||
        item.title_en.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q) ||
        item.description_en.toLowerCase().includes(q) ||
        item.version.toLowerCase().includes(q),
    );
  }, [installedPacks, searchQuery]);

  useEffect(() => {
    if (installedPacks.length > 0 || searchQuery.trim().length > 0) {
      onVisiblePacksCountChange?.(filteredPacks.length);
    }
  }, [installedPacks.length, filteredPacks.length, searchQuery, onVisiblePacksCountChange]);

  const scopeOptions: readonly { readonly value: string; readonly label: string }[] = [
    { value: "GLOBAL", label: copy.entirePlatformLabel },
    ...orgUnits.map((unit) => ({
      value: unit.slug,
      label: `${unit.level === "BU" ? copy.divisionLabel : copy.teamLabel} · ${unit.name}`,
    })),
    ...workspaces
      .filter((ws) => !orgUnits.some((u) => u.name === ws.name))
      .map((ws) => ({
        value: ws.workspaceId,
        label: `${copy.workspaceLabel} · ${ws.name}`,
      })),
  ];

  const formatScopeLabel = (scopePath: string): string => {
    if (scopePath === "GLOBAL") return copy.entirePlatformLabel;
    const foundOption = scopeOptions.find((opt) => opt.value === scopePath);
    return foundOption ? foundOption.label : scopePath;
  };

  const selectedScopeLabel = formatScopeLabel(selectedScopePath);

  return (
    <div data-testid="settings-packs-section" className="flex flex-col gap-5">
      <section className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]">
        {packsLoadError ? (
          <div className="px-5 pt-3">
            <OrciaAlertBanner tone="crimson" role="alert" testId="settings-packs-error-banner">
              {packsLoadError}
            </OrciaAlertBanner>
          </div>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-5 py-3.5">
          <h2 className="m-0 text-sm font-semibold text-[var(--color-foreground)]">
            {copy.catalogTitle}
          </h2>

          <div className="flex flex-wrap items-center gap-2">
            <label
              htmlFor="settings-pack-scope-select"
              className="text-xs font-semibold text-[var(--color-foreground)]"
            >
              {copy.targetScopeLabel}
            </label>
            <select
              id="settings-pack-scope-select"
              data-testid="pack-scope-input"
              value={selectedScopePath}
              title={
                scopeOptions.find((o) => o.value === selectedScopePath)?.label ?? selectedScopePath
              }
              onChange={(e) => setSelectedScopePath(e.target.value)}
              className="orcia-ds-select min-w-[220px] text-xs"
            >
              {scopeOptions.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div data-testid="installed-packs-catalog-grid">
          {installedPacks.length === 0 ? null : filteredPacks.length === 0 ? (
            <p
              data-testid="packs-no-search-results"
              className="m-0 px-6 py-10 text-center text-sm text-[var(--color-muted-foreground)]"
            >
              {extra.packsNoSearchResults}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left">
                <thead>
                  <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                    <th scope="col" className="px-4 py-3">{extra.packsTableColPack}</th>
                    <th scope="col" className="whitespace-nowrap px-3 py-3">{extra.packsTableColContent}</th>
                    <th scope="col" className="px-3 py-3">{extra.packsTableColScopes}</th>
                    <th scope="col" className="whitespace-nowrap px-4 py-3 text-right">
                      {extra.packsTableColAction}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)] text-xs">
                  {filteredPacks.map((item) => (
                    <SettingsPacksCatalogCard
                      key={item.pack_key}
                      item={item}
                      locale={locale}
                      copy={copy}
                      packs={packs}
                      selectedScopePath={selectedScopePath}
                      selectedScopeLabel={selectedScopeLabel}
                      formatScopeLabel={formatScopeLabel}
                      registerPack={registerPack}
                      removePack={removePack}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {packs.length === 0 ? (
          <p
            data-testid="packs-empty-state"
            className="m-0 border-t border-[var(--color-border)] px-5 py-3 text-xs text-[var(--color-muted-foreground)]"
          >
            {copy.emptyState}
          </p>
        ) : null}
      </section>

      <CollapsiblePacksSubSection
        title={extra.packsRegistrySectionTitle}
        testId="settings-packs-registry-toggle"
        expanded={registryExpanded}
        onToggle={() => setRegistryExpanded((prev) => !prev)}
        collapseLabel={extra.collapseSectionLabel}
        expandLabel={extra.expandSectionLabel}
      >
        <PacksRegistryPage embedded />
      </CollapsiblePacksSubSection>

      <CollapsiblePacksSubSection
        title={extra.packsTier2SectionTitle}
        testId="settings-packs-tier2-toggle"
        expanded={tier2Expanded}
        onToggle={() => setTier2Expanded((prev) => !prev)}
        collapseLabel={extra.collapseSectionLabel}
        expandLabel={extra.expandSectionLabel}
      >
        <Tier2PluginGovernancePanel isFr={isFr} />
      </CollapsiblePacksSubSection>

      <CollapsiblePacksSubSection
        title={extra.packsCatalogExplorerSectionTitle}
        testId="settings-packs-catalog-explorer-toggle"
        expanded={explorerExpanded}
        onToggle={() => setExplorerExpanded((prev) => !prev)}
        collapseLabel={extra.collapseSectionLabel}
        expandLabel={extra.expandSectionLabel}
      >
        <EmbeddedCatalogExplorerSection mode="admin" />
      </CollapsiblePacksSubSection>
    </div>
  );
}
