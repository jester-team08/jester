"use client";

// Build persona (new) and Edit persona pages.
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";

import { useToast } from "@/components/toast";
import { Button, PageHeader, Spinner } from "@/components/ui";
import { api, unwrap, type PersonaAttributes } from "@/lib/api/client";
import { usePersona, useRefresh } from "@/lib/api/hooks";
import { useAppState } from "@/lib/app-state";
import { useErrorText } from "@/lib/errors";
import { useFreshFormKey } from "@/lib/fresh-form";
import { useI18n } from "@/lib/i18n";

import { EMPTY_PERSONA, PersonaForm, valuesFromPersona } from "./PersonaForm";

const FORM_ID = "persona-form";

export function NewPersonaPage() {
  const { t } = useI18n();
  const router = useRouter();
  const toast = useToast();
  const refresh = useRefresh();
  const { myWorkspace, me } = useAppState();
  const params = useSearchParams();
  const requested = params.get("ws");
  const workspaceId = me?.workspaces.some((w) => w.id === requested) ? requested! : myWorkspace?.id;
  const backHref = requested && requested !== myWorkspace?.id ? "/personas?tab=team" : "/personas";
  const formKey = useFreshFormKey();

  async function save(attributes: PersonaAttributes) {
    if (!workspaceId) return;
    const persona = await unwrap(
      api.POST("/api/v1/workspaces/{workspace_id}/personas", {
        params: { path: { workspace_id: workspaceId } },
        body: attributes,
      }),
    );
    await refresh();
    toast.success(t("personas.toast.saved", { name: persona.name }));
    router.push(backHref);
  }

  return (
    <>
      <PageHeader
        breadcrumb={
          <>
            <Link href="/personas" className="hover:underline">
              {t("personas.form.breadcrumb")}
            </Link>{" "}
            / {t("personas.form.titleNew")}
          </>
        }
        title={t("personas.form.titleNew")}
        actions={
          <>
            <Button onClick={() => router.push(backHref)}>{t("common.actions.cancel")}</Button>
            <Button variant="primary" type="submit" form={FORM_ID} disabled={!workspaceId}>
              {t("personas.form.save")}
            </Button>
          </>
        }
      />
      <div className="p-8">
        <PersonaForm key={formKey} formId={FORM_ID} initial={EMPTY_PERSONA} onSubmit={save} />
      </div>
    </>
  );
}

export function EditPersonaPage() {
  const { t } = useI18n();
  const router = useRouter();
  const toast = useToast();
  const refresh = useRefresh();
  const errorText = useErrorText();
  const { id } = useParams<{ id: string }>();
  const persona = usePersona(id);

  async function save(attributes: PersonaAttributes) {
    const saved = await unwrap(
      api.PUT("/api/v1/personas/{persona_id}", { params: { path: { persona_id: id } }, body: attributes }),
    );
    await refresh();
    toast.success(t("personas.toast.updated", { name: saved.name }));
    router.push(saved.isTeam ? "/personas?tab=team" : "/personas");
  }

  return (
    <>
      <PageHeader
        breadcrumb={
          <>
            <Link href="/personas" className="hover:underline">
              {t("personas.form.breadcrumb")}
            </Link>{" "}
            / {persona.data?.name ?? "…"} / {t("personas.form.titleEdit")}
          </>
        }
        title={t("personas.form.titleEdit")}
        actions={
          <>
            <Button onClick={() => router.back()}>{t("common.actions.cancel")}</Button>
            <Button variant="primary" type="submit" form={FORM_ID} disabled={!persona.data}>
              {t("personas.form.save")}
            </Button>
          </>
        }
      />
      <div className="p-8">
        {persona.isPending && <Spinner label={t("common.loading")} />}
        {persona.isError && <p className="text-sm text-red-600">{errorText(persona.error)}</p>}
        {persona.data && (
          <PersonaForm
            key={persona.data.id}
            formId={FORM_ID}
            initial={valuesFromPersona(persona.data)}
            onSubmit={save}
          />
        )}
      </div>
    </>
  );
}
