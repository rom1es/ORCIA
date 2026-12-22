import React, { useEffect, useRef, useState } from "react";
import type { UiAssistantAttachedFileItem, UiAssistantAutocompleteOption } from "./AssistantPromptPlusAndAutocomplete";
import type { UiAssistantRagCitationItem } from "./AssistantResponseFooterActionsAndCitations";
import type {
  AssistantSpeedSelectorAndStreamViewLabels,
  UiAssistantModelOption,
  UiAssistantSpeedMode,
} from "./AssistantSpeedSelectorTypes";
import type { UiInferenceEffort, UiInferenceTier } from "./InferenceTierAndEffortSelector";

export function useAssistantSpeedViewState({
  initialSpeed,
  initialDeepAudit,
  supportsTools,
  initialTier,
  initialEffort,
  hideLegacySpeedPills = false,
  prefillPrompt,
  onPrefillConsumed,
  resetSignal = 0,
  errorMessage = null,
  inputRef,
}: {
  readonly initialSpeed: UiAssistantSpeedMode;
  readonly initialDeepAudit: boolean;
  readonly supportsTools: boolean;
  readonly initialTier: UiInferenceTier;
  readonly initialEffort?: UiInferenceEffort;
  readonly hideLegacySpeedPills?: boolean;
  readonly prefillPrompt: string | null;
  readonly onPrefillConsumed?: () => void;
  readonly resetSignal?: number;
  readonly errorMessage?: string | null;
  readonly inputRef: React.RefObject<HTMLTextAreaElement | null>;
}) {
  const defaultEffort: UiInferenceEffort = !supportsTools
    ? "fast"
    : initialEffort ?? (initialDeepAudit ? "deep" : hideLegacySpeedPills ? "balanced" : initialSpeed === "SPEED_2_AGENT_TOOLS" ? "balanced" : "fast");
  const defaultSpeed: UiAssistantSpeedMode = !supportsTools
    ? "SPEED_1_FAST"
    : initialDeepAudit
      ? "SPEED_3_DEEP_AUDIT"
      : hideLegacySpeedPills && defaultEffort === "balanced"
        ? "SPEED_2_AGENT_TOOLS"
        : initialSpeed;
  const [speed, setSpeed] = useState<UiAssistantSpeedMode>(defaultSpeed);
  const [deepAuditActive, setDeepAuditActive] = useState<boolean>(initialDeepAudit && supportsTools);
  const [tier, setTier] = useState<UiInferenceTier>(initialTier);
  const [effort, setEffort] = useState<UiInferenceEffort>(defaultEffort);
  const [pickerOpen, setPickerOpen] = useState<boolean>(false);
  const [thinkingSubmenuOpen, setThinkingSubmenuOpen] = useState<boolean>(true);
  const [plusMenuOpen, setPlusMenuOpen] = useState<boolean>(false);
  const [promptText, setPromptText] = useState<string>(() => prefillPrompt ?? "");
  const [lastSubmittedPrompt, setLastSubmittedPrompt] = useState<string>("");
  const [lastSubmittedFiles, setLastSubmittedFiles] = useState<readonly UiAssistantAttachedFileItem[]>([]);
  const [userEditedTierOrEffort, setUserEditedTierOrEffort] = useState<boolean>(false);
  const [localStoppedFlag, setLocalStoppedFlag] = useState<boolean>(false);
  const [attachedFiles, setAttachedFiles] = useState<readonly UiAssistantAttachedFileItem[]>([]);
  const [forcedAutocompleteKind, setForcedAutocompleteKind] = useState<"agent" | "skill" | null>(null);

  useEffect(() => {
    if (!supportsTools) {
      setSpeed("SPEED_1_FAST");
      setDeepAuditActive(false);
      setEffort("fast");
    } else if (hideLegacySpeedPills && !userEditedTierOrEffort && !deepAuditActive) {
      setSpeed("SPEED_2_AGENT_TOOLS");
      setEffort("balanced");
    }
  }, [supportsTools, hideLegacySpeedPills, userEditedTierOrEffort, deepAuditActive]);

  useEffect(() => {
    if (!prefillPrompt) return;
    setPromptText(prefillPrompt);
    setSpeed(supportsTools ? "SPEED_2_AGENT_TOOLS" : "SPEED_1_FAST");
    setEffort(supportsTools ? "balanced" : "fast");
    onPrefillConsumed?.();
    inputRef.current?.focus();
  }, [prefillPrompt, onPrefillConsumed, supportsTools, inputRef]);

  const prevResetSignalRef = useRef<number>(resetSignal);
  useEffect(() => {
    if (resetSignal !== prevResetSignalRef.current) {
      prevResetSignalRef.current = resetSignal;
      setPromptText("");
      setLastSubmittedPrompt("");
      setLastSubmittedFiles([]);
      setLocalStoppedFlag(false);
      setAttachedFiles([]);
      setForcedAutocompleteKind(null);
      setPlusMenuOpen(false);
      setPickerOpen(false);
    }
  }, [resetSignal]);

  const prevErrorRef = useRef<string | null>(errorMessage);
  useEffect(() => {
    const hadError = Boolean(prevErrorRef.current);
    prevErrorRef.current = errorMessage;
    if (!hadError && errorMessage && lastSubmittedPrompt) {
      setPromptText((curr) => (curr.trim() ? curr : lastSubmittedPrompt));
      if (lastSubmittedFiles.length > 0) {
        setAttachedFiles((curr) => (curr.length > 0 ? curr : lastSubmittedFiles));
      }
    }
  }, [errorMessage, lastSubmittedPrompt, lastSubmittedFiles]);

  const handleSelectEffort = (nextEffort: UiInferenceEffort) => {
    if (!supportsTools && nextEffort !== "fast") {
      setEffort("fast");
      setDeepAuditActive(false);
      setSpeed("SPEED_1_FAST");
      return;
    }
    setUserEditedTierOrEffort(true);
    setEffort(nextEffort);
    setDeepAuditActive(nextEffort === "deep");
    setSpeed(nextEffort === "deep" ? "SPEED_3_DEEP_AUDIT" : nextEffort === "balanced" ? "SPEED_2_AGENT_TOOLS" : "SPEED_1_FAST");
  };

  const handlePromptChange = (val: string) => {
    setPromptText(val);
    setForcedAutocompleteKind(null);
    if (!supportsTools) {
      setSpeed("SPEED_1_FAST");
      setDeepAuditActive(false);
      setEffort("fast");
      return;
    }
    if (!deepAuditActive && !userEditedTierOrEffort) {
      const hasTarget = /(?:^|\s)(@[a-zA-Z0-9_-]+|\/[a-zA-Z0-9_-]+)/.test(val);
      if (hasTarget || hideLegacySpeedPills) {
        setSpeed(hasTarget ? "SPEED_2_AGENT_TOOLS" : hideLegacySpeedPills ? "SPEED_2_AGENT_TOOLS" : "SPEED_1_FAST");
        setEffort("balanced");
      } else {
        setSpeed("SPEED_1_FAST");
        setEffort("fast");
      }
    }
  };

  return {
    speed, setSpeed, deepAuditActive, setDeepAuditActive, tier, setTier, effort, setEffort,
    pickerOpen, setPickerOpen, thinkingSubmenuOpen, setThinkingSubmenuOpen, plusMenuOpen, setPlusMenuOpen,
    promptText, setPromptText, lastSubmittedPrompt, setLastSubmittedPrompt, lastSubmittedFiles, setLastSubmittedFiles,
    userEditedTierOrEffort, setUserEditedTierOrEffort, localStoppedFlag, setLocalStoppedFlag,
    attachedFiles, setAttachedFiles, forcedAutocompleteKind, setForcedAutocompleteKind,
    handleSelectEffort, handlePromptChange,
  };
}

