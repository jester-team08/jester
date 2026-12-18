"use client";

// Select personas (UC08-S01, UC08-S02): tick up to 10 personas of My personas and Team personas.
import { useState } from "react";

import { Button, Dialog, EmptyState, Notice, Spinner, Tabs } from "@/components/ui";
import type { Persona } from "@/lib/api/client";
import { usePersonas } from "@/lib/api/hooks";
import { useAppState } from "@/lib/app-state";
import { useI18n } from "@/lib/i18n";
import { LIMITS } from "@/lib/limits";

import { PersonaCard } from "./PersonaCard";

export function SelectPersonasDialog({
  open,
  onOpenChange,
  selected,
  onConfirm,
  onBuild,
  onGenerate,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** Personas already on the test (generated ones included). */
  selected: Persona[];
  onConfirm: (personas: Persona[]) => void;
  onBuild: () => void;
  onGenerate: () => void;
}) {
  const { t } = useI18n();
  const { myWorkspace, teamWorkspace } = useAppState();
  const [tab, setTab] = useState<"my" | "team">("my");
  const [chosen, setChosen] = useState<Persona[] | null>(null);
  const current = chosen ?? selected;

  const my = usePersonas(myWorkspace?.id);
  const team = usePersonas(teamWorkspace?.id);
  const list = tab === "my" ? my : team;
  const full = current.length >= LIMITS.personasPerTest;
  const libraryEmpty = my.data?.length === 0 && (!teamWorkspace || team.data?.length === 0);

  function close() {
    setChosen(null);
    onOpenChange(false);
  }

  function toggle(p: Persona) {
    const isSelected = current.some((x) => x.id === p.id);
    if (isSelected) setChosen(current.filter((x) => x.id !== p.id));
    else if (!full) setChosen([...current, p]);
  }

  return (
    <Dialog
      open={open}
      onClose={close}
      title={t("personas.select.title")}
      size="xl"
      footer={
        <>
          <Button onClick={close}>{t("common.actions.cancel")}</Button>
          <Button
            variant="primary"
            onClick={() => {
              onConfirm(current);
              close();
            }}
          >
            {t("personas.select.add")}
          </Button>
        </>
      }
    >
      {libraryEmpty ? (
        <EmptyState
          title={t("personas.library.emptyTitle")}
          text={t("personas.library.emptyText")}
          actions={
            <>
              <Button variant="primary" onClick={onBuild}>
                {t("personas.library.build")}
              </Button>
              <Button onClick={onGenerate}>{t("personas.library.generate")}</Button>
            </>
          }
        />
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-slate-600">{t("personas.select.help")}</p>
            <p className="text-sm font-semibold tabular-nums text-slate-900" data-testid="select-counter">
              {t("personas.select.counter", { n: current.length })}
            </p>
          </div>
          {full && <Notice>{t("personas.select.limit")}</Notice>}
          <Tabs
            label={t("personas.select.title")}
            value={tab}
            onChange={setTab}
            tabs={[
              { value: "my", label: t("personas.library.myTab") },
              ...(teamWorkspace ? [{ value: "team" as const, label: t("personas.library.teamTab") }] : []),
            ]}
          />
          {list.isPending ? (
            <Spinner label={t("common.loading")} />
          ) : list.data && list.data.length === 0 ? (
            <p className="py-6 text-sm text-slate-500">
              {tab === "team" ? t("personas.library.teamEmpty") : t("personas.library.emptyTitle")}
            </p>
          ) : (
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {list.data?.map((p) => {
                const isSelected = current.some((x) => x.id === p.id);
                return (
                  <PersonaCard
                    key={p.id}
                    persona={p}
                    selected={isSelected}
                    disabled={!isSelected && full}
                    onToggle={() => toggle(p)}
                  />
                );
              })}
            </div>
          )}
        </div>
      )}
    </Dialog>
  );
}
