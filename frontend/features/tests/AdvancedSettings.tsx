"use client";

// Advanced settings of a test (UC27-S02 to S04): login credentials, allowed domains, test
// settings and fixture files. For a saved test, domains and files are saved at once (each
// answer carries its own reason); for a new test they are kept and saved with the test.
import { useRef, useState } from "react";

import { Button, Card, FormField, Switch, TextInput } from "@/components/ui";
import { ApiError, api, type FixtureFile, unwrap, uploadFixtureFile } from "@/lib/api/client";
import { useRefresh } from "@/lib/api/hooks";
import { useErrorText } from "@/lib/errors";
import { hasKey, useI18n } from "@/lib/i18n";
import { LIMITS } from "@/lib/limits";
import { formatBytes } from "@/lib/text";
import { allowedDomainRefusal, fixtureRefusal } from "@/lib/validation";

export type CredentialsState =
  | { mode: "none"; username: string; password: string }
  | { mode: "saved"; savedUsername: string; maskedPassword: string }
  | { mode: "change"; savedUsername: string; username: string; password: string }
  | { mode: "remove"; savedUsername: string; maskedPassword: string };

export type SettingsState = { formSubmission: boolean; extraCoverage: boolean; videoRecording: boolean };

export type AdvancedValues = {
  credentials: CredentialsState;
  settings: SettingsState;
  domains: string[];
  /** A new test: files chosen before the test exists */
  pendingFiles: File[];
};

export function AdvancedSettings({
  testId,
  targetDomain,
  values,
  onChange,
  errors,
  files,
}: {
  /** The saved test; undefined on the Create Test screen. */
  testId?: string;
  targetDomain: string | null;
  values: AdvancedValues;
  onChange: (values: AdvancedValues) => void;
  errors: string[];
  /** The fixture files of the saved test */
  files: FixtureFile[];
}) {
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <div className="space-y-5">
        <CredentialsCard values={values} onChange={onChange} errors={errors} />
        <DomainsCard testId={testId} targetDomain={targetDomain} values={values} onChange={onChange} />
      </div>
      <div className="space-y-5">
        <SettingsCard values={values} onChange={onChange} />
        <FixturesCard testId={testId} values={values} onChange={onChange} files={files} />
      </div>
    </div>
  );
}

function CredentialsCard({
  values,
  onChange,
  errors,
}: {
  values: AdvancedValues;
  onChange: (values: AdvancedValues) => void;
  errors: string[];
}) {
  const { t } = useI18n();
  const c = values.credentials;
  const set = (credentials: CredentialsState) => onChange({ ...values, credentials });
  const err = (field: string) => (errors.includes(field) ? t(`tests.form.errors.${field}`) : null);

  return (
    <Card title={t("tests.advanced.credentials.title")} description={t("tests.advanced.credentials.help")}>
      {c.mode === "saved" || c.mode === "remove" ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField id="cred-username" label={t("tests.advanced.credentials.username")}>
            {({ id }) => <TextInput id={id} value={c.savedUsername} readOnly disabled />}
          </FormField>
          <div className="space-y-1">
            <p className="text-sm font-medium text-slate-800">{t("tests.advanced.credentials.password")}</p>
            <div className="flex h-10 items-center rounded-md border border-slate-300 bg-slate-50 px-3">
              <span className="truncate text-sm text-slate-700" data-testid="masked-password">
                <span className="tracking-widest">{c.maskedPassword}</span>{" "}
                <span className="text-slate-500">{t("tests.advanced.credentials.saved")}</span>
              </span>
            </div>
            {c.mode === "saved" && (
              <span className="flex gap-4 pt-0.5">
                <Button
                  variant="link"
                  onClick={() =>
                    set({ mode: "change", savedUsername: c.savedUsername, username: c.savedUsername, password: "" })
                  }
                >
                  {t("tests.advanced.credentials.change")}
                </Button>
                <Button variant="link-danger" onClick={() => set({ ...c, mode: "remove" })}>
                  {t("tests.advanced.credentials.remove")}
                </Button>
              </span>
            )}
            <p className="text-xs text-slate-500">{t("tests.advanced.credentials.passwordNote")}</p>
          </div>
          {c.mode === "remove" && (
            <p className="text-sm text-amber-700 sm:col-span-2">
              {t("tests.advanced.credentials.removeNote")}{" "}
              <Button variant="link" onClick={() => set({ ...c, mode: "saved" })}>
                {t("tests.advanced.credentials.undo")}
              </Button>
            </p>
          )}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="cred-username"
            label={t("tests.advanced.credentials.username")}
            helper={t("tests.advanced.credentials.usernamePlaceholder")}
            error={err("username")}
          >
            {({ id, describedBy }) => (
              <TextInput
                id={id}
                autoComplete="off"
                value={c.username}
                onChange={(e) => set({ ...c, username: e.target.value })}
                invalid={errors.includes("username")}
                aria-describedby={describedBy}
              />
            )}
          </FormField>
          <FormField
            id="cred-password"
            label={t("tests.advanced.credentials.password")}
            helper={t("tests.advanced.credentials.passwordNote")}
            error={err("password")}
          >
            {({ id, describedBy }) => (
              <TextInput
                id={id}
                type="password"
                autoComplete="new-password"
                value={c.password}
                onChange={(e) => set({ ...c, password: e.target.value })}
                invalid={errors.includes("password")}
                aria-describedby={describedBy}
              />
            )}
          </FormField>
        </div>
      )}
    </Card>
  );
}

