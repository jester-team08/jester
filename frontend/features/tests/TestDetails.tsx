"use client";

// The test definition of the Create Test and Edit test screens (UC07-S02 to S04, UC08, UC10):
// name, project, target URL, goal, success condition, checkpoints, viewport and personas.
import { useState } from "react";

import { Button, Card, FormField, Select, TextArea, TextInput, cx } from "@/components/ui";
import type { Persona } from "@/lib/api/client";
import { useRefresh } from "@/lib/api/hooks";
import { useI18n } from "@/lib/i18n";
import { LIMITS } from "@/lib/limits";
import { charCount, clip } from "@/lib/text";

import { GeneratePersonasDialog } from "../personas/GeneratePersonasDialog";
import { PersonaFormDialog } from "../personas/PersonaFormDialog";
import { SelectPersonasDialog } from "../personas/SelectPersonasDialog";

export type Checkpoint = { key: number; text: string };

export type DetailsValues = {
  name: string;
  projectId: string;
  targetUrl: string;
  goal: string;
  successCondition: string;
  viewport: "mobile" | "tablet" | "desktop";
  checkpoints: Checkpoint[];
  personas: Persona[];
};

let checkpointKey = 1;
export const newCheckpoint = (text = ""): Checkpoint => ({ key: checkpointKey++, text });

