"use client";

// Create Test (UC07-S02 to S05) and Edit test (UC27-S02 to S04) screens.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";

import { useToast } from "@/components/toast";
import { Button, ErrorSummary, PageHeader, Spinner, cx } from "@/components/ui";
import { ApiError, api, unwrap, uploadFixtureFile, type Test, type TestDefinition } from "@/lib/api/client";
import { useRefresh, useTest } from "@/lib/api/hooks";
import { useAppState } from "@/lib/app-state";
import { useErrorText } from "@/lib/errors";
import { useFreshFormKey } from "@/lib/fresh-form";
import { hasKey, useI18n } from "@/lib/i18n";
import { targetDomain, validateTest } from "@/lib/validation";

import { AdvancedSettings, type AdvancedValues } from "./AdvancedSettings";
import { TestDetails, newCheckpoint, type DetailsValues } from "./TestDetails";

const FORM_ID = "test-form";

function definitionOf(d: DetailsValues): TestDefinition {
  return {
    name: d.name,
    targetUrl: d.targetUrl.trim(),
    goal: d.goal,
    successCondition: d.successCondition,
    viewport: d.viewport,
    projectId: d.projectId || null,
    checkpoints: d.checkpoints.map((c) => c.text),
    personaIds: d.personas.map((p) => p.id),
  };
}

function credentialErrors(a: AdvancedValues): string[] {
  const c = a.credentials;
  if (c.mode !== "none" && c.mode !== "change") return [];
  const any = c.username.trim() !== "" || c.password !== "";
  if (c.mode === "none" && !any) return [];
  const errors: string[] = [];
  if (!c.username.trim()) errors.push("username");
  if (!c.password) errors.push("password");
  return errors;
}

function Collapsible({
  title,
  subtitle,
  open,
  onToggle,
  children,
}: {
  title: string;
  subtitle?: string;
  open: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}) {
  return (
    <section>
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="mb-3 flex w-full items-center justify-between rounded-lg border border-slate-200 bg-white px-5 py-4 text-left hover:bg-slate-50"
      >
        <span>
          <span className="block text-base font-semibold text-slate-900">{title}</span>
          {subtitle && <span className="block text-xs text-slate-500">{subtitle}</span>}
        </span>
        <span className={cx("text-slate-500 transition-transform", open && "rotate-90")} aria-hidden>
          ▶
        </span>
      </button>
      {open && children}
    </section>
  );
}

