import { OrciaProblemError } from "@orcia/api-client";
import { OrciaAlertBanner } from "@orcia/ui";
import React from "react";
import { useI18n } from "../i18n";

export interface PackSlotUnboundMeta {
  readonly errorCode?: string;
  readonly missingSlots: readonly string[];
  readonly missingDatasourceSlots: readonly {
    readonly slotId: string;
    readonly label: string;
  }[];
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" ? (value as Record<string, unknown>) : null;
}

export function extractPackSlotUnboundMeta(error: unknown): PackSlotUnboundMeta | null {
  const source =
    error instanceof OrciaProblemError ? error.problem : asRecord(error) ?? asRecord(asRecord(error)?.problem);
  if (!source) return null;

  const rec = asRecord(source);
  if (!rec) return null;

  const errorCode = typeof rec.error_code === "string" ? rec.error_code : undefined;
  const problemType = typeof rec.type === "string" ? rec.type : "";
  const rawMissingSlots = Array.isArray(rec.missing_slots)
    ? rec.missing_slots.filter((s): s is string => typeof s === "string" && s.trim().length > 0)
    : [];
  const rawMissingDs = Array.isArray(rec.missing_datasource_slots)
    ? rec.missing_datasource_slots
        .map((item) => {
          const itemRec = asRecord(item);
          if (!itemRec || typeof itemRec.slot_id !== "string") return null;
          const label =
            typeof itemRec.label === "string" && itemRec.label.trim().length > 0
              ? itemRec.label
              : itemRec.slot_id;
          return { slotId: itemRec.slot_id, label };
        })
        .filter((x): x is { readonly slotId: string; readonly label: string } => x !== null)
    : [];

  const isMatch =
    errorCode === "ERR_PACK_SLOT_UNBOUND" ||
    problemType.endsWith("pack-slot-unbound") ||
    rawMissingDs.length > 0 ||
    (rawMissingSlots.length > 0 && (rec.status === 422 || problemType.includes("slot")));

  if (!isMatch) return null;
  return {
    errorCode,
    missingSlots: rawMissingSlots,
    missingDatasourceSlots: rawMissingDs,
  };
}

export function isPackSlotUnboundError(error: unknown): boolean {
  return extractPackSlotUnboundMeta(error) !== null;
}

export interface PackSlotUnboundInlineAlertProps {
  readonly error: unknown;
  readonly workspaceId?: string;
  readonly onNavigateToSources?: (route: string) => void;
  readonly testId?: string;
}

export function PackSlotUnboundInlineAlert({
  error,
  workspaceId,
  onNavigateToSources,
  testId = "pack-slot-unbound-inline-alert",
}: PackSlotUnboundInlineAlertProps): React.ReactElement | null {
  const { dictionary } = useI18n();
  const copy = dictionary.packSlotUnboundAlert;
  const meta = extractPackSlotUnboundMeta(error);
  if (!meta) return null;

  const labels =
    meta.missingDatasourceSlots.length > 0
      ? meta.missingDatasourceSlots.map((s) => s.label)
      : meta.missingSlots;
  const body =
    labels.length > 0 ? copy.bodyTemplate.replace("{slots}", labels.join(", ")) : copy.genericBody;
  const targetRoute = workspaceId
    ? `/spaces/${encodeURIComponent(workspaceId)}/sources`
    : "/admin?tab=packs";

  return (
    <OrciaAlertBanner
      tone="amber"
      role="alert"
      title={copy.title}
      testId={testId}
      action={
        onNavigateToSources ? (
          <button
            type="button"
            data-testid="pack-slot-unbound-connect-sources-btn"
            onClick={() => onNavigateToSources(targetRoute)}
            className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm whitespace-nowrap"
          >
            {copy.connectSourcesCta}
          </button>
        ) : undefined
      }
    >
      <span className="text-xs">{body}</span>
    </OrciaAlertBanner>
  );
}
