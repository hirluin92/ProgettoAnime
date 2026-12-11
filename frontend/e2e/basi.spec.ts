import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

// senza scheda video (CI) le onde animate rubano tutto il processore: si chiede meno movimento,
// e l'arena si disegna solo quando cambia qualcosa
test.use({ reducedMotion: "reduce" });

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

/** Conferma il turno; se compare l'avviso «senza azioni», conferma comunque. */
async function confermaTurno(page: Page) {
  await page.getByTestId("basi-conferma").click();
  const avviso = page.getByTestId("basi-avviso-conferma");
  if (await avviso.isVisible().catch(() => false)) await avviso.click();
}

/** Un turno: schiera una carta se può, dà un ordine se può, conferma. */
async function giocaTurno(page: Page, ordine: string | null) {
  const pronto = page.getByTestId("basi-conferma").and(page.locator(":enabled"));
  await expect(pronto.or(page.getByTestId("basi-esito"))).toBeVisible({ timeout: 20_000 });
  if (await page.getByTestId("basi-esito").isVisible()) return;
  await schieraUna(page);
  if (ordine) {
    const mie = page.locator("[data-testid^='basi-posto-0-'][data-carta]");
    if ((await mie.count()) > 0) {
      await mie.first().click();
      const bottone = page.getByTestId(`basi-ordine-${ordine}`);
      if (await bottone.isVisible()) {
        if (await bottone.isEnabled()) await bottone.click();
        else await page.getByRole("button", { name: "Annulla" }).click();
      }
    }
  }
  await confermaTurno(page);
}

/** Entra nel Duello a basi con un profilo nuovo e il mazzo pronto avuto in regalo. Queste prove
 * giocano con le regole classiche, che restano dietro l'interruttore (milestone 94): le regole
 * del gioco hanno le loro prove in `basi-regole.spec.ts`. */
async function entraBasi(page: Page, mazzo = "ciurma") {
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Prova");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId(`basi-regalo-${mazzo}`).click();
  await page.getByTestId("regole-basi-no").click();
  await expect(page.getByTestId("basi-inizia")).toBeEnabled();
}

/** Fissa il seme della partita contro la CPU, così i poteri di corsia sono noti. */
async function conSeme(page: Page, seed: number) {
  await page.route("**/api/basi/start", (route) =>
    route.continue({ postData: JSON.stringify({ ...route.request().postDataJSON(), seed }) }),
  );
}

test("Duello a basi contro la CPU: schierare, dare ordini, arrivare alla fine", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await conSeme(page, 3); // in mano c'è una carta da 2 già al primo turno
  await entraBasi(page, "ciurma");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 12");
  await expect(page.getByTestId("basi-energia")).toContainText(/Energia [23]\b/);

  // primo turno: una carta in campo, il piano si vede prima di confermare
  await page.locator("[data-testid^='basi-mano-']").first().click();
  await expect(page.getByTestId("basi-istruzione")).toContainText("Tocca un tuo posto libero");
  await page.locator("[data-testid^='basi-mano-']").first().click(); // la ritocchi: si deseleziona
  expect(await schieraUna(page)).toBe(true);
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
  await page.getByTestId("basi-apri-racconto").click();
  await expect(page.getByTestId("basi-racconto")).toContainText("schiera");
  await page.getByTestId("basi-chiudi-pannello").click();

  // secondo turno: un ordine (ritirata) compare come etichetta sulla carta
  const mia = page.locator("[data-testid^='basi-posto-0-'][data-carta]").first();
  await mia.click();
  await expect(page.getByTestId("basi-menu-ordini")).toBeVisible();
  await page.getByTestId("basi-ordine-ritirata").click();
  await expect(page.getByTestId("basi-etichetta")).toContainText("Ritirata");
  await expect(page.getByTestId("basi-ordini")).toContainText("Ordini: 1 di 2");
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 3 di 12");

  for (let k = 0; k < 12; k++) await giocaTurno(page, k % 2 ? "attacca" : null);
  await expect(page.getByTestId("basi-esito")).toBeVisible({ timeout: 20_000 });
  await page.getByTestId("basi-rigioca").click();
  await expect(page.getByTestId("basi-inizia")).toBeVisible();
});

