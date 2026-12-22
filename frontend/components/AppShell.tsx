"use client";

// Left menu (Tests, Personas), workspace switcher, language switch and the Demo menu.
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { api, unwrap, type Workspace } from "@/lib/api/client";
import { useAppState } from "@/lib/app-state";
import { useErrorText } from "@/lib/errors";
import { LOCALES, useI18n, type Translate } from "@/lib/i18n";

import { useToast } from "./toast";
import { Button, cx } from "./ui";

const smallSelect =
  "h-8 w-full rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-800 focus:outline-2 focus:outline-indigo-500";

export function workspaceLabel(w: Workspace, t: Translate): string {
  return w.type === "team" ? t("common.workspace.team", { name: w.name }) : t("common.workspace.personal", { name: w.name });
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { t, locale, setLocale } = useI18n();
  const { me, workspace, setWorkspaceId, account, setAccount } = useAppState();
  const queryClient = useQueryClient();
  const toast = useToast();
  const errorText = useErrorText();

  const reset = useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/demo/reset")),
    onSuccess: () => {
      queryClient.invalidateQueries();
      toast.success(t("common.demo.resetDone"));
    },
    onError: (e) => toast.error(errorText(e)),
  });

  return (
    <div className="flex min-h-screen">
      {/* The outer aside stretches to the height of the page, so its background and border
          reach the bottom of long pages; the inner column stays in view while scrolling. */}
      <aside className="w-64 shrink-0 border-r border-slate-200 bg-white">
        <div className="sticky top-0 flex h-screen flex-col px-4 py-5">
          <Link href="/tests" className="px-2 text-lg font-bold text-slate-900">
            {t("common.appName")}
          </Link>
          <div className="mt-2 px-2">
            {me && workspace ? (
              me.workspaces.length > 1 ? (
                <select
                  aria-label={t("common.workspace.switch")}
                  value={workspace.id}
                  onChange={(e) => setWorkspaceId(e.target.value)}
                  className={smallSelect}
                  data-testid="workspace-switcher"
                >
                  {me.workspaces.map((w) => (
                    <option key={w.id} value={w.id}>
                      {workspaceLabel(w, t)}
                    </option>
                  ))}
                </select>
              ) : (
                <p className="text-xs text-slate-500">{workspaceLabel(workspace, t)}</p>
              )
            ) : (
              <p className="text-xs text-slate-400">{t("common.loading")}</p>
            )}
          </div>
          <Suspense fallback={<NavLinks pathname="" />}>
            <ActiveNavLinks />
          </Suspense>

          <div className="mt-auto space-y-4 px-2">
            <div>
              <p className="mb-1 text-xs font-medium text-slate-500">{t("common.language.label")}</p>
              <div className="flex gap-1" role="group" aria-label={t("common.language.label")}>
                {LOCALES.map((l) => (
                  <button
                    key={l}
                    type="button"
                    lang={l}
                    aria-pressed={locale === l}
                    onClick={() => setLocale(l)}
                    className={cx(
                      "rounded-md px-2.5 py-1 text-xs font-medium",
                      locale === l ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200",
                    )}
                  >
                    {t(`common.language.${l}`)}
                  </button>
                ))}
              </div>
            </div>
            {me?.demoMode && (
              <div className="rounded-md border border-amber-200 bg-amber-50 p-2" data-testid="demo-menu">
                <p className="mb-1 text-xs font-semibold text-amber-800">{t("common.demo.menu")}</p>
                <select
                  aria-label={t("common.demo.menu")}
                  value={account}
                  onChange={(e) => setAccount(e.target.value as "demo" | "empty")}
                  className={smallSelect}
                >
                  <option value="demo">{t("common.demo.demoAccount")}</option>
                  <option value="empty">{t("common.demo.emptyAccount")}</option>
                </select>
                <Button
                  size="sm"
                  className="mt-2 w-full"
                  onClick={() => reset.mutate()}
                  disabled={reset.isPending}
                >
                  {t("common.demo.reset")}
                </Button>
              </div>
            )}
          </div>
        </div>
      </aside>
      <main className="min-w-0 flex-1 bg-slate-50">{children}</main>
    </div>
  );
}

function ActiveNavLinks() {
  return <NavLinks pathname={usePathname()} />;
}

function NavLinks({ pathname }: { pathname: string }) {
  const { t } = useI18n();
  const nav = [
    { href: "/tests", label: t("common.nav.tests") },
    { href: "/personas", label: t("common.nav.personas") },
  ];
  return (
    <nav aria-label={t("common.nav.menu")} className="mt-6 flex flex-col gap-1">
      {nav.map((item) => {
        const active = pathname === item.href || pathname.startsWith(item.href + "/");
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={cx(
              "rounded-md px-3 py-2 text-sm font-medium",
              active ? "bg-indigo-50 text-indigo-700" : "text-slate-700 hover:bg-slate-100",
            )}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
