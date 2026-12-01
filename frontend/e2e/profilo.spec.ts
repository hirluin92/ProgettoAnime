import { expect, test } from "@playwright/test";
import { playDraft } from "./helpers";

test("profilo: si crea, una partita dà XP e Kiri, non carte", async ({ page }) => {
  await page.goto("/profilo");
  await expect(page.getByTestId("profilo-nuovo")).toBeVisible();
  await page.getByLabel("Come ti chiami?").fill(`Tester${Date.now() % 100000}`);
  await page.getByRole("button", { name: "Crea il profilo" }).click();
  await expect(page.getByTestId("profilo")).toBeVisible();
  await expect(page.getByTestId("livello")).toHaveText("1");
  await expect(page.getByTestId("obiettivi").getByRole("listitem")).toHaveCount(3);

  await page.goto("/veloce");
  await playDraft(page);
  await page.getByRole("button", { name: "Salta" }).click();
  await expect(page.getByTestId("premio")).toBeVisible();
  await expect(page.getByTestId("premio-xp")).toContainText("XP");
  await expect(page.getByTestId("premio")).toContainText("Kiri");

  await page.goto("/profilo");
  await expect(page.getByTestId("coll-count")).toHaveText("12");
  await expect(page.getByTestId("nav-livello")).toBeVisible();
});

test("l'app è installabile: manifesto, icone e service worker", async ({ request }) => {
  const m = await request.get("/manifest.webmanifest");
  expect(m.ok()).toBeTruthy();
  const j = await m.json();
  expect(j.display).toBe("standalone");
  expect(j.icons.length).toBeGreaterThanOrEqual(3);
  for (const ic of j.icons) expect((await request.get(ic.src)).ok()).toBeTruthy();
  expect((await request.get("/sw.js")).ok()).toBeTruthy();
  expect((await request.get("/offline.html")).ok()).toBeTruthy();
});

test("account: registrazione, codice di recupero e accesso da un altro dispositivo", async ({
  page,
  browser,
}) => {
  const utente = `utente${Date.now() % 1000000}`;
  await page.goto("/profilo");
  await page.getByLabel("Come ti chiami?").fill("Giulia");
  await page.getByRole("button", { name: "Crea il profilo" }).click();
  await expect(page.getByTestId("profilo")).toBeVisible();

  await page.getByTestId("account-utente").fill(utente);
  await page.getByTestId("account-password").fill("password123");
  await page.getByTestId("account-invia").click();
  await expect(page.getByTestId("account-codice")).toBeVisible();
  await page.getByTestId("codice-ok").click();
  await expect(page.getByTestId("profilo-utente")).toContainText(utente);

  // altro dispositivo: contesto pulito, accede con le stesse credenziali
  const ctx = await browser.newContext();
  const altro = await ctx.newPage();
  await altro.goto("/profilo");
  await altro.getByTestId("ho-account").click();
  await altro.getByTestId("account-utente").fill(utente);
  await altro.getByTestId("account-password").fill("password123");
  await altro.getByTestId("account-invia").click();
  await expect(altro.getByTestId("profilo")).toBeVisible();
  await expect(altro.getByText("Giulia").first()).toBeVisible();
  await ctx.close();
});