test("Duello a basi fra amici: scelta in lobby, piani segreti, turno risolto per tutti e due", async ({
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
  await page.getByTestId("regole-basi-no").click(); // questa prova gioca con le classiche
  await expect(guest.page.getByTestId("basi-mazzo-lobby")).toBeVisible();
  await guest.page.getByTestId("basi-mazzo-lobby").selectOption("saiyan");
  await expect(page.getByTestId("basi-mazzo-di-1")).toContainText("Bruno: Saiyan");

  await page.getByTestId("avvia").click();
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("basi-gioco")).toBeVisible();
    await expect(p.getByTestId("basi-tempo")).toBeVisible();
  }
  await expect(guest.page.getByTestId("basi-mazzi")).toContainText("Saiyan");

  // l'anteprima arriva anche nelle stanze: schierata una carta, la base di fronte mostra il danno
  // (se in mano non c'è una carta che si può pagare al primo turno, non c'è niente da prevedere)
  if (await schieraUna(page))
    await expect(page.getByTestId("basi-base-prevista").first()).toContainText(/−\d/);
  await confermaTurno(page);
  await expect(page.getByTestId("basi-inviato")).toBeVisible();
  await giocaTurno(guest.page, null);
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
    await expect(p.getByTestId("basi-energia")).toBeVisible();
  }
});

