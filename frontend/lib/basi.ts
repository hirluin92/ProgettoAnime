/** Duello a basi (milestone 62): tipi delle viste e logica del piano del turno (pura, testata). */
import it from "@/i18n/it.json";

export interface CartaBasi {
  id: string;
  nome: string;
  anime: string;
  potenza: number;
  costo: number;
  testo_mossa: string;
  testo_passiva: string;
  immagine_url: string | null;
  rating: number;
  forma: string | null;
}

/** Una forma di un campione (milestone 67). */
export interface FormaBasi {
  id: string;
  nome: string;
  supplemento: number;
  aumento: number;
  potenza: number;
  annuncio: boolean;
  attesa: number;
  balzo: boolean;
  testo_effetto: string;
  testo_passiva: string;
  /** ritratto della forma (milestone 68), servito dal sito */
  immagine_url?: string | null;
}

export interface CampioneBasi {
  id: string;
  nome: string;
  forme: FormaBasi[];
}

export interface IstanzaBasi {
  uid: number;
  carta: CartaBasi;
  vita: number;
  puo_schivare: boolean;
  entrata: number;
  /** solo per le mie carte: la forma che può ancora prendere */
  forma?: FormaBasi | null;
  /** nome della forma annunciata, visibile a tutti e due */
  annunciata?: string | null;
  trasformata?: boolean;
}

export interface BaseBasi {
  vita: number;
  vita_max: number;
  caduta: boolean;
}

export interface CorsiaBasi {
  potere: string;
  testo_potere: string;
  basi: BaseBasi[]; // [mia, sua]
  posti: (IstanzaBasi | null)[][]; // [mia, sua][posto]
}

export interface StatoBasi {
  turno: number;
  turni_max: number;
  assedio_dal: number;
  energia: number;
  energia_rivale: number;
  riserva_max: number;
  ordini_max: number;
  mano: CartaBasi[];
  mano_rivale: number;
  mazzo: number[];
  corsie: CorsiaBasi[];
  finita: boolean;
  vincitore: number | null; // 0 = io
}

export type EventoBasi = Record<string, unknown> & { t: string };

export type TipoOrdine =
  "attacca" | "difendi" | "schiva" | "sposta" | "passa" | "ritirata" | "trasforma" | "annuncia";
export const TIPI_ORDINE: TipoOrdine[] = [
  "attacca",
  "difendi",
  "schiva",
  "sposta",
  "passa",
  "ritirata",
];
/** gli ordini della forma: si mostrano solo ai campioni (pulsante a parte) */
export const ORDINI_FORMA: TipoOrdine[] = ["trasforma", "annuncia"];
/** ordini che chiedono di toccare un bersaglio dopo averli scelti */
export const CON_BERSAGLIO: TipoOrdine[] = ["attacca", "difendi", "passa", "sposta"];

export interface SchieraBasi {
  carta: string;
  corsia: number;
  posto: number;
}
export interface OrdineBasi {
  tipo: TipoOrdine;
  uid: number;
  bersaglio?: number | null;
  corsia?: number | null;
  posto?: number | null;
}
export interface PianoBasi {
  schiera: SchieraBasi[];
  ordini: OrdineBasi[];
}

export interface MazzoBasi {
  id: string;
  nome: string;
  carte: CartaBasi[];
  campioni?: CampioneBasi[];
}

export interface BasiState {
  id: string;
  livello: string;
  stato: StatoBasi;
  mazzo_cpu: string;
}

export interface TurnoBasiOut {
  id: string;
  eventi: EventoBasi[];
  stato: StatoBasi;
  finita: boolean;
  vinto: boolean | null;
}

export const PIANO_VUOTO: PianoBasi = { schiera: [], ordini: [] };

export function trovaIstanza(stato: StatoBasi, uid: number): IstanzaBasi | null {
  for (const c of stato.corsie)
    for (const lato of c.posti) for (const x of lato) if (x?.uid === uid) return x;
  return null;
}

