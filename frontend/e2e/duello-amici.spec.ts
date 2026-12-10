import { expect, test, type Page } from "@playwright/test";
import { joinRoom } from "./helpers";

// Prende la prima carta libera a ogni proprio turno, finché non comincia il duello.
async function drafta(page: Page) {
  const duello = page.getByTestId("duello-conferma");
  for (let i = 0; i < 400 && !(await duello.isVisible().catch(() => false)); i++) {
    if (
      await page
        .getByTestId("specchio-turn-me")
        .isVisible()
        .catch(() => false)
    ) {
      await page
        .getByTestId("spec-card")
        .and(page.locator(":enabled"))
        .first()
        .click({ timeout: 1500 })
        .catch(() => {});
    }
    await page.waitForTimeout(200);
  }
}

// Conferma ogni turno senza giocare carte, finché il duello non finisce.
async function passa(page: Page) {
  const fine = page.getByTestId("tournament");
  for (let i = 0; i < 600 && !(await fine.isVisible().catch(() => false)); i++) {
    const conferma = page.getByTestId("duello-conferma");
    if (await conferma.isEnabled({ timeout: 300 }).catch(() => false))
      await conferma.click({ timeout: 1000 }).catch(() => {});
    await page.waitForTimeout(300);
  }
}

test("duello 1 contro 1 tra amici: draft a turno senza asta, poi il duello e la rivincita", async ({
  browser,
}) => {
  test.setTimeout(180_000);
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto("/con-gli-amici");
  await page.getByLabel("Il tuo nome").fill("Anna");
  await page.getByTestId("crea-duello").click();
  await expect(page.getByTestId("room-code")).toBeVisible();
  const code = (await page.getByTestId("room-code").textContent())!.trim();
  // la stanza nasce già pronta: niente campi dell'asta
  await expect(page.getByLabel("Modalità")).toHaveValue("specchio");
  await expect(page.getByTestId("regole-duello")).toHaveAttribute("aria-checked", "true");
  await expect(page.getByLabel("Budget")).toHaveCount(0);
  await expect(page.getByTestId("avvia")).toBeDisabled();

  const guest = await joinRoom(browser, code, "Bruno");
  await expect(page.getByTestId("player")).toHaveCount(2);
  await page.getByRole("button", { name: "Avvia il duello" }).click();
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("specchio")).toBeVisible();
    await expect(p.getByTestId("spec-team")).toHaveCount(0); // niente slot dei ruoli
    await expect(p.getByTestId("spec-mazzo")).toHaveCount(2);
  }

  await Promise.all([drafta(page), drafta(guest.page)]);
  for (const p of [page, guest.page]) await expect(p.getByTestId("duello-conferma")).toBeVisible();

  // si gioca fino in fondo (passando i turni), poi rivincita: riparte il draft con carte nuove
  await Promise.all([passa(page), passa(guest.page)]);
  for (const p of [page, guest.page]) await expect(p.getByTestId("rivincita-btn")).toBeVisible();
  await page.getByTestId("rivincita-btn").click();
  await expect(page.getByTestId("rivincita-btn")).toBeDisabled();
  await expect(guest.page.getByTestId("rivincita-vuole")).toContainText("Anna");
  await guest.page.getByTestId("rivincita-btn").click();
  for (const p of [page, guest.page]) {
    await expect(p.getByTestId("specchio")).toBeVisible();
    await expect(p.getByTestId("spec-mazzo-carta")).toHaveCount(0);
  }
  await expect(guest.page.getByTestId("specchio-turn-me")).toBeVisible(); // comincia l'altro
  await ctx.close();
  await guest.ctx.close();
});
