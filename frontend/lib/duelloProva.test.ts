import { describe, expect, it } from "vitest";
import type { StatoView } from "./duello";
import { eventoProva, testoEvento } from "./duelloProva";

const stato = {
  corsie: [
    [[], []],
    [[], []],
    [[], []],
  ],
} as unknown as StatoView;
const nomi = { 7: "Zoro" };

describe("racconto delle tecniche dichiarate e finte", () => {
  it("sono eventi raccontati", () => {
    for (const t of ["dichiara", "tecnica", "finta", "tecnica_svanita"])
      expect(eventoProva({ t })).toBe(true);
  });
  it("il segnale dice dove e quando, non se è vera", () => {
    const t = testoEvento({ t: "dichiara", lato: 1, corsia: 1, turno: 4 }, stato, "Bruno");
    expect(t).toBe("Bruno prepara una tecnica sulla corsia 2 (scatta al turno 4)");
  });
  it("vera, finta e schivata", () => {
    const vera = { t: "tecnica", lato: 0, corsia: 0, bers: [{ uid: 7, delta: -3 }] };
    expect(testoEvento(vera, stato, "Bruno", nomi)).toBe("Tu: la tecnica era vera! Zoro perde 3");
    const schiva = { ...vera, bers: [{ uid: 7, delta: 0, schivata: true }] };
    expect(testoEvento(schiva, stato, "Bruno", nomi)).toContain("schiva");
    expect(testoEvento({ t: "finta", lato: 1, corsia: 2 }, stato, "Bruno")).toBe(
      "Bruno: la tecnica sulla corsia 3 era una finta!",
    );
  });
});

describe("racconto del risveglio conquistato", () => {
  const conRisveglio = { ...stato, risveglio: { soglia: 3, punti: [2, 1] } } as StatoView;
  it("conta i punti e annuncia quando è pronto", () => {
    expect(eventoProva({ t: "risveglio" })).toBe(true);
    const e = { t: "risveglio", lato: 0, punti: 2, perse: 2, pronto: false };
    expect(testoEvento(e, conRisveglio, "Bruno")).toBe("Tu: +2 al risveglio (2/3)");
    expect(testoEvento({ ...e, lato: 1, pronto: true }, conRisveglio, "Bruno")).toContain(
      "Bruno: risveglio pronto",
    );
  });
});

describe("racconto delle arene trasformabili", () => {
  it("racconta scelta, parità e porto", () => {
    for (const t of ["arena_pronta", "arena", "porto"]) expect(eventoProva({ t })).toBe(true);
    expect(testoEvento({ t: "arena_pronta", lato: null }, stato, "Bruno")).toContain("parità");
    expect(testoEvento({ t: "arena", lato: 1, luogo: "ponte" }, stato, "Bruno")).toBe(
      "Bruno trasforma il centro: ora è Ponte",
    );
    expect(testoEvento({ t: "porto", lato: 0, energia: 1 }, stato, "Bruno")).toContain("+1");
  });
});

describe("racconto della staffetta", () => {
  const conSquadre = {
    ...stato,
    staffetta: {
      membro: 0,
      attivo: 0,
      tocca_a_te: true,
      carte_compagno: 3,
      costo_passaggio: 1,
      nomi: [
        ["Anna", "Carlo"],
        ["Bruno", "Dario"],
      ],
      svolte: [
        [0, 0],
        [0, 0],
      ],
    },
  } as StatoView;
  it("racconta passaggio e corsie girate col nome di chi giocava", () => {
    expect(eventoProva({ t: "passaggio" })).toBe(true);
    expect(testoEvento({ t: "passaggio", lato: 1 }, conSquadre, "Bruno")).toContain("compagno");
    expect(
      testoEvento({ t: "svolta", lato: 1, membro: 1, corsie: [0, 2] }, conSquadre, "Bruno"),
    ).toContain("Dario porta dalla sua parte corsia 1, 3");
  });
});
