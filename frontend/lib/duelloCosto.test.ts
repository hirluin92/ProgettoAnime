import { describe, expect, it } from "vitest";
import { potenzaCostoDaVoto } from "./duello";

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
