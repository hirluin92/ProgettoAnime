import { expect, test } from "@playwright/test";

test("la home dice a Google come si chiama il sito, chi lo pubblica e il suo logo", async ({
  page,
}) => {
  await page.goto("/");
  const testo = await page.locator('script[type="application/ld+json"]').first().textContent();
  const grafo = (JSON.parse(testo ?? "{}") as { "@graph": Record<string, unknown>[] })["@graph"];
  const di = (tipo: string) => grafo.find((x) => x["@type"] === tipo);
  const org = di("Organization");
  const sito = di("WebSite");
  expect(org?.name).toBe("Inkiri");
  expect((org?.logo as { url: string }).url).toMatch(/\/icons\/icon-512\.png$/);
  expect(sito?.name).toBe("Inkiri");
  expect(sito?.alternateName).toContain("Inkiri.it");
  expect((sito?.publisher as { "@id": string })["@id"]).toBe(org?.["@id"]);
});
