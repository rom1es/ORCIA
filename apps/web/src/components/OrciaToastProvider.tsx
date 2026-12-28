import {
  OrciaToastContainer,
  type OrciaToastItem,
  type OrciaToastTone,
} from "@orcia/ui";
import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from "react";
import { useI18n } from "../i18n";

export type { OrciaToastItem, OrciaToastTone };

export interface OrciaToastContextValue {
  readonly toasts: readonly OrciaToastItem[];
  readonly showToast: (message: string, tone?: OrciaToastTone, durationMs?: number) => string;
  readonly dismissToast: (id: string) => void;
  readonly clearToasts: () => void;
}

export interface OrciaToastProviderProps {
  readonly children: React.ReactNode;
  readonly maxVisible?: number;
  readonly autoDismissMs?: number | null;
  readonly dismissLabel?: string;
  readonly testId?: string;
}

const OrciaToastContext = createContext<OrciaToastContextValue>({
  toasts: [],
  showToast: () => "",
  dismissToast: () => undefined,
  clearToasts: () => undefined,
});

export function OrciaToastProvider({
  children,
  maxVisible = 3,
  autoDismissMs = 5000,
  dismissLabel,
  testId = "orcia-toast-container",
}: OrciaToastProviderProps): React.ReactElement {
  const { dictionary } = useI18n();
  const [toasts, setToasts] = useState<readonly OrciaToastItem[]>([]);
  const seqRef = useRef(0);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const clearToasts = useCallback(() => {
    setToasts([]);
  }, []);

  const showToast = useCallback(
    (message: string, tone: OrciaToastTone = "info", durationMs?: number): string => {
      seqRef.current += 1;
      const id = `orcia-toast-${seqRef.current}`;
      const next: OrciaToastItem =
        durationMs !== undefined ? { id, message, tone, durationMs } : { id, message, tone };
      setToasts((prev) => [...prev, next]);
      return id;
    },
    [],
  );

  const value = useMemo<OrciaToastContextValue>(
    () => ({ toasts, showToast, dismissToast, clearToasts }),
    [toasts, showToast, dismissToast, clearToasts],
  );

  const resolvedDismissLabel = dismissLabel ?? dictionary.fourZoneShell.toastDismissLabel ?? "";

  return (
    <OrciaToastContext.Provider value={value}>
      {children}
      <OrciaToastContainer
        toasts={toasts}
        onDismiss={dismissToast}
        dismissLabel={resolvedDismissLabel}
        maxVisible={maxVisible}
        autoDismissMs={autoDismissMs}
        testId={testId}
      />
    </OrciaToastContext.Provider>
  );
}

export function useOrciaToast(): OrciaToastContextValue {
  return useContext(OrciaToastContext);
}
