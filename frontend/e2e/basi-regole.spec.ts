import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

// Milestone 90: le regole nuove di prova del Duello a basi, accanto alle classiche.
test.use({ reducedMotion: "reduce" });

/** Conferma il turno; se compare l'avviso «senza azioni», conferma comunque. */
async function confermaTurno(page: Page) {
  await page.getByTestId("basi-conferma").click();
  const avviso = page.getByTestId("basi-avviso-conferma");
  if (await avviso.isVisible().catch(() => false)) await avviso.click();
}

/** Schiera la prima carta della mano che si può pagare in un posto libero; true se ci riesce. */
async function schieraUna(page: Page): Promise<boolean> {
  const mano = page.locator("[data-testid^='basi-mano-']");
  const energia = page.getByTestId("basi-energia");
  for (let k = 0; k < (await mano.count()); k++) {
    const prima = await energia.textContent();
    await mano.nth(k).click();
    const liberi = page.locator("[data-testid^='basi-posto-0-'][aria-label='Posto libero']");
    if ((await liberi.count()) === 0) return false;
    await liberi.first().click();
    if ((await energia.textContent()) !== prima) return true;
  }
  return false;
}

test("Duello a basi con le regole nuove: 9 turni, mossa gratis una volta, scelta ricordata", async ({
  page,
}) => {
  test.setTimeout(150_000);
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Prova");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-saiyan").click();
  await expect(page.getByTestId("basi-inizia")).toBeEnabled();

  // le classiche sono il predefinito; scelte le nuove cambiano le regole scritte e le forme
  await expect(page.getByTestId("regole-basi-no")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("basi-regole")).toContainText("Energia: 3 al primo turno");
  await expect(page.getByTestId("basi-scelta-forme")).toContainText("⚡");
  await page.getByTestId("regole-basi-si").click();
  await expect(page.getByTestId("basi-regole")).toContainText("Energia a crescendo");
  await expect(page.getByTestId("basi-scelta-forme")).toContainText("senza pagare energia");
  await expect(page.getByTestId("basi-scelta-forme")).not.toContainText("⚡");

  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 9");
  await expect(page.getByTestId("basi-regole-nuove")).toBeVisible();
  await expect(page.getByTestId("basi-guida")).toContainText("2 ora, poi una in più");
  await expect(page.getByTestId("basi-energia")).toContainText(/Energia [23]\b/);

  // finché non c'è una mia carta in campo si schiera (l'energia cresce: entro tre turni si può)
  const mie = page.locator("[data-testid^='basi-posto-0-'][data-carta]");
  for (let t = 1; t <= 3 && (await mie.count()) === 0; t++) {
    await schieraUna(page);
    await confermaTurno(page);
    await expect(page.getByTestId("basi-turno")).toContainText(`Turno ${t + 1} di 9`);
  }
  // la mossa è gratis e si usa una volta (se la carta è ancora in piedi)
  if ((await mie.count()) > 0) {
    await mie.first().click();
    await expect(page.getByTestId("basi-mossa-costo")).toHaveText(/Gratis · 1 volta|Già usata/);
    await page.getByRole("button", { name: "Annulla" }).click();
  }

  // si arriva in fondo entro il nono turno
  for (let k = 0; k < 9; k++) {
    const pronto = page.getByTestId("basi-conferma").and(page.locator(":enabled"));
    await expect(pronto.or(page.getByTestId("basi-esito"))).toBeVisible({ timeout: 20_000 });
    if (await page.getByTestId("basi-esito").isVisible()) break;
    await expect(page.getByTestId("basi-turno")).toContainText("di 9");
    await schieraUna(page);
    await confermaTurno(page);
  }
  await expect(page.getByTestId("basi-esito")).toBeVisible({ timeout: 20_000 });

  // la scelta delle regole resta per la partita dopo
  await page.getByTestId("basi-rigioca").click();
  await expect(page.getByTestId("regole-basi-si")).toHaveAttribute("aria-pressed", "true");
  await page.getByTestId("regole-basi-no").click();
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 12");
  await expect(page.getByTestId("basi-regole-nuove")).toHaveCount(0);
});

test("Duello a basi fra amici: chi ospita sceglie le regole nuove, valgono per tutti e due", async ({
  browser,
}) => {
  test.setTimeout(120_000);
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto("/con-gli-amici");
  await page.getByLabel("Il tuo nome").fill("Anna");
  await page.getByTestId("crea-prova").click();
  await expect(page.getByTestId("room-code")).toBeVisible();
  const code = (await page.getByTestId("room-code").textContent())!.trim();
  const guest = await joinRoom(browser, code, "Bruno");

  await page.getByTestId("basi-si").click();
  await expect(guest.page.getByTestId("regole-basi-stato")).toContainText("Regole classiche");
  await expect(guest.page.getByTestId("regole-basi-si")).toHaveCount(0); // sceglie chi ospita
  await page.getByTestId("regole-basi-si").click();
  await expect(guest.page.getByTestId("regole-basi-stato")).toContainText("Regole nuove");
  await expect(guest.page.getByTestId("basi-regole")).toContainText("Energia a crescendo");

  await page.getByTestId("avvia").click();
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("basi-gioco")).toBeVisible();
    await expect(p.getByTestId("basi-turno")).toContainText("Turno 1 di 9");
    await expect(p.getByTestId("basi-regole-nuove")).toBeVisible();
  }
});
