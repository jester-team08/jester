// Acceptance flows of SRS-UC-05 and SRS-UC-09 (SDD-AT-SET-01 to 09, SDD-AT-PLT-01, 02)
import { expect, test } from "@playwright/test";

import { card, menu, resetDemo, useTeamWorkspace } from "./helpers";

test.beforeEach(async ({ page }) => resetDemo(page));

test("SDD-AT-SET-01 the library shows the saved personas with all their values", async ({ page }) => {
  await page.goto("/tests");
  await page.getByRole("navigation").getByRole("link", { name: "Personas" }).click();
  await expect(page.getByRole("tab", { name: "My personas" })).toHaveAttribute("aria-selected", "true");
  const ayse = card(page, "Careful Ayşe");
  await expect(ayse).toContainText("O 40 · C 85 · E 30 · A 60 · N 65");
  await expect(ayse).toContainText("34 · Female · Türkiye · Accountant");
  await expect(ayse).toContainText("Usual device: Laptop · Tech familiarity: Experienced");
});

test("SDD-AT-PLT-01 a team member sees the team's shared personas", async ({ page }) => {
  await page.goto("/personas");
  await useTeamWorkspace(page);
  await page.getByRole("tab", { name: "Team personas" }).click();
  const zeynep = card(page, "Patient Zeynep");
  await expect(zeynep).toContainText("Team");
  await expect(zeynep).toContainText("O 50 · C 70 · E 45 · A 85 · N 25");
});

test("SDD-AT-SET-02 an empty library offers the builder and random generation", async ({ page }) => {
  await resetDemo(page, "empty");
  await page.goto("/personas");
  await expect(page.getByText("Your persona library is empty")).toBeVisible();
  await page.getByRole("navigation").getByRole("link", { name: "Tests" }).click();
  await page.getByRole("link", { name: "New test" }).first().click();
  await page.getByRole("button", { name: "Select personas" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("Your persona library is empty")).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Build persona" })).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Generate random personas" })).toBeVisible();
});

test("SDD-AT-SET-03 a saved persona can be edited", async ({ page }) => {
  await page.goto("/personas");
  await menu(page, "Careful Ayşe", "Edit");
  await expect(page.getByLabel("Persona name")).toHaveValue("Careful Ayşe");
  await page.getByRole("spinbutton", { name: "Openness" }).fill("70");
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(card(page, "Careful Ayşe")).toContainText("O 70 · C 85 · E 30 · A 60 · N 65");
});

test("SDD-AT-SET-04 a saved persona can be duplicated", async ({ page }) => {
  await page.goto("/personas");
  await menu(page, "Careful Ayşe", "Duplicate");
  await expect(card(page, "Careful Ayşe (copy)")).toContainText("O 40 · C 85 · E 30 · A 60 · N 65");
  await expect(card(page, "Careful Ayşe")).toContainText("O 40");
});

