import {
  OrciaIcon,
  type UiAssistantAutocompleteOption,
  type UiAssistantAutocompleteSuggestion,
} from "@orcia/ui";
import React, { useMemo } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";

export interface AssistantStarterCardItem {
  readonly slug: string;
  readonly prompt: string;
  readonly description: string;
}

export function buildAssistantStarterCards(
  agentOptions: readonly UiAssistantAutocompleteOption[],
  autocompleteSuggestions: readonly UiAssistantAutocompleteSuggestion[],
  maxCards = 4,
): readonly AssistantStarterCardItem[] {
  const seen = new Set<string>();
  const cards: AssistantStarterCardItem[] = [];

  for (const suggestion of autocompleteSuggestions) {
    if (suggestion.kind !== "agent") continue;
    const rawSlug = suggestion.token.replace(/^@/, "").trim();
    if (!rawSlug || seen.has(rawSlug)) continue;
    seen.add(rawSlug);
    const description = suggestion.description?.trim() || suggestion.name.trim();
    cards.push({
      slug: rawSlug,
      prompt: `@${rawSlug} ${description}`.trim(),
      description,
    });
    if (cards.length >= maxCards) return cards;
  }

  for (const agent of agentOptions) {
    if (agent.kind !== "agent") continue;
    const rawSlug = agent.slug.replace(/^@/, "").trim();
    if (!rawSlug || seen.has(rawSlug)) continue;
    seen.add(rawSlug);
    const description = agent.description?.trim() || agent.label.trim();
    cards.push({
      slug: rawSlug,
      prompt: `@${rawSlug} ${description}`.trim(),
      description,
    });
    if (cards.length >= maxCards) return cards;
  }

  return cards;
}

export interface AssistantEmptyStateCardsProps {
  readonly welcomeTitle?: string;
  readonly subtitle?: string;
  readonly activePacksCount: number | undefined;
  readonly canManagePacks: boolean;
  readonly workspaceName: string;
  readonly agentOptions: readonly UiAssistantAutocompleteOption[];
  readonly autocompleteSuggestions: readonly UiAssistantAutocompleteSuggestion[];
  readonly onSelectStarter: (prefillPrompt: string) => void;
  readonly onNavigatePacks: () => void;
  readonly onCopyPackRequest: (requestText: string) => void;
}

export function AssistantEmptyStateCards({
  welcomeTitle,
  subtitle,
  activePacksCount,
  canManagePacks,
  workspaceName,
  agentOptions,
  autocompleteSuggestions,
  onSelectStarter,
  onNavigatePacks,
  onCopyPackRequest,
}: AssistantEmptyStateCardsProps): React.JSX.Element {
  const { dictionary } = useI18n();
  const copy = dictionary.featureInboxAssistant.emptyState;
  const starterCards = useMemo(
    () => buildAssistantStarterCards(agentOptions, autocompleteSuggestions, 4),
    [agentOptions, autocompleteSuggestions],
  );

  const showZeroPacksBanner = activePacksCount === 0;
  const resolvedSpaceName = workspaceName.trim() || dictionary.modulePages.inbox.uriBadgeExample;

  return (
    <div
      data-testid="assistant-empty-state"
      className="space-y-6 py-8"
    >
      <div className="space-y-1.5">
        <h2
          data-testid="assistant-welcome-hero-title"
          className="text-base font-semibold tracking-tight text-text-primary"
        >
          {welcomeTitle ?? copy.title}
        </h2>
        <p className="max-w-xl text-sm text-text-secondary">
          {subtitle ?? copy.subtitle}
        </p>
      </div>

      {showZeroPacksBanner ? (
        <div
          data-testid="assistant-zero-packs-banner"
          className="flex flex-col justify-between gap-4 rounded-xl border p-5 sm:flex-row sm:items-center"
          style={{
            backgroundColor: "var(--color-surface-card)",
            borderColor: "var(--color-border)",
          }}
        >
          <div className="space-y-1">
            <div className="text-sm font-semibold text-text-primary">
              {copy.zeroPacksTitle}
            </div>
            <p className="text-xs leading-relaxed text-text-secondary">
              {canManagePacks ? copy.zeroPacksManagerBody : copy.zeroPacksMemberBody}
            </p>
          </div>
          {canManagePacks ? (
            <button
              type="button"
              data-testid="assistant-zero-packs-activate-btn"
              onClick={onNavigatePacks}
              className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm orcia-ds-nowrap inline-flex shrink-0 items-center gap-1.5"
            >
              <span>{copy.activatePacksCta}</span>
              <OrciaIcon name="arrowRight" size={14} />
            </button>
          ) : (
            <button
              type="button"
              data-testid="assistant-zero-packs-copy-btn"
              onClick={() =>
                onCopyPackRequest(
                  formatI18nTemplate(copy.copyRequestTemplate, {
                    spaceName: resolvedSpaceName,
                  }),
                )
              }
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm orcia-ds-nowrap inline-flex shrink-0 items-center gap-1.5"
            >
              <OrciaIcon name="copy" size={14} />
              <span>{copy.copyRequestCta}</span>
            </button>
          )}
        </div>
      ) : (
        <div
          data-testid="assistant-empty-state-grid"
          className="grid grid-cols-1 gap-3 sm:grid-cols-2"
        >
          {starterCards.map((card) => (
            <button
              key={card.slug}
              type="button"
              data-testid={`assistant-starter-card-${card.slug}`}
              onClick={() => onSelectStarter(card.prompt)}
              className="group rounded-xl border border-[var(--color-border)] p-4 text-left transition-colors hover:border-[var(--color-badge-cobalt-border)]"
              style={{
                backgroundColor: "var(--color-surface-card)",
              }}
            >
              <div className="flex items-center gap-2 text-xs font-semibold text-text-primary transition-colors group-hover:text-[var(--color-primary-cobalt)]">
                <span style={{ color: "var(--color-primary-cobalt)" }}>
                  <OrciaIcon name="agents" size={14} />
                </span>
                <span>@{card.slug}</span>
              </div>
              <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-text-secondary">
                {card.description}
              </p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