test("Duello a basi: si gioca sull'arena 3D, la plancia piatta resta come alternativa", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await conSeme(page, 9); // vulcano, fortezza, sorgente: i poteri seguono il disegno dell'arena
  await entraBasi(page);
  // l'arena «Santuario della marea» è disegnata dal codice: nessun modello da scaricare
  const modelli: string[] = [];
  page.on("request", (r) => r.url().includes("/modelli/") && modelli.push(r.url()));
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-plancia-3d")).toBeVisible();
  await expect(page.getByTestId("arene-3d").locator("canvas")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("basi-base-0-1")).toContainText(/\d+\/20/); // fortezza: +6
  // la targa della pista dice anche cosa fa il potere, senza aprire pannelli
  await expect(page.getByTestId("basi-targa-0")).toContainText("Vulcano");
  await expect(page.getByTestId("basi-targa-0")).toContainText("perde 1 Vita");
  await page.getByTestId("basi-guida-salta").click();
  await expect(page.getByTestId("basi-guida")).toHaveCount(0);
  expect(modelli).toEqual([]);
  await expect(page.getByTestId("segno-3d-potere-1")).toBeVisible();

  // con «meno movimento» le onde partono ferme; il tasto le accende e le rispegne
  const onde = page.getByTestId("arena-effetti");
  await expect(onde).toHaveAttribute("aria-pressed", "false");
  await onde.click();
  await expect(onde).toHaveAttribute("aria-pressed", "true");
  await onde.click();
  await expect(onde).toHaveAttribute("aria-pressed", "false");

  // turno 1 a vuoto con una carta che si potrebbe schierare: l'avviso esce, ma una volta sola
  await page.getByTestId("basi-conferma").click();
  await expect(page.getByTestId("basi-avviso")).toContainText("senza fare nulla");
  await page.getByTestId("basi-avviso-indietro").click();
  await expect(page.getByTestId("basi-avviso")).toHaveCount(0);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 12");
  await page.getByTestId("basi-conferma").click();
  await expect(page.getByTestId("basi-avviso")).toHaveCount(0);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");

  // schierare toccando un posto sull'arena
  const posto = page.getByTestId("basi-posto-0-1-1");
  const mano = page.locator("[data-testid^='basi-mano-']");
  for (let k = 0; k < (await mano.count()); k++) {
    await mano.nth(k).click(); // la prima carta che si può pagare accende i posti liberi
    if (/ring-\[#ffd21f\]/.test((await posto.getAttribute("class")) ?? "")) break;
  }
  await expect(posto).toHaveClass(/ring-\[#ffd21f\]/);
  await page.getByTestId("basi-posto-0-1-1").click();
  await expect(page.getByTestId("basi-posto-0-1-1")).toHaveAttribute("data-carta", "");
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 3 di 12");

  // un ordine alla carta in campo, dall'arena
  await page.getByTestId("basi-posto-0-1-1").click();
  await page.getByTestId("basi-ordine-ritirata").click();
  await expect(page.getByTestId("basi-etichetta")).toContainText("Ritirata");

  // plancia piatta e ritorno: la scelta resta anche dopo aver ricaricato
  await page.getByTestId("basi-menu").click();
  await page.getByTestId("basi-vista").click();
  await expect(page.getByTestId("basi-plancia-3d")).toHaveCount(0);
  await expect(page.getByTestId("basi-posto-0-1-1")).toHaveAttribute("data-carta", "");
  await page.getByTestId("basi-menu").click();
  await page.getByTestId("basi-vista").click();
  await expect(page.getByTestId("basi-plancia-3d")).toBeVisible();
});

test("Duello a basi: guida, anteprima del turno, carta del rivale, ripresa dopo la ricarica", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await conSeme(page, 9); // in mano c'è una carta da 2: si schiera subito
  await entraBasi(page);
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-plancia-3d")).toBeVisible();

  // la guida in tre passi parte da sola alla prima partita
  await expect(page.getByTestId("basi-guida")).toContainText("1 di 3");
  await page.getByTestId("basi-guida-capito").click();
  await expect(page.getByTestId("basi-guida")).toHaveCount(0);

  // prima di confermare si vede cosa succederà: la carta schierata colpisce la base di fronte
  await expect(page.getByTestId("basi-base-prevista")).toHaveCount(0);
  expect(await schieraUna(page)).toBe(true);
  await expect(page.getByTestId("basi-base-prevista").first()).toContainText(/−\d/);
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
  await expect(page.getByTestId("basi-guida")).toContainText("2 di 3");
  await page.getByTestId("basi-guida-salta").click();

  // toccata una propria carta, una freccia tratteggiata dice chi colpirà e di quanto
  const pronto = page.getByTestId("basi-conferma").and(page.locator(":enabled"));
  await expect(pronto).toBeVisible({ timeout: 20_000 });
  await page.locator("[data-testid^='basi-posto-0-'][data-carta]").first().click();
  await expect(page.getByTestId("basi-freccia-previsto")).toBeAttached();
  await expect(page.getByTestId("basi-istruzione")).toContainText("Se il rivale non cambia nulla");
  await page.getByTestId("basi-annulla").click();

  // le carte del rivale si possono leggere: un tocco apre la scheda
  const rivali = page.locator("[data-testid^='basi-posto-1-'][data-carta]");
  for (let k = 0; k < 6 && (await rivali.count()) === 0; k++) {
    await giocaTurno(page, null);
    await expect(pronto.or(page.getByTestId("basi-esito"))).toBeVisible({ timeout: 20_000 });
  }
  await rivali.first().click();
  await expect(page.getByTestId("basi-pannello-carta")).toContainText("Carta del rivale");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("basi-pannello-carta")).toHaveCount(0);

  // ricaricare la pagina non fa perdere la partita
  const turno = (await page.getByTestId("basi-turno").first().textContent()) ?? "";
  await page.reload();
  await expect(page.getByTestId("basi-nota")).toContainText("ripresa");
  await expect(page.getByTestId("basi-turno").first()).toHaveText(turno);
  await expect(rivali.first()).toBeVisible();
});

test("Duello a basi: qualunque potere abbiano le corsie, l'arena è il santuario e ci si gioca", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await conSeme(page, 7); // tempio, dojo, santuario: poteri scritti sopra le tre arene
  await entraBasi(page);
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("arene-3d").locator("canvas")).toBeVisible({ timeout: 60_000 });
  // gli effetti delle piste stanno nel pannello «i» sopra l'arena
  await page.getByTestId("basi-apri-piste").click();
  await expect(page.getByTestId("basi-corsia-0")).toContainText("Tempio");
  // «Segnala un problema»: una nota e il codice della partita da comunicare
  await page.getByTestId("basi-segnala").click();
  await page.getByTestId("basi-segnala-nota").fill("prova di segnalazione");
  await page.getByTestId("basi-segnala-invia").click();
  await expect(page.getByTestId("basi-segnalato")).toContainText(/[A-Z2-9]{6}/);
  await page.getByTestId("basi-chiudi-pannello").click();
  expect(await schieraUna(page)).toBe(true);
});