export function TestDetails({
  values,
  onChange,
  errors,
  projects,
  workspaceId,
}: {
  values: DetailsValues;
  onChange: (values: DetailsValues) => void;
  errors: string[];
  projects: { id: string; name: string }[];
  workspaceId: string;
}) {
  const { t } = useI18n();
  const refresh = useRefresh();
  const [selecting, setSelecting] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [building, setBuilding] = useState(false);

  const set = <K extends keyof DetailsValues>(key: K, value: DetailsValues[K]) =>
    onChange({ ...values, [key]: value });
  const err = (field: string) => (errors.includes(field) ? t(`tests.form.errors.${field}`) : null);

  const cps = values.checkpoints;
  const moveCheckpoint = (index: number, delta: number) => {
    const next = [...cps];
    const [item] = next.splice(index, 1);
    next.splice(index + delta, 0, item);
    set("checkpoints", next);
  };
  const addPersonas = (added: Persona[]) => {
    const ids = new Set(values.personas.map((p) => p.id));
    set("personas", [...values.personas, ...added.filter((p) => !ids.has(p.id))].slice(0, LIMITS.personasPerTest));
  };

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
      <Card title={t("tests.form.detailsSection")}>
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_14rem]">
            <FormField
              id="test-name"
              label={t("tests.form.name")}
              counter={t("common.counter", { n: charCount(values.name), max: LIMITS.testNameMax })}
              helper={t("tests.form.namePlaceholder")}
              error={err("name")}
            >
              {({ id, describedBy }) => (
                <TextInput
                  id={id}
                  value={values.name}
                  maxLength={LIMITS.testNameMax}
                  onChange={(e) => set("name", clip(e.target.value, LIMITS.testNameMax))}
                  invalid={errors.includes("name")}
                  aria-describedby={describedBy}
                />
              )}
            </FormField>
            <FormField id="test-project" label={t("tests.form.project")} helper={t("tests.form.projectHelp")}>
              {({ id, describedBy }) => (
                <Select
                  id={id}
                  value={values.projectId}
                  onChange={(e) => set("projectId", e.target.value)}
                  aria-describedby={describedBy}
                >
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </Select>
              )}
            </FormField>
          </div>
          <FormField
            id="test-url"
            label={t("tests.form.targetUrl")}
            helper={t("tests.form.targetUrlHelp")}
            error={err("targetUrl")}
          >
            {({ id, describedBy }) => (
              <TextInput
                id={id}
                type="url"
                inputMode="url"
                value={values.targetUrl}
                placeholder={t("tests.form.targetUrlPlaceholder")}
                onChange={(e) => set("targetUrl", e.target.value)}
                invalid={errors.includes("targetUrl")}
                aria-describedby={describedBy}
              />
            )}
          </FormField>
          <FormField
            id="test-goal"
            label={t("tests.form.goal")}
            counter={t("common.counter", { n: charCount(values.goal), max: LIMITS.goalMax })}
            helper={t("tests.form.goalHelp")}
            error={err("goal")}
          >
            {({ id, describedBy }) => (
              <TextArea
                id={id}
                value={values.goal}
                placeholder={t("tests.form.goalPlaceholder")}
                maxLength={LIMITS.goalMax}
                onChange={(e) => set("goal", clip(e.target.value, LIMITS.goalMax))}
                invalid={errors.includes("goal")}
                aria-describedby={describedBy}
              />
            )}
          </FormField>
          <FormField
            id="test-success"
            label={t("tests.form.successCondition")}
            counter={t("common.counter", { n: charCount(values.successCondition), max: LIMITS.successMax })}
            helper={t("tests.form.successHelp")}
            error={err("successCondition")}
          >
            {({ id, describedBy }) => (
              <TextArea
                id={id}
                value={values.successCondition}
                placeholder={t("tests.form.successPlaceholder")}
                maxLength={LIMITS.successMax}
                onChange={(e) => set("successCondition", clip(e.target.value, LIMITS.successMax))}
                invalid={errors.includes("successCondition")}
                aria-describedby={describedBy}
              />
            )}
          </FormField>
        </div>
      </Card>

      <div className="space-y-5">
        <Card
          title={t("tests.form.checkpoints")}
          aside={<span data-testid="checkpoint-counter">{t("common.counter", { n: cps.length, max: LIMITS.checkpointsPerTest })}</span>}
          description={t("tests.form.checkpointsHelp")}
        >
          <ol className="space-y-2">
            {cps.map((cp, i) => (
              <li key={cp.key} className="flex items-center gap-2" data-testid="checkpoint">
                <span className="w-5 text-right text-sm tabular-nums text-slate-500">{i + 1}</span>
                <TextInput
                  aria-label={t("tests.form.checkpointLabel", { n: i + 1 })}
                  value={cp.text}
                  placeholder={t("tests.form.checkpointPlaceholder")}
                  maxLength={LIMITS.checkpointMax}
                  onChange={(e) =>
                    set(
                      "checkpoints",
                      cps.map((c) => (c.key === cp.key ? { ...c, text: clip(e.target.value, LIMITS.checkpointMax) } : c)),
                    )
                  }
                  invalid={errors.includes("checkpoints") && !cp.text.trim()}
                  className="h-9"
                />
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label={t("tests.form.moveUp", { n: i + 1 })}
                  disabled={i === 0}
                  onClick={() => moveCheckpoint(i, -1)}
                >
                  ↑
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label={t("tests.form.moveDown", { n: i + 1 })}
                  disabled={i === cps.length - 1}
                  onClick={() => moveCheckpoint(i, 1)}
                >
                  ↓
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label={t("tests.form.removeCheckpoint", { n: i + 1 })}
                  onClick={() => set("checkpoints", cps.filter((c) => c.key !== cp.key))}
                >
                  ×
                </Button>
              </li>
            ))}
          </ol>
          {err("checkpoints") && <p className="mt-2 text-xs font-medium text-red-600">{err("checkpoints")}</p>}
          <div className="mt-3">
            {cps.length >= LIMITS.checkpointsPerTest ? (
              <p className="text-xs text-slate-500" data-testid="checkpoint-limit">
                {t("tests.form.checkpointLimit")}
              </p>
            ) : (
              <Button variant="link" onClick={() => set("checkpoints", [...cps, newCheckpoint()])}>
                + {t("tests.form.addCheckpoint")}
              </Button>
            )}
          </div>
        </Card>

        <Card title={t("tests.form.viewport")} description={t("tests.form.viewportHelp")}>
          <div role="radiogroup" aria-label={t("tests.form.viewport")} className="inline-flex rounded-md border border-slate-300 p-0.5">
            {(["mobile", "tablet", "desktop"] as const).map((v) => (
              <button
                key={v}
                type="button"
                role="radio"
                aria-checked={values.viewport === v}
                onClick={() => set("viewport", v)}
                className={cx(
                  "rounded px-4 py-1.5 text-sm font-medium",
                  values.viewport === v ? "bg-indigo-600 text-white" : "text-slate-700 hover:bg-slate-100",
                )}
              >
                {t(`tests.viewport.${v}`)}
              </button>
            ))}
          </div>
        </Card>

        <Card
          title={t("tests.form.personas")}
          aside={<span data-testid="persona-counter">{t("tests.form.personasCounter", { n: values.personas.length })}</span>}
        >
          {values.personas.length === 0 ? (
            <p className="mb-3 text-sm text-slate-500">{t("tests.form.personasEmpty")}</p>
          ) : (
            <ul className="mb-3 flex flex-wrap gap-2" data-testid="selected-personas">
              {values.personas.map((p) => (
                <li
                  key={p.id}
                  className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 py-1 pr-1.5 pl-3 text-sm text-slate-800"
                >
                  {p.name}
                  {p.source === "generated" && !p.libraryId && (
                    <span className="text-xs text-slate-500">({t("tests.form.generatedLabel")})</span>
                  )}
                  <button
                    type="button"
                    aria-label={t("tests.form.removePersona", { name: p.name })}
                    onClick={() => set("personas", values.personas.filter((x) => x.id !== p.id))}
                    className="rounded-full px-1 text-slate-500 hover:bg-slate-200 hover:text-slate-900"
                  >
                    ×
                  </button>
                </li>
              ))}
            </ul>
          )}
          {err("personas") && <p className="mb-2 text-xs font-medium text-red-600">{err("personas")}</p>}
          <div className="flex flex-wrap items-center gap-2">
            <Button onClick={() => setSelecting(true)}>{t("tests.form.selectPersonas")}</Button>
            <Button onClick={() => setGenerating(true)}>{t("tests.form.generatePersonas")}</Button>
          </div>
          <p className="mt-2 text-xs text-slate-500">{t("tests.form.personasHelp")}</p>
        </Card>
      </div>

      <SelectPersonasDialog
        open={selecting}
        onOpenChange={setSelecting}
        selected={values.personas}
        onConfirm={(personas) => set("personas", personas)}
        onBuild={() => {
          setSelecting(false);
          setBuilding(true);
        }}
        onGenerate={() => {
          setSelecting(false);
          setGenerating(true);
        }}
      />
      <GeneratePersonasDialog
        open={generating}
        onOpenChange={setGenerating}
        workspaceId={workspaceId}
        libraryWorkspaceId={workspaceId}
        existingPersonaIds={values.personas.map((p) => p.id)}
        onAdd={addPersonas}
      />
      <PersonaFormDialog
        open={building}
        workspaceId={workspaceId}
        title={t("personas.form.titleNew")}
        onClose={() => setBuilding(false)}
        onSaved={(persona) => {
          setBuilding(false);
          addPersonas([persona]);
          void refresh();
        }}
      />
    </div>
  );
}