test("SDD-AT-PLT-02 a persona saved to the team library can be used in a team test", async ({ page }) => {
  await page.goto("/personas");
  await menu(page, "Curious Mert", "Save to team personas");
  await expect(page.getByTestId("toast-success")).toContainText("Saved to team personas: Curious Mert");
  await page.getByRole("tab", { name: "Team personas" }).click();
  await expect(card(page, "Curious Mert")).toContainText("Team");
  await useTeamWorkspace(page);
  await page.getByRole("navigation").getByRole("link", { name: "Tests" }).click();
  await page.getByRole("link", { name: "New test" }).first().click();
  await page.getByRole("button", { name: "Select personas" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("tab", { name: "Team personas" }).click();
  await dialog.getByRole("checkbox", { name: "Curious Mert", exact: true }).check();
  await dialog.getByRole("button", { name: "Add to test" }).click();
  await expect(page.getByTestId("selected-personas")).toContainText("Curious Mert");
});

test("SDD-AT-SET-05 deleting a used persona lists the tests and removes it from them", async ({ page }) => {
  await page.goto("/personas");
  await menu(page, "Careful Ayşe", "Delete");
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByTestId("using-tests")).toContainText("Sign-up flow");
  await expect(dialog.getByTestId("using-tests")).toContainText("Checkout as guest");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(card(page, "Careful Ayşe")).toBeVisible();
  await menu(page, "Careful Ayşe", "Delete");
  await page.getByRole("dialog").getByRole("button", { name: "Delete persona" }).click();
  await expect(card(page, "Careful Ayşe")).toHaveCount(0);
  await page.getByRole("navigation").getByRole("link", { name: "Tests" }).click();
  await page.getByRole("link", { name: "Sign-up flow", exact: true }).click();
  const chips = page.getByTestId("selected-personas");
  await expect(chips).toContainText("Impulsive Ahmet");
  await expect(chips).not.toContainText("Careful Ayşe");
});

test("SDD-AT-SET-06 a persona used by no test is deleted after a short confirmation", async ({ page }) => {
  await page.goto("/personas");
  await menu(page, "Curious Mert", "Delete");
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Delete “Curious Mert”?");
  await expect(dialog.getByTestId("using-tests")).toHaveCount(0);
  await dialog.getByRole("button", { name: "Delete persona" }).click();
  await expect(card(page, "Curious Mert")).toHaveCount(0);
});

test("SDD-AT-SET-07 a custom persona can be built and saved", async ({ page }) => {
  await page.goto("/personas");
  await page.getByRole("link", { name: "Build persona" }).click();
  await page.getByLabel("Persona name").fill("Busy Deniz");
  await expect(page.getByTestId("persona-form-name-counter")).toHaveText("10 / 40");
  await page.getByRole("slider", { name: "Openness slider" }).fill("30");
  await page.getByRole("slider", { name: "Conscientiousness slider" }).fill("80");
  await page.getByRole("spinbutton", { name: "Extraversion" }).fill("50");
  await page.getByRole("spinbutton", { name: "Agreeableness" }).fill("60");
  await page.getByRole("spinbutton", { name: "Neuroticism" }).fill("20");
  await page.getByLabel("Age", { exact: true }).fill("34");
  await page.getByLabel("Gender").selectOption("female");
  await page.getByLabel("Country").selectOption("TR");
  await page.getByLabel("Occupation").fill("Nurse");
  await page.getByLabel("Usual device").selectOption("phone");
  await expect(page.getByText("Describes the persona only. The viewport of the test sets the browser size.")).toBeVisible();
  await expect(page.getByText("Low: prefers familiar paths · High: explores new features")).toBeVisible();
  await page.getByText("Inexperienced", { exact: true }).click();
  await page.getByRole("button", { name: "Save persona" }).click();
  const deniz = card(page, "Busy Deniz");
  await expect(deniz).toContainText("O 30 · C 80 · E 50 · A 60 · N 20");
  await expect(deniz).toContainText("34 · Female · Türkiye · Nurse");
  await expect(deniz).toContainText("Usual device: Phone · Tech familiarity: Inexperienced");
});

// Next.js keeps a page hidden instead of closing it (cacheComponents), so a form could keep
// what was typed the last time; found in the click-through of 20 December.
test("Build persona opens empty again after a persona is saved", async ({ page }) => {
  await page.goto("/personas");
  await page.getByRole("link", { name: "Build persona" }).click();
  await page.getByLabel("Persona name").fill("Busy Deniz");
  await page.getByRole("spinbutton", { name: "Openness" }).fill("30");
  await page.getByLabel("Age", { exact: true }).fill("34");
  await page.getByLabel("Gender").selectOption("female");
  await page.getByLabel("Country").selectOption("TR");
  await page.getByLabel("Occupation").fill("Nurse");
  await page.getByLabel("Usual device").selectOption("phone");
  await page.getByText("Inexperienced", { exact: true }).click();
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(card(page, "Busy Deniz")).toBeVisible();

  await page.getByRole("link", { name: "Build persona" }).click();
  await expect(page.getByLabel("Persona name")).toHaveValue("");
  await expect(page.getByRole("spinbutton", { name: "Openness" })).toHaveValue("50");
  await expect(page.getByLabel("Age", { exact: true })).toHaveValue("30");
  await expect(page.getByLabel("Occupation")).toHaveValue("");
});

test("Edit persona shows the saved values again after Cancel", async ({ page }) => {
  await page.goto("/personas");
  await menu(page, "Careful Ayşe", "Edit");
  await page.getByLabel("Persona name").fill("Not saved");
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(card(page, "Careful Ayşe")).toBeVisible();

  await menu(page, "Careful Ayşe", "Edit");
  await expect(page.getByLabel("Persona name")).toHaveValue("Careful Ayşe");
});

test("SDD-AT-SET-08 a persona with invalid fields is not saved and the fields are named", async ({ page }) => {
  await page.goto("/personas/new");
  await page.getByRole("spinbutton", { name: "Openness" }).fill("120");
  await page.getByLabel("Age", { exact: true }).fill("9");
  await page.getByLabel("Gender").selectOption("male");
  await page.getByLabel("Country").selectOption("TR");
  await page.getByLabel("Occupation").fill("Teacher");
  await page.getByLabel("Usual device").selectOption("laptop");
  await page.getByText("Experienced", { exact: true }).click();
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(page.getByRole("alert").first()).toContainText("Persona name, Openness, and Age");
  await expect(page.getByText("Enter a persona name")).toBeVisible();
  await expect(page.getByText("Openness must be a whole number from 0 to 100")).toBeVisible();
  await expect(page.getByText("Age must be from 13 to 90")).toBeVisible();
  await page.getByLabel("Persona name").fill("Fixed Fatma");
  await page.getByRole("spinbutton", { name: "Openness" }).fill("60");
  await page.getByLabel("Age", { exact: true }).fill("40");
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(card(page, "Fixed Fatma")).toBeVisible();
});

test("SDD-AT-SET-09 boundary values of the persona fields", async ({ page }) => {
  await page.goto("/personas/new");
  const name = page.getByLabel("Persona name");
  await name.fill("N".repeat(40));
  await name.pressSequentially("X");
  await expect(name).toHaveValue("N".repeat(40));
  const occupation = page.getByLabel("Occupation");
  await occupation.fill("o".repeat(80));
  await occupation.pressSequentially("X");
  await expect(occupation).toHaveValue("o".repeat(80));
  for (const trait of ["Openness", "Conscientiousness", "Extraversion", "Agreeableness", "Neuroticism"])
    await page.getByRole("spinbutton", { name: trait }).fill("100");
  await page.getByLabel("Age", { exact: true }).fill("91");
  await page.getByLabel("Gender").selectOption("prefer_not_to_say");
  await page.getByLabel("Country").selectOption("DE");
  await page.getByLabel("Usual device").selectOption("desktop");
  await page.getByText("Tech-native", { exact: true }).click();
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(page.getByText("Age must be from 13 to 90")).toBeVisible();
  await page.getByLabel("Age", { exact: true }).fill("90");
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(card(page, "N".repeat(40))).toContainText("O 100 · C 100 · E 100 · A 100 · N 100");
});
