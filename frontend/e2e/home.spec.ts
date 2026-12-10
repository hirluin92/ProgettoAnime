import { expect, test } from "@playwright/test";

test.use({ reducedMotion: "reduce" });

test("home: titolo per le ricerche, Duello a basi e quiz in apertura, quattro modi di giocare", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Giochi anime online gratis");
  await expect(page.getByTestId("cta-duello")).toHaveAttribute("href", "/duello/basi");
  await expect(page.getByTestId("cta-quiz")).toHaveAttribute("href", "/quiz");
  for (const href of ["/quiz", "/sfide", "/con-gli-amici", "/ranked", "/scala"])
    await expect(page.locator(`main a[href="${href}"]`).first()).toBeVisible();
  // senza profilo niente «Bentornato»; la collezione e la guida ci sono
  await expect(page.getByTestId("home-bentornato")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "La tua collezione" })).toBeVisible();
  await expect(page.getByTestId("guida")).toContainText("Duello a basi");
  await page.getByTestId("cta-quiz").click();
  await expect(page).toHaveURL(/\/quiz$/);
});

test("home: chi ha un profilo trova il «Bentornato» con i suoi mazzi", async ({ page }) => {
  await page.goto("/duello/basi");
  await page.getByTestId("basi-nome").fill("Ciro");
  await page.getByTestId("basi-crea-profilo").click();
  await page.getByTestId("basi-regalo-ciurma").click();
  await expect(page.getByTestId("basi-mio-0")).toBeChecked();
  await page.goto("/");
  const b = page.getByTestId("home-bentornato");
  await expect(b).toContainText("Bentornato, Ciro");
  await b.getByTestId("home-mazzi").click();
  await expect(page.getByTestId("basi-editor")).toBeVisible();
});

test("con gli amici: la pagina delle stanze crea la stanza dell'asta", async ({ page }) => {
  await page.goto("/con-gli-amici");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Giochi anime con gli amici");
  await page.getByLabel("Il tuo nome").fill("Anna");
  await page.getByRole("button", { name: "Crea stanza" }).click();
  await expect(page.getByTestId("room-code")).toBeVisible();
});
