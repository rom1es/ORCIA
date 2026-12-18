import type { UiManagedAgentItem, UiManagedSkillItem } from "@orcia/ui";
import { ignoreBenignStorageError } from "../utils/benignBrowserError";

export const AGENTS_AND_SKILLS_STORAGE_KEY = "orcia.agents_and_skills.v1";
export const ASSISTANT_PREFILL_PROMPT_STORAGE_KEY =
  "orcia.assistant_prefill_prompt.v1";

export interface CachedAgentsAndSkillsState {
  readonly agents: readonly UiManagedAgentItem[];
  readonly skills: readonly UiManagedSkillItem[];
}

let fallbackMemoryMap = new Map<string, CachedAgentsAndSkillsState>();
let fallbackPrefillPrompt: string | null = null;

function resolveAgentsStorageKey(workspaceId?: string): string {
  const cleaned = (workspaceId ?? "").trim();
  return cleaned ? `${AGENTS_AND_SKILLS_STORAGE_KEY}:${cleaned}` : AGENTS_AND_SKILLS_STORAGE_KEY;
}

export function resetCachedAgentsAndSkillsForTest(): void {
  fallbackMemoryMap = new Map();
  fallbackPrefillPrompt = null;
  if (typeof window !== "undefined") {
    try {
      const toRemove: string[] = [];
      for (let i = 0; i < (window.localStorage?.length ?? 0); i += 1) {
        const key = window.localStorage.key(i);
        if (key && key.startsWith(AGENTS_AND_SKILLS_STORAGE_KEY)) {
          toRemove.push(key);
        }
      }
      for (const key of toRemove) {
        window.localStorage?.removeItem?.(key);
      }
      window.localStorage?.removeItem?.(ASSISTANT_PREFILL_PROMPT_STORAGE_KEY);
      window.sessionStorage?.removeItem?.(ASSISTANT_PREFILL_PROMPT_STORAGE_KEY);
    } catch (err: unknown) {
      ignoreBenignStorageError("agentsStore.storage", err);
    }
  }
}

function readCachedEntryByKey(storageKey: string): CachedAgentsAndSkillsState | null {
  if (
    typeof window === "undefined" ||
    !window.localStorage ||
    typeof window.localStorage.getItem !== "function"
  ) {
    return fallbackMemoryMap.get(storageKey) ?? null;
  }
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (!raw) return fallbackMemoryMap.get(storageKey) ?? null;
    const parsed = JSON.parse(raw) as Partial<CachedAgentsAndSkillsState>;
    const hydrated: CachedAgentsAndSkillsState = {
      agents: Array.isArray(parsed.agents) ? parsed.agents : [],
      skills: Array.isArray(parsed.skills) ? parsed.skills : [],
    };
    fallbackMemoryMap.set(storageKey, hydrated);
    return hydrated;
  } catch (err: unknown) {
    ignoreBenignStorageError("agentsStore.parse", err);
    return fallbackMemoryMap.get(storageKey) ?? null;
  }
}

export function readCachedAgentsAndSkills(
  workspaceId?: string,
): CachedAgentsAndSkillsState {
  const storageKey = resolveAgentsStorageKey(workspaceId);
  const empty: CachedAgentsAndSkillsState = { agents: [], skills: [] };
  return readCachedEntryByKey(storageKey) ?? empty;
}

export function writeCachedAgentsAndSkills(
  state: CachedAgentsAndSkillsState,
  workspaceId?: string,
): void {
  const storageKey = resolveAgentsStorageKey(workspaceId);
  fallbackMemoryMap.set(storageKey, state);
  if (
    typeof window === "undefined" ||
    !window.localStorage ||
    typeof window.localStorage.setItem !== "function"
  ) {
    return;
  }
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(state));
  } catch (err: unknown) {
    ignoreBenignStorageError("agentsStore.write", err);
  }
}

export function writeAssistantPrefillPrompt(prefill: string): void {
  fallbackPrefillPrompt = prefill;
  if (typeof window !== "undefined") {
    try {
      window.localStorage?.setItem?.(
        ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
        prefill,
      );
      window.sessionStorage?.setItem?.(
        ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
        prefill,
      );
      window.dispatchEvent?.(
        new CustomEvent("orcia:assistant-prefill", { detail: prefill }),
      );
    } catch (err: unknown) {
      ignoreBenignStorageError("agentsStore.storage", err);
    }
  }
}

export function readAssistantPrefillPrompt(): string | null {
  if (typeof window !== "undefined") {
    try {
      const fromSession = window.sessionStorage?.getItem?.(
        ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
      );
      if (fromSession) return fromSession;
      const fromLocal = window.localStorage?.getItem?.(
        ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
      );
      if (fromLocal) return fromLocal;
    } catch (err: unknown) {
      ignoreBenignStorageError("agentsStore.storage", err);
    }
  }
  return fallbackPrefillPrompt;
}

export function consumeAssistantPrefillPrompt(): string | null {
  let found = fallbackPrefillPrompt;
  fallbackPrefillPrompt = null;
  if (typeof window !== "undefined") {
    try {
      const fromSession = window.sessionStorage?.getItem?.(
        ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
      );
      const fromLocal = window.localStorage?.getItem?.(
        ASSISTANT_PREFILL_PROMPT_STORAGE_KEY,
      );
      if (fromSession) {
        found = fromSession;
      } else if (fromLocal) {
        found = fromLocal;
      }
      window.sessionStorage?.removeItem?.(ASSISTANT_PREFILL_PROMPT_STORAGE_KEY);
      window.localStorage?.removeItem?.(ASSISTANT_PREFILL_PROMPT_STORAGE_KEY);
    } catch (err: unknown) {
      ignoreBenignStorageError("agentsStore.storage", err);
    }
  }
  return found;
}
