import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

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

/** Un turno: schiera una carta se può, dà un ordine se può, conferma. */
async function giocaTurno(page: Page, ordine: string | null) {
  const pronto = page.getByTestId("basi-conferma").and(page.locator(":enabled"));
  await expect(pronto.or(page.getByTestId("basi-esito"))).toBeVisible({ timeout: 20_000 });
  if (await page.getByTestId("basi-esito").isVisible()) return;
  await schieraUna(page);
  if (ordine) {
    const mie = page.locator("[data-testid^='basi-posto-0-'] .carta");
    if ((await mie.count()) > 0) {
      await mie.first().click();
      const bottone = page.getByTestId(`basi-ordine-${ordine}`);
      if (await bottone.isVisible()) {
        if (await bottone.isEnabled()) await bottone.click();
        else await page.getByRole("button", { name: "Annulla" }).click();
      }
    }
  }
  await page.getByTestId("basi-conferma").click();
}

test("Duello a basi contro la CPU: schierare, dare ordini, arrivare alla fine", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.goto("/duello/basi");
  await page.getByTestId("basi-mazzo-ciurma").check();
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 12");
  await expect(page.getByTestId("basi-energia")).toContainText(/Energia [23] /);

  // primo turno: una carta in campo, il piano si vede prima di confermare
  await page.locator("[data-testid^='basi-mano-']").first().click();
  await expect(page.getByTestId("basi-istruzione")).toContainText("Tocca un tuo posto libero");
  expect(await schieraUna(page)).toBe(true); // la Ciurma ha carte da 2
  await page.getByTestId("basi-conferma").click();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
  await expect(page.getByTestId("basi-racconto")).toContainText("schiera");

  // secondo turno: un ordine (ritirata) compare come etichetta sulla carta
  const mia = page.locator("[data-testid^='basi-posto-0-'] .carta").first();
  await mia.click();
  await expect(page.getByTestId("basi-menu-ordini")).toBeVisible();
  await page.getByTestId("basi-ordine-schiva").click();
  await expect(page.getByTestId("basi-etichetta")).toContainText("Schiva");
  await expect(page.getByTestId("basi-ordini")).toContainText("Ordini: 1 di 2");
  await page.getByTestId("basi-conferma").click();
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
  await page.goto("/");
  await page.getByLabel("Il tuo nome").fill("Anna");
  await page.getByTestId("crea-prova").click();
  await expect(page.getByTestId("room-code")).toBeVisible();
  const code = (await page.getByTestId("room-code").textContent())!.trim();
  const guest = await joinRoom(browser, code, "Bruno");

  await page.getByTestId("basi-si").click();
  await expect(guest.page.getByTestId("basi-mazzo-lobby")).toBeVisible();
  await guest.page.getByTestId("basi-mazzo-lobby").selectOption("saiyan");
  await expect(page.getByTestId("basi-mazzo-di-1")).toContainText("Bruno: Saiyan");

  await page.getByTestId("avvia").click();
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("basi-gioco")).toBeVisible();
    await expect(p.getByTestId("basi-tempo")).toBeVisible();
  }
  await expect(guest.page.getByTestId("basi-mazzi")).toContainText("Saiyan");

  await giocaTurno(page, null);
  await expect(page.getByTestId("basi-inviato")).toBeVisible();
  await giocaTurno(guest.page, null);
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("basi-turno")).toContainText("Turno 2 di 12");
    await expect(p.getByTestId("basi-energia")).toBeVisible();
  }
});

/** Fissa il seme della partita contro la CPU, così i poteri di corsia sono noti. */
async function conSeme(page: Page, seed: number) {
  await page.route("**/api/basi/start", (route) =>
    route.continue({ postData: JSON.stringify({ ...route.request().postDataJSON(), seed }) }),
  );
}

test("Duello a basi: arena 3D con basi e carte sulle corsie che hanno un'arena", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await conSeme(page, 9); // vulcano, sorgente, fortezza: tutte e tre le arene
  await page.goto("/duello/basi");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await schieraUna(page);
  await page.getByTestId("basi-conferma").click();
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 2 di 12");

  await page.getByTestId("basi-arena3d").click();
  await expect(page.getByTestId("arene-3d").locator("canvas")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("segno-3d-base-1-0")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("segno-3d-base-0-2")).toContainText(/Tu \d+\/30/); // fortezza: +6
  await expect(page.getByTestId("arene-3d")).not.toContainText("non si è caricata");
});

test("Duello a basi: senza poteri con un'arena il pulsante 3D non c'è", async ({ page }) => {
  await conSeme(page, 7); // tempio, dojo, santuario
  await page.goto("/duello/basi");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await expect(page.getByTestId("basi-arena3d")).toHaveCount(0);
});
