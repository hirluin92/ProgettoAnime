import { expect, test } from "@playwright/test";
import { finisciPartitaBasi } from "./helpers";

test.use({ reducedMotion: "reduce" });

test("classificata a basi: serve un account, si gioca col proprio mazzo, punti e piazzamento", async ({
  page,
  request,
}) => {
  test.setTimeout(150_000);
  const nome = `Rk${Date.now() % 100000}`;
  const p = await (
    await request.post("http://localhost:8000/api/profile", { data: { name: nome } })
  ).json();
  await page.addInitScript((id) => window.localStorage.setItem("arena-profile-id", id), p.id);

  // senza account: niente partite classificate
  await page.goto("/ranked");
  await expect(page.getByTestId("ranked")).toBeVisible();
  await expect(page.getByText("serve un account")).toBeVisible();
  await expect(page.getByTestId("gioca-ranked")).toHaveCount(0);

  await request.post("http://localhost:8000/api/account/registra", {
    data: { profile_id: p.id, username: nome.toLowerCase(), password: "password123" },
  });
  await page.reload();
  await expect(page.getByTestId("ranked-piazzamento")).toContainText("ancora 5 partite");
  await page.getByTestId("gioca-ranked").click();

  // senza mazzo a basi: prima il regalo, poi la scelta del mazzo
  await page.getByTestId("basi-regalo-saiyan").click();
  await expect(page.getByTestId("basi-inizia")).toContainText("Gioca la classificata");
  await page.getByTestId("basi-inizia").click();
  await expect(page.getByTestId("basi-rivale")).toContainText("Il rivale gioca");
  // milestone 94: la Classificata si gioca con le regole del gioco (9 turni, trappole)
  await expect(page.getByTestId("basi-turno")).toContainText("di 9");
  await expect(page.getByTestId("basi-regole-classiche")).toHaveCount(0);
  await finisciPartitaBasi(page);
  await expect(page.getByTestId("ranked-esito")).toContainText("Partita di piazzamento");
  await page.getByTestId("ranked-torna").click();
  await expect(page.getByTestId("ranked-piazzamento")).toContainText("ancora 4 partite");
});