/** corsia e lato (0 = mio) della carta in campo */
export function dove(
  stato: StatoBasi,
  uid: number,
): { corsia: number; lato: number; posto: number } | null {
  for (let c = 0; c < stato.corsie.length; c++)
    for (let l = 0; l < 2; l++) {
      const p = stato.corsie[c].posti[l].findIndex((x) => x?.uid === uid);
      if (p >= 0) return { corsia: c, lato: l, posto: p };
    }
  return null;
}

export function energiaRimasta(stato: StatoBasi, piano: PianoBasi): number {
  const costo = (id: string) => stato.mano.find((c) => c.id === id)?.costo ?? 0;
  const forme = piano.ordini
    .filter((o) => ORDINI_FORMA.includes(o.tipo))
    .reduce((s, o) => s + (trovaIstanza(stato, o.uid)?.forma?.supplemento ?? 0), 0);
  return stato.energia - forme - piano.schiera.reduce((s, x) => s + costo(x.carta), 0);
}

/** Il mio posto è libero, tenendo conto del piano (chi esce o si sposta lo libera; chi arriva lo
 * occupa). */
export function postoLibero(
  stato: StatoBasi,
  piano: PianoBasi,
  corsia: number,
  posto: number,
): boolean {
  if (piano.schiera.some((x) => x.corsia === corsia && x.posto === posto)) return false;
  if (
    piano.ordini.some(
      (o) =>
        (o.tipo === "sposta" || o.tipo === "trasforma") && o.corsia === corsia && o.posto === posto,
    )
  )
    return false;
  const qui = stato.corsie[corsia].posti[0][posto];
  if (!qui) return true;
  return piano.ordini.some(
    (o) =>
      o.uid === qui.uid &&
      (o.tipo === "sposta" ||
        o.tipo === "passa" ||
        o.tipo === "ritirata" ||
        (o.tipo === "trasforma" && o.corsia != null)),
  );
}

/** Carte della mano non ancora schierate nel piano (le copie con lo stesso id contano una volta l'una). */
export function manoRimasta(stato: StatoBasi, piano: PianoBasi): CartaBasi[] {
  const usate = piano.schiera.map((x) => x.carta);
  return stato.mano.filter((c) => {
    const k = usate.indexOf(c.id);
    if (k >= 0) {
      usate.splice(k, 1);
      return false;
    }
    return true;
  });
}

export function puoSchierare(
  stato: StatoBasi,
  piano: PianoBasi,
  carta: CartaBasi,
  corsia: number,
  posto: number,
) {
  return postoLibero(stato, piano, corsia, posto) && carta.costo <= energiaRimasta(stato, piano);
}

/** Perché un ordine non si può dare (chiave di `it.basi.motivi`), o null se si può. */
export type MotivoOrdine =
  | "giaOrdinata"
  | "finiti"
  | "nessunNemico"
  | "nessunAlleato"
  | "schivaDiFila"
  | "nessunPosto"
  | "presto"
  | "energia";

export function motivoOrdine(
  stato: StatoBasi,
  piano: PianoBasi,
  uid: number,
  tipo: TipoOrdine,
): MotivoOrdine | null {
  if (ordinePossibile(stato, piano, uid, tipo)) return null;
  if (piano.ordini.some((o) => o.uid === uid)) return "giaOrdinata";
  if (piano.ordini.length >= stato.ordini_max) return "finiti";
  switch (tipo) {
    case "attacca":
      return "nessunNemico";
    case "difendi":
    case "passa":
      return "nessunAlleato";
    case "schiva":
      return "schivaDiFila";
    case "trasforma":
    case "annuncia": {
      const ist = trovaIstanza(stato, uid);
      if (ist?.forma && stato.turno - ist.entrata < ist.forma.attesa) return "presto";
      return "energia";
    }
    default:
      return "nessunPosto";
  }
}

/** Il campione può prendere la sua forma in questo turno (ordine del tipo giusto)? */
export function formaPossibile(stato: StatoBasi, piano: PianoBasi, ist: IstanzaBasi): boolean {
  const f = ist.forma;
  if (!f) return false;
  if (stato.turno - ist.entrata < f.attesa) return false;
  return f.supplemento <= energiaRimasta(stato, piano);
}