function TestEditor({ test }: { test?: Test }) {
  const { t, list } = useI18n();
  const router = useRouter();
  const toast = useToast();
  const refresh = useRefresh();
  const errorText = useErrorText();
  const { workspace, me } = useAppState();
  const editing = !!test;

  const workspaceId = test?.workspaceId ?? workspace?.id ?? "";
  const ws = me?.workspaces.find((w) => w.id === workspaceId);
  const projects = test
    ? [{ id: test.projectId, name: test.projectName }]
    : ws
      ? [{ id: ws.defaultProjectId, name: "Default project" }]
      : [];

  const [details, setDetails] = useState<DetailsValues>(() => ({
    name: test?.name ?? "",
    projectId: test?.projectId ?? ws?.defaultProjectId ?? "",
    targetUrl: test?.targetUrl ?? "",
    goal: test?.goal ?? "",
    successCondition: test?.successCondition ?? "",
    viewport: test?.viewport ?? "desktop",
    checkpoints: (test?.checkpoints ?? []).map((c) => newCheckpoint(c)),
    personas: test?.personas ?? [],
  }));
  const [advanced, setAdvanced] = useState<AdvancedValues>(() => ({
    credentials: test?.credentials
      ? { mode: "saved", savedUsername: test.credentials.username, maskedPassword: test.credentials.maskedPassword }
      : { mode: "none", username: "", password: "" },
    settings: {
      formSubmission: test?.formSubmission ?? false,
      extraCoverage: test?.extraCoverage ?? false,
      videoRecording: test?.videoRecording ?? false,
    },
    domains: test?.allowedDomains ?? [],
    pendingFiles: [],
  }));
  const [errors, setErrors] = useState<string[]>([]);
  const [failure, setFailure] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [detailsOpen, setDetailsOpen] = useState(true);
  const [advancedOpen, setAdvancedOpen] = useState(editing);

  const domain = targetDomain(details.targetUrl.trim());

  async function applyAdvanced(testId: string, previous?: Test) {
    const c = advanced.credentials;
    if ((c.mode === "none" && c.username.trim()) || c.mode === "change") {
      await unwrap(
        api.PUT("/api/v1/tests/{test_id}/credentials", {
          params: { path: { test_id: testId } },
          body: { username: c.username.trim(), password: c.password },
        }),
      );
    } else if (c.mode === "remove") {
      await unwrap(api.DELETE("/api/v1/tests/{test_id}/credentials", { params: { path: { test_id: testId } } }));
    }
    const s = advanced.settings;
    const changed = previous
      ? s.formSubmission !== previous.formSubmission ||
        s.extraCoverage !== previous.extraCoverage ||
        s.videoRecording !== previous.videoRecording
      : s.formSubmission || s.extraCoverage || s.videoRecording;
    if (changed) {
      await unwrap(api.PUT("/api/v1/tests/{test_id}/settings", { params: { path: { test_id: testId } }, body: s }));
    }
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (e.target !== e.currentTarget || saving) return; // a form inside a dialog
    setFailure(null);
    const definition = definitionOf(details);
    const invalid = [
      ...validateTest({
        ...details,
        checkpoints: definition.checkpoints ?? [],
        personaIds: definition.personaIds ?? [],
      }),
      ...credentialErrors(advanced),
    ];
    setErrors(invalid);
    if (invalid.some((f) => f === "username" || f === "password")) setAdvancedOpen(true);
    if (invalid.length) {
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    setSaving(true);
    try {
      if (test) {
        const saved = await unwrap(
          api.PUT("/api/v1/tests/{test_id}", { params: { path: { test_id: test.id } }, body: definition }),
        );
        await applyAdvanced(saved.id, test);
        await refresh();
        toast.success(t("tests.toast.updated", { name: saved.name }));
      } else {
        const saved = await unwrap(
          api.POST("/api/v1/workspaces/{workspace_id}/tests", {
            params: { path: { workspace_id: workspaceId } },
            body: definition,
          }),
        );
        await applyAdvanced(saved.id);
        const problems: string[] = [];
        for (const host of advanced.domains) {
          try {
            await unwrap(
              api.POST("/api/v1/tests/{test_id}/allowed-domains", {
                params: { path: { test_id: saved.id } },
                body: { host },
              }),
            );
          } catch {
            problems.push(host);
          }
        }
        for (const file of advanced.pendingFiles) {
          try {
            await uploadFixtureFile(saved.id, file);
          } catch (error) {
            const code = error instanceof ApiError ? error.code : null;
            problems.push(
              code && hasKey(`tests.advanced.fixtures.reasons.${code}`)
                ? t(`tests.advanced.fixtures.reasons.${code}`, { name: file.name })
                : file.name,
            );
          }
        }
        await refresh();
        toast.success(t("tests.toast.saved", { name: saved.name }));
        if (problems.length) toast.error(problems.join(" · "));
      }
      router.push("/tests");
    } catch (error) {
      if (error instanceof ApiError && error.invalidFields.length) {
        setErrors(error.invalidFields);
        window.scrollTo({ top: 0, behavior: "smooth" });
      } else setFailure(errorText(error));
    } finally {
      setSaving(false);
    }
  }

  const title = editing ? t("tests.form.titleEdit") : t("tests.form.titleNew");
  const summaryFields = errors.map((f) => (hasKey(`tests.form.fields.${f}`) ? t(`tests.form.fields.${f}`) : f));

  return (
    <form id={FORM_ID} onSubmit={save} noValidate>
      <PageHeader
        breadcrumb={
          <>
            <Link href="/tests" className="hover:underline">
              {t("tests.form.breadcrumb")}
            </Link>
            {test && <> / {test.name}</>} / {title}
          </>
        }
        title={title}
        actions={
          <>
            <Button onClick={() => router.push("/tests")}>{t("common.actions.cancel")}</Button>
            <Button variant="primary" type="submit" disabled={saving || !workspaceId}>
              {saving ? t("common.saving") : editing ? t("tests.form.saveChanges") : t("tests.form.save")}
            </Button>
          </>
        }
      />
      <div className="space-y-5 p-8">
        {errors.length > 0 && (
          <ErrorSummary>{t("common.summary", { item: t("common.items.test"), fields: list(summaryFields) })}</ErrorSummary>
        )}
        {failure && <ErrorSummary>{failure}</ErrorSummary>}
        {editing ? (
          <Collapsible
            title={t("tests.form.detailsSection")}
            subtitle={t("tests.form.detailsSummary", {
              name: details.name,
              url: details.targetUrl,
              viewport: t(`tests.viewport.${details.viewport}`),
              personas: details.personas.length,
              checkpoints: details.checkpoints.length,
            })}
            open={detailsOpen}
            onToggle={() => setDetailsOpen((o) => !o)}
          >
            <TestDetails values={details} onChange={setDetails} errors={errors} projects={projects} workspaceId={workspaceId} />
          </Collapsible>
        ) : (
          <TestDetails values={details} onChange={setDetails} errors={errors} projects={projects} workspaceId={workspaceId} />
        )}
        <Collapsible
          title={t("tests.advanced.title")}
          subtitle={t("tests.advanced.subtitle")}
          open={advancedOpen}
          onToggle={() => setAdvancedOpen((o) => !o)}
        >
          <AdvancedSettings
            testId={test?.id}
            targetDomain={domain}
            values={advanced}
            onChange={setAdvanced}
            errors={errors}
            files={test?.fixtureFiles ?? []}
          />
        </Collapsible>
      </div>
    </form>
  );
}

export function CreateTestPage() {
  const { t } = useI18n();
  const { workspace } = useAppState();
  const formKey = useFreshFormKey();
  if (!workspace) return <Spinner label={t("common.loading")} />;
  return <TestEditor key={`${workspace.id}-${formKey}`} />;
}

export function EditTestPage() {
  const { t } = useI18n();
  const errorText = useErrorText();
  const { id } = useParams<{ id: string }>();
  const test = useTest(id);
  if (test.isPending) return <div className="p-8"><Spinner label={t("common.loading")} /></div>;
  if (test.isError) return <p className="p-8 text-sm text-red-600">{errorText(test.error)}</p>;
  return <TestEditor key={test.data.id} test={test.data} />;
}
