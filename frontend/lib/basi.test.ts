import { describe, expect, it as test } from "vitest";
import {
  PIANO_VUOTO,
  bersaglioValido,
  danniBasi,
  colpoPrevisto,
  motivoOrdine,
  motivoTrappola,
  previstoDi,
  raccontoRicco,
  senzaBersaglio,
  uidNuova,
  energiaRimasta,
  manoRimasta,
  motivoSchiera,
  ordinePossibile,
  passiTurno,
  postoLibero,
  puoScartare,
  puoSchierare,
  tributiPossibili,
  racconto,
  type CartaBasi,
  type IstanzaBasi,
  type StatoBasi,
} from "./basi";

const carta = (id: string, costo = 2, vita = 4, attiva: Partial<CartaBasi> = {}): CartaBasi => ({
  id,
  nome: id.toUpperCase(),
  anime: "x",
  ruolo: "attaccante",
  costo,
  att: 3,
  dif: 1,
  vita,
  passiva: "",
  testo_passiva: "",
  attiva: "Colpo",
  testo_attiva: "3 danni a un nemico della corsia.",
  costo_attiva: 1,
  bersaglio_attiva: "nemico",
  immagine_url: null,
  rating: 70,
  forma: null,
  ...attiva,
});
const ist = (uid: number, id: string): IstanzaBasi => ({
  uid,
  carta: carta(id),
  vita: 4,
  vita_max: 4,
  att: 3,
  dif: 1,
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
  corsie[0].posti[0][1] = ist(2, "alleata");
  corsie[0].posti[1][2] = ist(3, "nemica");
  return {
    turno: 2,
    turni_max: 12,
    assedio_dal: 10,
    energia: 3,
    energia_rivale: 3,
    ordini_max: 2,
    iniziativa: 0,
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

  test("un posto si libera con sposta o ritirata e si occupa con chi arriva", () => {
    const s = stato();
    expect(postoLibero(s, PIANO_VUOTO, 0, 0)).toBe(false);
    const p = { schiera: [], ordini: [{ tipo: "ritirata" as const, uid: 1 }] };
    expect(postoLibero(s, p, 0, 0)).toBe(true);
    const q = { schiera: [], ordini: [{ tipo: "sposta" as const, uid: 1, corsia: 1, posto: 2 }] };
    expect(postoLibero(s, q, 1, 2)).toBe(false);
  });

  test("ordini possibili: abilità con l'energia che serve, al massimo due ordini", () => {
    const s = stato();
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "abilita")).toBe(true);
    const povero = { ...s, energia: 0 };
    expect(ordinePossibile(povero, PIANO_VUOTO, 1, "abilita")).toBe(false);
    expect(motivoOrdine(povero, PIANO_VUOTO, 1, "abilita")).toBe("energia");
    const p = { schiera: [], ordini: [{ tipo: "abilita" as const, uid: 1, bersaglio: 3 }] };
    expect(energiaRimasta(s, p)).toBe(2);
    // con un solo nemico nella pista «attacca» non cambierebbe nulla: serve una scelta vera
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "attacca")).toBe(false);
    s.corsie[0].posti[1][0] = ist(4, "altra");
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "attacca")).toBe(true);
    expect(ordinePossibile(s, PIANO_VUOTO, 3, "ritirata")).toBe(false); // carta del rivale
    const due = {
      schiera: [],
      ordini: [
        { tipo: "difendi" as const, uid: 1, bersaglio: 2 },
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
    // l'abilità su un nemico vuole un nemico della corsia
    expect(
      bersaglioValido(s, PIANO_VUOTO, 1, "abilita", { uid: 3, corsia: 0, posto: 2, lato: 1 }),
    ).toBe(true);
    expect(
      bersaglioValido(s, PIANO_VUOTO, 1, "abilita", { uid: 2, corsia: 0, posto: 1, lato: 0 }),
    ).toBe(false);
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
    expect(motivoOrdine(s, PIANO_VUOTO, 1, "attacca")).toBe("inutile"); // un solo nemico
    s.corsie[0].posti[1][0] = ist(4, "altra");
    expect(motivoOrdine(s, PIANO_VUOTO, 1, "attacca")).toBeNull();
    s.corsie[0].posti[1][0] = null;
    s.corsie[0].posti[1][2] = null;
    expect(motivoOrdine(s, PIANO_VUOTO, 1, "attacca")).toBe("nessunNemico");
    const uno = { schiera: [], ordini: [{ tipo: "ritirata" as const, uid: 1 }] };
    expect(motivoOrdine(s, uno, 1, "difendi")).toBe("giaOrdinata");
    const due = {
      schiera: [],
      ordini: [
        { tipo: "ritirata" as const, uid: 1 },
        { tipo: "ritirata" as const, uid: 9 },
      ],
    };
    expect(motivoOrdine(s, due, 2, "ritirata")).toBe("finiti");
  });

  test("il racconto dice chi prende l'energia del Torneo e che la lava brucia", () => {
    const s = stato();
    const righe = racconto(s, [
      { t: "potere", lato: 0, potere: "torneo", corsia: 1 },
      { t: "danno", uid: 7, n: 1, vita: 3, fonte: "lava" },
    ]);
    expect(righe[0]).toBe("Torneo, pista 2: Tu +1 energia al prossimo turno.");
    expect(righe[1]).toContain("(lava)");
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

describe("trasformazioni (milestone 67)", () => {
  const forma = (supplemento: number, attesa = 1) => ({
    id: "mia--forma",
    nome: "Forma",
    supplemento,
    aumento: 3,
    att: 6,
    dif: 2,
    vita: 7,
    attesa,
    passiva: "",
    testo_passiva: "",
    attiva: "",
    testo_attiva: "",
  });
  const conForma = (f: ReturnType<typeof forma>) => {
    const s = stato();
    s.corsie[0].posti[0][0] = { ...ist(1, "mia"), forma: f };
    return s;
  };

  test("il supplemento si toglie dall'energia; serve abbastanza energia", () => {
    const s = conForma(forma(2));
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "trasforma")).toBe(true);
    const piano = { schiera: [], ordini: [{ tipo: "trasforma" as const, uid: 1 }] };
    expect(energiaRimasta(s, piano)).toBe(1);
    expect(motivoOrdine(conForma(forma(4)), PIANO_VUOTO, 1, "trasforma")).toBe("energia");
  });

  test("attesa in campo", () => {
    const s = conForma(forma(1));
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "trasforma")).toBe(true);
    expect(motivoOrdine(conForma(forma(0, 2)), PIANO_VUOTO, 1, "trasforma")).toBe("presto");
    // chi non ha forma non riceve l'ordine
    expect(ordinePossibile(s, PIANO_VUOTO, 2, "trasforma")).toBe(false);
  });

  test("racconto di trasformazione, abilità, sfondamento e iniziativa", () => {
    const righe = raccontoRicco(stato(), [
      { t: "turno", turno: 3, iniziativa: 1 },
      { t: "trasforma", uid: 1, lato: 0, nome: "Gear 4", n: 4 },
      { t: "abilita", uid: 3, lato: 1, tipo: "colpo", nome: "Pugno di fuoco", bersaglio: 1 },
      { t: "sfonda", uid: 1, n: 2 },
    ]);
    expect(righe.map((r) => r.tipo)).toEqual(["turno", "forma", "abilita", "colpoBase"]);
    expect(righe[0].testo).toContain("Turno 3");
    expect(righe[1].testo).toContain("si trasforma: Gear 4");
    expect(righe[2].testo).toContain("Pugno di fuoco su MIA");
    expect(righe[3].testo).toContain("2 di avanzo");
  });
});

