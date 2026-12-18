"use client";

// The Build persona form in a dialog: editing a generated persona (UC10-S02 Edit) or building
// a persona from the empty Select personas screen without leaving the Create Test screen.
import { useId } from "react";

import { Button, Dialog } from "@/components/ui";
import { api, unwrap, type Persona, type PersonaAttributes } from "@/lib/api/client";
import { useI18n } from "@/lib/i18n";

import { EMPTY_PERSONA, PersonaForm, valuesFromPersona } from "./PersonaForm";

export function PersonaFormDialog({
  open,
  persona,
  workspaceId,
  title,
  onClose,
  onSaved,
}: {
  open: boolean;
  /** The persona to edit; without it a new persona is built in the workspace's library. */
  persona?: Persona;
  workspaceId?: string;
  title: string;
  onClose: () => void;
  onSaved: (persona: Persona) => void;
}) {
  const { t } = useI18n();
  const formId = `persona-dialog-${useId().replace(/:/g, "")}`;

  async function save(attributes: PersonaAttributes) {
    const saved = persona
      ? await unwrap(
          api.PUT("/api/v1/personas/{persona_id}", {
            params: { path: { persona_id: persona.id } },
            body: attributes,
          }),
        )
      : await unwrap(
          api.POST("/api/v1/workspaces/{workspace_id}/personas", {
            params: { path: { workspace_id: workspaceId! } },
            body: attributes,
          }),
        );
    onSaved(saved);
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={title}
      size="xl"
      footer={
        <>
          <Button onClick={onClose}>{t("common.actions.cancel")}</Button>
          <Button variant="primary" type="submit" form={formId}>
            {t("personas.form.save")}
          </Button>
        </>
      }
    >
      {open && (
        <PersonaForm
          key={persona?.id ?? "new"}
          formId={formId}
          initial={persona ? valuesFromPersona(persona) : EMPTY_PERSONA}
          onSubmit={save}
        />
      )}
    </Dialog>
  );
}
