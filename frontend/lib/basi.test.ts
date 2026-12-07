import { describe, expect, it as test } from "vitest";
import {
  PIANO_VUOTO,
  bersaglioValido,
  danniBasi,
  motivoOrdine,
  raccontoRicco,
  energiaRimasta,
  manoRimasta,
  ordinePossibile,
  postoLibero,
  racconto,
  type CartaBasi,
  type IstanzaBasi,
  type StatoBasi,
} from "./basi";

const carta = (id: string, costo = 2, potenza = 4): CartaBasi => ({
  id,
  nome: id.toUpperCase(),
  anime: "x",
  potenza,
  costo,
  testo_mossa: "",
  testo_passiva: "",
  immagine_url: null,
  rating: 70,
  forma: null,
});
const ist = (uid: number, id: string, schiva = true): IstanzaBasi => ({
  uid,
  carta: carta(id),
  vita: 4,
  puo_schivare: schiva,
  entrata: 1,
});
const base = { vita: 24, vita_max: 24, caduta: false };

function stato(): StatoBasi {
  const vuoto = () => [null, null, null] as (IstanzaBasi | null)[];
  const corsie = [0, 1, 2].map(() => ({
    potere: "-",
    testo_potere: "",
    basi: [base, base],
    posti: [vuoto(), vuoto()],
  }));
  corsie[0].posti[0][0] = ist(1, "mia");
  corsie[0].posti[0][1] = ist(2, "alleata", false);
  corsie[0].posti[1][2] = ist(3, "nemica");
  return {
    turno: 2,
    turni_max: 12,
    assedio_dal: 10,
    energia: 3,
    energia_rivale: 3,
    riserva_max: 3,
    ordini_max: 2,
    mano: [carta("a", 2), carta("b", 2), carta("a", 2)],
    mano_rivale: 4,
    mazzo: [8, 8],
    corsie,
    finita: false,
    vincitore: null,
  };
}

describe("Duello a basi: piano del turno", () => {
  test("energia e mano tengono conto delle carte già schierate", () => {
    const s = stato();
    const p = { ...PIANO_VUOTO, schiera: [{ carta: "a", corsia: 1, posto: 0 }] };
    expect(energiaRimasta(s, p)).toBe(1);
    expect(manoRimasta(s, p).map((c) => c.id)).toEqual(["b", "a"]);
  });

  test("un posto si libera con sposta, passa o ritirata e si occupa con chi arriva", () => {
    const s = stato();
    expect(postoLibero(s, PIANO_VUOTO, 0, 0)).toBe(false);
    const p = { schiera: [], ordini: [{ tipo: "ritirata" as const, uid: 1 }] };
    expect(postoLibero(s, p, 0, 0)).toBe(true);
    const q = { schiera: [], ordini: [{ tipo: "sposta" as const, uid: 1, corsia: 1, posto: 2 }] };
    expect(postoLibero(s, q, 1, 2)).toBe(false);
  });

  test("ordini possibili: schiva non due turni di fila, al massimo due ordini", () => {
    const s = stato();
    expect(ordinePossibile(s, PIANO_VUOTO, 2, "schiva")).toBe(false);
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "attacca")).toBe(true);
    expect(ordinePossibile(s, PIANO_VUOTO, 3, "ritirata")).toBe(false); // carta del rivale
    const due = {
      schiera: [],
      ordini: [
        { tipo: "schiva" as const, uid: 1 },
        { tipo: "ritirata" as const, uid: 2 },
      ],
    };
    expect(ordinePossibile(s, due, 1, "attacca")).toBe(false);
  });

  test("bersagli: attacca un nemico della corsia, difendi un alleato, sposta in una corsia vicina", () => {
    const s = stato();
    expect(
      bersaglioValido(s, PIANO_VUOTO, 1, "attacca", { uid: 3, corsia: 0, posto: 2, lato: 1 }),
    ).toBe(true);
    expect(
      bersaglioValido(s, PIANO_VUOTO, 1, "attacca", { uid: 2, corsia: 0, posto: 1, lato: 0 }),
    ).toBe(false);
    expect(
      bersaglioValido(s, PIANO_VUOTO, 1, "difendi", { uid: 2, corsia: 0, posto: 1, lato: 0 }),
    ).toBe(true);
    expect(bersaglioValido(s, PIANO_VUOTO, 1, "sposta", { corsia: 1, posto: 0, lato: 0 })).toBe(
      true,
    );
    expect(bersaglioValido(s, PIANO_VUOTO, 1, "sposta", { corsia: 2, posto: 0, lato: 0 })).toBe(
      false,
    );
  });

  test("il racconto nomina le carte, anche quelle appena schierate dal rivale", () => {
    const s = stato();
    const righe = racconto(s, [
      { t: "schiera", uid: 9, lato: 1, carta_view: carta("goku") },
      { t: "colpo", uid: 9, bersaglio: 1, n: 3 },
      { t: "caduta_base", lato: 0, corsia: 2 },
    ]);
    expect(righe[0]).toContain("GOKU");
    expect(righe[1]).toContain("MIA");
    expect(righe[2]).toContain("3");
  });

  test("una carta che ha lasciato il campo si nomina con i nomi visti prima", () => {
    const s = stato();
    expect(racconto(s, [{ t: "ritirata", uid: 42 }])[0]).toContain("?");
    expect(racconto(s, [{ t: "ritirata", uid: 42 }], { 42: "Brook" })[0]).toContain("Brook");
  });
});

describe("Duello a basi: spiegazioni per l'interfaccia", () => {
  test("motivoOrdine dice perché un ordine non si può dare", () => {
    const s = stato();
    expect(motivoOrdine(s, PIANO_VUOTO, 1, "attacca")).toBeNull();
    expect(motivoOrdine(s, PIANO_VUOTO, 2, "schiva")).toBe("schivaDiFila");
    s.corsie[0].posti[1][2] = null;
    expect(motivoOrdine(s, PIANO_VUOTO, 1, "attacca")).toBe("nessunNemico");
    const uno = { schiera: [], ordini: [{ tipo: "ritirata" as const, uid: 1 }] };
    expect(motivoOrdine(s, uno, 1, "schiva")).toBe("giaOrdinata");
    const due = {
      schiera: [],
      ordini: [
        { tipo: "ritirata" as const, uid: 1 },
        { tipo: "ritirata" as const, uid: 9 },
      ],
    };
    expect(motivoOrdine(s, due, 2, "ritirata")).toBe("finiti");
  });

  test("raccontoRicco dà tipo e lato di ogni riga; danniBasi somma i colpi alle basi", () => {
    const s = stato();
    const ev = [
      { t: "colpo", uid: 3, bersaglio: 1, n: 5 },
      { t: "base", lato: 0, corsia: 0, n: 6, vita: 18 },
      { t: "base", lato: 1, corsia: 2, n: 2, vita: 22 },
      { t: "base", lato: 0, corsia: 0, n: 1, vita: 17 },
    ];
    const r = raccontoRicco(s, ev);
    expect(r.map((x) => [x.tipo, x.lato])).toEqual([
      ["colpo", 1],
      ["base", 0],
      ["base", 1],
      ["base", 0],
    ]);
    expect(danniBasi(ev, 3)).toEqual([
      [7, 0],
      [0, 0],
      [0, 2],
    ]);
  });
});
