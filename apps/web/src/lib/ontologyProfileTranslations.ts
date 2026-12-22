export const ONTOLOGY_PROFILE_KEYS = [
  "EXECUTIVE",
  "PM_BUSINESS",
  "ARCHITECT",
  "TECH_LEAD",
  "DEVELOPER",
  "SECOPS",
] as const;

export function mergeProfileTranslationsOnEdit(
  existing: Readonly<Record<string, string>> | undefined,
  previousDefinition: string,
  nextDefinition: string,
): Record<string, string> {
  const prevTrimmed = previousDefinition.trim();
  const merged: Record<string, string> = {};
  for (const key of ONTOLOGY_PROFILE_KEYS) {
    const current = existing?.[key]?.trim() ?? "";
    const isCustomized = current.length > 0 && current !== prevTrimmed;
    merged[key] = isCustomized ? current : nextDefinition;
  }
  return merged;
}
