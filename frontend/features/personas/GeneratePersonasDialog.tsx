"use client";

// Generate random personas (UC10-S01 to S03). For a test, the remaining slots are 10 minus the
// personas already chosen; from the library, up to 10 at a time.
import { useState } from "react";

import { Button, Dialog, Notice, TextInput } from "@/components/ui";
import { ApiError, api, unwrap, type Persona } from "@/lib/api/client";
import { useRefresh } from "@/lib/api/hooks";
import { useErrorText } from "@/lib/errors";
import { useI18n } from "@/lib/i18n";
import { LIMITS } from "@/lib/limits";
import { toWholeNumber } from "@/lib/validation";

import { PersonaCard } from "./PersonaCard";
import { PersonaFormDialog } from "./PersonaFormDialog";

export function GeneratePersonasDialog({
  open,
  onOpenChange,
  workspaceId,
  libraryWorkspaceId,
  existingPersonaIds,
  onAdd,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  workspaceId: string;
  /** Where "Save to library" keeps a persona (the current workspace's library). */
  libraryWorkspaceId: string;
  /** Personas already on the test; undefined when opened from the persona library. */
  existingPersonaIds?: string[];
  onAdd?: (personas: Persona[]) => void;
}) {
  const { t } = useI18n();
  const errorText = useErrorText();
  const refresh = useRefresh();
  const forTest = existingPersonaIds !== undefined;
  const selected = existingPersonaIds?.length ?? 0;
  const remaining = forTest ? LIMITS.personasPerTest - selected : LIMITS.personasPerTest;

  const [count, setCount] = useState("3");
  const [generated, setGenerated] = useState<Persona[]>([]);
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<Persona | null>(null);
  const [inLibrary, setInLibrary] = useState<Set<string>>(new Set());

  function close() {
    setGenerated([]);
    setFieldError(null);
    setFailure(null);
    setInLibrary(new Set());
    onOpenChange(false);
  }

  async function request(n: number, others: string[]): Promise<Persona[]> {
    return unwrap(
      api.POST("/api/v1/workspaces/{workspace_id}/personas/generate", {
        params: { path: { workspace_id: workspaceId } },
        body: { count: n, existingPersonaIds: others },
      }),
    );
  }

  async function generate() {
    setFailure(null);
    const n = toWholeNumber(count);
    if (remaining <= 0) {
      setFieldError(t("personas.generate.full"));
      return;
    }
    if (n === null || n < 1) {
      setFieldError(t("personas.generate.invalid", { max: remaining }));
      return;
    }
    if (n > remaining) {
      setFieldError(t("personas.generate.overLimit", { max: remaining, selected }));
      return;
    }
    setFieldError(null);
    setBusy(true);
    try {
      setGenerated(await request(n, existingPersonaIds ?? []));
      setInLibrary(new Set());
    } catch (error) {
      if (error instanceof ApiError && error.code === "too_many_to_generate")
        setFieldError(t("personas.generate.overLimit", { max: remaining, selected }));
      else setFailure(errorText(error));
    } finally {
      setBusy(false);
    }
  }

  async function regenerate(index: number) {
    setFailure(null);
    try {
      const others = [
        ...(existingPersonaIds ?? []),
        ...generated.filter((_, i) => i !== index).map((p) => p.id),
      ];
      const [fresh] = await request(1, others.slice(0, LIMITS.personasPerTest - 1));
      setGenerated((list) => list.map((p, i) => (i === index ? fresh : p)));
    } catch (error) {
      setFailure(errorText(error));
    }
  }

  async function saveToLibrary(persona: Persona) {
    setFailure(null);
    try {
      const saved = await unwrap(
        api.POST("/api/v1/personas/{persona_id}/save-to-library", {
          params: { path: { persona_id: persona.id } },
          body: { workspaceId: libraryWorkspaceId },
        }),
      );
      setGenerated((list) => list.map((p) => (p.id === saved.id ? saved : p)));
      setInLibrary((s) => new Set(s).add(saved.id));
      await refresh();
    } catch (error) {
      if (error instanceof ApiError && error.code === "already_in_library") setFailure(t("personas.generate.alreadyInLibrary"));
      else setFailure(errorText(error));
    }
  }

  return (
    <>
      <Dialog
        open={open && !editing}
        onClose={close}
        title={t("personas.generate.title")}
        size="xl"
        footer={
          <>
            <Button onClick={close}>{forTest ? t("common.actions.cancel") : t("personas.generate.done")}</Button>
            {forTest && (
              <Button
                variant="primary"
                disabled={generated.length === 0}
                onClick={() => {
                  onAdd?.(generated);
                  close();
                }}
              >
                {t("personas.generate.add")}
              </Button>
            )}
          </>
        }
      >
        <div className="space-y-4">
          <div className="space-y-1">
            <label htmlFor="generate-count" className="text-sm font-medium text-slate-800">
              {t("personas.generate.number")}
            </label>
            <div className="flex gap-2">
              <TextInput
                id="generate-count"
                type="number"
                inputMode="numeric"
                min={1}
                max={10}
                value={count}
                onChange={(e) => setCount(e.target.value)}
                invalid={!!fieldError}
                aria-describedby="generate-count-note"
                className="w-28"
              />
              <Button onClick={generate} disabled={busy}>
                {generated.length ? t("personas.generate.again") : t("personas.generate.generate")}
              </Button>
            </div>
            {fieldError && (
              <p className="text-xs font-medium text-red-600" role="alert">
                {fieldError}
              </p>
            )}
            <p id="generate-count-note" className="text-xs text-slate-500">
              {forTest
                ? t("personas.generate.remainingNote", { selected, remaining: Math.max(0, remaining) })
                : t("personas.generate.libraryNote")}
            </p>
          </div>
          {failure && <p className="text-sm text-red-600">{failure}</p>}
          {generated.length > 0 && forTest && <Notice>{t("personas.generate.keptNote")}</Notice>}
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {generated.map((p, i) => (
              <PersonaCard
                key={p.id}
                persona={p}
                footer={
                  <div className="flex flex-wrap gap-x-4 gap-y-1">
                    <Button variant="link" onClick={() => setEditing(p)}>
                      {t("common.actions.edit")}
                    </Button>
                    <Button variant="link" onClick={() => regenerate(i)}>
                      {t("personas.generate.regenerate")}
                    </Button>
                    {inLibrary.has(p.id) || p.libraryId ? (
                      <span className="text-sm text-emerald-700">{t("personas.generate.inLibrary")}</span>
                    ) : (
                      <Button variant="link" onClick={() => saveToLibrary(p)}>
                        {t("personas.generate.saveToLibrary")}
                      </Button>
                    )}
                    <Button
                      variant="link-danger"
                      onClick={() => setGenerated((list) => list.filter((x) => x.id !== p.id))}
                    >
                      {t("common.actions.remove")}
                    </Button>
                  </div>
                }
              />
            ))}
          </div>
        </div>
      </Dialog>
      <PersonaFormDialog
        open={!!editing}
        persona={editing ?? undefined}
        title={t("personas.generate.editTitle")}
        onClose={() => setEditing(null)}
        onSaved={(saved) => {
          setGenerated((list) => list.map((p) => (p.id === saved.id ? saved : p)));
          setEditing(null);
          void refresh();
        }}
      />
    </>
  );
}
