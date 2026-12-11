import { expect, test } from "@playwright/test";
import { finisciPartitaBasi } from "./helpers";

test.use({ reducedMotion: "reduce" });

test("la Scala a basi: col proprio mazzo, primo gradino, poi potenziamento o fine corsa", async ({
  page,
}) => {
  test.setTimeout(150_000);
  await page.goto("/scala");
  await page.getByTestId("basi-nome").fill("Scalatore");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-cacciatori").click();
  await expect(page.getByTestId("basi-inizia")).toContainText("Inizia la scalata");
  await page.getByTestId("basi-inizia").click();

  await expect(page.getByTestId("scala-hub")).toBeVisible();
  await expect(page.getByTestId("scala-gradino")).toContainText("Gradino 1 di 12");
  // milestone 94: i primi rivali sono più deboli, e si gioca con le regole del gioco (9 turni)
  await expect(page.getByTestId("scala-hub")).toContainText("Le sue carte: −1 Vita");
  await page.getByTestId("scala-combatti").click();
  await expect(page.getByTestId("basi-turno")).toContainText("di 9");
  await expect(page.getByTestId("basi-apri-trappole")).toBeVisible();
  await finisciPartitaBasi(page);
  await expect(page.getByTestId("scala-esito")).toBeVisible();

  // vinto: si sceglie un potenziamento e si arriva al gradino 2; perso: la corsa finisce
  const offerta = page.getByTestId("scala-offerta-0");
  if (await offerta.isVisible()) {
    await offerta.click();
    await expect(page.getByTestId("scala-gradino")).toContainText("Gradino 2 di 12");
    await expect(page.getByTestId("scala-potenziate")).toBeVisible();
  } else {
    await expect(page.getByTestId("scala-esito")).toContainText("La corsa è finita");
    await page.getByTestId("scala-nuova").click();
    await expect(page.getByTestId("basi-inizia")).toBeVisible();
  }
});
