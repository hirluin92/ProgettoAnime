import { expect, test } from "@playwright/test";

test("la home si carica", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
});

test("«Come si gioca» spiega il Duello a basi con le regole del gioco", async ({ page }) => {
  await page.goto("/come-si-gioca");
  const guida = page.getByRole("main");
  await expect(guida).toContainText("Vinci se distruggi due basi del rivale");
  await expect(guida).toContainText("Le trappole coperte");
  await expect(guida).not.toContainText("sesto turno");
});
