"use client";

// The Tests screen: no tests yet (UC07-S01), the saved tests (UC07-S05, UC27-S01), Start test,
// Duplicate (UC27-S05) and Delete (UC27-S06).
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { ConfirmDialog } from "@/components/ConfirmDialog";
import { useToast } from "@/components/toast";
import { Button, EmptyState, LinkButton, Menu, PageHeader, Spinner } from "@/components/ui";
import { api, unwrap, type TestSummary } from "@/lib/api/client";
import { useRefresh, useTests } from "@/lib/api/hooks";
import { useAppState } from "@/lib/app-state";
import { useErrorText } from "@/lib/errors";
import { useI18n } from "@/lib/i18n";

import { StartTestDialog } from "./StartTestDialog";

export function TestsPage() {
  const { t } = useI18n();
  const router = useRouter();
  const toast = useToast();
  const refresh = useRefresh();
  const errorText = useErrorText();
  const { workspace } = useAppState();
  const tests = useTests(workspace?.id);
  const [starting, setStarting] = useState<TestSummary | null>(null);
  const [deleting, setDeleting] = useState<TestSummary | null>(null);
  const [busy, setBusy] = useState(false);

  async function duplicate(test: TestSummary) {
    try {
      const copy = await unwrap(
        api.POST("/api/v1/tests/{test_id}/duplicate", { params: { path: { test_id: test.id } } }),
      );
      await refresh();
      toast.success(t("tests.toast.duplicated", { name: copy.name }));
    } catch (error) {
      toast.error(errorText(error));
    }
  }

  async function confirmDelete() {
    if (!deleting) return;
    setBusy(true);
    try {
      await unwrap(api.DELETE("/api/v1/tests/{test_id}", { params: { path: { test_id: deleting.id } } }));
      await refresh();
      toast.success(t("tests.toast.deleted", { name: deleting.name }));
      setDeleting(null);
    } catch (error) {
      toast.error(errorText(error));
    } finally {
      setBusy(false);
    }
  }

  const newTest = (
    <LinkButton href="/tests/new" variant="primary">
      {t("tests.list.newTest")}
    </LinkButton>
  );

  return (
    <>
      <PageHeader title={t("tests.list.title")} subtitle={t("tests.list.subtitle")} actions={newTest} />
      <div className="p-8">
        {tests.isPending ? (
          <Spinner label={t("common.loading")} />
        ) : tests.isError ? (
          <p className="text-sm text-red-600">{errorText(tests.error)}</p>
        ) : tests.data.length === 0 ? (
          <EmptyState title={t("tests.list.emptyTitle")} text={t("tests.list.emptyText")} actions={newTest} />
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full min-w-[56rem] text-left text-sm" data-testid="tests-table">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                <tr>
                  <th className="px-4 py-3">{t("tests.list.columns.name")}</th>
                  <th className="px-4 py-3">{t("tests.list.columns.targetUrl")}</th>
                  <th className="px-4 py-3">{t("tests.list.columns.project")}</th>
                  <th className="px-4 py-3">{t("tests.list.columns.viewport")}</th>
                  <th className="px-4 py-3">{t("tests.list.columns.personas")}</th>
                  <th className="px-4 py-3 text-right">
                    <span className="sr-only">{t("tests.list.columns.actions")}</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tests.data.map((test) => (
                  <tr key={test.id} data-testid="test-row" data-name={test.name}>
                    <td className="max-w-80 truncate px-4 py-3 font-medium text-slate-900" title={test.name}>
                      <Link href={`/tests/${test.id}/edit`} className="hover:text-indigo-700 hover:underline">
                        {test.name}
                      </Link>
                    </td>
                    <td className="max-w-72 truncate px-4 py-3 text-slate-600" title={test.targetUrl}>
                      {test.targetUrl}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{test.projectName}</td>
                    <td className="px-4 py-3 text-slate-600">{t(`tests.viewport.${test.viewport}`)}</td>
                    <td className="px-4 py-3 tabular-nums text-slate-600">{test.personaCount}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-2">
                        <Button size="sm" onClick={() => setStarting(test)}>
                          {t("tests.list.start")}
                        </Button>
                        <Menu
                          label={t("common.actions.more", { name: test.name })}
                          items={[
                            { label: t("tests.menu.edit"), onSelect: () => router.push(`/tests/${test.id}/edit`) },
                            { label: t("tests.menu.duplicate"), onSelect: () => duplicate(test) },
                            { label: t("tests.menu.delete"), onSelect: () => setDeleting(test), danger: true },
                          ]}
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      {starting && (
        <StartTestDialog
          open={!!starting}
          onOpenChange={(open) => !open && setStarting(null)}
          testId={starting.id}
          testName={starting.name}
          targetUrl={starting.targetUrl}
        />
      )}
      <ConfirmDialog
        open={!!deleting}
        title={t("tests.delete.title")}
        confirmLabel={t("tests.delete.confirm")}
        onConfirm={confirmDelete}
        onCancel={() => setDeleting(null)}
        busy={busy}
      >
        {t("tests.delete.text", { name: deleting?.name ?? "" })}
      </ConfirmDialog>
    </>
  );
}
