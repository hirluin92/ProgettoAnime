import { expect, test } from "@playwright/test";

// Milestone 72: pagine «Quiz <anime>» per chi arriva dalle ricerche.
test("quiz per anime: dall'elenco alla pagina di One Piece, con il quiz dei suoi personaggi", async ({
  page,
}) => {
  await page.goto("/quiz");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Quiz anime");
  await page.getByTestId("quiz-link-one-piece").click();
  await expect(page).toHaveURL(/\/quiz\/one-piece$/);
  await expect(page).toHaveTitle(/Quiz One Piece: indovina il personaggio/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Quiz One Piece");
  await expect(page.getByTestId("quiz-personaggi")).toContainText("Zoro");
  // il gioco parte da solo, solo con i personaggi di One Piece
  await expect(page.getByTestId("zoom-immagine")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByTestId("zoom-nuovo")).toBeVisible();
  // gli altri quiz sono collegati
  await page.getByRole("link", { name: "Quiz Naruto" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Quiz Naruto");
  // la mappa del sito li elenca
  const mappa = await (await page.request.get("/sitemap.xml")).text();
  expect(mappa).toContain("/quiz/one-piece");
});