/** I posti liberi in cui la forma può balzare (Gear 4). */
export function puoBalzare(stato: StatoBasi, piano: PianoBasi, uid: number): boolean {
  const d = dove(stato, uid);
  if (!d) return false;
  return [d.corsia - 1, d.corsia + 1].some(
    (c) =>
      c >= 0 && c < stato.corsie.length && [0, 1, 2].some((p) => postoLibero(stato, piano, c, p)),
  );
}

/** Si può dare questo ordine (senza bersaglio) a questa carta? */
export function ordinePossibile(
  stato: StatoBasi,
  piano: PianoBasi,
  uid: number,
  tipo: TipoOrdine,
): boolean {
  const d = dove(stato, uid);
  const ist = trovaIstanza(stato, uid);
  if (!d || !ist || d.lato !== 0) return false;
  if (piano.ordini.some((o) => o.uid === uid)) return false;
  if (piano.ordini.length >= stato.ordini_max) return false;
  const posti = stato.corsie[d.corsia].posti;
  const alleati = posti[0].filter((x) => x && x.uid !== uid).length;
  switch (tipo) {
    case "attacca":
      return posti[1].some(Boolean);
    case "difendi":
    case "passa":
      return alleati > 0;
    case "schiva":
      return ist.puo_schivare;
    case "sposta":
      return [d.corsia - 1, d.corsia + 1].some(
        (c) =>
          c >= 0 &&
          c < stato.corsie.length &&
          [0, 1, 2].some((p) => postoLibero(stato, piano, c, p)),
      );
    case "ritirata":
      return true;
    case "trasforma":
    case "annuncia":
      return (
        !!ist.forma &&
        ist.forma.annuncio === (tipo === "annuncia") &&
        formaPossibile(stato, piano, ist)
      );
  }
}

/** Il bersaglio toccato va bene per l'ordine scelto? `lato` 0 = mio, 1 = rivale. */
export function bersaglioValido(
  stato: StatoBasi,
  piano: PianoBasi,
  uid: number,
  tipo: TipoOrdine,
  bersaglio: { uid?: number; corsia: number; posto: number; lato: number },
): boolean {
  const d = dove(stato, uid);
  if (!d) return false;
  if (tipo === "attacca")
    return bersaglio.lato === 1 && bersaglio.corsia === d.corsia && !!bersaglio.uid;
  if (tipo === "difendi" || tipo === "passa")
    return (
      bersaglio.lato === 0 &&
      bersaglio.corsia === d.corsia &&
      !!bersaglio.uid &&
      bersaglio.uid !== uid
    );
  if (tipo === "sposta" || tipo === "trasforma")
    return (
      bersaglio.lato === 0 &&
      Math.abs(bersaglio.corsia - d.corsia) === 1 &&
      postoLibero(stato, piano, bersaglio.corsia, bersaglio.posto)
    );
  return false;
}

/** nomi delle carte per uid, dal campo e dagli eventi di schieramento */
export function nomiCarte(stato: StatoBasi, eventi: EventoBasi[]): Record<number, string> {
  const nomi: Record<number, string> = {};
  for (const e of eventi)
    if (e.t === "schiera" && e.carta_view) nomi[e.uid as number] = (e.carta_view as CartaBasi).nome;
  for (const c of stato.corsie)
    for (const l of c.posti) for (const x of l) if (x) nomi[x.uid] = x.carta.nome;
  return nomi;
}

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/** Il racconto del turno in italiano: una riga per evento che conta. `noti`: nomi visti nei turni
 * prima (una carta ritirata o caduta non è più in campo). */
/** Una riga del racconto: il testo, che cosa è successo e di chi è (0 = tuo, 1 = rivale). */
export interface RigaRacconto {
  testo: string;
  tipo:
    | "schiera"
    | "colpo"
    | "colpoBase"
    | "schiva"
    | "difesa"
    | "cade"
    | "base"
    | "cadutaBase"
    | "movimento"
    | "potere"
    | "forma"
    | "fine";
  lato: number | null;
}