function DomainsCard({
  testId,
  targetDomain,
  values,
  onChange,
}: {
  testId?: string;
  targetDomain: string | null;
  values: AdvancedValues;
  onChange: (values: AdvancedValues) => void;
}) {
  const { t } = useI18n();
  const errorText = useErrorText();
  const refresh = useRefresh();
  const [host, setHost] = useState("");
  const [reason, setReason] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function add(e?: React.FormEvent) {
    e?.preventDefault();
    const refusal = allowedDomainRefusal(host, targetDomain, values.domains);
    if (refusal) {
      setReason(t(`tests.advanced.domains.reasons.${refusal}`));
      return;
    }
    if (!testId) {
      onChange({ ...values, domains: [...values.domains, host.trim().toLowerCase()] });
      setHost("");
      setReason(null);
      return;
    }
    setBusy(true);
    try {
      const result = await unwrap(
        api.POST("/api/v1/tests/{test_id}/allowed-domains", { params: { path: { test_id: testId } }, body: { host } }),
      );
      onChange({ ...values, domains: result.allowedDomains });
      setHost("");
      setReason(null);
      void refresh();
    } catch (error) {
      const code = error instanceof ApiError ? error.code : null;
      setReason(code && hasKey(`tests.advanced.domains.reasons.${code}`) ? t(`tests.advanced.domains.reasons.${code}`) : errorText(error));
    } finally {
      setBusy(false);
    }
  }

  async function remove(domain: string) {
    if (!testId) {
      onChange({ ...values, domains: values.domains.filter((d) => d !== domain) });
      return;
    }
    try {
      const result = await unwrap(
        api.DELETE("/api/v1/tests/{test_id}/allowed-domains/{host}", {
          params: { path: { test_id: testId, host: domain } },
        }),
      );
      onChange({ ...values, domains: result.allowedDomains });
      void refresh();
    } catch (error) {
      setReason(errorText(error));
    }
  }

  return (
    <Card title={t("tests.advanced.domains.title")} description={t("tests.advanced.domains.help")}>
      <ul className="mb-4 flex flex-wrap gap-2" data-testid="allowed-domains">
        {targetDomain && (
          <li className="inline-flex items-center gap-2 rounded-full bg-slate-200 px-3 py-1 text-sm text-slate-800">
            {targetDomain}
            <span className="text-xs text-slate-500">{t("tests.advanced.domains.alwaysAllowed")}</span>
          </li>
        )}
        {values.domains.map((d) => (
          <li
            key={d}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white py-1 pr-1.5 pl-3 text-sm text-slate-800"
          >
            {d}
            <button
              type="button"
              aria-label={t("tests.advanced.domains.removeDomain", { host: d })}
              onClick={() => remove(d)}
              className="rounded-full px-1 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
            >
              ×
            </button>
          </li>
        ))}
      </ul>
      <FormField
        id="domain-input"
        label={t("tests.advanced.domains.addLabel")}
        helper={t("tests.advanced.domains.placeholder")}
        error={reason}
      >
        {({ id, describedBy }) => (
          <div className="flex gap-2">
            <TextInput
              id={id}
              value={host}
              placeholder={t("tests.advanced.domains.placeholder")}
              onChange={(e) => setHost(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") void add(e);
              }}
              invalid={!!reason}
              aria-describedby={describedBy}
            />
            <Button onClick={() => add()} disabled={busy || !host.trim()}>
              {t("tests.advanced.domains.add")}
            </Button>
          </div>
        )}
      </FormField>
    </Card>
  );
}

