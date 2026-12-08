import { expect, test } from "@playwright/test";

// Milestone 72: «Quiz anime» (tutti gli anime o una serie) e «Quiz One Piece», per le ricerche.
test("quiz anime: tutti gli anime, poi una serie sola, poi la pagina di One Piece", async ({
  page,
}) => {
  await page.goto("/quiz");
  await expect(page).toHaveTitle(/Quiz anime: indovina il personaggio/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Quiz anime");
  await expect(page.getByTestId("zoom-immagine")).toBeVisible({ timeout: 20_000 });
  // si sceglie una serie: il quiz riparte solo con i suoi personaggi
  const richiesta = page.waitForRequest((r) => r.url().includes("/zoom/personaggio/nuovo"));
  await page.getByTestId("quiz-serie").selectOption("20");
  expect((await richiesta).postDataJSON().serie).toBe(20);
  await expect(page.getByTestId("zoom-immagine")).toBeVisible();

  await page.getByRole("link", { name: "Quiz One Piece →" }).click();
  await expect(page).toHaveTitle(/Quiz One Piece: indovina il personaggio/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Quiz One Piece");
  await expect(page.getByTestId("quiz-personaggi")).toContainText("Zoro");
  await expect(page.getByTestId("zoom-immagine")).toBeVisible({ timeout: 20_000 });

  const mappa = await (await page.request.get("/sitemap.xml")).text();
  expect(mappa).toContain("/quiz/one-piece");
  expect(mappa).not.toContain("/quiz/naruto");
});
