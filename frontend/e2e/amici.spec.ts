import { expect, test } from "@playwright/test";

async function conAccount(page: import("@playwright/test").Page, nome: string, utente: string) {
  await page.goto("/profilo");
  await page.getByLabel("Come ti chiami?").fill(nome);
  await page.getByRole("button", { name: "Crea il profilo" }).click();
  await expect(page.getByTestId("profilo")).toBeVisible();
  await page.getByTestId("account-utente").fill(utente);
  await page.getByTestId("account-password").fill("password123");
  await page.getByTestId("account-invia").click();
  await page.getByTestId("codice-ok").click();
  await expect(page.getByTestId("profilo-utente")).toContainText(utente);
}

test("amici: richiesta, accettazione e sfida a duello con invito", async ({ browser }) => {
  const sfx = String(Date.now() % 1000000);
  const anna = `anna${sfx}`;
  const bruno = `bruno${sfx}`;
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();
  await conAccount(a, "Anna", anna);
  await conAccount(b, "Bruno", bruno);

  await a.goto("/amici");
  await a.getByTestId("amico-nome").fill(bruno);
  await a.getByTestId("amico-aggiungi").click();
  await expect(a.getByTestId("amici-inviate")).toContainText(bruno);

  await b.goto("/amici");
  await expect(b.getByTestId("amici-ricevute")).toContainText(anna);
  await b.getByTestId(`accetta-${anna}`).click();
  await expect(b.getByTestId("amici-elenco")).toContainText(anna);

  await a.reload();
  await expect(a.getByTestId("amici-elenco")).toContainText(bruno);
  await a.getByTestId(`sfida-${bruno}`).click();
  await expect(a).toHaveURL(/\/stanza\//);

  // Bruno vede l'invito (anche da un'altra pagina) e entra nella stessa stanza
  await b.goto("/");
  await expect(b.getByTestId("invito-sfida")).toBeVisible({ timeout: 15000 });
  await b.getByTestId("invito-entra").click();
  await expect(b).toHaveURL(/\/stanza\//);
});

test("amici: senza account si spiega cosa fare", async ({ page }) => {
  await page.goto("/profilo");
  await page.getByLabel("Come ti chiami?").fill("Solo");
  await page.getByRole("button", { name: "Crea il profilo" }).click();
  await expect(page.getByTestId("profilo")).toBeVisible();
  await page.goto("/amici");
  await expect(page.getByTestId("amici-serve-account")).toBeVisible();
});
