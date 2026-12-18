// Start test: the target URL check (SDD-AT-SET-21 to 23). Needs the test web server TS.
import { expect, test } from "@playwright/test";

import { resetDemo, row } from "./helpers";

test.beforeEach(async ({ page }) => {
  await resetDemo(page);
  await page.goto("/tests");
});

test("SDD-AT-SET-21 a target URL that answers without an error passes", async ({ page }) => {
  await row(page, "Landing page").getByRole("button", { name: "Start test" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByTestId("start-title")).toHaveText("The target URL check passed");
  await expect(dialog).toContainText("ready to run");
  await expect(dialog).toContainText("not part of this version");
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(page.getByRole("heading", { name: "Tests" })).toBeVisible();
});

test("SDD-AT-SET-22 the start is refused when the URL cannot be reached or fails", async ({ page }) => {
  const cases: [string, string][] = [
    ["Unreachable staging", "The host could not be resolved"],
    ["Report export", "The server answered with an error (500)"],
  ];
  if (process.env.E2E_SLOW) cases.push(["Slow search", "No response arrived within 30 seconds"]);
  for (const [name, reason] of cases) {
    await row(page, name).getByRole("button", { name: "Start test" }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByTestId("start-title")).toHaveText("The test was not started", { timeout: 40_000 });
    await expect(dialog.getByTestId("start-reason")).toContainText(reason);
    if (name === cases[cases.length - 1][0]) {
      await dialog.getByRole("button", { name: "Edit test" }).click();
      await expect(page.getByRole("heading", { name: "Edit test" })).toBeVisible();
    } else await dialog.getByRole("button", { name: "Close" }).click();
  }
});

test("SDD-AT-SET-23 a client error gives a warning and allows the start", async ({ page }) => {
  await row(page, "Old pricing page").getByRole("button", { name: "Start test" }).click();
  let dialog = page.getByRole("dialog");
  await expect(dialog.getByTestId("start-title")).toHaveText("The target URL answered with an error");
  await expect(dialog).toContainText("“Page not found” (404)");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await row(page, "Old pricing page").getByRole("button", { name: "Start test" }).click();
  dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: "Start anyway" }).click();
  await expect(dialog.getByTestId("start-title")).toHaveText("The test is ready to run");
});
