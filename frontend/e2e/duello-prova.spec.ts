import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

async function conferma(page: Page) {
  await expect(page.getByTestId("duello-conferma")).toBeEnabled({ timeout: 20_000 });
  await page.getByTestId("duello-conferma").click();
}

async function turno(page: Page, n: number) {
  await expect(page.getByTestId("duello-turno")).toContainText(`TURNO ${n} `, {
    ignoreCase: true,
    timeout: 20_000,
  });
  await expect(page.getByTestId("duello-conferma")).toBeEnabled({ timeout: 20_000 });
}

test("Duello sperimentale: mazzi pronti, segnale visto dal rivale, mosse in due finestre", async ({
  browser,
}) => {
  test.setTimeout(120_000);
  const ctx = await browser.newContext({ reducedMotion: "reduce" });
  const page = await ctx.newPage();
  await page.goto("/con-gli-amici");
  await page.getByLabel("Il tuo nome").fill("Anna");
  await page.getByTestId("crea-prova").click();
  await expect(page.getByTestId("room-code")).toBeVisible();
  const code = (await page.getByTestId("room-code").textContent())!.trim();
  await expect(page.getByTestId("mazzi-prova")).toBeVisible();
  await expect(page.getByTestId("mazzo-ciurma-di")).toContainText("Anna");

  const guest = await joinRoom(browser, code, "Bruno");
  await expect(page.getByTestId("mazzo-presidio-di")).toContainText("Bruno");
  // l'host inverte i mazzi, l'ospite lo vede
  await page.getByTestId("inverti-mazzi").click();
  await expect(guest.page.getByTestId("mazzo-ciurma-di")).toContainText("Bruno");
  await page.getByTestId("inverti-mazzi").click();
  await expect(guest.page.getByTestId("mazzo-ciurma-di")).toContainText("Anna");

  // ognuno sceglie il suo Luffy: l'ospite prende Gear 5 dalla mano, l'host lo vede
  await guest.page.getByTestId("versione-monkey-d-luffy--gear-5").click();
  await expect(page.getByTestId("versione-presidio")).toContainText("Gear 5 dalla mano");
  await expect(page.getByTestId("versioni-ciurma")).toBeVisible();

  await page.getByTestId("avvia").click();
  for (const p of [page, guest.page]) await expect(p.getByTestId("duello-gioco")).toBeVisible();

  // Anna passa finché non può giocare Usopp (trappola) o Nami (temporale), poi mette il segnale
  // in una corsia vicina; un luogo Gravità può alzare il costo, quindi si prova ogni corsia
  let segnale = -1;
  let n = 1;
  for (; n <= 5 && segnale < 0; n++) {
    await turno(page, n);
    for (const carta of ["USOPP", "NAMI"]) {
      const inMano = page.getByTestId("duello-mano").filter({ hasText: carta });
      if (segnale >= 0 || (await inMano.count()) === 0) continue;
      await inMano.click();
      for (const k of [0, 2, 1]) {
        if (!(await page.getByTestId(`gioca-${k}`).isEnabled())) continue;
        await page.getByTestId(`gioca-${k}`).click();
        segnale = k === 1 ? 0 : 1;
        await expect(page.getByTestId("scegli-segnale")).toBeVisible();
        await page.getByTestId(`segnale-corsia-${segnale}`).click();
        break;
      }
      if (segnale < 0) await inMano.click(); // deseleziona
    }
    await conferma(page);
    await conferma(guest.page);
  }
  expect(segnale, "Usopp o Nami giocabili entro il turno 5").toBeGreaterThanOrEqual(0);

  // il turno dopo Bruno vede il segnale di Anna prima di decidere
  await turno(guest.page, n);
  await expect(guest.page.getByTestId(`segnali-${segnale}`).getByTestId("segnale")).toContainText(
    "di Anna",
  );
  await expect(page.getByTestId(`segnali-${segnale}`).getByTestId("segnale")).toContainText(
    / tu[ao]/,
  );

  // l'arena «Santuario della marea»: le carte in campo e i luoghi con i totali
  await page.getByTestId("mostra-arena-3d").click();
  await expect(page.getByTestId("arene-3d").locator("canvas")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("arena-carta").first()).toBeVisible({ timeout: 20_000 });
  await expect(page.getByTestId("segno-3d-luogo-0")).toBeVisible();
  await page.getByTestId("mostra-arena-3d").click();
  await expect(page.getByTestId("arene-3d")).toHaveCount(0);
  await ctx.close();
  await guest.ctx.close();
});
