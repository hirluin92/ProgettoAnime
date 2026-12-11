import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

// Le regole del gioco (le «nuove» della milestone 90, di tutti dalla 94) e le classiche accanto.
test.use({ reducedMotion: "reduce" });
/** una partita in cui le carte si scontrano presto: serve alla prova del conto del colpo */
const SEME_CONTO = 7;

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

test("Duello a basi con le regole del gioco: 9 turni, mossa gratis una volta, scelta ricordata", async ({
  page,
}) => {
  test.setTimeout(150_000);
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Prova");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-saiyan").click();
  await expect(page.getByTestId("basi-inizia")).toBeEnabled();

  // milestone 94: le regole del gioco sono già scelte; con le classiche cambiano regole e forme
  await expect(page.getByTestId("regole-basi-si")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("regole-basi-si")).toContainText("Regole del gioco");
  await page.getByTestId("regole-basi-no").click();
  await expect(page.getByTestId("basi-regole")).toContainText("Energia: 3 al primo turno");
  await expect(page.getByTestId("basi-scelta-forme")).toContainText("⚡");
  await page.getByTestId("regole-basi-si").click();
  await expect(page.getByTestId("basi-regole")).toContainText("Energia a crescendo");
  await expect(page.getByTestId("basi-scelta-forme")).toContainText("senza pagare energia");
  await expect(page.getByTestId("basi-scelta-forme")).not.toContainText("⚡");

  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 9");
  await expect(page.getByTestId("basi-regole-classiche")).toHaveCount(0);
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
    // milestone 95: la ritirata rende metà del costo, chi difende può parare tutto
    await expect(page.getByTestId("basi-ordine-ritirata")).toHaveAttribute(
      "title",
      /ti rende metà del suo costo in energia/,
    );
    await expect(page.getByTestId("basi-ordine-difendi")).toHaveAttribute(
      "title",
      /lo para tutto: nessun danno|Nessun alleato in questa pista/, // da sola non ha chi difendere
    );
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
  await expect(page.getByTestId("basi-regole-classiche")).toBeVisible();
  // con le classiche le piste restano quelle di sempre, senza ruolo favorito
  await expect(page.getByTestId("basi-targa-0")).toBeVisible();
  await expect(page.getByTestId("basi-favorito-0")).toHaveCount(0);
});

test("Duello a basi fra amici: chi ospita sceglie le regole, valgono per tutti e due", async ({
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
  await expect(guest.page.getByTestId("regole-basi-stato")).toContainText("Regole del gioco");
  await expect(guest.page.getByTestId("regole-basi-no")).toHaveCount(0); // sceglie chi ospita
  await page.getByTestId("regole-basi-no").click();
  await expect(guest.page.getByTestId("regole-basi-stato")).toContainText("Regole classiche");
  await expect(guest.page.getByTestId("basi-regole")).toContainText("Energia: 3 al primo turno");
  await page.getByTestId("regole-basi-si").click();
  await expect(guest.page.getByTestId("regole-basi-stato")).toContainText("Regole del gioco");
  await expect(guest.page.getByTestId("basi-regole")).toContainText("Energia a crescendo");

  await page.getByTestId("avvia").click();
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("basi-gioco")).toBeVisible();
    await expect(p.getByTestId("basi-turno")).toContainText("Turno 1 di 9");
    await expect(p.getByTestId("basi-regole-classiche")).toHaveCount(0);
  }
});

test.describe("base semplice", () => {
  // qui serve il movimento: il conto del colpo si vede mentre il turno si rigioca
  test.use({ reducedMotion: "no-preference" });

  test("Duello a basi con le regole nuove: ruoli con i loro numeri e il conto del colpo", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    // seme fisso: a caso, una volta su otto la CPU attaccava solo la pista vuota e vinceva al
    // turno 4 senza che una carta ne colpisse un'altra (niente conto da vedere)
    await page.route("**/api/basi/start", async (route) => {
      const dati = route.request().postDataJSON();
      await route.continue({ postData: JSON.stringify({ ...dati, seed: SEME_CONTO }) });
    });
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
    await expect(conto).toHaveText(/^\d+ − \d+(: almeno 1|: parato| = \d+)$/);
    await page.getByTestId("basi-salta").click();

    // il racconto dice lo stesso conto, e la scheda di una carta dice il ruolo con i nomi nuovi
    await page.getByTestId("basi-apri-racconto").click();
    await expect(page.getByTestId("basi-racconto")).toContainText(/colpisce .+: \d+ − \d+/);
    await page.getByTestId("basi-chiudi-pannello").click();
  });
});

// Milestone 93: trappole coperte (la fusione, provata, è stata tolta su richiesta dell'utente).
test("Duello a basi con le regole nuove: trappole coperte", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Trappole");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-saiyan").click();
  await page.getByTestId("regole-basi-si").click();
  await expect(page.getByTestId("basi-regole")).toContainText("Trappole coperte");
  await expect(page.getByTestId("basi-regole")).not.toContainText("Fusione");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 9");
  const chiudi = () =>
    page.getByTestId("basi-pannello-trappole").getByRole("button", { name: "Chiudi" }).click();

  // turno 1: due trappole coperte; costano energia, una per tipo e una per pista
  await page.getByTestId("basi-apri-trappole").click();
  const energia = page.getByTestId("basi-energia");
  await expect(energia).toContainText("Energia 2");
  await page.getByTestId("basi-trappola-finta-0").click();
  await expect(page.getByTestId("basi-trappola-imboscata-0")).toBeDisabled(); // pista occupata
  await page.getByTestId("basi-trappola-sostituzione-2").click();
  await expect(energia).toContainText("Energia 1");
  await expect(page.getByTestId("basi-trappola-imboscata-1")).toBeDisabled(); // costa 2
  // una trappola messa si può togliere prima di confermare
  await page.getByTestId("basi-trappola-togli-sostituzione").click();
  await expect(energia).toContainText("Energia 2");
  await page.getByTestId("basi-trappola-sostituzione-2").click();
  await chiudi();
  await expect(page.getByTestId("basi-trappola-mia-0")).toContainText("Finta");
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 9");

  // dal turno dopo sono in campo, e non si piazzano una seconda volta
  await expect(page.getByTestId("basi-trappola-mia-2")).toHaveText("Sostituzione");
  await page.getByTestId("basi-apri-trappole").click();
  await expect(page.getByTestId("basi-trappola-finta")).toContainText("Già piazzata");
  await chiudi();
  // nessun segno e nessun ordine di fusione
  await expect(page.locator("[data-testid^='basi-fusione-']")).toHaveCount(0);
});
