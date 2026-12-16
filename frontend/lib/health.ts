export type HealthResponse = { status: string };

export function isHealthy(body: HealthResponse): boolean {
  return body.status === "ok";
}
