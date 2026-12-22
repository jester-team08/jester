// SDD-ST-SET-01 end-to-end scenario and SDD-ST-CON-01 Turkish interface
import { expect, test } from "@playwright/test";

import { API_URL, card, fillTest, menu, resetDemo, row, selectPersonas } from "./helpers";

test.beforeEach(async ({ page }) => resetDemo(page));

test("SDD-ST-SET-01 build, generate, create, configure, duplicate, check, delete", async ({ page }) => {
  await page.goto("/personas/new");
  await page.getByLabel("Persona name").fill("E2E Emre");
  await page.getByLabel("Age", { exact: true }).fill("28");
  await page.getByLabel("Gender").selectOption("male");
  await page.getByLabel("Country").selectOption("TR");
  await page.getByLabel("Occupation").fill("Developer");
  await page.getByLabel("Usual device").selectOption("laptop");
  await page.getByText("Tech-native", { exact: true }).click();
  await page.getByRole("button", { name: "Save persona" }).click();
  await expect(card(page, "E2E Emre")).toBeVisible();
  await page.reload();
  await expect(card(page, "E2E Emre")).toBeVisible();

  await page.goto("/tests/new");
  await fillTest(page, { name: "E2E flow", url: `${process.env.E2E_TS_URL ?? "http://localhost:4000"}/ok` });
  await selectPersonas(page, ["E2E Emre"]);
  await page.getByRole("button", { name: "Generate random personas" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Number of personas").fill("2");
  await dialog.getByRole("button", { name: "Generate", exact: true }).click();
  await dialog.getByRole("button", { name: "Add to test" }).click();
  await expect(page.getByTestId("persona-counter")).toHaveText("3 / 10 selected");
  await page.getByRole("button", { name: /Advanced settings/ }).click();
  await page.getByLabel("Username").fill("e2e");
  await page.getByLabel("Password").fill("E2e!secret");
  await page.getByLabel("Add a domain").fill("auth.example.com");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await page.getByTestId("fixture-input").setInputFiles({ name: "cv.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4") });
  await page.getByRole("button", { name: "Save test" }).click();
  await expect(page.getByTestId("toast-success").first()).toContainText("Test saved: E2E flow");

  await page.reload();
  await row(page, "E2E flow").getByRole("link").click();
  await expect(page.getByLabel("Username")).toHaveValue("e2e");
  await expect(page.getByTestId("allowed-domains")).toContainText("auth.example.com");
  await expect(page.getByTestId("fixture-files")).toContainText("cv.pdf");
  await page.getByRole("navigation").getByRole("link", { name: "Tests" }).click();

  await menu(page, "E2E flow", "Duplicate");
  await expect(row(page, "E2E flow (copy)")).toBeVisible();
  await row(page, "E2E flow").getByRole("button", { name: "Start test" }).click();
  await expect(page.getByTestId("start-title")).toHaveText("The target URL check passed");
  await page.getByRole("dialog").getByRole("button", { name: "Close" }).click();

  await page.goto("/personas");
  await menu(page, "E2E Emre", "Delete");
  await expect(page.getByRole("dialog").getByTestId("using-tests")).toContainText("E2E flow");
  await page.getByRole("dialog").getByRole("button", { name: "Delete persona" }).click();
  await page.goto("/tests");
  await menu(page, "E2E flow", "Delete");
  await page.getByRole("dialog").getByRole("button", { name: "Delete test" }).click();
  await expect(row(page, "E2E flow")).toHaveCount(0);
  const health = await page.request.get(`${API_URL}/health`);
  expect(health.ok()).toBeTruthy();
});

test("SDD-ST-CON-01 English by default; Turkish after the switch", async ({ page }) => {
  await page.goto("/tests");
  await expect(page.getByRole("heading", { name: "Tests" })).toBeVisible();
  await page.getByRole("button", { name: "Türkçe" }).click();
  await expect(page.getByRole("heading", { name: "Testler" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Yeni test" })).toBeVisible();
  await page.getByRole("navigation").getByRole("link", { name: "Personalar" }).click();
  await expect(page.getByRole("tab", { name: "Personalarım" })).toBeVisible();
  await expect(card(page, "Careful Ayşe")).toContainText("Kullandığı cihaz: Dizüstü bilgisayar");
  await page.goto("/tests/new");
  await expect(page.getByRole("heading", { name: "Test oluştur" })).toBeVisible();
  await page.getByRole("button", { name: "Testi kaydet" }).click();
  await expect(page.getByText("http:// veya https:// ile başlayan tam bir URL girin")).toBeVisible();
});

test("The left menu background reaches the bottom of a long page", async ({ page }) => {
  await page.goto("/tests");
  await page.getByRole("button", { name: "More actions for Sign-up flow", exact: true }).click();
  await page.getByRole("menuitem", { name: "Edit" }).click();
  await expect(page.getByLabel("Goal")).toBeVisible();
  const pageHeight = await page.evaluate(() => document.documentElement.scrollHeight);
  expect(pageHeight).toBeGreaterThan(720); // Edit test is longer than the window
  const aside = await page.locator("aside").boundingBox();
  expect(aside?.height ?? 0).toBeGreaterThanOrEqual(pageHeight - 1);
  await page.mouse.wheel(0, pageHeight);
  await expect(page.getByRole("navigation").getByRole("link", { name: "Tests" })).toBeInViewport();
});
