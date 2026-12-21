import type React from "react";
import {
  getOrciaIconGlyph,
  ORCIA_EIGHT_MENU_ICON_NAMES,
  type OrciaIconName,
} from "../components/icons";
import type { PresenceClaimPillLabels } from "./PresenceClaimPill";

export type ShellContextMode = "platform" | "space";

export type PlatformSectionKey =
  | "cockpit"
  | "organization"
  | "glossary"
  | "finops"
  | "admin"
  | "help";

export type SpaceSectionKey =
  | "assistant"
  | "processes"
  | "reviews"
  | "deliverables"
  | "sources"
  | "process-studio"
  | "agents"
  | "glossary"
  | "packs"
  | "settings";

export interface ShellSpaceSummaryItem {
  readonly workspaceId: string;
  readonly slug?: string;
  readonly name: string;
  readonly isPersonal: boolean;
  readonly billingTeamName?: string;
  readonly pendingReviewsCount?: number;
  readonly pendingProcessesCount?: number;
  readonly hasUnreadProcessStateChange?: boolean;
  readonly connectedSourcesCount?: number;
  readonly activePacksCount?: number;
}

export interface ContextualShellLabels {
  readonly platformGroupLabel: string;
  readonly mySpacesGroupLabel: string;
  readonly personalSpaceLabel: string;
  readonly backToPlatformLabel: string;
  readonly newSpaceLabel: string;
  readonly filterSpacesPlaceholder: string;
  readonly noSpacesMatchLabel: string;
  readonly spaceWorkGroupLabel: string;
  readonly spaceConfigGroupLabel: string;
  readonly switchSpaceAriaLabel: string;
  readonly platformSections: Record<PlatformSectionKey, string>;
  readonly spaceSections: Record<SpaceSectionKey, string>;
}

export const ORCIA_PLATFORM_MENU_ICON_NAMES: Record<PlatformSectionKey, OrciaIconName> = {
  cockpit: "cockpit",
  organization: "organizationBu",
  glossary: "bookOpen",
  finops: "finops",
  admin: "configuration",
  help: "help",
};

export const ORCIA_SPACE_MENU_ICON_NAMES: Record<SpaceSectionKey, OrciaIconName> = {
  assistant: "assistant",
  processes: "processes",
  reviews: "shield",
  deliverables: "document",
  sources: "plug",
  "process-studio": "slidersHorizontal",
  agents: "agents",
  glossary: "bookOpen",
  packs: "pack",
  settings: "configuration",
};

export type EightFixedMenuKey =
  | "cockpit"
  | "assistant"
  | "processes"
  | "agents"
  | "spaces"
  | "organization"
  | "finops"
  | "configuration"
  | "help";

export interface EightFixedMenuEntrySpec {
  readonly key: EightFixedMenuKey;
  readonly iconName: OrciaIconName;
  readonly icon: string;
  readonly route: string;
}

export const DEFAULT_EIGHT_FIXED_MENU_ENTRIES: readonly EightFixedMenuEntrySpec[] = [
  { key: "cockpit", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.cockpit, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.cockpit); }, route: "/cockpit" },
  { key: "assistant", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.assistant, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.assistant); }, route: "/assistant" },
  { key: "processes", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.processes, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.processes); }, route: "/processes" },
  { key: "agents", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.agents, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.agents); }, route: "/agents" },
  { key: "spaces", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.spaces, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.spaces); }, route: "/spaces" },
  { key: "organization", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.organization, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.organization); }, route: "/organization" },
  { key: "finops", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.finops, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.finops); }, route: "/finops" },
  { key: "configuration", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.configuration, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.configuration); }, route: "/configuration" },
  { key: "help", iconName: ORCIA_EIGHT_MENU_ICON_NAMES.help, get icon() { return getOrciaIconGlyph(ORCIA_EIGHT_MENU_ICON_NAMES.help); }, route: "/help" },
] as const;

