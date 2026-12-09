import { expect, test } from "@playwright/test";
import { playDraft } from "./helpers";

test("nella partita veloce non c'è più il piano di battaglia: si combatte subito", async ({
  page,
}) => {
  await page.goto("/veloce");
  await expect(page.getByTestId("step")).toBeVisible();
  await playDraft(page);
  await expect(page.getByTestId("tactic-0-assalto")).toHaveCount(0);
  await expect(page.getByTestId("arena")).toBeVisible();
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.getByTestId("result")).toBeVisible();
});

test("una partita veloce si completa in meno di 3 minuti", async ({ page }) => {
  const t0 = Date.now();
  await page.goto("/");
  await page.getByTestId("home-altro").locator("summary").click();
  await page.getByRole("link", { name: /Partita veloce/ }).click();
  await expect(page.getByTestId("step")).toBeVisible();
  await expect(page.getByTestId("arena-banner")).toBeVisible();
  await playDraft(page, { reroll: true, swap: true });
  await expect(page.getByTestId("arena")).toBeVisible();
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.getByTestId("result")).toBeVisible();
  await expect(page.getByTestId("momenti")).toBeVisible();
  await expect(page.getByTestId("perche")).toBeVisible();
  await expect(page.getByTestId("arena-info")).toBeVisible();
  expect(Date.now() - t0).toBeLessThan(180_000);
});