describe("Duello a basi: turno a fasi", () => {
  test("base semplice: il conto del colpo va sopra la carta colpita e nel racconto", () => {
    const prima = stato();
    const dopo = stato();
    dopo.turno = 3;
    const eventi = [
      { t: "turno", turno: 2, iniziativa: 0 },
      { t: "colpo", uid: 3, bersaglio: 1, n: 3, base: false, att: 5, dif: 2 },
      { t: "danno", uid: 1, n: 3, vita: 1, fonte: "colpo" },
      { t: "colpo", uid: 1, bersaglio: 3, n: 1, base: false, att: 1, dif: 2 },
      { t: "danno", uid: 3, n: 1, vita: 3, fonte: "colpo" },
    ];
    const { passi } = passiTurno(prima, dopo, eventi);
    expect(passi[0].conto).toBe("5 − 2 = 3");
    expect(passi[0].segni).toEqual({ 1: "−3" });
    expect(passi[0].contoSu).toBe(1);
    // sotto il minimo il conto non torna: sulla carta resta il danno, la barra dice «almeno 1»
    expect(passi[1].conto).toBe("1 − 2: almeno 1");
    expect(passi[1].segni).toEqual({ 3: "−1" });
    expect(passi[1].contoSu).toBeUndefined();
    // chi difende un alleato può parare tutto: nessun danno, e la barra dice «parato»
    const parata = [
      { t: "turno", turno: 2, iniziativa: 0 },
      { t: "difende", uid: 1, per: 2 },
      { t: "colpo", uid: 3, bersaglio: 1, n: 0, base: false, att: 3, dif: 3 },
    ];
    expect(passiTurno(prima, dopo, parata).passi.map((p) => p.conto)).toContain("3 − 3: parato");
    expect(racconto(prima, parata).join(" ")).toContain("parato");
    expect(racconto(prima, [{ t: "ritirata", uid: 1, n: 2 }])[0]).toContain("+2 energia");
  });

  test("i colpi diventano passi, chi cade lascia il KO dove stava", () => {
    const prima = stato();
    const dopo = stato();
    dopo.turno = 3;
    dopo.corsie[0].posti[1][2] = null; // la nemica è caduta
    dopo.corsie[0].posti[0][0] = { ...ist(1, "mia"), vita: 2 };
    dopo.corsie[0].basi = [base, { ...base, vita: 21 }];
    const eventi = [
      { t: "turno", turno: 2, iniziativa: 0 },
      { t: "colpo", uid: 3, bersaglio: 1, n: 2, base: false },
      { t: "danno", uid: 1, n: 2, vita: 2, fonte: "colpo" },
      { t: "colpo", uid: 1, bersaglio: 3, n: 7, base: false },
      { t: "danno", uid: 3, n: 4, vita: 0, fonte: "colpo" },
      { t: "cade", uid: 3, lato: 1, corsia: 0, posto: 2, carta: "nemica" },
      { t: "sfonda", uid: 1, n: 3 },
      { t: "base", lato: 1, corsia: 0, n: 3, vita: 21 },
    ];
    const { passi, cadute } = passiTurno(prima, dopo, eventi);
    expect(cadute).toEqual([{ uid: 3, lato: 1, corsia: 0, posto: 2, carta: null }]);
    expect(passi).toHaveLength(2);
    // primo colpo: la nemica colpisce la mia, nessuno cade ancora
    expect(passi[0].attacca).toBe(3);
    expect(passi[0].segni).toEqual({ 1: "−2" });
    expect(passi[0].vita[1]).toBe(2);
    expect(passi[0].vita[3]).toBe(4);
    expect(passi[0].ko).toEqual([]);
    expect(passi[0].basiVita[0][1]).toBe(24);
    // secondo colpo: la mia abbatte la nemica e sfonda sulla base
    expect(passi[1].colpiti).toEqual([3]);
    expect(passi[1].ko).toEqual([3]);
    expect(passi[1].basi[0][1]).toBe(3);
    expect(passi[1].basiVita[0][1]).toBe(21);
  });

  test("senza lo stato del turno prima non si rivede niente", () => {
    const dopo = stato();
    dopo.turno = 3;
    expect(passiTurno(null, dopo, [{ t: "colpo", uid: 1 }]).passi).toEqual([]);
    expect(passiTurno(stato(), stato(), [{ t: "colpo", uid: 1 }]).passi).toEqual([]);
  });
});

