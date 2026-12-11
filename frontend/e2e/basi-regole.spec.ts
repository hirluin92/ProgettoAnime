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
  // milestone 92: le piste hanno le regole del primo Duello e un ruolo favorito ciascuna
  for (const k of [0, 1, 2]) {
    await expect(page.getByTestId(`basi-targa-${k}`)).toContainText(
      /Torneo|Lava|Luna rossa|Fonte|Palestra/,
    );
    await expect(page.getByTestId(`basi-favorito-${k}`)).toContainText(
      /(Attaccante|Difensore|Equilibrato|Veloce|Sostegno) \+1 Att/,
    );
  }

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
  // con le classiche le piste restano quelle di sempre, senza ruolo favorito
  await expect(page.getByTestId("basi-targa-0")).toBeVisible();
  await expect(page.getByTestId("basi-favorito-0")).toHaveCount(0);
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

test.describe("base semplice", () => {
  // qui serve il movimento: il conto del colpo si vede mentre il turno si rigioca
  test.use({ reducedMotion: "no-preference" });

  test("Duello a basi con le regole nuove: ruoli con i loro numeri e il conto del colpo", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    await page.goto("/duello/basi");
    await page.getByTestId("basi-nome").fill("Prova");
    await page.getByTestId("basi-crea-profilo").click();
    await page.getByTestId("basi-regalo-ciurma").click();
    await page.getByTestId("regole-basi-si").click();
    await expect(page.getByTestId("basi-regole")).toContainText("Cinque ruoli");
    // regole nuove: ogni campione ha solo la trasformazione più forte, con i numeri che si giocano
    const forme = page.getByTestId("basi-scelta-forme");
    await expect(forme).toContainText("Gear 5");
    await expect(forme).toContainText("Att 8 · Dif 1 · Vita 14");
    await expect(forme).toContainText("Re degli Inferi");
    await expect(forme).not.toContainText("Gear 4");
    await expect(forme).not.toContainText("Asura");
    await page.getByTestId("basi-inizia").click();
    await expect(page.getByTestId("basi-gioco")).toBeVisible();
    await page.getByTestId("basi-menu").click();
    await page.getByTestId("basi-vista").click(); // plancia piatta: niente WebGL nei test

    // finché il conto non si è visto si schiera più che si può e si conferma
    const conto = page.getByTestId("basi-conto");
    let visto = false;
    for (let k = 0; k < 9 && !visto; k++) {
      const pronto = page.getByTestId("basi-conferma").and(page.locator(":enabled"));
      await expect(pronto.or(page.getByTestId("basi-esito"))).toBeVisible({ timeout: 30_000 });
      if (await page.getByTestId("basi-esito").isVisible()) break;
      for (let n = 0; n < 4 && (await schieraUna(page)); n++);
      await confermaTurno(page);
      // il turno si rigioca colpo per colpo: appena un colpo va su una carta, compare il conto
      visto = await conto
        .waitFor({ state: "visible", timeout: 12_000 })
        .then(() => true)
        .catch(() => false);
    }
    expect(visto).toBe(true);
    await expect(conto).toHaveText(/^\d+ − \d+(: almeno 1| = \d+)$/);
    await page.getByTestId("basi-salta").click();

    // il racconto dice lo stesso conto, e la scheda di una carta dice il ruolo con i nomi nuovi
    await page.getByTestId("basi-apri-racconto").click();
    await expect(page.getByTestId("basi-racconto")).toContainText(/colpisce .+: \d+ − \d+/);
    await page.getByTestId("basi-chiudi-pannello").click();
  });
});