export function resolveDisplayModelBadge(activeModelOption: UiAssistantModelOption): string {
  if (activeModelOption.configuredModelName && activeModelOption.title !== activeModelOption.configuredModelName) {
    return `${activeModelOption.title} (${activeModelOption.configuredModelName})`;
  }
  return activeModelOption.configuredModelName || activeModelOption.title;
}

export function mergeRagCitationsWithFiles(
  ragCitations: readonly UiAssistantRagCitationItem[],
  lastSubmittedFiles: readonly UiAssistantAttachedFileItem[],
): readonly UiAssistantRagCitationItem[] {
  return [
    ...ragCitations,
    ...lastSubmittedFiles
      .map((f) => ({ title: f.name, uri: f.uri ?? `#local-file-${encodeURIComponent(f.name)}` }))
      .filter((item) => !ragCitations.some((r) => r.uri === item.uri || r.title === item.title)),
  ];
}

export function resolveEffectiveTurnPrompt(
  overridePrompt: string | undefined,
  promptText: string,
  lastSubmittedPrompt: string,
  defaultGreetingPrompt: string,
): string {
  const trimmed = (overridePrompt ?? promptText).trim();
  return trimmed || lastSubmittedPrompt || defaultGreetingPrompt;
}

export function findTopAutocompleteMatch(
  kind: "agent" | "skill",
  query: string,
  promptText: string,
  mergedAgentOptions: readonly UiAssistantAutocompleteOption[],
  mergedSkillOptions: readonly UiAssistantAutocompleteOption[],
): UiAssistantAutocompleteOption | null {
  const list = kind === "agent" ? mergedAgentOptions : mergedSkillOptions;
  const q = query.toLowerCase();
  const matches = list.filter((opt) => !q || opt.slug.toLowerCase().includes(q) || opt.label.toLowerCase().includes(q));
  if (matches.length > 0 && (q.length === 0 || !promptText.includes(" "))) {
    return matches[0] ?? null;
  }
  return null;
}

