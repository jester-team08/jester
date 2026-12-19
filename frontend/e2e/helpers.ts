import { expect, type Page } from "@playwright/test";

export const API_URL = process.env.E2E_API_URL ?? "http://localhost:8000";

/** Demo data D1 is loaded again before each acceptance test (SDD Section 2). */
export async function resetDemo(page: Page, account: "demo" | "empty" = "demo") {
  const response = await page.request.post(`${API_URL}/api/v1/demo/reset`);
  expect(response.ok(), "DEMO_MODE=true is needed for /demo/reset").toBeTruthy();
  // Runs before the first page load of the test only (a later call wins), so a test can
  // still switch the language or the workspace afterwards.
  await page.addInitScript((acc) => {
    const key = `e2e-init-${acc}`;
    if (!sessionStorage.getItem(key)) {
      localStorage.removeItem("jester.workspace");
      localStorage.setItem("jester.account", acc);
      localStorage.setItem("jester.lang", "en");
      sessionStorage.setItem(key, "1");
    }
  }, account);
}

export async function useTeamWorkspace(page: Page) {
  await page.getByTestId("workspace-switcher").selectOption({ label: "Demo team (team)" });
}

export function card(page: Page, name: string) {
  return page.locator(`[data-testid="persona-card"][data-name="${name}"]`);
}

export function row(page: Page, name: string) {
  return page.locator(`[data-testid="test-row"][data-name="${name}"]`);
}

export async function menu(page: Page, name: string, action: string) {
  await page.getByRole("button", { name: `More actions for ${name}`, exact: true }).click();
  await page.getByRole("menuitem", { name: action }).click();
}

export async function fillTest(
  page: Page,
  values: { name: string; url: string; goal?: string; success?: string },
) {
  await page.getByLabel("Test name").fill(values.name);
  await page.getByLabel("Target URL").fill(values.url);
  await page.getByLabel("Goal").fill(values.goal ?? "Create a new account with an email address");
  await page.getByLabel("Success condition").fill(values.success ?? "The page shows the message Welcome to your account");
}

export async function selectPersonas(page: Page, names: string[]) {
  await page.getByRole("button", { name: "Select personas" }).click();
  const dialog = page.getByRole("dialog");
  for (const name of names) await dialog.getByRole("checkbox", { name, exact: true }).check();
  await dialog.getByRole("button", { name: "Add to test" }).click();
}
