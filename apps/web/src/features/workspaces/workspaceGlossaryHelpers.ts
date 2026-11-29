import type {
  ControlCenterWorkspaceGovItem,
  OrciaIconName,
  UiOntologyConceptView,
  UiOntologyLevel,
} from "@orcia/ui";
import type { ConfiguredOrgUnit } from "../../components/platformSetupStore";
import { isPersonalSpace } from "../../components/sessionLastVisitedSpace";
import { formatI18nTemplate } from "../../i18n";
import type { FeatureWorkspacesDictionary } from "../../i18n/locales/feature_workspaces_labels";
import type { OntologyGlossaryCopy } from "../../i18n/locales/ontology_glossary_labels";
import type { GlossaryCascadeTierView } from "./WorkspaceGlossaryCascadeGrid";

export function buildWorkspaceGlossaryCascadeModel(params: {
  readonly selectedWorkspace: ControlCenterWorkspaceGovItem | null;
  readonly orgUnits: readonly ConfiguredOrgUnit[];
  readonly displayedConcepts: readonly UiOntologyConceptView[];
  readonly copy: OntologyGlossaryCopy;
  readonly glossaryTabCopy: FeatureWorkspacesDictionary["glossaryTab"];
}): {
  readonly wsName: string;
  readonly wsId: string;
  readonly ownerTeamUnit: ConfiguredOrgUnit | undefined;
  readonly parentBuUnit: ConfiguredOrgUnit | undefined;
  readonly isPersonal: boolean;
  readonly hasTeamTier: boolean;
  readonly teamLabel: string;
  readonly buLabel: string;
  readonly domainText: string;
  readonly teamText: string;
  readonly wsText: string;
  readonly cascadeTiers: readonly GlossaryCascadeTierView[];
} {
  const { selectedWorkspace, orgUnits, displayedConcepts, copy, glossaryTabCopy } = params;
  const wsName = selectedWorkspace?.name ?? copy.workspaceGlossaryDefaultPlatformName;
  const wsId = selectedWorkspace?.workspaceId ?? "scope-global";
  const isPersonal = selectedWorkspace ? isPersonalSpace(selectedWorkspace) : false;
  const ownerTeamUnit = isPersonal
    ? undefined
    : orgUnits.find(
        (u) =>
          u.id === selectedWorkspace?.ownerOrgUnitId ||
          (selectedWorkspace?.ownerOrgUnitName && u.name === selectedWorkspace.ownerOrgUnitName),
      );
  const parentBuUnit = ownerTeamUnit
    ? orgUnits.find((u) => u.id === ownerTeamUnit.parentId && u.level === "BU")
    : orgUnits.find((u) => u.level === "BU");
  const teamLabel = isPersonal
    ? ""
    : (selectedWorkspace?.ownerOrgUnitName ?? ownerTeamUnit?.name ?? "").trim();
  const hasTeamTier = !isPersonal && teamLabel.length > 0;
  const buLabel = parentBuUnit?.name ?? "BU";

  const domainText = formatI18nTemplate(glossaryTabCopy.domainBadgeTemplate, { name: buLabel });
  const teamText = formatI18nTemplate(glossaryTabCopy.teamBadgeTemplate, { name: teamLabel });
  const wsText = formatI18nTemplate(glossaryTabCopy.workspaceBadgeTemplate, { name: wsName });

  const tiers: GlossaryCascadeTierView[] = [
    {
      tierId: "enterprise",
      iconName: "organizationBu" as OrciaIconName,
      badge: copy.workspaceGlossaryEnterpriseTitle,
      subtitle: copy.workspaceGlossaryEnterpriseSub,
      items: displayedConcepts.filter((c) => c.level === "1_ENTERPRISE"),
    },
    {
      tierId: "domain",
      iconName: "divisionLandmark" as OrciaIconName,
      badge: domainText,
      subtitle: copy.workspaceGlossaryDomainSub,
      items: displayedConcepts.filter((c) => c.level === "2_DOMAIN"),
    },
  ];
  if (hasTeamTier) {
    tiers.push({
      tierId: "team",
      iconName: "team" as OrciaIconName,
      badge: teamText,
      subtitle: copy.workspaceGlossaryTeamSub,
      items: displayedConcepts.filter((c) => c.level === "3_TEAM"),
    });
  }
  tiers.push({
    tierId: "workspace",
    iconName: "workspaceFolder" as OrciaIconName,
    badge: wsText,
    subtitle: copy.workspaceGlossaryWorkspaceSub,
    items: displayedConcepts.filter(
      (c) =>
        c.level === "4_WORKSPACE" || c.level === "3_WORKSPACE" || c.level === "4_RUN_EPHEMERAL",
    ),
  });

  return {
    wsName,
    wsId,
    ownerTeamUnit,
    parentBuUnit,
    isPersonal,
    hasTeamTier,
    teamLabel,
    buLabel,
    domainText,
    teamText,
    wsText,
    cascadeTiers: tiers,
  };
}

export function resolveGlossaryPromotionLevel(params: {
  readonly concept: UiOntologyConceptView;
  readonly hasTeamTier: boolean;
  readonly hasTeamScopeId: boolean;
}): UiOntologyLevel {
  const { concept, hasTeamTier, hasTeamScopeId } = params;
  if (concept.nextPromotionLevel && (hasTeamTier || concept.nextPromotionLevel !== "3_TEAM")) {
    return concept.nextPromotionLevel;
  }
  if (concept.level === "4_WORKSPACE" || concept.level === "3_WORKSPACE") {
    return hasTeamTier && hasTeamScopeId ? "3_TEAM" : "2_DOMAIN";
  }
  if (concept.level === "3_TEAM") {
    return "2_DOMAIN";
  }
  return "1_ENTERPRISE";
}