export function useAssistantPinnedScroll(
  deps: readonly unknown[],
  resetKeys: readonly unknown[] = [],
) {
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);
  const streamContentRef = useRef<HTMLDivElement | null>(null);
  const isUserPinnedToBottomRef = useRef<boolean>(true);
  const isProgrammaticScrollRef = useRef<boolean>(false);
  const lastProgrammaticScrollTopRef = useRef<number | null>(null);
  const lastScrollTopRef = useRef<number | null>(null);
  const lastScrollHeightRef = useRef<number | null>(null);
  const rafIdRef = useRef<number | null>(null);
  const prevResetKeysRef = useRef<readonly unknown[]>(resetKeys);
  const [isPinnedToBottom, setIsPinnedToBottom] = useState<boolean>(true);

  const applyProgrammaticScrollToBottom = (el: HTMLDivElement) => {
    isProgrammaticScrollRef.current = true;
    el.scrollTop = el.scrollHeight;
    lastProgrammaticScrollTopRef.current = el.scrollTop;
    lastScrollTopRef.current = el.scrollTop;
    lastScrollHeightRef.current = el.scrollHeight;
    if (typeof window !== "undefined" && typeof window.requestAnimationFrame === "function") {
      if (rafIdRef.current !== null && typeof window.cancelAnimationFrame === "function") {
        window.cancelAnimationFrame(rafIdRef.current);
      }
      rafIdRef.current = window.requestAnimationFrame(() => {
        rafIdRef.current = null;
        const currentEl = scrollContainerRef.current;
        if (!currentEl || !isUserPinnedToBottomRef.current) {
          isProgrammaticScrollRef.current = false;
          return;
        }
        currentEl.scrollTop = currentEl.scrollHeight;
        lastProgrammaticScrollTopRef.current = currentEl.scrollTop;
        lastScrollTopRef.current = currentEl.scrollTop;
        lastScrollHeightRef.current = currentEl.scrollHeight;
        isProgrammaticScrollRef.current = false;
      });
    } else {
      isProgrammaticScrollRef.current = false;
    }
  };

  const handleStreamScroll = () => {
    const el = scrollContainerRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const prevScrollTop = lastScrollTopRef.current;
    const prevScrollHeight = lastScrollHeightRef.current;
    lastScrollTopRef.current = el.scrollTop;
    lastScrollHeightRef.current = el.scrollHeight;

    if (isProgrammaticScrollRef.current) {
      const matchesProgrammaticTop =
        lastProgrammaticScrollTopRef.current !== null &&
        Math.abs(el.scrollTop - lastProgrammaticScrollTopRef.current) <= 1;
      isProgrammaticScrollRef.current = false;
      if (matchesProgrammaticTop) {
        return;
      }
    }
    if (
      prevScrollHeight !== null &&
      prevScrollHeight > 0 &&
      el.scrollHeight > prevScrollHeight &&
      prevScrollTop !== null &&
      el.scrollTop === prevScrollTop &&
      isUserPinnedToBottomRef.current
    ) {
      return;
    }

    if (distanceFromBottom > 48 && isUserPinnedToBottomRef.current) {
      isUserPinnedToBottomRef.current = false;
      setIsPinnedToBottom(false);
    } else if (distanceFromBottom <= 24 && !isUserPinnedToBottomRef.current) {
      isUserPinnedToBottomRef.current = true;
      setIsPinnedToBottom(true);
    }
  };

  const scrollToStreamBottom = () => {
    const el = scrollContainerRef.current;
    isUserPinnedToBottomRef.current = true;
    setIsPinnedToBottom(true);
    if (el) applyProgrammaticScrollToBottom(el);
  };

  const pinToBottomRef = () => {
    isUserPinnedToBottomRef.current = true;
    setIsPinnedToBottom(true);
  };

  useEffect(() => {
    const el = scrollContainerRef.current;
    if (isUserPinnedToBottomRef.current && deps.some(Boolean) && el) {
      applyProgrammaticScrollToBottom(el);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    const prev = prevResetKeysRef.current;
    const changed =
      prev.length !== resetKeys.length ||
      resetKeys.some((value, index) => !Object.is(value, prev[index]));
    if (!changed) return;
    prevResetKeysRef.current = resetKeys;
    isUserPinnedToBottomRef.current = true;
    setIsPinnedToBottom(true);
    if (scrollContainerRef.current) {
      applyProgrammaticScrollToBottom(scrollContainerRef.current);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, resetKeys);

  useEffect(() => {
    const contentEl = streamContentRef.current;
    const observer =
      typeof ResizeObserver !== "undefined" && contentEl
        ? new ResizeObserver(() => {
            if (isUserPinnedToBottomRef.current && scrollContainerRef.current) {
              applyProgrammaticScrollToBottom(scrollContainerRef.current);
            }
          })
        : null;
    if (observer && contentEl) {
      observer.observe(contentEl);
    }
    return () => {
      observer?.disconnect();
      if (
        rafIdRef.current !== null &&
        typeof window !== "undefined" &&
        typeof window.cancelAnimationFrame === "function"
      ) {
        window.cancelAnimationFrame(rafIdRef.current);
        rafIdRef.current = null;
      }
    };
  }, []);

  return {
    scrollContainerRef,
    streamContentRef,
    isPinnedToBottom,
    handleStreamScroll,
    scrollToStreamBottom,
    pinToBottomRef,
  };
}

export function AssistantTechnicalCacheHeader({
  labels,
  cacheHit,
  cacheLookupMs,
  cacheKey,
  nodes1To4DeterministicMs,
  ttftMs,
}: {
  readonly labels: AssistantSpeedSelectorAndStreamViewLabels;
  readonly cacheHit: boolean;
  readonly cacheLookupMs: number;
  readonly cacheKey: string;
  readonly nodes1To4DeterministicMs: number;
  readonly ttftMs: number;
}): React.JSX.Element {
  return (
    <header className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-2">
      <h3 className="text-sm font-semibold">{labels.headerTitle}</h3>
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span
          data-testid="assistant-prompt-cache-badge"
          className="rounded border border-border-subtle bg-surface-secondary px-2 py-0.5 font-mono text-[11px]"
        >
          {`${cacheHit ? labels.cacheHitBadge : labels.cacheMissBadge} · ${cacheLookupMs} ${labels.durationMsUnit} · ${cacheKey}`}
        </span>
        <span
          data-testid="assistant-nodes-deterministic-badge"
          className="rounded bg-surface-secondary px-2 py-0.5 font-mono text-[11px] text-text-secondary"
        >
          {`${labels.nodesDeterministicLabel}: ${nodes1To4DeterministicMs} ${labels.durationMsUnit}`}
        </span>
        <span
          data-testid="assistant-ttft-badge"
          className="rounded bg-action-primary/15 px-2 py-0.5 font-mono text-[11px] font-semibold text-action-primary"
        >
          {`${labels.ttftBadgePrefix}: ${ttftMs} ${labels.durationMsUnit}`}
        </span>
      </div>
    </header>
  );
}
