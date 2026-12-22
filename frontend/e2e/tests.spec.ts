// Acceptance flows of SRS-UC-07 and SRS-UC-27 (SDD-AT-SET-15 to 30)
import path from "node:path";

import { expect, test } from "@playwright/test";

import { fillTest, menu, resetDemo, row, selectPersonas } from "./helpers";

const TS = process.env.E2E_TS_URL ?? "http://localhost:4000";

test.beforeEach(async ({ page }) => resetDemo(page));

test("SDD-AT-SET-15 a user without tests can start creating one", async ({ page }) => {
  await resetDemo(page, "empty");
  await page.goto("/personas");
  await page.getByRole("navigation").getByRole("link", { name: "Tests" }).click();
  await expect(page.getByText("No tests yet")).toBeVisible();
  await page.getByRole("link", { name: "New test" }).first().click();
  await expect(page.getByRole("heading", { name: "Create test" })).toBeVisible();
});

test("SDD-AT-SET-16 a complete test is created and saved", async ({ page }) => {
  await page.goto("/tests");
  await page.getByRole("link", { name: "New test" }).first().click();
  await page.getByLabel("Test name").fill("Sign-up flow 2");
  await expect(page.getByTestId("test-name-counter")).toHaveText("14 / 80");
  await expect(page.getByText("Example: “The order confirmation page shows an order number.”")).toBeVisible();
  await expect(page.getByRole("radio", { name: "Desktop" })).toHaveAttribute("aria-checked", "true");
  await page.getByLabel("Target URL").fill(`${TS}/ok`);
  await page.getByLabel("Goal").fill("Create a new account with an email address");
  await page.getByLabel("Success condition").fill("The page shows the message Welcome to your account");
  for (const text of ["The sign-up form is shown", "The verification notice is shown", "The dashboard opens"]) {
    await page.getByRole("button", { name: "Add checkpoint" }).click();
    await page.getByTestId("checkpoint").last().getByRole("textbox").fill(text);
  }
  await selectPersonas(page, ["Careful Ayşe", "Busy Lena", "Quiet Leo"]);
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(page.getByTestId("toast-success")).toHaveText(/Test saved: Sign-up flow 2/);
  const r = row(page, "Sign-up flow 2");
  await expect(r).toContainText(`${TS}/ok`);
  await expect(r).toContainText("Default project");
  await expect(r).toContainText("Desktop");
  await expect(r.locator("td").nth(4)).toHaveText("3");
});

test("New test opens empty again after a test is saved", async ({ page }) => {
  await page.goto("/tests");
  await page.getByRole("link", { name: "New test" }).first().click();
  await fillTest(page, { name: "Password reset", url: `${TS}/ok`, goal: "Reset the password of the account" });
  await page.getByRole("button", { name: "Add checkpoint" }).click();
  await page.getByTestId("checkpoint").last().getByRole("textbox").fill("The reset email notice is shown");
  await selectPersonas(page, ["Careful Ayşe"]);
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(page.getByTestId("toast-success")).toHaveText(/Test saved: Password reset/);

  await page.getByRole("link", { name: "New test" }).first().click();
  await expect(page.getByLabel("Test name")).toHaveValue("");
  await expect(page.getByLabel("Target URL")).toHaveValue("");
  await expect(page.getByLabel("Goal")).toHaveValue("");
  await expect(page.getByLabel("Success condition")).toHaveValue("");
  await expect(page.getByTestId("checkpoint")).toHaveCount(0);
  await expect(page.getByRole("radio", { name: "Desktop" })).toHaveAttribute("aria-checked", "true");
});

test("SDD-AT-SET-17 a test with invalid fields is not saved and the fields are named", async ({ page }) => {
  await page.goto("/tests/new");
  await fillTest(page, { name: "Invalid", url: "myapp.com", goal: "Sign up" });
  await selectPersonas(page, ["Quiet Leo"]);
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(page.getByRole("alert").first()).toContainText("Target URL and Goal");
  await expect(page.getByText("Enter a full URL that starts with http:// or https://")).toBeVisible();
  await expect(page.getByText("The goal must be 10 to 500 characters")).toBeVisible();
  await expect(page.getByTestId("test-goal-counter")).toHaveText("7 / 500");
  await page.getByLabel("Target URL").fill("https://myapp.com");
  await page.getByLabel("Goal").fill("Create a new account with an email address");
  await page.getByLabel("Success condition").fill("s".repeat(9));
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(page.getByRole("alert").first()).toContainText("Success condition");
  await expect(page).toHaveURL(/\/tests\/new/);
});

test("SDD-AT-SET-18 name limit and an AI app builder preview URL", async ({ page }) => {
  await page.goto("/tests/new");
  await fillTest(page, { name: "T".repeat(80), url: "https://sign-up-demo.lovable.app" });
  await page.getByLabel("Test name").pressSequentially("X");
  await expect(page.getByTestId("test-name-counter")).toHaveText("80 / 80");
  await selectPersonas(page, ["Quiet Leo"]);
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(row(page, "T".repeat(80))).toBeVisible();
});