export type UiNotificationCenterItemKind =
  | "SETUP_PREREQUISITE"
  | "ACTION_REQUIRED"
  | "DECISION_WAITING"
  | "INFO";

export interface UiNotificationCenterItem {
  readonly id: string;
  readonly kind: UiNotificationCenterItemKind;
  readonly badgeLabel: string;
  readonly title: string;
  readonly description: string;
  readonly targetRoute?: string;
  readonly ctaLabel?: string;
  readonly triggerLabel?: string;
  readonly isAutonomousNominal?: boolean;
  readonly isAutonomousPriority?: boolean;
  readonly claimable?: boolean;
  readonly notificationId?: string;
  readonly stepExecutionId?: string;
  readonly claimedBy?: string | null;
  readonly claimState?: "UNCLAIMED" | "CLAIMED_BY_ME" | "CLAIMED_BY_OTHER";
  readonly canForceUnclaim?: boolean;
  readonly readOnlyObserver?: boolean;
  readonly sseLatencyMs?: number;
}

export interface ShellBreadcrumbItem {
  readonly label: string;
  readonly route?: string;
}

export interface ScopeOptionItem {
  readonly id: string;
  readonly label: string;
}

export interface UnifiedScopeOptionGroup {
  readonly label: string;
  readonly options: readonly ScopeOptionItem[];
}

export interface DoubleScopeSelectorLabels {
  readonly teamBuLabel: string;
  readonly workspaceLabel: string;
  readonly allWorkspacesOption: string;
  readonly personalGroupLabel?: string;
  readonly otherSpacesGroupLabel?: string;
  readonly allMySpacesOption?: string;
  readonly globalPlatformLabel?: string;
}

export type MobileCompanionBottomTabKey = "cockpit" | "assistant" | "decisions";

export interface MobileCompanionTabLabels {
  readonly navAriaLabel: string;
  readonly cockpit: string;
  readonly assistant: string;
  readonly decisions: string;
  readonly menuLabel: string;
}

export interface FourZoneDirectionCShellLabels {
  readonly brandName?: string;
  readonly breadcrumbAriaLabel?: string;
  readonly workspacePrefix: string;
  readonly searchTriggerPlaceholder: string;
  readonly contextualHelpButtonLabel: string;
  readonly notificationsButtonLabel: string;
  readonly notificationsDrawerTitle: string;
  readonly notificationsEmptyText: string;
  readonly notificationsVsActivityHint?: string;
  readonly notificationsOpenActivityCta?: string;
  readonly autonomousNominalGroupTitle?: string;
  readonly autonomousDefaultTriggerLabel?: string;
  readonly sidebarAriaLabel: string;
  readonly railCollapseLabel: string;
  readonly railExpandLabel: string;
  readonly packSelectorLabel: string;
  readonly helpColumnTitle: string;
  readonly helpColumnExpectedTitle: string;
  readonly helpColumnExpectedBody: string;
  readonly helpColumnScrollMoreLabel?: string;
  readonly menuEntries: Record<Exclude<EightFixedMenuKey, "organization">, string> & {
    readonly organization?: string;
  };
  readonly organizationMenuLabel?: string;
  readonly activityMenuLabel?: string;
  readonly doubleSelector?: DoubleScopeSelectorLabels;
  readonly mobileTabs?: MobileCompanionTabLabels;
  readonly mobileDesktopRecommendedText?: string;
  readonly contextual?: ContextualShellLabels;
  readonly presenceClaimLabels?: PresenceClaimPillLabels;
  readonly toastDismissLabel?: string;
  readonly themeSwitchToDarkLabel?: string;
  readonly themeSwitchToLightLabel?: string;
  readonly backToCockpitTitle?: string;
}

export interface WorkspaceSwitcherOption {
  readonly id: string;
  readonly label: string;
  readonly groupLabel?: string;
}