export function raccontoRicco(
  stato: StatoBasi,
  eventi: EventoBasi[],
  noti: Record<number, string> = {},
): RigaRacconto[] {
  const E = it.basi.ev;
  const nomi = { ...noti, ...nomiCarte(stato, eventi) };
  const nome = (uid: unknown) => nomi[uid as number] ?? "?";
  const di = (lato: unknown) => (lato === 0 ? it.basi.di.tu : it.basi.di.lui);
  const chi = (lato: unknown) => (lato === 0 ? it.basi.tu : it.basi.lui);
  // di chi è una carta: dal campo di adesso o dagli eventi che lo dicono
  const lati: Record<number, number> = {};
  for (const e of eventi)
    if (typeof e.uid === "number" && typeof e.lato === "number") lati[e.uid] = e.lato;
  const latoDi = (uid: unknown): number | null =>
    lati[uid as number] ?? dove(stato, uid as number)?.lato ?? null;
  const out: RigaRacconto[] = [];
  const r = (tipo: RigaRacconto["tipo"], testo: string, lato: number | null) =>
    out.push({ tipo, testo, lato });
  for (const e of eventi) {
    const corsia = Number(e.corsia ?? 0) + 1;
    switch (e.t) {
      case "schiera":
        r("schiera", fmt(E.schiera, { chi: chi(e.lato), carta: nome(e.uid) }), Number(e.lato));
        break;
      case "colpo":
        if (e.base)
          r("colpoBase", fmt(E.colpoBase, { carta: nome(e.uid), n: Number(e.n) }), latoDi(e.uid));
        else
          r(
            "colpo",
            fmt(E.colpo, { carta: nome(e.uid), bersaglio: nome(e.bersaglio), n: Number(e.n) }),
            latoDi(e.uid),
          );
        break;
      case "danno":
        if (e.schivata) r("schiva", fmt(E.schivata, { carta: nome(e.uid) }), latoDi(e.uid));
        else if (e.protetta) r("difesa", fmt(E.protetta, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "difende":
        r("difesa", fmt(E.difende, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "cade":
        r("cade", fmt(E.cade, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "base":
        r(
          "base",
          fmt(E.base, {
            di: di(e.lato === 0 ? 0 : 1),
            corsia,
            n: Number(e.n),
            vita: Number(e.vita),
          }),
          e.lato === 0 ? 0 : 1,
        );
        break;
      case "sposta":
        r(
          "movimento",
          fmt(E.sposta, { carta: nome(e.uid), corsia: Number(e.a) + 1 }),
          latoDi(e.uid),
        );
        break;
      case "passa":
        r("movimento", fmt(E.passa, { carta: nome(e.uid), n: Number(e.n) }), latoDi(e.uid));
        break;
      case "ritirata":
        r("movimento", fmt(E.ritirata, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "caduta_base":
        r("cadutaBase", fmt(E.caduta_base, { di: di(e.lato), corsia }), Number(e.lato));
        break;
      case "esegue":
        r("cade", fmt(E.esegue, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "potere":
        r(
          "potere",
          fmt(E.potere, {
            potere: (it.basi.poteri as Record<string, string>)[String(e.potere)] ?? "",
          }),
          typeof e.lato === "number" ? e.lato : null,
        );
        break;
      case "trasforma":
        r(
          "forma",
          fmt(E.trasforma, { carta: nome(e.uid), forma: String(e.nome ?? ""), n: Number(e.n) }),
          Number(e.lato),
        );
        break;
      case "annuncia":
        r(
          "forma",
          fmt(E.annuncia, { carta: nome(e.uid), forma: String(e.nome ?? "") }),
          Number(e.lato),
        );
        break;
      case "fine":
        r("fine", E.fine, null);
        break;
    }
  }
  return out;
}

export function racconto(
  stato: StatoBasi,
  eventi: EventoBasi[],
  noti: Record<number, string> = {},
): string[] {
  return raccontoRicco(stato, eventi, noti).map((x) => x.testo);
}

/** Danni presi da ogni base nell'ultimo turno: [corsia][lato] (0 = tua). */
export function danniBasi(eventi: EventoBasi[], corsie: number): number[][] {
  const d = Array.from({ length: corsie }, () => [0, 0]);
  for (const e of eventi)
    if (e.t === "base") d[Number(e.corsia ?? 0)][e.lato === 0 ? 0 : 1] += Number(e.n);
  return d;
}