test("SDD-AT-SET-19 checkpoints up to the limit, reordered, removed, order kept", async ({ page }) => {
  await page.goto("/tests/new");
  for (const text of ["A", "B", "C", "D", "E"]) {
    await page.getByRole("button", { name: "Add checkpoint" }).click();
    await page.getByTestId("checkpoint").last().getByRole("textbox").fill(text);
  }
  await expect(page.getByTestId("checkpoint-counter")).toHaveText("5 / 5");
  await expect(page.getByText("You have added 5 checkpoints, the limit for one test")).toBeVisible();
  await expect(page.getByRole("button", { name: "Add checkpoint" })).toHaveCount(0);
  for (let i = 5; i > 1; i--) await page.getByRole("button", { name: `Move checkpoint ${i} up` }).click();
  const texts = () => page.getByTestId("checkpoint").getByRole("textbox").evaluateAll((els) => els.map((e) => (e as HTMLInputElement).value));
  expect(await texts()).toEqual(["E", "A", "B", "C", "D"]);
  await page.getByRole("button", { name: "Remove checkpoint 3" }).click();
  expect(await texts()).toEqual(["E", "A", "C", "D"]);
  await expect(page.getByRole("button", { name: "Add checkpoint" })).toBeVisible();
  await fillTest(page, { name: "Checkpoint order", url: "https://myapp.com" });
  await selectPersonas(page, ["Quiet Leo"]);
  await page.getByRole("button", { name: "Save test" }).click();
  await row(page, "Checkpoint order").getByRole("link").click();
  await expect(page.getByTestId("checkpoint").first().getByRole("textbox")).toHaveValue("E");
  expect(await texts()).toEqual(["E", "A", "C", "D"]);
});

test("SDD-AT-SET-20 a viewport can be chosen and is saved", async ({ page }) => {
  await page.goto("/tests/new");
  await page.getByRole("radio", { name: "Tablet" }).click();
  await expect(page.getByRole("radio", { name: "Tablet" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("radio", { name: "Desktop" })).toHaveAttribute("aria-checked", "false");
  await fillTest(page, { name: "Tablet test", url: "https://myapp.com" });
  await selectPersonas(page, ["Quiet Leo"]);
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(row(page, "Tablet test")).toContainText("Tablet");
  await row(page, "Tablet test").getByRole("link").click();
  await expect(page.getByRole("radio", { name: "Tablet" })).toHaveAttribute("aria-checked", "true");
});

test("SDD-AT-SET-24 a saved test can be edited", async ({ page }) => {
  await page.goto("/tests");
  await page.getByRole("button", { name: "More actions for Sign-up flow" }).click();
  for (const action of ["Edit", "Duplicate", "Delete"]) await expect(page.getByRole("menuitem", { name: action })).toBeVisible();
  await page.getByRole("menuitem", { name: "Edit" }).click();
  await expect(page.getByLabel("Test name")).toHaveValue("Sign-up flow");
  await page.getByLabel("Goal").fill("Sign up and see dashboard");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByTestId("toast-success")).toContainText("Changes saved: Sign-up flow");
  await row(page, "Sign-up flow").getByRole("link").click();
  await expect(page.getByLabel("Goal")).toHaveValue("Sign up and see dashboard");
});

test("SDD-AT-SET-25 login credentials are entered, masked, changed and removed", async ({ page }) => {
  await page.goto("/tests");
  await menu(page, "Checkout as guest", "Edit");
  await page.getByLabel("Username").fill("tester");
  const password = page.getByLabel("Password");
  await password.fill("S3cret!pw");
  await expect(password).toHaveAttribute("type", "password");
  await expect(page.getByText("A saved password is never shown again.")).toBeVisible();
  await page.getByRole("button", { name: "Save changes" }).click();
  await row(page, "Checkout as guest").getByRole("link").click();
  await expect(page.getByLabel("Username")).toHaveValue("tester");
  await expect(page.getByTestId("masked-password")).toContainText("••••••••••");
  await expect(page.locator("body")).not.toContainText("S3cret!pw");
  await page.getByRole("button", { name: "Change", exact: true }).click();
  await page.getByLabel("Username").fill("tester2");
  await page.getByLabel("Password").fill("N3w!pw");
  await page.getByRole("button", { name: "Save changes" }).click();
  await row(page, "Checkout as guest").getByRole("link").click();
  await expect(page.getByLabel("Username")).toHaveValue("tester2");
  await page.getByRole("button", { name: "Remove", exact: true }).click();
  await page.getByRole("button", { name: "Save changes" }).click();
  await row(page, "Checkout as guest").getByRole("link").click();
  await expect(page.getByTestId("masked-password")).toHaveCount(0);
  await expect(page.getByLabel("Username")).toHaveValue("");
});

test("SDD-AT-SET-26 allowed domains are added and removed; invalid entries refused", async ({ page }) => {
  await page.goto("/tests");
  await menu(page, "Checkout as guest", "Edit");
  const domains = page.getByTestId("allowed-domains");
  await expect(domains).toContainText("myapp.com");
  await expect(domains).toContainText("always allowed");
  await expect(page.getByRole("button", { name: "Remove myapp.com" })).toHaveCount(0);
  await page.getByLabel("Add a domain").fill("auth.example.com");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(domains).toContainText("auth.example.com");
  await page.getByLabel("Add a domain").fill("https://auth.example.com/login");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByText("Enter only the host name, without https://, a port or a path")).toBeVisible();
  await page.getByRole("button", { name: "Remove auth.example.com" }).click();
  await expect(domains).not.toContainText("auth.example.com");
  await expect(domains).toContainText("myapp.com");
});