// Milestone 93: trappole coperte e fusione. Il seme è fisso: Goten e Trunks sono in mano dal
// primo turno e arrivano vivi al quarto, quando si possono fondere.
test("Duello a basi con le regole nuove: trappole coperte e fusione di tre turni", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.route("**/api/basi/start", async (route) => {
    const dati = route.request().postDataJSON();
    await route.continue({ postData: JSON.stringify({ ...dati, seed: 3 }) });
  });
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Fusione");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-saiyan").click();
  await page.getByTestId("regole-basi-si").click();
  await expect(page.getByTestId("basi-regole")).toContainText("Trappole coperte");
  await expect(page.getByTestId("basi-regole")).toContainText("Goten e Trunks diventano Gotenks");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 9");

  const avanti = async (turno: number) => {
    await confermaTurno(page);
    await expect(page.getByTestId("basi-turno")).toContainText(`Turno ${turno + 1} di 9`);
    await expect(page.getByTestId("basi-conferma").and(page.locator(":enabled"))).toBeVisible({
      timeout: 20_000,
    });
  };
  const schiera = async (nome: string, corsia: number, posto: number) => {
    await page
      .locator(`[data-testid^='basi-mano-'][aria-label^='${nome},']`)
      .first()
      .click({ position: { x: 40, y: 24 }, force: true });
    await page.getByTestId(`basi-posto-0-${corsia}-${posto}`).click();
  };

  // turno 1: due trappole coperte; costano energia, una per tipo e una per pista
  await page.getByTestId("basi-apri-trappole").click();
  const energia = page.getByTestId("basi-energia");
  await expect(energia).toContainText("Energia 2");
  await page.getByTestId("basi-trappola-finta-0").click();
  await expect(page.getByTestId("basi-trappola-imboscata-0")).toBeDisabled(); // pista occupata
  await page.getByTestId("basi-trappola-sostituzione-2").click();
  await expect(energia).toContainText("Energia 1");
  await expect(page.getByTestId("basi-trappola-imboscata-1")).toBeDisabled(); // costa 2
  await expect(page.getByTestId("basi-trappola-togli-finta")).toBeVisible();
  await page.getByTestId("basi-pannello-trappole").getByRole("button", { name: "Chiudi" }).click();
  await expect(page.getByTestId("basi-trappola-mia-0")).toContainText("Finta");
  await avanti(1);
  // dal turno dopo sono in campo, e non si piazzano una seconda volta
  await expect(page.getByTestId("basi-trappola-mia-2")).toHaveText("Sostituzione");
  await page.getByTestId("basi-apri-trappole").click();
  await expect(page.getByTestId("basi-trappola-finta")).toContainText("Già piazzata");
  await page.getByTestId("basi-pannello-trappole").getByRole("button", { name: "Chiudi" }).click();

  // Goten e Trunks nella stessa pista: dal turno dopo la fusione è pronta
  await schiera("Goten", 2, 0);
  await avanti(2);
  await schiera("Trunks", 2, 1);
  await avanti(3);
  await expect(page.locator("[data-testid^='basi-fusione-'][data-pronta]")).toHaveCount(2);
  await page.locator("[data-testid^='basi-posto-0-2-'][aria-label^='Goten,']").click();
  await expect(page.getByTestId("basi-ordine-fondi")).toContainText("Gotenks");
  await expect(page.getByTestId("basi-ordine-fondi")).toContainText("3 turni");
  await page.getByTestId("basi-ordine-fondi").click();
  await expect(page.locator("[data-testid='basi-etichetta']")).toHaveCount(2); // tutte e due
  await avanti(4);

  // una carta sola al posto delle due, con i turni che le restano; il racconto lo dice
  await expect(
    page.locator("[data-testid^='basi-posto-0-2-'][aria-label^='Gotenks,']"),
  ).toHaveCount(1);
  await expect(page.locator("[data-testid^='basi-posto-0-2-'][aria-label^='Trunks,']")).toHaveCount(
    0,
  );
  await expect(page.locator("[data-testid^='basi-fusa-']")).toContainText("2");
  await page.getByTestId("basi-apri-racconto").click();
  await expect(page.getByTestId("basi-gioco")).toContainText("nasce Gotenks");
});