function SettingsCard({
  values,
  onChange,
}: {
  values: AdvancedValues;
  onChange: (values: AdvancedValues) => void;
}) {
  const { t } = useI18n();
  const s = values.settings;
  const set = (key: keyof SettingsState, value: boolean) =>
    onChange({ ...values, settings: { ...s, [key]: value } });
  const state = (on: boolean) => (on ? t("tests.advanced.settings.on") : t("tests.advanced.settings.off"));
  const credits =
    LIMITS.creditsPerRun +
    (s.extraCoverage ? LIMITS.extraCoverageCredits : 0) +
    (s.videoRecording ? LIMITS.videoCredits : 0);

  return (
    <Card title={t("tests.advanced.settings.title")}>
      <div className="space-y-4">
        <div className="space-y-1">
          <Switch
            id="setting-form"
            checked={s.formSubmission}
            onChange={(v) => set("formSubmission", v)}
            label={t("tests.advanced.settings.formSubmission")}
            stateText={state(s.formSubmission)}
          />
          <p className="pl-12 text-xs text-slate-500">{t("tests.advanced.settings.formNote")}</p>
        </div>
        <div className="space-y-1">
          <Switch
            id="setting-extra"
            checked={s.extraCoverage}
            onChange={(v) => set("extraCoverage", v)}
            label={t("tests.advanced.settings.extraCoverage")}
            stateText={state(s.extraCoverage)}
          />
          <p className="pl-12 text-xs text-slate-500">{t("tests.advanced.settings.extraHelp")}</p>
          {s.extraCoverage && (
            <p className="pl-12 text-xs font-medium text-amber-700" data-testid="note-extra">
              {t("tests.advanced.settings.notes.extra_coverage_quota")}
            </p>
          )}
        </div>
        <div className="space-y-1">
          <Switch
            id="setting-video"
            checked={s.videoRecording}
            onChange={(v) => set("videoRecording", v)}
            label={t("tests.advanced.settings.video")}
            stateText={state(s.videoRecording)}
          />
          <p className="pl-12 text-xs text-slate-500">{t("tests.advanced.settings.videoHelp")}</p>
          {s.videoRecording && (
            <p className="pl-12 text-xs font-medium text-amber-700" data-testid="note-video">
              {t("tests.advanced.settings.notes.video_quota")}
            </p>
          )}
        </div>
        {(s.extraCoverage || s.videoRecording) && (
          <p className="text-xs text-slate-600">{t("tests.advanced.settings.credits", { credits })}</p>
        )}
      </div>
    </Card>
  );
}

