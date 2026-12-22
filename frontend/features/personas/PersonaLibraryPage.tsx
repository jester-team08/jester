"use client";

// The persona library (UC05-S01 to S05): My personas, Team personas, the ••• actions.
import { useQuery } from "@tanstack/react-query";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import { ConfirmDialog } from "@/components/ConfirmDialog";
import { useToast } from "@/components/toast";
import { Button, EmptyState, LinkButton, Menu, PageHeader, Spinner, Tabs } from "@/components/ui";
import { api, unwrap, type Persona } from "@/lib/api/client";
import { keys, usePersonas, useRefresh } from "@/lib/api/hooks";
import { useAppState } from "@/lib/app-state";
import { useErrorText } from "@/lib/errors";
import { useI18n } from "@/lib/i18n";

import { GeneratePersonasDialog } from "./GeneratePersonasDialog";
import { PersonaCard } from "./PersonaCard";

function DeletePersonaDialog({ persona, onClose }: { persona: Persona | null; onClose: () => void }) {
  const { t } = useI18n();
  const toast = useToast();
  const refresh = useRefresh();
  const errorText = useErrorText();
  const [busy, setBusy] = useState(false);
  const using = useQuery({
    queryKey: keys.usingTests(persona?.id),
    queryFn: () =>
      unwrap(api.GET("/api/v1/personas/{persona_id}/using-tests", { params: { path: { persona_id: persona!.id } } })),
    enabled: !!persona,
  });

  async function confirm() {
    if (!persona) return;
    setBusy(true);
    try {
      await unwrap(api.DELETE("/api/v1/personas/{persona_id}", { params: { path: { persona_id: persona.id } } }));
      await refresh();
      toast.success(t("personas.toast.deleted", { name: persona.name }));
      onClose();
    } catch (error) {
      toast.error(errorText(error));
    } finally {
      setBusy(false);
    }
  }

  const tests = using.data ?? [];
  return (
    <ConfirmDialog
      open={!!persona}
      title={t("personas.delete.title")}
      confirmLabel={t("personas.delete.confirm")}
      onConfirm={confirm}
      onCancel={onClose}
      busy={busy || using.isPending}
    >
      {using.isPending ? (
        <Spinner label={t("common.loading")} />
      ) : tests.length > 0 ? (
        <>
          <p>{t("personas.delete.used", { name: persona?.name ?? "" })}</p>
          <ul className="mt-3 list-disc space-y-1 pl-5 font-medium" data-testid="using-tests">
            {tests.map((x) => (
              <li key={x.testId}>{x.name}</li>
            ))}
          </ul>
        </>
      ) : (
        <p>{t("personas.delete.unused", { name: persona?.name ?? "" })}</p>
      )}
    </ConfirmDialog>
  );
}

export function PersonaLibraryPage() {
  const { t } = useI18n();
  const router = useRouter();
  const toast = useToast();
  const refresh = useRefresh();
  const errorText = useErrorText();
  const params = useSearchParams();
  const { myWorkspace, teamWorkspace, workspace } = useAppState();
  const [tab, setTab] = useState<"my" | "team">(params.get("tab") === "team" ? "team" : "my");
  const [deleting, setDeleting] = useState<Persona | null>(null);
  const [generating, setGenerating] = useState(false);

  const activeTab = tab === "team" && teamWorkspace ? "team" : "my";
  const tabWorkspace = activeTab === "team" ? teamWorkspace : myWorkspace;
  const personas = usePersonas(tabWorkspace?.id);
  const buildHref = activeTab === "team" && teamWorkspace ? `/personas/new?ws=${teamWorkspace.id}` : "/personas/new";

  async function act(call: () => Promise<Persona>, message: string) {
    try {
      const persona = await call();
      await refresh();
      toast.success(t(message, { name: persona.name }));
    } catch (error) {
      toast.error(errorText(error));
    }
  }

  const duplicate = (p: Persona) =>
    act(
      () => unwrap(api.POST("/api/v1/personas/{persona_id}/duplicate", { params: { path: { persona_id: p.id } } })),
      "personas.toast.duplicated",
    );
  const saveToTeam = (p: Persona) =>
    act(
      () =>
        unwrap(
          api.POST("/api/v1/personas/{persona_id}/share-to-team", {
            params: { path: { persona_id: p.id } },
            body: { teamWorkspaceId: teamWorkspace!.id },
          }),
        ),
      "personas.toast.savedToTeam",
    );

  const actions = (
    <>
      <Button onClick={() => setGenerating(true)} disabled={!tabWorkspace}>
        {t("personas.library.generate")}
      </Button>
      <LinkButton href={buildHref} variant="primary">
        {t("personas.library.build")}
      </LinkButton>
    </>
  );

  return (
    <>
      <PageHeader title={t("personas.library.title")} subtitle={t("personas.library.subtitle")} actions={actions} />
      <div className="space-y-5 p-8">
        <Tabs
          label={t("personas.library.title")}
          value={activeTab}
          onChange={(value) => {
            setTab(value);
            router.replace(value === "team" ? "/personas?tab=team" : "/personas");
          }}
          tabs={[
            { value: "my", label: t("personas.library.myTab") },
            ...(teamWorkspace ? [{ value: "team" as const, label: t("personas.library.teamTab") }] : []),
          ]}
        />
        {personas.isPending ? (
          <Spinner label={t("common.loading")} />
        ) : personas.isError ? (
          <p className="text-sm text-red-600">{errorText(personas.error)}</p>
        ) : personas.data.length === 0 ? (
          activeTab === "my" ? (
            <EmptyState
              title={t("personas.library.emptyTitle")}
              text={t("personas.library.emptyText")}
              actions={actions}
            />
          ) : (
            <EmptyState title={t("personas.library.teamEmpty")} />
          )
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3" data-testid="persona-grid">
            {personas.data.map((p) => (
              <PersonaCard
                key={p.id}
                persona={p}
                menu={
                  <Menu
                    label={t("common.actions.more", { name: p.name })}
                    items={[
                      { label: t("personas.menu.edit"), onSelect: () => router.push(`/personas/${p.id}/edit`) },
                      { label: t("personas.menu.duplicate"), onSelect: () => duplicate(p) },
                      {
                        label: t("personas.menu.saveToTeam"),
                        onSelect: () => saveToTeam(p),
                        hidden: activeTab === "team" || !teamWorkspace,
                      },
                      { label: t("personas.menu.delete"), onSelect: () => setDeleting(p), danger: true },
                    ]}
                  />
                }
              />
            ))}
          </div>
        )}
      </div>
      <DeletePersonaDialog persona={deleting} onClose={() => setDeleting(null)} />
      {tabWorkspace && workspace && (
        <GeneratePersonasDialog
          open={generating}
          onOpenChange={setGenerating}
          workspaceId={tabWorkspace.id}
          libraryWorkspaceId={tabWorkspace.id}
        />
      )}
    </>
  );
}
