"use client";

// Build persona / Edit persona (UC09-S02, UC09-S03). Used on its own page and in a dialog.
import { useMemo, useState } from "react";

import { Card, ErrorSummary, FormField, Select, TextInput, cx } from "@/components/ui";
import { ApiError, type Persona, type PersonaAttributes } from "@/lib/api/client";
import { COUNTRY_CODES, countryName } from "@/lib/countries";
import { useErrorText } from "@/lib/errors";
import { useI18n } from "@/lib/i18n";
import { LIMITS, TRAITS, type Trait } from "@/lib/limits";
import { charCount, clip } from "@/lib/text";
import { toWholeNumber, validatePersona, type PersonaValues } from "@/lib/validation";

export const EMPTY_PERSONA: PersonaValues = {
  name: "",
  openness: 50,
  conscientiousness: 50,
  extraversion: 50,
  agreeableness: 50,
  neuroticism: 50,
  age: 30,
  gender: "",
  country: "",
  occupation: "",
  usualDevice: "",
  techFamiliarity: "",
};

export function valuesFromPersona(p: Persona): PersonaValues {
  return {
    name: p.name,
    openness: p.openness,
    conscientiousness: p.conscientiousness,
    extraversion: p.extraversion,
    agreeableness: p.agreeableness,
    neuroticism: p.neuroticism,
    age: p.age,
    gender: p.gender,
    country: p.country,
    occupation: p.occupation,
    usualDevice: p.usualDevice,
    techFamiliarity: p.techFamiliarity,
  };
}

function toNumber(v: number | string): number | string {
  const n = toWholeNumber(v);
  if (n !== null) return n;
  const f = typeof v === "number" ? v : Number(v);
  return v === "" || Number.isNaN(f) ? (v as string) : f;
}

export function toAttributes(v: PersonaValues): PersonaAttributes {
  return {
    name: v.name,
    openness: toNumber(v.openness) as number,
    conscientiousness: toNumber(v.conscientiousness) as number,
    extraversion: toNumber(v.extraversion) as number,
    agreeableness: toNumber(v.agreeableness) as number,
    neuroticism: toNumber(v.neuroticism) as number,
    age: toNumber(v.age) as number,
    gender: v.gender,
    country: v.country,
    occupation: v.occupation,
    usualDevice: v.usualDevice,
    techFamiliarity: v.techFamiliarity,
  };
}

const DEVICES = ["phone", "tablet", "laptop", "desktop"] as const;
const GENDERS = ["female", "male", "non_binary", "prefer_not_to_say"] as const;
const TECH = ["tech_native", "experienced", "inexperienced"] as const;

