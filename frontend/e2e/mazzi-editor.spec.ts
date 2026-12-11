import { expect, test } from "@playwright/test";

test.use({ reducedMotion: "reduce", viewport: { width: 390, height: 844 } });

test("editor dei mazzi a basi: filtri per anime, costo e nome, scheda della carta, barra sul telefono", async ({
  page,
}) => {
  test.setTimeout(90_000);
  await page.addInitScript(() => window.localStorage.setItem("cookie-consent", "rejected"));
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Bea");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-ciurma").click();
  await expect(page.getByTestId("basi-mio-0")).toBeChecked();
  await page.goto("/duello/basi/mazzi");
  await expect(page.getByTestId("basi-editor")).toBeVisible();
  await expect(page.getByTestId("editor-per-anime")).toContainText("One Piece 14");

  // filtro per anime: solo One Piece, tutte già nel mazzo
  const tutte = Number(
    (await page.getByTestId("editor-risultati").textContent())?.match(/\d+/)?.[0],
  );
  await page.getByTestId("editor-anime-one-piece").click();
  await expect(page.getByTestId("editor-risultati")).toHaveText("14 carte");
  await expect(page.locator("[data-testid^='editor-carta-']:not([data-scelta])")).toHaveCount(0);
  // più filtri insieme, poi la ricerca per nome
  await page.getByTestId("editor-costo-5").click();
  await expect(page.locator("[data-testid^='editor-carta-']")).not.toHaveCount(14);
  await page.getByTestId("editor-azzera").click();
  await expect(page.getByTestId("editor-risultati")).toHaveText(`${tutte} carte`);
  await page.getByTestId("editor-cerca").fill("luff");
  await expect(page.locator("[data-testid^='editor-carta-']")).toHaveCount(1);

  // la scheda: numeri, abilità, forme; da lì si toglie la carta dal mazzo
  await page.getByTestId("editor-info-monkey-d-luffy").click();
  const scheda = page.getByTestId("editor-scheda");
  await expect(scheda).toContainText("Monkey D. Luffy");
  await expect(scheda).toContainText("Passiva");
  // milestone 94: una sola forma, il Risveglio (la più forte), senza energia da pagare
  await expect(page.getByTestId("editor-scheda-forme")).toContainText("Il suo Risveglio");
  await expect(page.getByTestId("editor-scheda-forme")).toContainText("Gear 5");
  await expect(page.getByTestId("editor-scheda-forme")).not.toContainText("energia");
  await page.getByTestId("editor-scheda-metti").click();
  await expect(scheda).toHaveCount(0);
  await expect(page.getByTestId("editor-barra-conteggio")).toHaveText("13/14");

  // la barra in basso salva (13 carte non bastano: il server lo dice)
  await page.getByTestId("editor-barra-salva").click();
  await expect(page.getByTestId("editor-messaggio")).toContainText("14");
});
