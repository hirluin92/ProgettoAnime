import { expect, test, type Page } from "@playwright/test";

// Milestone 98, regole di prova «posizioni»: attacco e difesa, scudo per turno, ordini liberi.
test.use({ reducedMotion: "reduce" });

/** Conferma il turno; se compare l'avviso «senza azioni», conferma comunque. */
async function confermaTurno(page: Page) {
  await page.getByTestId("basi-conferma").click();
  const avviso = page.getByTestId("basi-avviso-conferma");
  if (await avviso.isVisible().catch(() => false)) await avviso.click();
}

/** Mette nel piano la prima carta della mano che si può pagare; true se ci riesce. */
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

test("Duello a basi, prova delle posizioni: si entra in difesa, la carta resta in difesa e torna in attacco con un ordine", async ({
  page,
}) => {
  test.setTimeout(150_000);
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Prova");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-saiyan").click();
  await expect(page.getByTestId("basi-inizia")).toBeEnabled();

  // la prova si accende a parte e porta le sue regole in cima all'elenco
  await expect(page.getByTestId("prova-posizioni-no")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("basi-regole")).not.toContainText("Scudo del turno");
  await page.getByTestId("prova-posizioni-si").click();
  await expect(page.getByTestId("basi-regole")).toContainText("Scudo del turno");
  await expect(page.getByTestId("basi-regole")).toContainText("5 + 5 − 7 = 3");
  // milestone 99: le carte sono a ranghi, e il mazzo avuto in regalo si vede nella sua versione
  // a ranghi (2 campioni, 2 forti, il resto medie e scarse)
  await expect(page.getByTestId("basi-regole")).toContainText("Quattro ranghi");
  await expect(page.getByTestId("basi-mio-ranghi-0")).toContainText(
    "2 campioni · 2 forti · 4 medie · 6 scarse",
  );
  await expect(page.getByTestId("basi-mio-ranghi-0")).toContainText("Versione a ranghi");
  // con le classiche la prova non c'è
  await page.getByTestId("regole-basi-no").click();
  await expect(page.getByTestId("prova-posizioni-si")).toHaveCount(0);
  await expect(page.getByTestId("basi-mio-ranghi-0")).toHaveCount(0);
  await page.getByTestId("regole-basi-si").click();
  await expect(page.getByTestId("prova-posizioni-si")).toHaveAttribute("aria-pressed", "true");

  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-gioco")).toBeVisible();
  await expect(page.getByTestId("basi-regole-posizioni")).toContainText("Prova: posizioni");
  await expect(page.getByTestId("basi-turno")).toContainText("Turno 1 di 9");

  // schiero una carta: entra in attacco; un tocco la gira in difesa, un altro la toglie
  const mie = page.locator("[data-testid^='basi-posto-0-'][data-carta]");
  let turno = 1;
  while (!(await schieraUna(page))) {
    await confermaTurno(page);
    turno += 1;
    await expect(page.getByTestId("basi-turno")).toContainText(`Turno ${turno} di 9`);
    expect(turno).toBeLessThan(4);
  }
  await expect(mie).toHaveCount(1);
  await expect(mie.first().getByTestId("basi-etichetta")).toHaveText("Entra in attacco");
  await mie.first().click();
  await expect(mie.first().getByTestId("basi-etichetta")).toHaveText("Entra in difesa");
  await expect(mie.first()).toHaveAttribute("data-guardia", "");
  await mie.first().click();
  await expect(mie).toHaveCount(0);
  expect(await schieraUna(page)).toBe(true);
  await mie.first().click();
  await expect(mie.first().getByTestId("basi-etichetta")).toHaveText("Entra in difesa");
  await confermaTurno(page);
  await expect(page.getByTestId("basi-turno")).toContainText(`Turno ${turno + 1} di 9`);

  // se è ancora in piedi è in difesa: ha lo scudo, e «Attacca» la riporta in attacco
  const inDifesa = page.locator("[data-testid^='basi-posto-0-'][data-guardia]");
  if ((await inDifesa.count()) > 0) {
    await expect(inDifesa.first().getByTestId("basi-guardia")).toBeVisible();
    await inDifesa.first().click();
    const attacca = page.getByTestId("basi-ordine-attacca");
    await expect(attacca).toContainText("In attacco");
    await expect(attacca).toHaveAttribute("title", /Torna in attacco/);
    await expect(attacca).toHaveAttribute("aria-disabled", "false");
  }
  // milestone 99: la scheda di una carta della mano dice il suo rango
  await page.locator("[data-testid^='basi-mano-']").first().click();
  await page.getByTestId("basi-dettagli").click();
  await expect(page.getByTestId("basi-scheda-rango")).toHaveText(/^(Scarsa|Media|Forte|Campione)$/);
  await page.screenshot({ path: process.env.FOTO_POSIZIONI ?? "test-results/posizioni.png" });
});
