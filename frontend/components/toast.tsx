"use client";

// Green confirmation and red error messages at the bottom right (UC07-S05, UC27-S05).
import { createContext, useCallback, useContext, useMemo, useState } from "react";

import { cx } from "./ui";

type Toast = { id: number; text: string; tone: "success" | "error" };
type ToastApi = { success: (text: string) => void; error: (text: string) => void };

const ToastContext = createContext<ToastApi | null>(null);
let nextId = 1;

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const dismiss = useCallback((id: number) => setToasts((all) => all.filter((t) => t.id !== id)), []);
  const push = useCallback(
    (text: string, tone: Toast["tone"]) => {
      const id = nextId++;
      setToasts((all) => [...all, { id, text, tone }]);
      setTimeout(() => dismiss(id), tone === "error" ? 12000 : 6000);
    },
    [dismiss],
  );
  const api = useMemo<ToastApi>(
    () => ({ success: (text) => push(text, "success"), error: (text) => push(text, "error") }),
    [push],
  );
  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="pointer-events-none fixed right-6 bottom-6 z-50 flex w-96 max-w-[calc(100%-3rem)] flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            role={t.tone === "error" ? "alert" : "status"}
            data-testid={`toast-${t.tone}`}
            className={cx(
              "pointer-events-auto flex items-start justify-between gap-3 rounded-lg px-4 py-3 text-sm font-medium text-white shadow-lg",
              t.tone === "success" ? "bg-emerald-600" : "bg-red-600",
            )}
          >
            <span className="min-w-0 break-words">{t.text}</span>
            <button
              type="button"
              aria-label="×"
              onClick={() => dismiss(t.id)}
              className="text-white/80 hover:text-white"
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast outside ToastProvider");
  return ctx;
}