describe("Duello a basi: capire il turno (milestone 87)", () => {
  test("il racconto dice i danni veri e perché sono meno di Attacco meno Difesa", () => {
    const s = stato();
    const righe = racconto(s, [
      { t: "colpo", uid: 1, bersaglio: 3, n: 4, base: false },
      { t: "colpo", uid: 1, bersaglio: 3, n: 3, pieno: 5, motivi: ["riflessi"], base: false },
      { t: "colpo", uid: 1, bersaglio: 3, n: 0, pieno: 2, motivi: ["riflessi"], base: false },
      { t: "abilita_persa", uid: 3, lato: 1, n: 3, motivo: "stordita" },
      { t: "trasforma", uid: 1, lato: 0, nome: "Gear 4", n: 0, vita: 4 },
    ]);
    expect(righe[0]).toBe("MIA colpisce NEMICA: 4 danni.");
    expect(righe[1]).toBe("MIA colpisce NEMICA: 3 danni invece di 5 (riflessi).");
    expect(righe[2]).toBe("MIA colpisce NEMICA: nessun danno (riflessi).");
    expect(righe[3]).toContain("NEMICA è stordita");
    expect(righe[3]).toContain("3 energia tornano");
    expect(righe[4]).toBe("MIA si trasforma: Gear 4!"); // niente «+0 Vita»
    const uno = racconto(s, [{ t: "colpo", uid: 1, bersaglio: 3, n: 1, base: false }]);
    expect(uno[0]).toBe("MIA colpisce NEMICA: 1 danno."); // al singolare
  });

  test("l'anteprima dice quanta Vita perderebbe ogni carta, chi cadrebbe e chi colpisce chi", () => {
    const a = {
      turno: 3,
      danni: { "1": 2, "3": 5, "2": -1 },
      cadono: [3],
      nuove: { "9": [1, 2] },
      colpi: [
        { uid: 1, bersaglio: 3, corsia: 0, n: 5 },
        { uid: 9, bersaglio: null, corsia: 1, n: 4 },
      ],
      basi: [
        [0, 0],
        [0, 4],
        [0, 0],
      ],
      basi_cadute: [],
    };
    expect(previstoDi(a, 1)).toEqual({ danni: 2, cade: false });
    expect(previstoDi(a, 3)).toEqual({ danni: 5, cade: true });
    expect(previstoDi(a, 2)).toBeNull(); // curata: nessun danno da segnalare
    expect(previstoDi(a, 7)).toBeNull();
    expect(previstoDi(null, 1)).toBeNull();
    expect(uidNuova(a, 1, 2)).toBe(9);
    expect(uidNuova(a, 0, 0)).toBeUndefined();
    expect(colpoPrevisto(a, 9)).toEqual({ uid: 9, bersaglio: null, corsia: 1, n: 4 });
    expect(colpoPrevisto(a, 2)).toBeUndefined(); // non colpisce
  });
});