test("Duello a basi: scegliere la forma in lobby, schierare il campione e trasformarlo", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await conSeme(page, 11); // in mano Tanjiro e Zenitsu, i campioni dei Cacciatori
  await entraBasi(page, "cacciatori");
  await expect(page.getByTestId("basi-scelta-forme")).toContainText("Segno del cacciatore");
  await expect(page.getByTestId("basi-scelta-forme")).toContainText("Dio del tuono");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();

  // turno 1: si passa; turno 2: Tanjiro (3 energia) in campo
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
  await page.getByRole("button", { name: /^Tanjiro Kamado, Costa/ }).click();
  await page.locator("[data-testid^='basi-posto-0-'][aria-label='Posto libero']").first().click();
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 3 di 12");

  // turno 3: il pulsante della forma, con supplemento ed effetto
  const tanjiro = page.locator("[data-testid^='basi-posto-0-'][aria-label^='Tanjiro']");
  await tanjiro.click();
  const forma = page.getByTestId("basi-ordine-trasforma");
  await expect(forma).toContainText("Segno del cacciatore");
  await expect(forma).toContainText("+2 energia");
  await forma.click();
  await expect(page.getByTestId("basi-etichetta")).toContainText("Trasformati");
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 4 di 12");
  await page.getByTestId("basi-apri-racconto").click();
  await expect(page.getByTestId("basi-racconto")).toContainText(
    "si trasforma: Segno del cacciatore",
  );
  // una volta sola: la carta trasformata non ha più il pulsante della forma
  const trasformato = page.locator("[data-testid^='basi-trasformata-']");
  if ((await trasformato.count()) > 0) {
    await tanjiro.click();
    await expect(page.getByTestId("basi-ordine-trasforma")).toHaveCount(0);
  }
});

test("Duello a basi: partita a tutto schermo, icone degli ordini e pannelli", async ({ page }) => {
  test.setTimeout(120_000);
  await conSeme(page, 11);
  await page.setViewportSize({ width: 390, height: 844 });
  await entraBasi(page, "cacciatori");
  await page.getByTestId("basi-inizia").click();
  const gioco = page.getByTestId("basi-gioco");
  await expect(gioco).toHaveAttribute("data-grande", "");
  // rivale: energia e carte in mano sempre in vista
  await expect(page.getByTestId("basi-carte-rivale")).toContainText("Mano 4");
  await confermaTurno(page);
  // finché il primo turno non è risolto la plancia ignora i tocchi: si aspetta il secondo
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
  await page.getByRole("button", { name: /^Tanjiro Kamado, Costa/ }).click();
  await page.locator("[data-testid^='basi-posto-0-'][aria-label='Posto libero']").first().click();
  await confermaTurno(page);
  // il racconto non si apre da solo: il suo tasto ha un pallino, toccandolo si legge
  await expect(page.getByTestId("basi-racconto")).toHaveCount(0);
  await expect(page.getByTestId("basi-apri-racconto-nuovo")).toBeVisible();
  await page.getByTestId("basi-apri-racconto").click();
  await expect(page.getByTestId("basi-racconto")).toContainText("Tanjiro Kamado");
  await expect(page.getByTestId("basi-apri-racconto-nuovo")).toHaveCount(0);
  await page.getByTestId("basi-chiudi-pannello").click();
  await expect(page.getByTestId("basi-racconto")).toHaveCount(0);
  await page.getByTestId("basi-apri-racconto").click();
  await page.locator("[data-testid^='basi-posto-0-'][aria-label^='Tanjiro']").click();
  await expect(page.getByTestId("basi-racconto")).toHaveCount(0); // toccare una carta lo chiude
  // icone sull'arena: un'icona spenta, toccata, dice il perché
  await expect(page.getByTestId("basi-menu-ordini")).toBeVisible();
  await page.getByTestId("basi-ordine-difendi").click({ force: true });
  await expect(page.getByTestId("basi-istruzione")).toContainText("Nessun alleato");
  await expect(page.getByTestId("basi-ordini")).toContainText("Ordini: 0 di 2");
  // i dettagli della carta si aprono dal nome
  await page.getByTestId("basi-dettagli").click();
  await expect(page.getByTestId("basi-pannello-carta")).toContainText("Tanjiro Kamado");
  await page.getByTestId("basi-chiudi-pannello").click();
  await page.getByTestId("basi-annulla").click();
  await expect(page.getByTestId("basi-menu-ordini")).toHaveCount(0);
  // si può tornare alla pagina con il sito intorno
  await page.getByTestId("basi-menu").click();
  await page.getByTestId("basi-grande").click();
  await expect(gioco).not.toHaveAttribute("data-grande", "");
});

