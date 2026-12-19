"use client";

// The current workspace (my workspace or a team workspace) and, in the demo, the demo account.
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { api, setDemoAccount, unwrap, type Me, type Workspace } from "./api/client";

const ACCOUNT_KEY = "jester.account";
const WORKSPACE_KEY = "jester.workspace";

type AppState = {
  me: Me | undefined;
  meError: unknown;
  account: "demo" | "empty";
  setAccount: (account: "demo" | "empty") => void;
  workspace: Workspace | undefined;
  setWorkspaceId: (id: string) => void;
  myWorkspace: Workspace | undefined;
  teamWorkspace: Workspace | undefined;
};

const AppStateContext = createContext<AppState | null>(null);

export function AppStateProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const [account, setAccountState] = useState<"demo" | "empty" | null>(null);
  const [workspaceId, setWorkspaceIdState] = useState<string | null>(null);

  useEffect(() => {
    const saved = window.localStorage.getItem(ACCOUNT_KEY) === "empty" ? "empty" : "demo";
    setDemoAccount(saved);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- read once after hydration
    setAccountState(saved);
    setWorkspaceIdState(window.localStorage.getItem(WORKSPACE_KEY));
  }, []);

  const meQuery = useQuery({
    queryKey: ["me", account],
    queryFn: () => unwrap(api.GET("/api/v1/me")),
    enabled: account !== null,
  });
  const me = meQuery.data;

  const setAccount = useCallback(
    (next: "demo" | "empty") => {
      window.localStorage.setItem(ACCOUNT_KEY, next);
      window.localStorage.removeItem(WORKSPACE_KEY);
      setDemoAccount(next);
      setAccountState(next);
      setWorkspaceIdState(null);
      queryClient.clear();
    },
    [queryClient],
  );

  const setWorkspaceId = useCallback((id: string) => {
    window.localStorage.setItem(WORKSPACE_KEY, id);
    setWorkspaceIdState(id);
  }, []);

  const value = useMemo<AppState>(() => {
    const myWorkspace = me?.workspaces.find((w) => w.type === "individual");
    const current = me?.workspaces.find((w) => w.id === workspaceId) ?? myWorkspace;
    const teamWorkspace =
      current?.type === "team" ? current : me?.workspaces.find((w) => w.type === "team");
    return {
      me,
      meError: meQuery.error,
      account: account ?? "demo",
      setAccount,
      workspace: current,
      setWorkspaceId,
      myWorkspace,
      teamWorkspace,
    };
  }, [me, meQuery.error, account, setAccount, workspaceId, setWorkspaceId]);

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
}

export function useAppState(): AppState {
  const ctx = useContext(AppStateContext);
  if (!ctx) throw new Error("useAppState outside AppStateProvider");
  return ctx;
}
