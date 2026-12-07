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

describe("racconto delle funzioni di ingegno e sostegno", () => {
  const nomiF = { 7: "Zoro", 9: "Levi", 4: "Todo" };
  it("taglio, quaderno e boogie", () => {
    expect(eventoProva({ t: "funzione" })).toBe(true);
    const taglio = {
      t: "funzione",
      cosa: "taglio",
      lato: 0,
      uid: 9,
      bers: [{ uid: 7, delta: -3 }],
    };
    expect(testoEvento(taglio, stato, "Bruno", nomiF)).toBe("Tu: Levi taglia Zoro: −3");
    const q = {
      t: "funzione",
      cosa: "quaderno",
      lato: 1,
      uid: 9,
      corsia: 2,
      bers: [{ uid: 7, delta: -3 }],
    };
    expect(testoEvento(q, stato, "Bruno", nomiF)).toBe("Quaderno! Nella corsia 3 Zoro perde 3");
    const b = { t: "funzione", cosa: "boogie", lato: 1, uid: 4, con: 7, a: 0, bers: [] };
    expect(testoEvento(b, stato, "Bruno", nomiF)).toContain("Bruno: Todo batte le mani");
  });
});