export interface FourZoneDirectionCShellProps {
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly breadcrumbItems?: readonly ShellBreadcrumbItem[];
  readonly onNavigateBreadcrumb?: (route: string) => void;
  readonly activeWorkspaceName: string;
  readonly activeScopeId?: string;
  readonly workspaceOptions?: readonly WorkspaceSwitcherOption[];
  readonly teamBuOptions?: readonly ScopeOptionItem[];
  readonly activeTeamBuId?: string;
  readonly onSelectTeamBu?: (scopeId: string) => void;
  readonly workspaceSelectorOptions?: readonly ScopeOptionItem[];
  readonly activeWorkspaceSelectorId?: string;
  readonly onSelectWorkspaceFromSidebar?: (scopeId: string) => void;
  readonly unifiedScopeGroups?: readonly UnifiedScopeOptionGroup[];
  readonly unifiedAllSpacesOption?: ScopeOptionItem;
  readonly unifiedScopeLabel?: string;
  readonly activeUnifiedScopeId?: string;
  readonly onSelectUnifiedScope?: (scopeId: string) => void;
  readonly onNavigateHome?: () => void;
  readonly doubleSelectorLabels?: DoubleScopeSelectorLabels;
  readonly activePackKey: string;
  readonly availablePacks: readonly string[];
  readonly userDisplayName?: string;
  readonly userHatLabel?: string;
  readonly pendingDecisionsTotal: number;
  readonly notifications?: readonly UiNotificationCenterItem[];
  readonly onSelectNotification?: (item: UiNotificationCenterItem) => void;
  readonly onClaimNotification?: (notificationId: string) => void;
  readonly onReleaseNotification?: (notificationId: string, force: boolean) => void;
  readonly viewportWidth?: number;
  readonly isDesktopOnlyRoute?: boolean;
  readonly mobileDesktopRecommendedText?: string;
  readonly activeMobileBottomTab?: MobileCompanionBottomTabKey | null;
  readonly onSelectMobileBottomTab?: (tab: MobileCompanionBottomTabKey) => void;
  readonly labels: FourZoneDirectionCShellLabels;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly hiddenMenuKeys?: readonly EightFixedMenuKey[];
  readonly onSelectMenu: (key: EightFixedMenuKey, route: string) => void;
  readonly onSelectActivityMenu?: (route: string) => void;
  readonly onOpenWorkspaceSwitcher?: () => void;
  readonly onSelectWorkspace?: (scopeId: string) => void;
  readonly onOpenSearchCommand?: () => void;
  readonly onSelectPack?: (packKey: string) => void;
  readonly onOpenUserDropdown?: () => void;
  readonly headerUserControl?: React.ReactNode;
  readonly sidebarSecondarySlot?: React.ReactNode;
  readonly renderSidebarFooter?: (railCollapsed: boolean) => React.ReactNode;
  readonly helpColumnContent?: React.ReactNode;
  readonly helpColumnOpen?: boolean;
  readonly helpColumnToggleDisabled?: boolean;
  readonly onHelpColumnOpenChange?: (open: boolean) => void;
  readonly mobileDrawerCloseSignal?: string | boolean | number;
  readonly shellMode?: ShellContextMode;
  readonly activePlatformSection?: PlatformSectionKey | null;
  readonly activeSpaceSection?: SpaceSectionKey | null;
  readonly activeSpace?: ShellSpaceSummaryItem | null;
  readonly spaces?: readonly ShellSpaceSummaryItem[];
  readonly showAdminNav?: boolean;
  readonly onNavigatePlatform?: (section: PlatformSectionKey) => void;
  readonly onEnterSpace?: (workspaceId: string, section?: SpaceSectionKey) => void;
  readonly onSelectSpaceSection?: (section: SpaceSectionKey) => void;
  readonly onOpenNewSpaceModal?: () => void;
  /** Opt-in edge-to-edge `<main>` layout dropping default `p-6` so child owns inner scrolling. */
  readonly integratedLayout?: boolean;
  readonly theme?: "light" | "dark" | "system";
  readonly onToggleTheme?: () => void;
  readonly children: React.ReactNode;
}