export function PersonaForm({
  formId,
  initial,
  onSubmit,
  compact,
}: {
  formId: string;
  initial: PersonaValues;
  /** Saves the persona; an ApiError with invalid fields marks them on the form. */
  onSubmit: (attributes: PersonaAttributes) => Promise<void>;
  compact?: boolean;
}) {
  const { t, locale, list } = useI18n();
  const errorText = useErrorText();
  const [values, setValues] = useState<PersonaValues>(initial);
  const [errors, setErrors] = useState<string[]>([]);
  const [failure, setFailure] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const set = <K extends keyof PersonaValues>(key: K, value: PersonaValues[K]) =>
    setValues((v) => ({ ...v, [key]: value }));

  const countries = useMemo(
    () =>
      COUNTRY_CODES.map((code) => ({ code, name: countryName(code, locale) })).sort((a, b) =>
        a.name.localeCompare(b.name, locale),
      ),
    [locale],
  );

  const message = (field: string): string | null => {
    if (!errors.includes(field)) return null;
    if ((TRAITS as readonly string[]).includes(field))
      return t("personas.form.errors.trait", { trait: t(`personas.traits.${field}.name`) });
    return t(`personas.form.errors.${field}`);
  };

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    e.stopPropagation(); // the dialog version sits inside the Create Test form
    if (submitting) return;
    setFailure(null);
    const invalid = validatePersona(values);
    setErrors(invalid);
    if (invalid.length) return;
    setSubmitting(true);
    try {
      await onSubmit(toAttributes(values));
    } catch (error) {
      if (error instanceof ApiError && error.invalidFields.length) setErrors(error.invalidFields);
      else setFailure(errorText(error));
    } finally {
      setSubmitting(false);
    }
  }

  const traitRow = (trait: Trait) => {
    const raw = values[trait];
    const n = toWholeNumber(raw);
    const sliderValue = n === null ? 50 : Math.min(100, Math.max(0, n));
    const error = message(trait);
    const id = `${formId}-${trait}`;
    return (
      <div key={trait} className="space-y-1">
        <div className="grid grid-cols-[9.5rem_1fr_4.5rem] items-center gap-3">
          <label htmlFor={id} className="text-sm font-medium text-slate-800">
            {t(`personas.traits.${trait}.name`)}
          </label>
          <input
            type="range"
            min={0}
            max={100}
            step={1}
            value={sliderValue}
            onChange={(e) => set(trait, Number(e.target.value))}
            aria-label={`${t(`personas.traits.${trait}.name`)} slider`}
            className="w-full"
          />
          <TextInput
            id={id}
            type="number"
            inputMode="numeric"
            value={raw}
            onChange={(e) => set(trait, e.target.value)}
            invalid={!!error}
            aria-describedby={`${id}-desc`}
            className="h-9 text-right tabular-nums"
          />
        </div>
        <p id={`${id}-desc`} className="text-xs text-slate-500">
          {t(`personas.traits.${trait}.low`)} · {t(`personas.traits.${trait}.high`)}
        </p>
        {error && (
          <p className="text-xs font-medium text-red-600" role="alert">
            {error}
          </p>
        )}
      </div>
    );
  };

  const fieldNames = errors.map((f) => t(`personas.form.fields.${f}`));

  return (
    <form id={formId} onSubmit={submit} noValidate data-submitting={submitting || undefined}>
      {errors.length > 0 && (
        <ErrorSummary>
          {t("common.summary", { item: t("common.items.persona"), fields: list(fieldNames) })}
        </ErrorSummary>
      )}
      {failure && <ErrorSummary>{failure}</ErrorSummary>}
      <div className={cx("grid gap-5", compact ? "grid-cols-1" : "lg:grid-cols-2")}>
        <Card title={t("personas.form.traitsSection")}>
          <div className="space-y-4">
            <FormField
              id={`${formId}-name`}
              label={t("personas.form.name")}
              counter={t("common.counter", { n: charCount(values.name), max: LIMITS.personaNameMax })}
              error={message("name")}
            >
              {({ id, describedBy }) => (
                <TextInput
                  id={id}
                  value={values.name}
                  placeholder={t("personas.form.namePlaceholder")}
                  maxLength={LIMITS.personaNameMax}
                  onChange={(e) => set("name", clip(e.target.value, LIMITS.personaNameMax))}
                  invalid={errors.includes("name")}
                  aria-describedby={describedBy}
                />
              )}
            </FormField>
            <p className="text-xs text-slate-500">{t("personas.form.traitsHelp")}</p>
            <div className="space-y-4">{TRAITS.map(traitRow)}</div>
          </div>
        </Card>

        <div className="space-y-5">
          <Card title={t("personas.form.demographicsSection")}>
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                id={`${formId}-age`}
                label={t("personas.form.age")}
                helper={t("personas.form.ageHelp")}
                error={message("age")}
              >
                {({ id, describedBy }) => (
                  <TextInput
                    id={id}
                    type="number"
                    inputMode="numeric"
                    value={values.age}
                    onChange={(e) => set("age", e.target.value)}
                    invalid={errors.includes("age")}
                    aria-describedby={describedBy}
                  />
                )}
              </FormField>
              <FormField id={`${formId}-gender`} label={t("personas.form.gender")} error={message("gender")}>
                {({ id, describedBy }) => (
                  <Select
                    id={id}
                    value={values.gender}
                    onChange={(e) => set("gender", e.target.value)}
                    invalid={errors.includes("gender")}
                    aria-describedby={describedBy}
                  >
                    <option value="">{t("personas.form.selectPlaceholder")}</option>
                    {GENDERS.map((g) => (
                      <option key={g} value={g}>
                        {t(`personas.gender.${g}`)}
                      </option>
                    ))}
                  </Select>
                )}
              </FormField>
              <FormField id={`${formId}-country`} label={t("personas.form.country")} error={message("country")}>
                {({ id, describedBy }) => (
                  <Select
                    id={id}
                    value={values.country}
                    onChange={(e) => set("country", e.target.value)}
                    invalid={errors.includes("country")}
                    aria-describedby={describedBy}
                  >
                    <option value="">{t("personas.form.selectPlaceholder")}</option>
                    {countries.map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                )}
              </FormField>
              <FormField
                id={`${formId}-occupation`}
                label={t("personas.form.occupation")}
                counter={t("common.counter", { n: charCount(values.occupation), max: LIMITS.occupationMax })}
                error={message("occupation")}
              >
                {({ id, describedBy }) => (
                  <TextInput
                    id={id}
                    value={values.occupation}
                    placeholder={t("personas.form.occupationPlaceholder")}
                    maxLength={LIMITS.occupationMax}
                    onChange={(e) => set("occupation", clip(e.target.value, LIMITS.occupationMax))}
                    invalid={errors.includes("occupation")}
                    aria-describedby={describedBy}
                  />
                )}
              </FormField>
              <FormField
                id={`${formId}-device`}
                className="sm:col-span-2"
                label={t("personas.form.usualDevice")}
                helper={t("personas.form.deviceNote")}
                error={message("usualDevice")}
              >
                {({ id, describedBy }) => (
                  <Select
                    id={id}
                    value={values.usualDevice}
                    onChange={(e) => set("usualDevice", e.target.value)}
                    invalid={errors.includes("usualDevice")}
                    aria-describedby={describedBy}
                  >
                    <option value="">{t("personas.form.selectPlaceholder")}</option>
                    {DEVICES.map((d) => (
                      <option key={d} value={d}>
                        {t(`personas.device.${d}`)}
                      </option>
                    ))}
                  </Select>
                )}
              </FormField>
            </div>
          </Card>

          <Card title={t("personas.form.techSection")}>
            <fieldset className="space-y-2" aria-invalid={errors.includes("techFamiliarity") || undefined}>
              <legend className="sr-only">{t("personas.form.techSection")}</legend>
              {TECH.map((level) => {
                const checked = values.techFamiliarity === level;
                return (
                  <label
                    key={level}
                    className={cx(
                      "flex cursor-pointer items-start gap-3 rounded-md border px-3 py-2.5",
                      checked ? "border-indigo-500 bg-indigo-50/60" : "border-slate-200 hover:bg-slate-50",
                    )}
                  >
                    <input
                      type="radio"
                      name={`${formId}-tech`}
                      value={level}
                      checked={checked}
                      onChange={() => set("techFamiliarity", level)}
                      className="mt-1 accent-indigo-600"
                    />
                    <span>
                      <span className="block text-sm font-medium text-slate-900">
                        {t(`personas.tech.${level}.name`)}
                      </span>
                      <span className="block text-xs text-slate-500">
                        {t(`personas.tech.${level}.description`)}
                      </span>
                    </span>
                  </label>
                );
              })}
              {message("techFamiliarity") && (
                <p className="text-xs font-medium text-red-600" role="alert">
                  {message("techFamiliarity")}
                </p>
              )}
            </fieldset>
          </Card>
        </div>
      </div>
    </form>
  );
}
