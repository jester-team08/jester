"use client";

// A persona as a card: name, the five OCEAN values, demographics and tech familiarity
// (SRS-FR-SET-16, UC05-S01).
import type { ReactNode } from "react";

import { Badge, cx } from "@/components/ui";
import type { Persona } from "@/lib/api/client";
import { countryName } from "@/lib/countries";
import { useI18n } from "@/lib/i18n";
import { TRAITS } from "@/lib/limits";

export function useOceanLine(): (p: Persona) => string {
  const { t } = useI18n();
  return (p) => TRAITS.map((trait) => `${t(`personas.traits.${trait}.short`)} ${p[trait]}`).join(" · ");
}

export function PersonaSummary({ persona }: { persona: Persona }) {
  const { t, locale } = useI18n();
  const ocean = useOceanLine();
  return (
    <div className="space-y-1">
      <p className="text-sm text-slate-800 tabular-nums" data-testid="persona-ocean">
        {ocean(persona)}
      </p>
      <p className="text-xs text-slate-500">
        {t("personas.card.demographics", {
          age: persona.age,
          gender: t(`personas.gender.${persona.gender}`),
          country: countryName(persona.country, locale),
          occupation: persona.occupation,
        })}
      </p>
      <p className="text-xs text-slate-500">
        {t("personas.card.device", {
          device: t(`personas.device.${persona.usualDevice}`),
          tech: t(`personas.tech.${persona.techFamiliarity}.name`),
        })}
      </p>
    </div>
  );
}

export function PersonaCard({
  persona,
  menu,
  footer,
  selected,
  disabled,
  onToggle,
}: {
  persona: Persona;
  menu?: ReactNode;
  footer?: ReactNode;
  selected?: boolean;
  disabled?: boolean;
  onToggle?: () => void;
}) {
  const { t } = useI18n();
  const selectable = onToggle !== undefined;
  const body = (
    <>
      <div className="mb-2 flex items-start justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          {selectable && (
            <input
              type="checkbox"
              checked={!!selected}
              disabled={disabled}
              onChange={onToggle}
              aria-label={persona.name}
              className="h-4 w-4 accent-indigo-600"
            />
          )}
          <h3 className="truncate text-sm font-semibold text-slate-900">{persona.name}</h3>
          {persona.isTeam && <Badge tone="indigo">{t("personas.library.teamLabel")}</Badge>}
        </div>
        {menu}
      </div>
      <PersonaSummary persona={persona} />
      {footer && <div className="mt-3 border-t border-slate-100 pt-3">{footer}</div>}
    </>
  );
  return (
    <article
      data-testid="persona-card"
      data-name={persona.name}
      data-persona-id={persona.id}
      data-disabled={disabled || undefined}
      className={cx(
        "rounded-lg border bg-white p-4 transition-colors",
        selected ? "border-indigo-500 bg-indigo-50/60 ring-1 ring-indigo-500" : "border-slate-200",
        disabled && "opacity-45",
        selectable && !disabled && "cursor-pointer hover:border-indigo-300",
      )}
      onClick={(e) => {
        if (!selectable || disabled) return;
        if ((e.target as HTMLElement).closest("input,button,a")) return;
        onToggle?.();
      }}
    >
      {body}
    </article>
  );
}