test.describe("turno a fasi", () => {
  // qui serve il movimento: i colpi si rivedono uno alla volta
  test.use({ reducedMotion: "no-preference" });

  test("Duello a basi: i colpi si rivedono uno alla volta, «Salta» e il segno KO", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    await conSeme(page, 3);
    await entraBasi(page, "ciurma");
    await page.getByTestId("basi-inizia").click();
    await expect(page.getByTestId("basi-gioco")).toBeVisible();
    await page.getByTestId("basi-menu").click();
    await page.getByTestId("basi-vista").click(); // plancia piatta: niente WebGL nei test
    let vistoFase = false;
    let saltato = false;
    const fase = page.getByTestId("basi-fase");
    for (let k = 0; k < 12; k++) {
      if (await page.getByTestId("basi-esito").isVisible()) break;
      const turno = await page.getByTestId("basi-turno").textContent();
      // più carte possibili in campo: così qualcuno cade presto
      const pronto = page.getByTestId("basi-conferma").and(page.locator(":enabled"));
      await expect(pronto.or(page.getByTestId("basi-esito"))).toBeVisible({ timeout: 20_000 });
      if (await page.getByTestId("basi-esito").isVisible()) break;
      for (let n = 0; n < 6 && (await schieraUna(page)); n++);
      await confermaTurno(page);
      await expect
        .poll(
          async () =>
            (await page.getByTestId("basi-esito").isVisible()) ||
            (await page.getByTestId("basi-turno").textContent()) !== turno,
          { timeout: 20_000 },
        )
        .toBe(true);
      if (await fase.isVisible().catch(() => false)) {
        vistoFase = true;
        await expect(fase).toContainText(/colpo \d+ di \d+/);
        if (!saltato) {
          await page.getByTestId("basi-salta").click();
          saltato = true;
        }
      }
      await expect(fase).toBeHidden({ timeout: 30_000 }); // il turno rivisto finisce da solo
      if ((await page.locator("[data-ko]").count()) > 0) break;
    }
    expect(vistoFase).toBe(true);
    // la carta caduta resta dov'era con il timbro, e il posto si può riusare
    const ko = page.locator("[data-ko]").first();
    await expect(ko).toBeVisible();
    await expect(ko.getByTestId("basi-ko")).toHaveText("KO");
    await expect(ko).toHaveAttribute("aria-label", /è caduta qui/);
  });
});

test("Duello a basi: se il server non risponde non si chiede di creare un profilo", async ({
  page,
}) => {
  await entraBasi(page);
  // rete giù mentre si carica il profilo: prima compariva «Crea il profilo» e, scrivendo un nome,
  // il profilo vero veniva rinominato
  await page.route("**/api/profile/*", (r) => r.abort());
  await page.reload();
  await expect(page.getByTestId("profilo-non-caricato")).toBeVisible();
  await expect(page.getByTestId("basi-nome")).toHaveCount(0);
  await page.unroute("**/api/profile/*");
  await page.getByTestId("profilo-riprova").click();
  await expect(page.getByTestId("basi-inizia")).toBeEnabled();
});