function FixturesCard({
  testId,
  values,
  onChange,
  files,
}: {
  testId?: string;
  values: AdvancedValues;
  onChange: (values: AdvancedValues) => void;
  files: FixtureFile[];
}) {
  const { t, locale } = useI18n();
  const errorText = useErrorText();
  const refresh = useRefresh();
  const input = useRef<HTMLInputElement>(null);
  const [reasons, setReasons] = useState<string[]>([]);
  const [uploading, setUploading] = useState(false);

  const listed: { fileName: string; sizeBytes: number }[] = testId
    ? files
    : values.pendingFiles.map((f) => ({ fileName: f.name, sizeBytes: f.size }));
  const full = listed.length >= LIMITS.fixtureFilesPerTest;
  const reasonText = (code: string, name: string) =>
    hasKey(`tests.advanced.fixtures.reasons.${code}`)
      ? t(`tests.advanced.fixtures.reasons.${code}`, { name })
      : `${name}: ${code}`;

  async function choose(chosen: FileList | null) {
    if (!chosen) return;
    const refused: string[] = [];
    const names = listed.map((f) => f.fileName);
    const pending = [...values.pendingFiles];
    setUploading(true);
    for (const file of Array.from(chosen)) {
      const refusal = fixtureRefusal(file.name, file.size, names);
      if (refusal) {
        refused.push(reasonText(refusal, file.name));
        continue;
      }
      if (!testId) {
        pending.push(file);
        names.push(file.name);
        continue;
      }
      try {
        await uploadFixtureFile(testId, file);
        names.push(file.name);
      } catch (error) {
        const code = error instanceof ApiError ? error.code : null;
        refused.push(code ? reasonText(code, file.name) : `${file.name}: ${errorText(error)}`);
      }
    }
    if (!testId) onChange({ ...values, pendingFiles: pending });
    else await refresh();
    setReasons(refused);
    setUploading(false);
    if (input.current) input.current.value = "";
  }

  async function remove(name: string) {
    setReasons([]);
    if (!testId) {
      onChange({ ...values, pendingFiles: values.pendingFiles.filter((f) => f.name !== name) });
      return;
    }
    try {
      await unwrap(
        api.DELETE("/api/v1/tests/{test_id}/fixture-files/{file_name}", {
          params: { path: { test_id: testId, file_name: name } },
        }),
      );
      await refresh();
    } catch (error) {
      setReasons([errorText(error)]);
    }
  }

  return (
    <Card
      title={t("tests.advanced.fixtures.title")}
      aside={<span data-testid="fixture-counter">{t("common.counter", { n: listed.length, max: LIMITS.fixtureFilesPerTest })}</span>}
      description={t("tests.advanced.fixtures.help")}
    >
      <ul className="mb-3 space-y-2" data-testid="fixture-files">
        {listed.map((f) => (
          <li key={f.fileName} className="flex items-center justify-between rounded-md border border-slate-200 px-3 py-2">
            <span className="truncate text-sm text-slate-800">
              {f.fileName} <span className="ml-1 text-xs text-slate-500">{formatBytes(f.sizeBytes, locale)}</span>
            </span>
            <button
              type="button"
              aria-label={t("tests.advanced.fixtures.removeFile", { name: f.fileName })}
              onClick={() => remove(f.fileName)}
              className="rounded px-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
            >
              ×
            </button>
          </li>
        ))}
      </ul>
      {reasons.length > 0 && (
        <ul className="mb-3 space-y-1" role="alert" data-testid="fixture-reasons">
          {reasons.map((r) => (
            <li key={r} className="text-xs font-medium text-red-600">
              {r}
            </li>
          ))}
        </ul>
      )}
      <input
        ref={input}
        type="file"
        multiple
        className="sr-only"
        data-testid="fixture-input"
        aria-label={t("tests.advanced.fixtures.choose")}
        onChange={(e) => void choose(e.target.files)}
        disabled={full}
      />
      {full ? (
        <p className="text-xs text-slate-500" data-testid="fixture-limit">
          {t("tests.advanced.fixtures.limit")}
        </p>
      ) : (
        <Button onClick={() => input.current?.click()} disabled={uploading}>
          {uploading ? t("tests.advanced.fixtures.uploading") : t("tests.advanced.fixtures.choose")}
        </Button>
      )}
    </Card>
  );
}