describe("Duello a basi: trappole coperte (milestone 93)", () => {
  test("le trappole costano energia, una volta a partita e una per pista", () => {
    const s = stato();
    const t = (tipo: string, costo: number, usata = false) => ({
      tipo,
      nome: tipo,
      testo: "",
      costo,
      usata,
    });
    s.trappole = [t("imboscata", 2), t("muro", 2), t("finta", 0), t("sostituzione", 1, true)];
    s.corsie[2].trappola_mia = "sostituzione";
    expect(motivoTrappola(s, PIANO_VUOTO, "imboscata", 0)).toBeNull();
    expect(motivoTrappola(s, PIANO_VUOTO, "sostituzione", 0)).toBe("usata");
    expect(motivoTrappola(s, PIANO_VUOTO, "imboscata", 2)).toBe("pista");
    const p = { ...PIANO_VUOTO, trappole: [{ tipo: "imboscata", corsia: 0 }] };
    expect(energiaRimasta(s, p)).toBe(1);
    expect(motivoTrappola(s, p, "imboscata", 1)).toBe("usata");
    expect(motivoTrappola(s, p, "finta", 0)).toBe("pista");
    expect(motivoTrappola(s, p, "muro", 1)).toBe("energia");
    expect(motivoTrappola(s, p, "finta", 1)).toBeNull();
  });

  test("il racconto dice le trappole senza svelare quella del rivale", () => {
    const s = stato();
    const righe = racconto(s, [
      { t: "trappola", lato: 0, corsia: 1, tipo: "muro" },
      { t: "trappola", lato: 1, corsia: 2 },
      { t: "scatta", lato: 1, corsia: 0, tipo: "imboscata", uid: 1 },
      { t: "scatta", lato: 0, corsia: 1, tipo: "muro" },
    ]);
    expect(righe).toEqual([
      "Metti una trappola coperta in pista 2: Muro.",
      "Il rivale mette una carta coperta in pista 3.",
      "Scatta la trappola del rivale in pista 1: Imboscata! MIA ci cade dentro.",
      "Scatta la tua trappola in pista 2: Muro! Il colpo alla base è annullato.",
    ]);
  });
});

