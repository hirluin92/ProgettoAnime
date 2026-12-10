import { describe, expect, it } from "vitest";
import type { CartaBasi } from "./basi";
import { filtraCarte, SENZA_FILTRI } from "./filtriMazzo";

const carta = (id: string, nome: string, anime: string, costo: number, ruolo = "tank") =>
  ({ id, nome, anime, costo, ruolo }) as CartaBasi;

const carte = [
  carta("luffy", "Monkey D. Luffy", "one-piece", 5, "lottatore"),
  carta("nami", "Nami", "one-piece", 2, "supporto"),
  carta("naruto", "Naruto Uzumaki", "naruto", 5),
  carta("goku", "Son Goku", "dragon-ball", 7),
  carta("bulma", "Bulma", "dragon-ball", 1, "supporto"),
];
const ids = (xs: CartaBasi[]) => xs.map((c) => c.id);

describe("filtri dell'editor dei mazzi", () => {
  it("senza filtri ordina per costo, poi per nome", () => {
    expect(ids(filtraCarte(carte, SENZA_FILTRI, "costo"))).toEqual([
      "bulma",
      "nami",
      "luffy",
      "naruto",
      "goku",
    ]);
  });
  it("filtra per anime, costo (6 = 6 o più), ruolo e nome, anche insieme", () => {
    expect(ids(filtraCarte(carte, { ...SENZA_FILTRI, anime: "one-piece" }, "nome"))).toEqual([
      "luffy",
      "nami",
    ]);
    expect(ids(filtraCarte(carte, { ...SENZA_FILTRI, costo: 6 }, "costo"))).toEqual(["goku"]);
    expect(
      ids(
        filtraCarte(carte, { ...SENZA_FILTRI, anime: "dragon-ball", ruolo: "supporto" }, "costo"),
      ),
    ).toEqual(["bulma"]);
    expect(ids(filtraCarte(carte, { ...SENZA_FILTRI, cerca: " uzu" }, "costo"))).toEqual([
      "naruto",
    ]);
  });
  it("ordina per anime col nome della serie", () => {
    expect(ids(filtraCarte(carte, SENZA_FILTRI, "anime"))).toEqual([
      "bulma",
      "goku",
      "naruto",
      "nami",
      "luffy",
    ]);
  });
});
