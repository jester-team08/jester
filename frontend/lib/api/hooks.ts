"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";

import { api, unwrap } from "./client";

export const keys = {
  personas: (workspaceId?: string) => ["personas", workspaceId] as const,
  persona: (id?: string) => ["persona", id] as const,
  tests: (workspaceId?: string) => ["tests", workspaceId] as const,
  test: (id?: string) => ["test", id] as const,
  usingTests: (id?: string) => ["using-tests", id] as const,
};

export function usePersonas(workspaceId: string | undefined) {
  return useQuery({
    queryKey: keys.personas(workspaceId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/workspaces/{workspace_id}/personas", { params: { path: { workspace_id: workspaceId! } } })),
    enabled: !!workspaceId,
  });
}

export function usePersona(id: string | undefined) {
  return useQuery({
    queryKey: keys.persona(id),
    queryFn: () => unwrap(api.GET("/api/v1/personas/{persona_id}", { params: { path: { persona_id: id! } } })),
    enabled: !!id,
  });
}

export function useTests(workspaceId: string | undefined) {
  return useQuery({
    queryKey: keys.tests(workspaceId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/workspaces/{workspace_id}/tests", { params: { path: { workspace_id: workspaceId! } } })),
    enabled: !!workspaceId,
  });
}

export function useTest(id: string | undefined) {
  return useQuery({
    queryKey: keys.test(id),
    queryFn: () => unwrap(api.GET("/api/v1/tests/{test_id}", { params: { path: { test_id: id! } } })),
    enabled: !!id,
  });
}

/** After a change, refresh the persona and test lists that may show it. */
export function useRefresh() {
  const queryClient = useQueryClient();
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ["personas"] }),
      queryClient.invalidateQueries({ queryKey: ["persona"] }),
      queryClient.invalidateQueries({ queryKey: ["tests"] }),
      queryClient.invalidateQueries({ queryKey: ["test"] }),
      queryClient.invalidateQueries({ queryKey: ["using-tests"] }),
    ]);
}
