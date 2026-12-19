// Typed REST client. Types come from the backend's OpenAPI schema (`make contract`), so a
// changed endpoint breaks the build of the web interface (SDD-IT-SET-09).
import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

type Schemas = components["schemas"];
export type Persona = Schemas["PersonaOut"];
export type PersonaAttributes = Schemas["PersonaAttributesIn"];
export type Test = Schemas["TestOut"];
export type TestSummary = Schemas["TestSummaryOut"];
export type TestDefinition = Schemas["TestDefinitionIn"];
export type Me = Schemas["MeOut"];
export type Workspace = Schemas["WorkspaceOut"];
export type StartResult = Schemas["StartOut"];
export type FixtureFile = Schemas["FixtureFileOut"];

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

let demoAccount: "demo" | "empty" = "demo";
export function setDemoAccount(account: "demo" | "empty") {
  demoAccount = account;
}

export const api = createClient<paths>({ baseUrl: API_URL });
api.use({
  onRequest({ request }) {
    // Ignored by the backend unless DEMO_MODE=true
    request.headers.set("X-Demo-Account", demoAccount);
    return request;
  },
});

export type ApiErrorBody =
  | { error: "validation"; invalidFields: string[] }
  | { error: "refused"; code: string; maxAllowed?: number | null }
  | { error: "not_found" }
  | { error: "internal"; referenceId: string }
  | { error: "network" };

export class ApiError extends Error {
  constructor(
    public status: number,
    public body: ApiErrorBody,
  ) {
    super(`API error ${status}: ${body.error}`);
  }
  get invalidFields(): string[] {
    return this.body.error === "validation" ? this.body.invalidFields : [];
  }
  get code(): string | null {
    return this.body.error === "refused" ? this.body.code : null;
  }
}

type Result<T> = { data?: T; error?: unknown; response: Response };

/** Returns the data of a successful call, or throws an ApiError with the error shape. */
export async function unwrap<T>(call: Promise<Result<T>>): Promise<T> {
  let result: Result<T>;
  try {
    result = await call;
  } catch {
    throw new ApiError(0, { error: "network" });
  }
  if (result.response.ok) return result.data as T;
  const body = (result.error ?? { error: "internal", referenceId: "?" }) as ApiErrorBody;
  throw new ApiError(result.response.status, body);
}

/** Multipart upload of one fixture file (SRS-FR-SET-42). */
export async function uploadFixtureFile(testId: string, file: File): Promise<FixtureFile> {
  const form = new FormData();
  form.append("file", file, file.name);
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/v1/tests/${testId}/fixture-files`, {
      method: "POST",
      body: form,
      headers: { "X-Demo-Account": demoAccount },
    });
  } catch {
    throw new ApiError(0, { error: "network" });
  }
  const body = await response.json().catch(() => ({ error: "internal", referenceId: "?" }));
  if (!response.ok) throw new ApiError(response.status, body as ApiErrorBody);
  return body as FixtureFile;
}
