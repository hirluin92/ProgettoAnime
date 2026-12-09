import { expect, test } from "@playwright/test";

test.use({ reducedMotion: "reduce" });

test("Duello: la pagina di scelta porta al draft e crea la stanza dell'asta", async ({ page }) => {
  await page.goto("/duello");
  await expect(page.getByTestId("scelta-basi")).toBeVisible();
  await expect(page.getByTestId("scelta-asta")).toBeVisible();
  await page.getByTestId("scelta-draft-gioca").click();
  await expect(page).toHaveURL(/\/duello\/draft$/);
  await expect(page.getByTestId("duello-regole")).toBeVisible({ timeout: 20_000 });

  await page.goto("/duello");
  await page.getByTestId("scelta-asta-nome").fill("Anna");
  await page.getByTestId("scelta-asta-crea").click();
  await expect(page).toHaveURL(/\/stanza\/[A-Z0-9]+$/);
});

test("Duello a basi: profilo, mazzo in regalo, editor e partita col proprio mazzo", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.goto("/duello");
  await page.getByTestId("scelta-basi-gioca").click();
  await expect(page).toHaveURL(/\/duello\/basi$/);
  // senza profilo: si scrive il nome
  await page.getByTestId("basi-nome").fill("Anna");
  await page.getByTestId("basi-crea-profilo").click();
  // senza mazzo: si sceglie quello in regalo
  await expect(page.getByTestId("basi-regalo")).toBeVisible();
  await page.getByTestId("basi-regalo-shinobi").click();
  await expect(page.getByTestId("basi-mio-0")).toBeChecked();
  await expect(page.getByTestId("basi-scelta-forme")).toBeVisible();
  // il regalo è uno solo: ricaricando restano i mazzi
  await page.reload();
  await expect(page.getByTestId("basi-mio-0")).toBeVisible();
  await expect(page.getByTestId("basi-regalo")).toHaveCount(0);

  // nell'editor si toglie una carta: 13 non bastano
  await page.getByTestId("basi-modifica-mazzi").click();
  await expect(page.getByTestId("basi-editor")).toBeVisible();
  await expect(page.getByTestId("editor-conteggio")).toContainText("14 di 14");
  await page.getByTestId("editor-slot-0").click();
  await expect(page.getByTestId("editor-conteggio")).toContainText("13 di 14");
  await page.getByTestId("editor-salva").click();
  await expect(page.getByTestId("editor-messaggio")).toContainText("14");
  // si aggiunge un'altra carta posseduta (quelle iniziali del profilo) e si salva
  const fuori = page.locator("[data-testid^='editor-carta-']:not([data-scelta])");
  await fuori.first().click();
  await expect(page.getByTestId("editor-conteggio")).toContainText("14 di 14");
  await page.getByTestId("editor-nome").fill("Il mio");
  await page.getByTestId("editor-salva").click();
  await expect(page.getByTestId("editor-messaggio")).toContainText("Mazzi salvati");
  await page.getByTestId("editor-gioca").click();

  await expect(page.getByTestId("basi-mio-0")).toBeChecked();
  await expect(page.getByTestId("basi-mio-0").locator("xpath=..")).toContainText("Il mio");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
});
