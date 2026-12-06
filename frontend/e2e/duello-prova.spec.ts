import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

// Gioca una carta dalla mano in una corsia (tocca la carta, poi «Gioca qui»).
async function gioca(page: Page, nome: string, corsia: number) {
  await page.getByTestId("duello-mano").filter({ hasText: nome }).click();
  await page.getByTestId(`gioca-${corsia}`).click();
}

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
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto("/");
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

  await page.getByTestId("avvia").click();
  for (const p of [page, guest.page]) await expect(p.getByTestId("duello-gioco")).toBeVisible();

  // turno 1: si passa; turno 2: Anna gioca una comune nuova e mette il segnale nella corsia 2
  await conferma(page);
  await conferma(guest.page);
  await turno(page, 2);
  // Usopp (trappola) o Nami (temporale): almeno una delle due è quasi sempre in mano
  const carta = (await page.getByTestId("duello-mano").filter({ hasText: "USOPP" }).count())
    ? "USOPP"
    : "NAMI";
  if ((await page.getByTestId("duello-mano").filter({ hasText: carta }).count()) === 0)
    test.skip(true, "né Usopp né Nami nella mano iniziale con questo seme");
  await gioca(page, carta, 0);
  await expect(page.getByTestId("scegli-segnale")).toBeVisible();
  await page.getByTestId("segnale-corsia-1").click();
  await conferma(page);
  await conferma(guest.page);

  // turno 3: Bruno vede la trappola di Anna prima di decidere
  await turno(guest.page, 3);
  await expect(guest.page.getByTestId("segnali-1").getByTestId("segnale")).toContainText("di Anna");
  await expect(page.getByTestId("segnali-1").getByTestId("segnale")).toContainText(/ tu[ao]/);
  await ctx.close();
  await guest.ctx.close();
});
