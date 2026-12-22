import React from "react";
import { OrciaIntegratedPageHeader } from "../primitives/OrciaIntegratedPageHeader";
import { OrciaTabStrip, type OrciaTabStripItem } from "../primitives/OrciaTabStrip";
import type {
  AgentsAndSkillsManagerLabels,
  AgentsAndSkillsSubTab,
  UiAgentSkillVisibilityFilter,
} from "./AgentsAndSkillsTypes";
import { OrciaIcon } from "./icons";

export interface AgentPackFilterOption {
  readonly key: string;
  readonly label: string;
}

export type AgentsViewMode = "cards" | "list";

export const AgentsAndSkillsHeaderAndToolbar: React.FC<{
  readonly labels: AgentsAndSkillsManagerLabels;
  readonly activeTab: AgentsAndSkillsSubTab;
  readonly agentsCount: number;
  readonly activeAgentsCount?: number;
  readonly filteredAgentsCount?: number;
  readonly skillsCount: number;
  readonly packOrTeamAgentsCount?: number;
  readonly mcpExposedAgentsCount?: number;
  readonly searchQuery: string;
  readonly visibilityFilter: UiAgentSkillVisibilityFilter;
  readonly packFilterOptions?: readonly AgentPackFilterOption[];
  readonly selectedPackFilter?: string;
  readonly viewMode?: AgentsViewMode;
  readonly alertSlot?: React.ReactNode;
  readonly onSelectTab: (tab: AgentsAndSkillsSubTab) => void;
  readonly onToggleCreateAgent: () => void;
  readonly onToggleCreateSkill: () => void;
  readonly onOpenMcpTestBench?: () => void;
  readonly onChangeSearchQuery: (q: string) => void;
  readonly onChangeVisibilityFilter: (f: UiAgentSkillVisibilityFilter) => void;
  readonly onChangePackFilter?: (packKey: string) => void;
  readonly onChangeViewMode?: (mode: AgentsViewMode) => void;
  readonly onLoadPackTemplates?: () => void;
  readonly onManagePacks?: () => void;
}> = ({
  labels,
  activeTab,
  agentsCount,
  activeAgentsCount,
  filteredAgentsCount,
  skillsCount,
  packOrTeamAgentsCount = 0,
  mcpExposedAgentsCount = 0,
  searchQuery,
  visibilityFilter,
  packFilterOptions = [],
  selectedPackFilter = "ALL",
  viewMode = "cards",
  alertSlot,
  onSelectTab,
  onToggleCreateAgent,
  onToggleCreateSkill,
  onOpenMcpTestBench,
  onChangeSearchQuery,
  onChangeVisibilityFilter,
  onChangePackFilter,
  onChangeViewMode,
  onLoadPackTemplates,
  onManagePacks,
}) => {
  const studio = labels.studio;
  const filterItems = [
    ["ALL", "visibility-filter-all", studio.filterAll, null],
    ["PACK", "visibility-filter-pack", studio.filterPack, "spaces"],
    ["TEAM", "visibility-filter-team", studio.filterTeam, "team"],
    ["PRIVATE", "visibility-filter-private", studio.filterPrivate, "lock"],
  ] as const;

  const tabs: readonly OrciaTabStripItem<AgentsAndSkillsSubTab>[] = [
    {
      key: "AGENTS",
      label: agentsCount > 0 ? `${labels.tabAgents} (${agentsCount})` : labels.tabAgents,
      icon: "agents",
      testId: "agents-subview-tab-agents",
    },
    {
      key: "SKILLS",
      label: skillsCount > 0 ? `${labels.tabSkills} (${skillsCount})` : labels.tabSkills,
      icon: "tools",
      testId: "agents-subview-tab-skills",
    },
    {
      key: "CONNECTIONS",
      label: labels.tabConnections,
      icon: "plug",
      testId: "agents-subview-tab-connections",
    },
  ];

  const activeTabButton =
    activeTab === "AGENTS" ? (
      <button type="button" data-testid="open-create-agent-drawer-btn" onClick={onToggleCreateAgent} className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap">
        {studio.newAgentButton}
      </button>
    ) : activeTab === "SKILLS" ? (
      <button type="button" data-testid="open-create-skill-drawer-btn" onClick={onToggleCreateSkill} className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap">
        {studio.newSkillButton}
      </button>
    ) : (
      <button type="button" data-testid="open-mcp-test-bench-btn" onClick={() => { onSelectTab("CONNECTIONS"); onOpenMcpTestBench?.(); }} className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap">
        <OrciaIcon name="plug" />
        <span>{studio.testMcpButton}</span>
      </button>
    );

  const secondaryActions =
    onManagePacks || onLoadPackTemplates ? (
      <div className="flex flex-wrap items-center gap-2">
        {onManagePacks ? (
          <button type="button" data-testid="manage-packs-btn" onClick={onManagePacks} className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap">
            <OrciaIcon name="pack" size={14} className="text-[var(--color-primary-cobalt)]" />
            <span>{studio.managePacksButton}</span>
          </button>
        ) : null}
        {onLoadPackTemplates ? (
          <button type="button" data-testid="load-pack-agents-templates-btn" onClick={onLoadPackTemplates} className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap">
            <OrciaIcon name="spaces" size={14} />
            <span>{studio.loadPackAgentsButton}</span>
          </button>
        ) : null}
      </div>
    ) : null;

  const showCatalogControls = activeTab !== "CONNECTIONS";
  const resolvedFiltered = filteredAgentsCount ?? agentsCount;
  const counterText = (
    resolvedFiltered === 1 ? studio.activeCounterSingular : studio.activeCounterPlural
  ).replace("{count}", String(resolvedFiltered));

  return (
    <>
      <OrciaIntegratedPageHeader
        testId="agents-page-header"
        icon="agents"
        title={labels.heading}
        subtitle={labels.subtitle}
        secondaryActions={secondaryActions}
        primaryAction={activeTabButton}
        tabs={
          <OrciaTabStrip<AgentsAndSkillsSubTab>
            testId="agents-tab-strip"
            ariaLabel={labels.tabsAriaLabel ?? labels.heading}
            variant="underline"
            tabs={tabs}
            activeTabId={activeTab}
            onSelectTab={onSelectTab}
          />
        }
        alertSlot={alertSlot}
      />

      {showCatalogControls ? (
        <div
          data-testid="agents-kpi-and-filters-card"
          className="shrink-0 space-y-2.5 border-b border-[var(--color-border)] bg-[var(--color-surface-base)] px-6 py-3"
        >
          {agentsCount + skillsCount > 0 && (
            <div
              data-testid="agents-kpi-strip"
              className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-[var(--color-muted-foreground)]"
            >
              {(activeAgentsCount ?? agentsCount) > 0 && (() => {
                const resolvedActive = activeAgentsCount ?? agentsCount;
                const activeSuffix =
                  resolvedActive === 1
                    ? (studio.kpiActiveSingular ?? studio.kpiActiveSuffix)
                    : studio.kpiActiveSuffix;
                return (
                  <span className="inline-flex items-center gap-1.5 tabular-nums">
                    <span className="uppercase tracking-wide">{studio.kpiAgentsTitle}</span>
                    <strong className="font-semibold text-[var(--color-foreground)]">
                      {resolvedActive} {activeSuffix}
                    </strong>
                  </span>
                );
              })()}
              {skillsCount > 0 && (() => {
                const reusableSuffix =
                  skillsCount === 1
                    ? (studio.kpiReusableSingular ?? studio.kpiReusableSuffix)
                    : studio.kpiReusableSuffix;
                return (
                  <span className="inline-flex items-center gap-1.5 tabular-nums">
                    <span className="uppercase tracking-wide">{studio.kpiSkillsTitle}</span>
                    <strong className="font-semibold text-[var(--color-foreground)]">
                      {skillsCount} {reusableSuffix}
                    </strong>
                  </span>
                );
              })()}
              {(packOrTeamAgentsCount > 0 || mcpExposedAgentsCount > 0) && (() => {
                const packTeamSuffix =
                  packOrTeamAgentsCount === 1
                    ? (studio.kpiPackTeamSingular ?? studio.kpiPackTeamSuffix)
                    : studio.kpiPackTeamSuffix;
                return (
                  <span className="inline-flex items-center gap-1.5 tabular-nums">
                    <span className="uppercase tracking-wide">{studio.kpiOriginMcpTitle}</span>
                    <strong className="font-semibold text-[var(--color-foreground)]">
                      {[
                        packOrTeamAgentsCount > 0
                          ? `${packOrTeamAgentsCount} ${packTeamSuffix}`
                          : null,
                        mcpExposedAgentsCount > 0
                          ? `${mcpExposedAgentsCount} ${
                              mcpExposedAgentsCount === 1
                                ? (studio.mcpActiveSingular ?? studio.mcpActiveBadge)
                                : studio.mcpActiveBadge
                            }`
                          : null,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </strong>
                  </span>
                );
              })()}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2.5 text-xs">
            <div className="flex flex-1 flex-wrap items-center gap-2 min-w-[240px]">
              <div className="relative flex-1 min-w-[220px] max-w-md">
                <OrciaIcon
                  name="search"
                  size={14}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-muted-foreground)]"
                />
                <input
                  type="text"
                  autoComplete="off"
                  data-lpignore="true"
                  data-1p-ignore="true"
                  data-bwignore="true"
                  data-form-type="other"
                  data-testid="agents-skills-search-input"
                  value={searchQuery}
                  onChange={(e) => onChangeSearchQuery(e.target.value)}
                  placeholder={studio.searchPlaceholder}
                  className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] py-1.5 pl-9 pr-8 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:outline-none"
                />
                {searchQuery.length > 0 ? (
                  <button
                    type="button"
                    data-testid="agents-skills-search-clear-btn"
                    title={studio.clearSearchLabel}
                    aria-label={studio.clearSearchLabel}
                    onClick={() => onChangeSearchQuery("")}
                    className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-foreground)]"
                  >
                    <OrciaIcon name="close" size={14} />
                  </button>
                ) : null}
              </div>

              {activeTab === "AGENTS" && packFilterOptions.length > 1 && onChangePackFilter ? (
                <div
                  role="group"
                  data-testid="agents-pack-filter-group"
                  aria-label={studio.packFilterAriaLabel}
                  className="inline-flex flex-wrap items-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] p-0.5 text-xs"
                >
                  <button
                    type="button"
                    data-testid="agents-pack-filter-all"
                    aria-pressed={selectedPackFilter === "ALL"}
                    onClick={() => onChangePackFilter("ALL")}
                    className={`whitespace-nowrap rounded-md px-2.5 py-1 font-medium transition-colors ${
                      selectedPackFilter === "ALL"
                        ? "bg-[var(--color-badge-cobalt-bg)] text-[var(--color-badge-cobalt-fg)]"
                        : "text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
                    }`}
                  >
                    {studio.packFilterAllLabel}
                  </button>
                  {packFilterOptions.map((pack) => (
                    <button
                      key={pack.key}
                      type="button"
                      data-testid={`agents-pack-filter-${pack.key}`}
                      aria-pressed={selectedPackFilter === pack.key}
                      onClick={() => onChangePackFilter(pack.key)}
                      className={`whitespace-nowrap rounded-md px-2.5 py-1 font-medium transition-colors ${
                        selectedPackFilter === pack.key
                          ? "bg-[var(--color-badge-cobalt-bg)] text-[var(--color-badge-cobalt-fg)]"
                          : "text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
                      }`}
                    >
                      {pack.label}
                    </button>
                  ))}
                </div>
              ) : null}

              <div
                role="group"
                aria-label={studio.visibilityFilterAriaLabel}
                className="flex flex-wrap items-center gap-1.5"
              >
                {filterItems.map(([filterKey, testId, filterLabel, iconName]) => (
                  <button
                    key={filterKey}
                    type="button"
                    data-testid={testId}
                    aria-pressed={visibilityFilter === filterKey}
                    onClick={() => onChangeVisibilityFilter(filterKey)}
                    className="orcia-ds-filter-pill"
                  >
                    {iconName ? (
                      <>
                        <OrciaIcon name={iconName} size={13} /> {filterLabel}
                      </>
                    ) : (
                      filterLabel
                    )}
                  </button>
                ))}
              </div>
            </div>

            {activeTab === "AGENTS" && onChangeViewMode ? (
              <div className="flex shrink-0 items-center gap-3">
                <span
                  data-testid="agents-filtered-count"
                  className="text-xs text-[var(--color-muted-foreground)] tabular-nums"
                >
                  {counterText}
                </span>
                <div
                  role="group"
                  data-testid="agents-view-mode-toggle"
                  aria-label={studio.viewModeAriaLabel}
                  className="inline-flex items-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-card)] p-0.5 text-xs"
                >
                  <button
                    type="button"
                    data-testid="agents-view-cards"
                    aria-pressed={viewMode === "cards"}
                    aria-label={studio.viewCardsLabel}
                    title={studio.viewCardsLabel}
                    onClick={() => onChangeViewMode("cards")}
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 font-medium transition-colors ${
                      viewMode === "cards"
                        ? "bg-[var(--color-badge-cobalt-bg)] text-[var(--color-badge-cobalt-fg)]"
                        : "text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
                    }`}
                  >
                    <OrciaIcon name="layoutGrid" size={14} />
                    <span className="hidden sm:inline">{studio.viewCardsLabel}</span>
                  </button>
                  <button
                    type="button"
                    data-testid="agents-view-list"
                    aria-pressed={viewMode === "list"}
                    aria-label={studio.viewListLabel}
                    title={studio.viewListLabel}
                    onClick={() => onChangeViewMode("list")}
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 font-medium transition-colors ${
                      viewMode === "list"
                        ? "bg-[var(--color-badge-cobalt-bg)] text-[var(--color-badge-cobalt-fg)]"
                        : "text-[var(--color-muted-foreground)] hover:text-[var(--color-foreground)]"
                    }`}
                  >
                    <OrciaIcon name="list" size={14} />
                    <span className="hidden sm:inline">{studio.viewListLabel}</span>
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </>
  );
};
