import { OrciaIcon, OrciaTooltip, StatusBadge } from "@orcia/ui";
import React, { useState } from "react";
import type { OntologyPromotionProposalDetailItem } from "../../components/ontologyApiBridge";
import type { OntologyGlossaryCopy } from "../../i18n/locales/ontology_glossary_labels";
import type { PlatformGlossaryCopy } from "../../i18n/locales/platform_glossary_labels";
import { normalizeOntologyTier } from "./platformGlossaryHelpers";

export interface OntologyPromotionProposalsTabProps {
  readonly proposals: readonly OntologyPromotionProposalDetailItem[];
  readonly copy: OntologyGlossaryCopy;
  readonly pCopy: PlatformGlossaryCopy;
  readonly hasSearchQuery?: boolean;
  readonly busyProposalId: string | null;
  readonly onDecideProposal: (
    proposalId: string,
    decision: "APPROVE" | "REJECT",
    comment?: string,
  ) => void;
}

export function OntologyPromotionProposalsTab({
  proposals,
  copy,
  pCopy,
  hasSearchQuery = false,
  busyProposalId,
  onDecideProposal,
}: OntologyPromotionProposalsTabProps): React.ReactElement {
  const [commentsById, setCommentsById] = useState<Record<string, string>>({});

  return (
    <section
      data-testid="ontology-promotions-proposals-tab"
      className="overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] shadow-[var(--shadow-card)]"
    >
      {proposals.length === 0 ? (
        <div
          data-testid="ontology-promotions-empty-state"
          className="px-6 py-12 text-center text-sm text-[var(--color-muted-foreground)]"
        >
          {hasSearchQuery ? pCopy.emptyFilteredPromotions : copy.proposalsEmptyState}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-[var(--color-border)] bg-[var(--color-surface-base)] text-[11px] font-semibold uppercase tracking-wider text-[var(--color-muted-foreground)]">
                <th className="px-4 py-3">{pCopy.proposalTableTermColumn}</th>
                <th className="whitespace-nowrap px-3 py-3">{pCopy.proposalTableTransitionColumn}</th>
                <th className="whitespace-nowrap px-3 py-3">{pCopy.proposalTableAuthorColumn}</th>
                <th className="whitespace-nowrap px-3 py-3">{pCopy.proposalTableStatusColumn}</th>
                <th className="whitespace-nowrap px-4 py-3 text-right">
                  {pCopy.proposalTableActionsColumn}
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)] text-xs">
              {proposals.map((p) => {
                const isPending = p.status === "PENDING_REVIEW";
                const isBusy = busyProposalId === p.id;
                const statusLabel =
                  p.status === "APPROVED"
                    ? copy.statusApproved
                    : p.status === "REJECTED"
                      ? copy.statusRejected
                      : copy.statusPending;
                const statusTone =
                  p.status === "APPROVED" ? "emerald" : p.status === "REJECTED" ? "crimson" : "amber";
                const sourceTier = normalizeOntologyTier(p.source_level);
                const targetTier = normalizeOntologyTier(p.target_level);

                return (
                  <tr
                    key={p.id}
                    data-testid={`promotion-proposal-card-${p.id}`}
                    className="transition-colors hover:bg-[var(--color-surface-hover)]"
                  >
                    <td className="px-4 py-3 align-top">
                      <div className="font-semibold text-[var(--color-foreground)]">
                        {p.canonical_term}
                      </div>
                      {p.definition_text ? (
                        <p className="mt-0.5 text-[11px] leading-relaxed text-[var(--color-muted-foreground)]">
                          {p.definition_text}
                        </p>
                      ) : null}
                      {p.collision_detected ? (
                        <div
                          data-testid={`promotion-collision-alert-${p.id}`}
                          className="mt-2 rounded-lg border border-[var(--color-status-warning)] bg-[var(--color-arbitration-bg)] px-2.5 py-1.5 text-[11px] text-[var(--color-foreground)]"
                        >
                          <strong className="inline-flex items-center gap-1">
                            <OrciaIcon name="warning" size={12} />
                            <span>{copy.collisionWarningPrefix}</span>
                          </strong>{" "}
                          {p.colliding_definition ? (
                            <span>{`${copy.existingDefinitionLabel} ${p.colliding_definition}`}</span>
                          ) : null}
                        </div>
                      ) : null}
                      {isPending && p.can_decide ? (
                        <input
                          type="text"
                          autoComplete="off"
                          data-lpignore="true"
                          data-1p-ignore="true"
                          data-bwignore="true"
                          data-form-type="other"
                          data-testid={`promotion-comment-input-${p.id}`}
                          value={commentsById[p.id] ?? ""}
                          onChange={(e) =>
                            setCommentsById((prev) => ({ ...prev, [p.id]: e.target.value }))
                          }
                          placeholder={copy.proposalsCommentPlaceholder}
                          className="mt-2 w-full max-w-md rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2.5 py-1.5 text-xs text-[var(--color-foreground)] placeholder:text-[var(--color-muted-foreground)] focus:border-[var(--color-border-focus)] focus:bg-[var(--color-surface-card)] focus:outline-none"
                        />
                      ) : null}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 align-top text-[var(--color-muted-foreground)]">
                      <StatusBadge
                        label={`${sourceTier} → ${targetTier}`}
                        tone="cobalt"
                        monospace
                      />
                      <div className="mt-1 text-[11px]">{p.target_scope_id}</div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 align-top text-[var(--color-muted-foreground)]">
                      {p.proposed_by_user_id}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 align-top">
                      <StatusBadge label={statusLabel} tone={statusTone} />
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right align-top">
                      {isPending ? (
                        p.can_decide ? (
                          <div className="inline-flex items-center justify-end gap-1.5">
                            <OrciaTooltip content={copy.rejectButtonLabel}>
                              <button
                                type="button"
                                data-testid={`reject-promotion-btn-${p.id}`}
                                aria-label={`${copy.rejectButtonLabel} ${p.canonical_term}`}
                                disabled={isBusy}
                                onClick={() => onDecideProposal(p.id, "REJECT", commentsById[p.id])}
                                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-base)] text-[var(--color-muted-foreground)] transition-colors hover:border-[var(--color-stale-crimson)] hover:text-[var(--color-stale-crimson)] disabled:opacity-50"
                              >
                                <OrciaIcon name="cross" size={14} />
                              </button>
                            </OrciaTooltip>
                            <OrciaTooltip content={copy.approveButtonLabel}>
                              <button
                                type="button"
                                data-testid={`approve-promotion-btn-${p.id}`}
                                aria-label={`${copy.approveButtonLabel} ${p.canonical_term}`}
                                disabled={isBusy}
                                onClick={() => onDecideProposal(p.id, "APPROVE", commentsById[p.id])}
                                className="orcia-ds-btn orcia-ds-btn-primary inline-flex h-8 w-8 items-center justify-center !p-0 disabled:opacity-50"
                              >
                                <OrciaIcon name="check" size={14} />
                              </button>
                            </OrciaTooltip>
                          </div>
                        ) : (
                          <span className="text-[11px] text-[var(--color-muted-foreground)]">
                            {`${pCopy.awaitingArbitrationLabel} ${targetTier}`}
                          </span>
                        )
                      ) : (
                        <span className="text-[11px] text-[var(--color-muted-foreground)]">
                          {copy.spaceGlossaryNoActionsDash}
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
