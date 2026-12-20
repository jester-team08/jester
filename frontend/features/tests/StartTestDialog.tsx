"use client";

// Start test performs only the target URL check (UC07-S06 to S08); no personas are run.
import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { Button, Dialog, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api/client";
import { useErrorText } from "@/lib/errors";
import { hasKey, useI18n } from "@/lib/i18n";

export function StartTestDialog({
  open,
  onOpenChange,
  testId,
  testName,
  targetUrl,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  testId: string;
  testName: string;
  targetUrl: string;
}) {
  const { t } = useI18n();
  const router = useRouter();
  const errorText = useErrorText();
  const [startedAnyway, setStartedAnyway] = useState(false);
  const check = useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/tests/{test_id}/start", { params: { path: { test_id: testId } } })),
  });
  const { mutate } = check;
  const fired = useRef(false);

  // The dialog is mounted for one start; the ref keeps a development double render from
  // sending the request twice.
  useEffect(() => {
    if (open && !fired.current) {
      fired.current = true;
      mutate();
    }
  }, [open, mutate]);

  const close = () => onOpenChange(false);
  const result = check.data;
  const statusText = (status: number | null | undefined) =>
    status && hasKey(`tests.start.status.${status}`) ? t(`tests.start.status.${status}`) : t("tests.start.status.other");

  let title = t("tests.start.checkingTitle");
  let body: React.ReactNode = (
    <>
      <p className="text-sm text-slate-700">{t("tests.start.checkingText", { url: targetUrl })}</p>
      <Spinner label={t("common.loading")} />
    </>
  );
  let footer: React.ReactNode = <Button onClick={close}>{t("common.actions.cancel")}</Button>;
  let tone: "ok" | "warn" | "error" | "neutral" = "neutral";

  if (check.isError) {
    title = t("tests.start.refusedTitle");
    body = <p className="text-sm text-slate-700">{errorText(check.error)}</p>;
    footer = <Button onClick={close}>{t("common.actions.close")}</Button>;
    tone = "error";
  } else if (result && (result.status === "passed" || startedAnyway)) {
    title = result.status === "passed" ? t("tests.start.passedTitle") : t("tests.start.readyTitle");
    body = (
      <div className="space-y-2 text-sm text-slate-700">
        <p>{t("tests.start.passedText", { name: testName })}</p>
        <p className="text-slate-500">{t("tests.start.versionNote")}</p>
      </div>
    );
    footer = (
      <Button variant="primary" onClick={close}>
        {t("common.actions.close")}
      </Button>
    );
    tone = "ok";
  } else if (result?.status === "warning") {
    title = t("tests.start.warningTitle");
    body = (
      <p className="text-sm text-slate-700">
        {t("tests.start.warningText", { statusText: statusText(result.httpStatus), status: result.httpStatus ?? "" })}
      </p>
    );
    footer = (
      <>
        <Button onClick={close}>{t("common.actions.cancel")}</Button>
        <Button variant="primary" onClick={() => setStartedAnyway(true)}>
          {t("tests.start.startAnyway")}
        </Button>
      </>
    );
    tone = "warn";
  } else if (result?.status === "refused") {
    title = t("tests.start.refusedTitle");
    const reason = result.reasonCode ?? "connection";
    body = (
      <p className="text-sm text-slate-700" data-testid="start-reason">
        {hasKey(`tests.start.reasons.${reason}`)
          ? t(`tests.start.reasons.${reason}`, { status: result.httpStatus ?? "" })
          : t("tests.start.reasons.connection")}
      </p>
    );
    footer = (
      <>
        <Button onClick={close}>{t("common.actions.close")}</Button>
        <Button variant="primary" onClick={() => router.push(`/tests/${testId}/edit`)}>
          {t("tests.start.editTest")}
        </Button>
      </>
    );
    tone = "error";
  }

  const accent = { ok: "bg-emerald-500", warn: "bg-amber-500", error: "bg-red-500", neutral: "bg-slate-300" }[tone];
  return (
    <Dialog
      open={open}
      onClose={close}
      title={
        <span className="flex items-center gap-2" data-testid="start-title">
          <span className={`h-2.5 w-2.5 rounded-full ${accent}`} aria-hidden />
          {title}
        </span>
      }
      size="sm"
      footer={footer}
    >
      {body}
    </Dialog>
  );
}
