import type { IamAccountResponse } from "@orcia/api-client";
import type { ConfiguredOrgUnit } from "../../../components/platformSetupStorageHelpers";

export interface ResolvedAccountTopology {
  readonly ledBus: readonly ConfiguredOrgUnit[];
  readonly ontologyLedBus: readonly ConfiguredOrgUnit[];
  readonly ledTeams: readonly ConfiguredOrgUnit[];
  readonly memberTeams: readonly ConfiguredOrgUnit[];
}

export function resolveAccountTopology(
  acc: IamAccountResponse,
  orgUnits: readonly ConfiguredOrgUnit[],
): ResolvedAccountTopology {
  const principalLower = acc.principal_id.toLowerCase().trim();
  const emailLower = acc.email ? acc.email.toLowerCase().trim() : null;

  const isMatchUser = (idOrEmail?: string | null) => {
    if (!idOrEmail) return false;
    const lower = idOrEmail.toLowerCase().trim();
    return lower === principalLower || (emailLower !== null && lower === emailLower);
  };

  const ledBus: ConfiguredOrgUnit[] = [];
  const ontologyLedBus: ConfiguredOrgUnit[] = [];
  const ledTeams: ConfiguredOrgUnit[] = [];
  const memberTeams: ConfiguredOrgUnit[] = [];

  for (const unit of orgUnits) {
    const isLead =
      (unit.level === "BU" && acc.led_bu_ids?.includes(unit.id)) ||
      (unit.level === "TEAM" && acc.led_team_ids?.includes(unit.id)) ||
      (Array.isArray(unit.leadUserIds) && unit.leadUserIds.some(isMatchUser)) ||
      isMatchUser(unit.leadUserId);
    const isOntoLead =
      unit.level === "BU" &&
      (Boolean(acc.ontology_led_bu_ids?.includes(unit.id)) ||
        (Array.isArray(unit.ontologyLeadUserIds) &&
          unit.ontologyLeadUserIds.some(isMatchUser)));

    if (unit.level === "BU") {
      if (isLead && !ledBus.some((b) => b.id === unit.id)) {
        ledBus.push(unit);
      }
      if (isOntoLead && !ontologyLedBus.some((b) => b.id === unit.id)) {
        ontologyLedBus.push(unit);
      }
    } else if (unit.level === "TEAM") {
      if (isLead) {
        if (!ledTeams.some((t) => t.id === unit.id)) {
          ledTeams.push(unit);
        }
      } else {
        const isMember =
          acc.team_ids?.includes(unit.id) ||
          acc.team_ids?.includes(unit.slug) ||
          (Array.isArray(unit.memberUserIds) && unit.memberUserIds.some(isMatchUser));
        if (isMember && !memberTeams.some((t) => t.id === unit.id)) {
          memberTeams.push(unit);
        }
      }
    }
  }

  return { ledBus, ontologyLedBus, ledTeams, memberTeams };
}