describe("Duello a basi: regole di prova «posizioni» (milestone 98)", () => {
  const prova = (): StatoBasi => ({ ...stato(), posizioni: true, ordini_max: 9 });

  test("mettersi in difesa e tornare in attacco sono ordini anche senza bersaglio", () => {
    const s = prova();
    // la carta 1 è in attacco, con un'alleata nella pista e un solo nemico
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "difendi")).toBe(true);
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "attacca")).toBe(false); // lo colpisce già
    // c'è un'alleata da coprire: si sceglie toccando lei, o la carta stessa per stare solo in difesa
    expect(senzaBersaglio(s, 1, "difendi")).toBe(false);
    const io = { uid: 1, corsia: 0, posto: 0, lato: 0 };
    expect(bersaglioValido(s, PIANO_VUOTO, 1, "difendi", io)).toBe(true);
    expect(bersaglioValido(stato(), PIANO_VUOTO, 1, "difendi", io)).toBe(false);
    // in difesa: «Attacca» la riporta in attacco, subito se c'è al più un nemico
    s.corsie[0].posti[0][0]!.guardia = true;
    expect(ordinePossibile(s, PIANO_VUOTO, 1, "attacca")).toBe(true);
    expect(senzaBersaglio(s, 1, "attacca")).toBe(true);
    expect(bersaglioValido(s, PIANO_VUOTO, 1, "difendi", io)).toBe(false);
    // una carta sola nella sua pista si mette in difesa senza toccare altro
    s.corsie[1].posti[0][0] = ist(9, "sola");
    expect(senzaBersaglio(s, 9, "difendi")).toBe(true);
    // con le regole del gioco niente di tutto questo
    expect(senzaBersaglio(stato(), 1, "difendi")).toBe(false);
  });

  test("gli ordini non hanno più il tetto di due", () => {
    const s = prova();
    const due = {
      ...PIANO_VUOTO,
      ordini: [
        { tipo: "ritirata" as const, uid: 2 },
        { tipo: "ritirata" as const, uid: 7 },
      ],
    };
    expect(ordinePossibile(s, due, 1, "ritirata")).toBe(true);
    expect(ordinePossibile(stato(), due, 1, "ritirata")).toBe(false);
  });

  test("il racconto dice la posizione, lo scudo e il colpo fermato", () => {
    const s = prova();
    const righe = racconto(s, [
      { t: "schiera", uid: 1, lato: 0, guardia: true },
      { t: "posizione", uid: 2, guardia: true },
      { t: "posizione", uid: 2, guardia: false },
      { t: "colpo", uid: 3, bersaglio: 1, n: 0, base: false, att: 5, dif: 7, scudo: 7 },
      { t: "colpo", uid: 3, bersaglio: 1, n: 3, base: false, att: 5, dif: 2, scudo: 7 },
      { t: "argine", uid: 1, n: 2, corsia: 0 },
    ]);
    expect(righe).toEqual([
      "Tu schiera MIA in difesa.",
      "ALLEATA si mette in difesa.",
      "ALLEATA torna in attacco.",
      "NEMICA colpisce MIA: 5 contro scudo 7. Nessun danno.",
      "NEMICA colpisce MIA: 5 contro scudo 2 = 3 danni. Lo scudo del turno era 7: altri colpi lo avevano già consumato.",
      "MIA cade in difesa: 2 di avanzo non passano alla base.",
    ]);
  });

  test("milestone 99: il racconto dice quando lo scudo assorbe una mossa", () => {
    const righe = racconto(prova(), [
      { t: "scudo", uid: 1, n: 3, passa: 0 },
      { t: "scudo", uid: 1, n: 5, passa: 2 },
    ]);
    expect(righe).toEqual([
      "Lo scudo di MIA assorbe 3 della mossa: ai colpi di questo turno ne resta meno.",
      "Lo scudo di MIA assorbe 5 della mossa, il resto passa.",
    ]);
  });

  test("milestone 100: una carta per turno, e forti e campioni chiedono un tributo", () => {
    const s: StatoBasi = { ...prova(), tributi: true, scala: 500, energia: 0 };
    const libera = { ...carta("libera"), tributi: 0 };
    const forte = { ...carta("forte", 4), tributi: 1 };
    s.mano = [libera, forte];
    // niente energia: non costa niente, ma se ne schiera una sola
    expect(energiaRimasta(s, PIANO_VUOTO)).toBeGreaterThan(50);
    expect(puoSchierare(s, PIANO_VUOTO, libera, 1, 0)).toBe(true);
    const una = { ...PIANO_VUOTO, schiera: [{ carta: "libera", corsia: 1, posto: 0 }] };
    expect(puoSchierare(s, una, forte, 1, 1)).toBe(false);
    expect(motivoSchiera(s, una, forte)).toBe("unaPerTurno");
    // la forte vuole un tributo: senza non entra, con sì, anche al posto della carta sacrificata
    expect(puoSchierare(s, PIANO_VUOTO, forte, 1, 0)).toBe(false);
    expect(puoSchierare(s, PIANO_VUOTO, forte, 1, 0, [1])).toBe(true);
    expect(postoLibero(s, PIANO_VUOTO, 0, 0)).toBe(false);
    expect(puoSchierare(s, PIANO_VUOTO, forte, 0, 0, [1])).toBe(true);
    expect(puoSchierare(s, PIANO_VUOTO, forte, 0, 1, [1])).toBe(false); // lì c'è ALLEATA
    expect(puoSchierare(s, PIANO_VUOTO, libera, 1, 0, [1])).toBe(false); // non ne chiede
    expect(motivoSchiera(s, PIANO_VUOTO, forte)).toBeNull();
    // chi è sacrificato nel piano non riceve ordini e non si sacrifica due volte
    const piano = {
      ...PIANO_VUOTO,
      schiera: [{ carta: "forte", corsia: 0, posto: 0, tributi: [1] }],
    };
    expect(ordinePossibile(s, piano, 1, "ritirata")).toBe(false);
    expect(motivoOrdine(s, piano, 1, "ritirata")).toBe("tributo");
    expect(ordinePossibile(s, piano, 2, "ritirata")).toBe(true);
    expect(tributiPossibili(s, piano).map((x) => x.uid)).toEqual([2]);
    // senza carte in campo la forte resta in mano
    const vuoto: StatoBasi = {
      ...s,
      corsie: s.corsie.map((c) => ({ ...c, posti: [[null, null, null], c.posti[1]] })),
    };
    expect(motivoSchiera(vuoto, PIANO_VUOTO, forte)).toBe("tributi");
    expect(motivoSchiera(vuoto, PIANO_VUOTO, libera)).toBeNull();
    // con l'energia niente di tutto questo
    expect(motivoSchiera(prova(), una, forte)).toBeNull();
  });

  test("milestone 100: il racconto dice il tributo e il Torneo senza energia", () => {
    const s: StatoBasi = { ...prova(), tributi: true };
    const nuova = { ...carta("goku"), nome: "Son Goku" };
    const righe = racconto(s, [
      { t: "tributo", uid: 1, lato: 0, per: "goku" },
      { t: "schiera", uid: 9, lato: 0, carta: "goku", carta_view: nuova },
      { t: "potere", potere: "torneo", lato: 0, corsia: 1 },
      { t: "ritirata", uid: 2, lato: 0 },
    ]);
    expect(righe).toEqual([
      "Tu sacrifica MIA per schierare Son Goku.",
      "Tu schiera Son Goku.",
      "Torneo, pista 2: Tu pesca una carta.",
      "ALLEATA si ritira.",
    ]);
  });

  test("milestone 101: una scarsa con l'effetto dalla mano si scarta su una carta in campo", () => {
    const s: StatoBasi = { ...prova(), tributi: true, effetti: true };
    const medico: CartaBasi = { ...carta("medico"), effetto: "Soccorso", effetto_mano: "alleato" };
    const ombra: CartaBasi = { ...carta("ombra"), effetto: "Blocco", effetto_mano: "nemico" };
    const muro: CartaBasi = { ...carta("muro"), effetto: "Baluardo", effetto_mano: null };
    s.mano = [medico, ombra, muro];
    const mia = s.corsie[0].posti[0][0];
    const sua = s.corsie[0].posti[1][2];
    // chi cura vuole una mia carta, chi blocca un nemico; chi non ha l'effetto dalla mano niente
    expect(puoScartare(s, PIANO_VUOTO, medico, mia, 0)).toBe(true);
    expect(puoScartare(s, PIANO_VUOTO, medico, sua, 1)).toBe(false);
    expect(puoScartare(s, PIANO_VUOTO, ombra, sua, 1)).toBe(true);
    expect(puoScartare(s, PIANO_VUOTO, ombra, mia, 0)).toBe(false);
    expect(puoScartare(s, PIANO_VUOTO, muro, mia, 0)).toBe(false);
    expect(puoScartare(s, PIANO_VUOTO, medico, null, 0)).toBe(false);
    // uno solo per turno, e la carta scartata esce dalla mano; schierarne un'altra resta possibile
    const piano = { ...PIANO_VUOTO, scarti: [{ carta: "medico", bersaglio: 1 }] };
    expect(puoScartare(s, piano, ombra, sua, 1)).toBe(false);
    expect(manoRimasta(s, piano).map((c) => c.id)).toEqual(["ombra", "muro"]);
    expect(motivoSchiera(s, piano, muro)).toBeNull();
    expect(puoSchierare(s, piano, muro, 1, 0)).toBe(true);
    // dopo aver schierato si può ancora scartare; chi sarà sacrificato non si aiuta
    const una = { ...PIANO_VUOTO, schiera: [{ carta: "muro", corsia: 1, posto: 0 }] };
    expect(puoScartare(s, una, medico, mia, 0)).toBe(true);
    const sacr = { ...PIANO_VUOTO, schiera: [{ carta: "x", corsia: 0, posto: 0, tributi: [1] }] };
    expect(puoScartare(s, sacr, medico, mia, 0)).toBe(false);
    // con le altre regole non si scarta
    expect(puoScartare({ ...s, effetti: false }, PIANO_VUOTO, medico, mia, 0)).toBe(false);
  });

  test("milestone 101: il racconto dice gli effetti delle carte scarse", () => {
    const s: StatoBasi = { ...prova(), tributi: true, effetti: true };
    const medico = { ...carta("medico"), nome: "Sakura", effetto: "Soccorso" };
    const righe = racconto(s, [
      {
        t: "scarto",
        lato: 0,
        carta: "medico",
        tipo: "mano_cura",
        bersaglio: 1,
        n: 1000,
        carta_view: medico,
      },
      {
        t: "scarto",
        lato: 1,
        carta: "ombra",
        tipo: "mano_blocca",
        bersaglio: 1,
        n: 0,
        carta_view: carta("ombra"),
      },
      { t: "effetto", tipo: "pesca", uid: 2, lato: 0 },
      { t: "effetto", tipo: "sprone", uid: 2, lato: 0, per: 1, n: 300 },
      { t: "effetto", tipo: "agguato", uid: 1, lato: 0, per: 3, n: 1000 },
      { t: "tributo", uid: 2, lato: 0, per: "goku", torna: true },
      { t: "schiera", uid: 9, lato: 0, carta: "goku", carta_view: carta("goku") },
    ]);
    expect(righe).toEqual([
      "Tu scarta Sakura: MIA recupera 1000 Vita.",
      "Rivale scarta OMBRA: MIA in questo turno non colpisce e non usa la mossa.",
      "ALLEATA entra: Tu pesca una carta.",
      "ALLEATA cade: MIA ha +300 Attacco finché resta in campo.",
      "Agguato di MIA: NEMICA perde 1000 Vita.",
      "Tu sacrifica ALLEATA per schierare GOKU: ALLEATA torna in mano.",
      "Tu schiera GOKU.",
    ]);
  });
});
