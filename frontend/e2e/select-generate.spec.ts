// Acceptance flows of SRS-UC-08 and SRS-UC-10 (SDD-AT-SET-10 to 14, SDD-AT-PLT-03)
import { expect, test } from "@playwright/test";

import { fillTest, resetDemo, row, selectPersonas } from "./helpers";

test.beforeEach(async ({ page }) => {
  await resetDemo(page);
  await page.goto("/tests/new");
});

test("SDD-AT-SET-10 personas selected from the library are added to a test", async ({ page }) => {
  await page.getByRole("button", { name: "Select personas" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("tab", { name: "My personas" })).toBeVisible();
  await expect(dialog.getByRole("tab", { name: "Team personas" })).toBeVisible();
  for (const name of ["Careful Ayşe", "Busy Lena", "Quiet Leo"])
    await dialog.getByRole("checkbox", { name, exact: true }).check();
  await expect(dialog.getByTestId("select-counter")).toHaveText("3 / 10 selected");
  await dialog.getByRole("button", { name: "Add to test" }).click();
  await expect(page.getByTestId("persona-counter")).toHaveText("3 / 10 selected");
  await expect(page.getByTestId("selected-personas")).toContainText("Busy Lena");
});

test("SDD-AT-PLT-03 no more than 10 personas can be selected", async ({ page }) => {
  await page.getByRole("button", { name: "Select personas" }).click();
  const dialog = page.getByRole("dialog");
  const boxes = dialog.getByRole("checkbox");
  for (let i = 0; i < 10; i++) await boxes.nth(i).check();
  await expect(dialog.getByTestId("select-counter")).toHaveText("10 / 10 selected");
  await expect(dialog.getByText("You have selected 10 personas, the limit for one test")).toBeVisible();
  await expect(boxes.nth(10)).toBeDisabled();
  await boxes.nth(0).uncheck();
  await expect(boxes.nth(10)).toBeEnabled();
});

test("SDD-AT-SET-11 random personas are generated, shown and added", async ({ page }) => {
  await selectPersonas(page, ["Careful Ayşe", "Busy Lena", "Quiet Leo"]);
  await page.getByRole("button", { name: "Generate random personas" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("so you can add up to 7 more")).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Add to test" })).toBeDisabled();
  await dialog.getByLabel("Number of personas").fill("3");
  await dialog.getByRole("button", { name: "Generate", exact: true }).click();
  await expect(dialog.getByTestId("persona-card")).toHaveCount(3);
  const ocean = await dialog.getByTestId("persona-ocean").allTextContents();
  const values = ocean.map((line) => [...line.matchAll(/\d+/g)].map((m) => Number(m[0])));
  for (let a = 0; a < 3; a++)
    for (let b = a + 1; b < 3; b++)
      expect(values[a].filter((v, i) => Math.abs(v - values[b][i]) >= 25).length).toBeGreaterThanOrEqual(2);
  await dialog.getByRole("button", { name: "Add to test" }).click();
  await expect(page.getByTestId("persona-counter")).toHaveText("6 / 10 selected");
});

test("SDD-AT-SET-12 and SET-14 actions on generated personas; kept with the saved test", async ({ page }) => {
  await page.getByRole("button", { name: "Generate random personas" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Number of personas").fill("3");
  await dialog.getByRole("button", { name: "Generate", exact: true }).click();
  const cards = dialog.getByTestId("persona-card");
  await expect(cards).toHaveCount(3);
  const before = await cards.nth(0).getByTestId("persona-ocean").textContent();
  await cards.nth(0).getByRole("button", { name: "Regenerate" }).click();
  await expect(cards.nth(0).getByTestId("persona-ocean")).not.toHaveText(before ?? "");
  // A generated name can repeat a demo persona's name (e.g. "Cautious Kemal"), so the saved
  // persona is found by its id, which cannot match two cards.
  const savedId = await cards.nth(1).getAttribute("data-persona-id");
  expect(savedId).toBeTruthy();
  await cards.nth(1).getByRole("button", { name: "Save to library" }).click();
  await expect(cards.nth(1)).toContainText("In My personas");
  await cards.nth(2).getByRole("button", { name: "Edit" }).click();
  const edit = page.getByRole("dialog", { name: "Edit generated persona" });
  await edit.getByLabel("Persona name").fill("Edited Ece");
  await edit.getByRole("button", { name: "Save persona" }).click();
  await expect(dialog.getByTestId("persona-card").nth(2)).toContainText("Edited Ece");
  await dialog.getByTestId("persona-card").nth(0).getByRole("button", { name: "Remove" }).click();
  await expect(dialog.getByTestId("persona-card")).toHaveCount(2);
  await dialog.getByRole("button", { name: "Add to test" }).click();

  await fillTest(page, { name: "Generated personas", url: "https://myapp.com" });
  await page.getByRole("button", { name: "Save test" }).click();
  await row(page, "Generated personas").getByRole("link").click();
  // The hidden Create test page stays in the DOM (cacheComponents), so check only the visible list.
  await expect(page.getByTestId("selected-personas").filter({ visible: true })).toContainText("Edited Ece");
  await page.getByRole("navigation").getByRole("link", { name: "Personas" }).click();
  await expect(page.locator(`[data-testid="persona-card"][data-persona-id="${savedId}"]`)).toBeVisible();
  await expect(page.locator('[data-testid="persona-card"][data-name="Edited Ece"]')).toHaveCount(0);
});

test("SDD-AT-SET-13 generating more personas than the test allows is refused", async ({ page }) => {
  await selectPersonas(page, ["Careful Ayşe", "Busy Lena", "Quiet Leo"]);
  await page.getByRole("button", { name: "Generate random personas" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Number of personas").fill("12");
  await dialog.getByRole("button", { name: "Generate", exact: true }).click();
  await expect(dialog.getByText("You can generate up to 7 personas for this test, because 3 of the 10")).toBeVisible();
  await expect(dialog.getByTestId("persona-card")).toHaveCount(0);
  await dialog.getByLabel("Number of personas").fill("7");
  await dialog.getByRole("button", { name: "Generate", exact: true }).click();
  await expect(dialog.getByTestId("persona-card")).toHaveCount(7);
});
