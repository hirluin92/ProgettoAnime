import { describe, expect, it } from "vitest";
import { potenzaCostoDaVoto, schedaDuello } from "./duello";

describe("potenzaCostoDaVoto (stessa formula di backend/app/duello/carte.py)", () => {
  it("60 → potenza 2, costo 1", () => {
    expect(potenzaCostoDaVoto(60)).toEqual({ potenza: 2, costo: 1 });
  });
  it("80 → potenza 7, costo 4", () => {
    expect(potenzaCostoDaVoto(80)).toEqual({ potenza: 7, costo: 4 });
  });
  it("99 → potenza 11, costo 6", () => {
    expect(potenzaCostoDaVoto(99)).toEqual({ potenza: 11, costo: 6 });
  });
  it("sta sempre tra 1 e 6 di costo", () => {
    for (let r = 0; r <= 120; r++) {
      const { potenza, costo } = potenzaCostoDaVoto(r);
      expect(potenza).toBeGreaterThanOrEqual(1);
      expect(potenza).toBeLessThanOrEqual(11);
      expect(costo).toBeGreaterThanOrEqual(1);
      expect(costo).toBeLessThanOrEqual(6);
    }
  });
});

describe("schedaDuello", () => {
  it("usa la scheda del server, non il voto", () => {
    expect(schedaDuello({ rating: 95, duello_costo: 3, duello_potenza: 5 })).toEqual({
      potenza: 5,
      costo: 3,
    });
  });
  it("senza scheda torna alla formula dal voto", () => {
    expect(schedaDuello({ rating: 80 })).toEqual(potenzaCostoDaVoto(80));
  });
});