test("SDD-AT-SET-27 default values of the settings and the quota notes", async ({ page }) => {
  await page.goto("/tests");
  await menu(page, "Checkout as guest", "Edit");
  for (const name of ["Allow form submissions", "Extra coverage", "Record video"])
    await expect(page.getByRole("switch", { name })).not.toBeChecked();
  await expect(page.getByText("Payments and protected transactions are always blocked")).toBeVisible();
  await page.getByText("Extra coverage", { exact: true }).click();
  await expect(page.getByTestId("note-extra")).toHaveText("Each run of this test will use additional testing quota");
  await page.getByText("Record video", { exact: true }).click();
  await expect(page.getByTestId("note-video")).toContainText("1 additional credit");
  await page.getByRole("button", { name: "Save changes" }).click();
  await row(page, "Checkout as guest").getByRole("link").click();
  await expect(page.getByRole("switch", { name: "Extra coverage" })).toBeChecked();
  await expect(page.getByRole("switch", { name: "Record video" })).toBeChecked();
});

test("SDD-AT-SET-28 fixture files up to the limits, refused with the reason", async ({ page }) => {
  await page.goto("/tests");
  await menu(page, "Checkout as guest", "Edit");
  const input = page.getByTestId("fixture-input");
  const file = (name: string, size: number) => ({ name, mimeType: "application/octet-stream", buffer: Buffer.alloc(size, 1) });
  const MB = 1024 * 1024;
  await input.setInputFiles([file("form.pdf", MB), file("photo.png", 2 * MB)]);
  await expect(page.getByTestId("fixture-counter")).toHaveText("2 / 5");
  await expect(page.getByTestId("fixture-files")).toContainText("form.pdf");
  await input.setInputFiles([file("setup.exe", 1000), file("product-video.mp4", 11 * MB)]);
  await expect(page.getByTestId("fixture-reasons")).toContainText("setup.exe: executable files are not allowed");
  await expect(page.getByTestId("fixture-reasons")).toContainText("product-video.mp4: the file is larger than 10 MB");
  await expect(page.getByTestId("fixture-counter")).toHaveText("2 / 5");
  await input.setInputFiles([file("a.csv", 10), file("b.csv", 10), file("c.csv", 10)]);
  await expect(page.getByTestId("fixture-counter")).toHaveText("5 / 5");
  await expect(page.getByTestId("fixture-limit")).toBeVisible();
  await page.getByRole("button", { name: "Remove a.csv" }).click();
  await expect(page.getByTestId("fixture-counter")).toHaveText("4 / 5");
  void path;
});

test("SDD-AT-SET-29 a saved test is duplicated without its credentials", async ({ page }) => {
  await page.goto("/tests");
  await menu(page, "Sign-up flow", "Duplicate");
  await expect(page.getByTestId("toast-success")).toContainText("The login credentials were not copied");
  await row(page, "Sign-up flow (copy)").getByRole("link").click();
  await expect(page.getByLabel("Goal")).toHaveValue("Create an account with an email address and reach the dashboard.");
  await expect(page.getByTestId("selected-personas")).toContainText("Careful Ayşe");
  await expect(page.getByTestId("masked-password")).toHaveCount(0);
});

test("SDD-AT-SET-30 a saved test is deleted only after confirmation", async ({ page }) => {
  await page.goto("/tests");
  await menu(page, "Checkout as guest", "Delete");
  await expect(page.getByRole("dialog")).toContainText("“Checkout as guest”");
  await page.getByRole("dialog").getByRole("button", { name: "Cancel" }).click();
  await expect(row(page, "Checkout as guest")).toBeVisible();
  await menu(page, "Checkout as guest", "Delete");
  await page.getByRole("dialog").getByRole("button", { name: "Delete test" }).click();
  await expect(row(page, "Checkout as guest")).toHaveCount(0);
});
