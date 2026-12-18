"use client";

// English and Turkish texts of every screen (SRS-NFR-CON-01). English is the default; the
// choice is kept in the browser. Texts live in messages/<lang>/<feature>.json.
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import enCommon from "@/messages/en/common.json";
import enPersonas from "@/messages/en/personas.json";
import enTests from "@/messages/en/tests.json";
import trCommon from "@/messages/tr/common.json";
import trPersonas from "@/messages/tr/personas.json";
import trTests from "@/messages/tr/tests.json";

export const LOCALES = ["en", "tr"] as const;
export type Locale = (typeof LOCALES)[number];
type Tree = { [key: string]: string | Tree };

const MESSAGES: Record<Locale, Tree> = {
  en: { common: enCommon, personas: enPersonas, tests: enTests },
  tr: { common: trCommon, personas: trPersonas, tests: trTests },
};
const STORAGE_KEY = "jester.lang";

export type Vars = Record<string, string | number>;
export type Translate = (key: string, vars?: Vars) => string;

function lookup(tree: Tree, key: string): string | undefined {
  let node: string | Tree | undefined = tree;
  for (const part of key.split(".")) {
    if (node === undefined || typeof node === "string") return undefined;
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

export function translate(locale: Locale, key: string, vars?: Vars): string {
  const text = lookup(MESSAGES[locale], key) ?? lookup(MESSAGES.en, key) ?? key;
  if (!vars) return text;
  return text.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in vars ? String(vars[name]) : match,
  );
}

export function hasKey(key: string): boolean {
  return lookup(MESSAGES.en, key) !== undefined;
}

type I18n = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: Translate;
  list: (items: string[]) => string;
};

const I18nContext = createContext<I18n | null>(null);

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>("en");

  useEffect(() => {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- read once after hydration
    if (saved === "tr" || saved === "en") setLocaleState(saved);
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const setLocale = useCallback((next: Locale) => {
    window.localStorage.setItem(STORAGE_KEY, next);
    setLocaleState(next);
  }, []);

  const value = useMemo<I18n>(() => {
    const listFormat = new Intl.ListFormat(locale, { style: "long", type: "conjunction" });
    return {
      locale,
      setLocale,
      t: (key, vars) => translate(locale, key, vars),
      list: (items) => listFormat.format(items),
    };
  }, [locale, setLocale]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n outside I18nProvider");
  return ctx;
}
