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

test("duello 1 contro 1 tra amici: draft a turno senza asta, poi il duello", async ({
  browser,
}) => {
  test.setTimeout(180_000);
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto("/");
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
  await ctx.close();
  await guest.ctx.close();
});
