import type { Premio } from "@/lib/profile";
import type { RankedEsito } from "@/lib/ranked";
/** Duello a basi (milestone 62): tipi delle viste e logica del piano del turno (pura, testata). */
import it from "@/i18n/it.json";

export type BersaglioAttiva = "nemico" | "nemico_ovunque" | "alleato" | "posto" | "nessuno";

export interface CartaBasi {
  id: string;
  nome: string;
  anime: string;
  ruolo: string;
  costo: number;
  att: number;
  dif: number;
  vita: number;
  /** nome della passiva */
  passiva: string;
  testo_passiva: string;
  /** nome dell'attiva */
  attiva: string;
  testo_attiva: string;
  costo_attiva: number;
  bersaglio_attiva: BersaglioAttiva;
  immagine_url: string | null;
  rating: number;
  forma: string | null;
  /** la passiva cambia i colpi che dà ("att") o che riceve ("dif") oltre i numeri scritti */
  segno_passiva?: "att" | "dif" | null;
  /** regole a ranghi (milestone 99): scarsa, media, forte o campione */
  rango?: string;
  /** l'indole del personaggio (aggressiva, guardinga, coriacea), che sposta di poco i numeri */
  indole?: string;
  /** le stelle della carta, 1-10 (milestone 100) */
  livello?: number;
  /** regole a tributi: quante mie carte in campo vanno sacrificate per schierarla */
  tributi?: number;
  /** l'effetto della carta scarsa (milestone 101): nome e testo, vuoti se non ne ha */
  effetto?: string;
  testo_effetto?: string;
  /** l'effetto si usa scartandola dalla mano: su una mia carta in campo o su un nemico */
  effetto_mano?: "alleato" | "nemico" | null;
}

/** Cosa succede in questo turno se il rivale non fa nulla (milestone 87). */
export interface AnteprimaBasi {
  turno: number;
  /** uid → Vita persa, al netto delle cure */
  danni: Record<string, number>;
  cadono: number[];
  /** uid delle mie carte schierate nel piano → [pista, posto] */
  nuove: Record<string, number[]>;
  colpi: { uid: number; bersaglio: number | null; corsia: number; n: number }[];
  /** danni alle basi: [pista][mia, sua] */
  basi: number[][];
  basi_cadute: boolean[][];
}

/** Una forma di un campione (milestone 67, numeri della 70). */
export interface FormaBasi {
  id: string;
  nome: string;
  supplemento: number;
  /** Vita in più rispetto alla carta di partenza */
  aumento: number;
  att: number;
  dif: number;
  vita: number;
  attesa: number;
  passiva: string;
  testo_passiva: string;
  attiva: string;
  testo_attiva: string;
  /** ritratto della forma (milestone 68), servito dal sito */
  immagine_url?: string | null;
  /** le stelle della forma (milestone 100) */
  livello?: number;
  /** la stessa forma con le regole nuove: solo nella scelta prima della partita */
  att_nuove?: number | null;
  dif_nuove?: number | null;
  vita_nuove?: number | null;
  testo_attiva_nuove?: string | null;
  /** solo se con quelle regole i numeri sono in un'altra scala */
  testo_passiva_nuove?: string | null;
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
  vita_max: number;
  /** Attacco e Difesa di adesso (con passive e aure) */
  att: number;
  dif: number;
  entrata: number;
  /** solo per le mie carte: la forma che può ancora prendere */
  forma?: FormaBasi | null;
  trasformata?: boolean;
  /** regole nuove: perché adesso non può prendere la forma (null = può) */
  forma_motivo?: string | null;
  /** regole nuove: ha già usato la sua mossa */
  mossa_usata?: boolean;
  /** regole di prova «posizioni»: la carta è in difesa */
  guardia?: boolean;
}

export interface TrappolaBasi {
  tipo: string;
  nome: string;
  testo: string;
  costo: number;
  /** già piazzata in questa partita */
  usata: boolean;
}

export interface BaseBasi {
  vita: number;
  vita_max: number;
  caduta: boolean;
}

export interface CorsiaBasi {
  potere: string;
  testo_potere: string;
  /** regole nuove: il ruolo che in questa pista ha +1 Attacco */
  favorito?: string | null;
  /** la mia trappola coperta in questa pista (il tipo) e se il rivale ne ha una (non quale) */
  trappola_mia?: string | null;
  trappola_sua?: boolean;
  basi: BaseBasi[]; // [mia, sua]
  posti: (IstanzaBasi | null)[][]; // [mia, sua][posto]
}

export interface StatoBasi {
  /** "classiche" o "nuove" (regole di prova, milestone 90) */
  regole?: string;
  /** regole di prova (milestone 98): carte in attacco o in difesa, scudo per turno */
  posizioni?: boolean;
  /** i numeri sono a centinaia: quanto vale un punto delle regole del gioco (milestone 100) */
  scala?: number;
  /** niente energia: una carta per turno, forti e campioni chiedono tributi (milestone 100) */
  tributi?: boolean;
  /** le carte scarse hanno un effetto, e alcune si scartano dalla mano (milestone 101) */
  effetti?: boolean;
  /** la mossa è gratis, ma ogni carta la usa una volta sola */
  mossa_una?: boolean;
  /** la forma non si paga: si prende quando la carta ha perso metà della Vita */
  risveglio?: boolean;
  /** energia che arriva al prossimo turno */
  energia_prossima?: number;
  /** quanta energia non spesa resta al turno dopo (null = tutta) */
  riserva?: number | null;
  /** le mie trappole (vuoto o assente: con queste regole non si usano) */
  trappole?: TrappolaBasi[];
  turno: number;
  turni_max: number;
  assedio_dal: number;
  energia: number;
  energia_rivale: number;
  ordini_max: number;
  /** chi usa per primo le abilità in questo turno (0 = io) */
  iniziativa: number;
  mano: CartaBasi[];
  mano_rivale: number;
  mazzo: number[];
  corsie: CorsiaBasi[];
  finita: boolean;
  vincitore: number | null; // 0 = io
}

export type EventoBasi = Record<string, unknown> & { t: string };

export type TipoOrdine = "attacca" | "difendi" | "sposta" | "ritirata" | "abilita" | "trasforma";
/** gli ordini di base, uguali per tutte le carte (abilità e forma hanno un pulsante a parte) */
export const TIPI_ORDINE: TipoOrdine[] = ["attacca", "difendi", "sposta", "ritirata"];
export const ORDINI_FORMA: TipoOrdine[] = ["trasforma"];

/** L'ordine chiede di toccare un bersaglio dopo averlo scelto? */
export function conBersaglio(tipo: TipoOrdine, carta?: CartaBasi | null): boolean {
  if (tipo === "abilita") return !!carta && carta.bersaglio_attiva !== "nessuno";
  return tipo === "attacca" || tipo === "difendi" || tipo === "sposta";
}

export interface SchieraBasi {
  carta: string;
  corsia: number;
  posto: number;
  /** regole «posizioni»: la carta entra in difesa */
  difesa?: boolean;
  /** regole a tributi: le mie carte in campo sacrificate per schierarla (uid) */
  tributi?: number[];
}
export interface OrdineBasi {
  tipo: TipoOrdine;
  uid: number;
  bersaglio?: number | null;
  corsia?: number | null;
  posto?: number | null;
}
export interface TrappolaPiano {
  tipo: string;
  corsia: number;
}
/** Una carta della mano scartata per il suo effetto, su una carta in campo (uid). */
export interface ScartoBasi {
  carta: string;
  bersaglio: number;
}
export interface PianoBasi {
  schiera: SchieraBasi[];
  ordini: OrdineBasi[];
  /** le trappole coperte piazzate in questo turno */
  trappole?: TrappolaPiano[];
  /** l'effetto dalla mano usato in questo turno (uno solo) */
  scarti?: ScartoBasi[];
}

/** Un mazzo a basi del profilo (milestone 78): 14 carte possedute; `errori` vuoto = giocabile. */
export interface MazzoMioBasi {
  nome: string;
  carte: string[];
  errori: string[];
  campioni: CampioneBasi[];
  /** con le regole a ranghi: è la versione a ranghi di un mazzo pronto ancora com'era */
  a_ranghi?: boolean;
}

export interface MieiBasi {
  /** le carte possedute che si possono mettere in un mazzo */
  carte: CartaBasi[];
  mazzi: MazzoMioBasi[];
  /** il mazzo pronto già avuto in regalo (null: si può ancora scegliere) */
  regalo: string | null;
  mazzo: number;
  max_mazzi: number;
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
  /** codice del registro della partita (milestone 71) */
  codice?: string;
}

export interface TurnoBasiOut {
  id: string;
  eventi: EventoBasi[];
  stato: StatoBasi;
  finita: boolean;
  vinto: boolean | null;
  /** Classificata: punti e lega dopo la partita (milestone 80) */
  ranked?: RankedEsito | null;
  /** Scala: esito del gradino e potenziamenti da scegliere */
  scala?: ScalaEsito | null;
}

// Scala del Duello a basi (specchio di backend/app/scala_basi.py ed esiti_basi.py)
export interface PotenziamentoBasi {
  tipo: "vita" | "attacco" | "difesa";
  carta_id: string;
  carta_nome: string;
  quanto: number;
  testo: string;
}
export interface ScalaEsito {
  gradino: number;
  vinto: boolean | null;
  finita: boolean;
  completata: boolean;
  vinti: number;
  offerte: PotenziamentoBasi[];
  premio: Premio | null;
}
export interface RunBasi {
  run_id: string;
  nome_mazzo: string;
  gradino: number;
  max_gradini: number;
  vinti: number;
  finita: boolean;
  boss: boolean;
  rivale: string;
  vita_rivale: number;
  attacco_rivale: number;
  mazzo: CartaBasi[];
  potenziate: Record<string, string>;
  offerte: PotenziamentoBasi[];
  premio: Premio | null;
}

export const PIANO_VUOTO: PianoBasi = { schiera: [], ordini: [], trappole: [] };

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

/** Energia che costa un ordine: il supplemento della forma o l'energia dell'abilità. */
export function costoOrdine(stato: StatoBasi, o: OrdineBasi): number {
  const ist = trovaIstanza(stato, o.uid);
  if (o.tipo === "trasforma") return ist?.forma?.supplemento ?? 0;
  if (o.tipo === "abilita") return ist?.carta.costo_attiva ?? 0;
  return 0;
}

export function energiaRimasta(stato: StatoBasi, piano: PianoBasi): number {
  if (stato.tributi) return 99; // non c'è energia: niente costa
  const costo = (id: string) => stato.mano.find((c) => c.id === id)?.costo ?? 0;
  const ordini = piano.ordini.reduce((s, o) => s + costoOrdine(stato, o), 0);
  const trappole = (piano.trappole ?? []).reduce(
    (s, t) => s + (stato.trappole?.find((x) => x.tipo === t.tipo)?.costo ?? 0),
    0,
  );
  return stato.energia - ordini - trappole - piano.schiera.reduce((s, x) => s + costo(x.carta), 0);
}

/** Perché questa trappola non si può mettere in questa pista (chiave di `it.basi.trappole.no`). */
export function motivoTrappola(
  stato: StatoBasi,
  piano: PianoBasi,
  tipo: string,
  corsia: number,
): "usata" | "pista" | "energia" | null {
  const t = stato.trappole?.find((x) => x.tipo === tipo);
  const messe = piano.trappole ?? [];
  if (!t || t.usata || messe.some((x) => x.tipo === tipo)) return "usata";
  if (stato.corsie[corsia]?.trappola_mia || messe.some((x) => x.corsia === corsia)) return "pista";
  if (t.costo > energiaRimasta(stato, piano)) return "energia";
  return null;
}

/** Le mie carte in campo che il piano sacrifica come tributo (uid). */
export function tributiDelPiano(piano: PianoBasi): number[] {
  return piano.schiera.flatMap((x) => x.tributi ?? []);
}

/** Le mie carte in campo che si possono ancora sacrificare: non già scelte come tributo. */
export function tributiPossibili(stato: StatoBasi, piano: PianoBasi): IstanzaBasi[] {
  const presi = tributiDelPiano(piano);
  return stato.corsie.flatMap((c) =>
    c.posti[0].filter((x): x is IstanzaBasi => !!x && !presi.includes(x.uid)),
  );
}

/** Regole a tributi: perché questa carta della mano non si può schierare adesso (o null). */
export function motivoSchiera(
  stato: StatoBasi,
  piano: PianoBasi,
  carta: CartaBasi,
): "unaPerTurno" | "tributi" | null {
  if (!stato.tributi) return null;
  if (piano.schiera.length > 0) return "unaPerTurno";
  if ((carta.tributi ?? 0) > tributiPossibili(stato, piano).length) return "tributi";
  return null;
}

/** Il mio posto è libero, tenendo conto del piano (chi esce o si sposta lo libera; chi arriva lo
 * occupa). `tributi`: le carte che si stanno per sacrificare (il loro posto si libera). */
export function postoLibero(
  stato: StatoBasi,
  piano: PianoBasi,
  corsia: number,
  posto: number,
  tributi: number[] = [],
): boolean {
  if (piano.schiera.some((x) => x.corsia === corsia && x.posto === posto)) return false;
  if (
    piano.ordini.some(
      (o) =>
        (o.tipo === "sposta" || o.tipo === "abilita") && o.corsia === corsia && o.posto === posto,
    )
  )
    return false;
  const qui = stato.corsie[corsia].posti[0][posto];
  if (!qui) return true;
  if (tributi.includes(qui.uid) || tributiDelPiano(piano).includes(qui.uid)) return true;
  return piano.ordini.some(
    (o) =>
      o.uid === qui.uid &&
      (o.tipo === "sposta" || o.tipo === "ritirata" || (o.tipo === "abilita" && o.corsia != null)),
  );
}

/** Si può scartare questa carta della mano per il suo effetto su `ist` (lato 0: mia carta)?
 * Uno solo per turno; una mia carta sacrificata in questo turno non si aiuta. */
export function puoScartare(
  stato: StatoBasi,
  piano: PianoBasi,
  carta: CartaBasi,
  ist: IstanzaBasi | null,
  lato: number,
): boolean {
  if (!stato.effetti || !carta.effetto_mano || !ist || (piano.scarti ?? []).length > 0)
    return false;
  if ((carta.effetto_mano === "alleato") !== (lato === 0)) return false;
  return !tributiDelPiano(piano).includes(ist.uid);
}

/** Carte della mano non ancora schierate né scartate nel piano (le copie con lo stesso id contano una volta l'una). */
export function manoRimasta(stato: StatoBasi, piano: PianoBasi): CartaBasi[] {
  const usate = [...piano.schiera.map((x) => x.carta), ...(piano.scarti ?? []).map((x) => x.carta)];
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
  tributi: number[] = [],
) {
  if (stato.tributi)
    return (
      piano.schiera.length === 0 &&
      tributi.length === (carta.tributi ?? 0) &&
      postoLibero(stato, piano, corsia, posto, tributi)
    );
  return postoLibero(stato, piano, corsia, posto) && carta.costo <= energiaRimasta(stato, piano);
}

/** Perché un ordine non si può dare (chiave di `it.basi.motivi`), o null se si può. */
export type MotivoOrdine =
  | "giaOrdinata"
  | "finiti"
  | "nessunNemico"
  | "nessunAlleato"
  | "nessunPosto"
  | "presto"
  | "mossaUsata"
  | "risveglio"
  | "energia"
  | "tributo"
  | "inutile";

export function motivoOrdine(
  stato: StatoBasi,
  piano: PianoBasi,
  uid: number,
  tipo: TipoOrdine,
): MotivoOrdine | null {
  if (ordinePossibile(stato, piano, uid, tipo)) return null;
  if (tributiDelPiano(piano).includes(uid)) return "tributo";
  if (piano.ordini.some((o) => o.uid === uid)) return "giaOrdinata";
  if (piano.ordini.length >= stato.ordini_max) return "finiti";
  const ist = trovaIstanza(stato, uid);
  switch (tipo) {
    case "attacca": {
      const d = dove(stato, uid);
      const nemici = d ? stato.corsie[d.corsia].posti[1].filter(Boolean).length : 0;
      return nemici === 1 ? "inutile" : "nessunNemico";
    }
    case "difendi":
      return "nessunAlleato";
    case "trasforma":
      if (stato.risveglio) return "risveglio";
      if (ist?.forma && stato.turno - ist.entrata < ist.forma.attesa) return "presto";
      return "energia";
    case "abilita":
      if (stato.mossa_una && ist?.mossa_usata) return "mossaUsata";
      if (ist && ist.carta.costo_attiva > energiaRimasta(stato, piano)) return "energia";
      return ist?.carta.bersaglio_attiva === "posto" ? "nessunPosto" : "nessunNemico";
    default:
      return "nessunPosto";
  }
}

/** Il campione può prendere la sua forma in questo turno? */
export function formaPossibile(stato: StatoBasi, piano: PianoBasi, ist: IstanzaBasi): boolean {
  const f = ist.forma;
  if (!f) return false;
  if (stato.risveglio) return !ist.forma_motivo; // lo dice il server: metà della Vita persa
  if (stato.turno - ist.entrata < f.attesa) return false;
  return f.supplemento <= energiaRimasta(stato, piano);
}

function postiLiberiAltrove(stato: StatoBasi, piano: PianoBasi, corsia: number, vicine: boolean) {
  return stato.corsie.some(
    (_, c) =>
      c !== corsia &&
      (!vicine || Math.abs(c - corsia) === 1) &&
      [0, 1, 2].some((p) => postoLibero(stato, piano, c, p)),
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
  if (tributiDelPiano(piano).includes(uid)) return false; // sacrificata: non riceve ordini
  if (piano.ordini.some((o) => o.uid === uid)) return false;
  if (piano.ordini.length >= stato.ordini_max) return false;
  const posti = stato.corsie[d.corsia].posti;
  const alleati = posti[0].filter((x) => x && x.uid !== uid).length;
  switch (tipo) {
    case "attacca":
      if (stato.posizioni && ist.guardia) return true; // torna in attacco
      // con un solo nemico nella pista lo colpisce già: l'ordine andrebbe sprecato
      return posti[1].filter(Boolean).length > 1;
    case "difendi":
      if (stato.posizioni && !ist.guardia) return true; // si mette in difesa
      return alleati > 0;
    case "sposta":
      return postiLiberiAltrove(stato, piano, d.corsia, true);
    case "ritirata":
      return true;
    case "trasforma":
      return formaPossibile(stato, piano, ist);
    case "abilita": {
      const c = ist.carta;
      if (!c.attiva || c.costo_attiva > energiaRimasta(stato, piano)) return false;
      if (stato.mossa_una && ist.mossa_usata) return false;
      switch (c.bersaglio_attiva) {
        case "nemico":
          return posti[1].some(Boolean);
        case "nemico_ovunque":
          return stato.corsie.some((k) => k.posti[1].some(Boolean));
        case "posto":
          return postiLiberiAltrove(stato, piano, d.corsia, false);
        default:
          return true;
      }
    }
  }
}

/** Regole «posizioni»: l'ordine parte subito, senza toccare un bersaglio? Mettersi in difesa
 * quando nella pista non c'è un alleato da coprire; tornare in attacco quando c'è al più un nemico. */
export function senzaBersaglio(stato: StatoBasi, uid: number, tipo: TipoOrdine): boolean {
  const d = dove(stato, uid);
  const ist = trovaIstanza(stato, uid);
  if (!stato.posizioni || !d || !ist) return false;
  const posti = stato.corsie[d.corsia].posti;
  if (tipo === "difendi") return posti[0].filter((x) => x && x.uid !== uid).length === 0;
  if (tipo === "attacca") return !!ist.guardia && posti[1].filter(Boolean).length <= 1;
  return false;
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
  const nemicoQui = bersaglio.lato === 1 && bersaglio.corsia === d.corsia && !!bersaglio.uid;
  const alleatoQui = bersaglio.lato === 0 && bersaglio.corsia === d.corsia && !!bersaglio.uid;
  if (tipo === "attacca") return nemicoQui;
  // con le posizioni si può toccare la carta stessa: va in difesa senza coprire nessuno
  if (tipo === "difendi")
    return (
      alleatoQui &&
      (bersaglio.uid !== uid || (!!stato.posizioni && !trovaIstanza(stato, uid)?.guardia))
    );
  if (tipo === "sposta")
    return (
      bersaglio.lato === 0 &&
      Math.abs(bersaglio.corsia - d.corsia) === 1 &&
      postoLibero(stato, piano, bersaglio.corsia, bersaglio.posto)
    );
  if (tipo === "abilita") {
    switch (trovaIstanza(stato, uid)?.carta.bersaglio_attiva) {
      case "nemico":
        return nemicoQui;
      case "nemico_ovunque":
        return bersaglio.lato === 1 && !!bersaglio.uid;
      case "alleato":
        return alleatoQui;
      case "posto":
        return (
          bersaglio.lato === 0 &&
          bersaglio.corsia !== d.corsia &&
          postoLibero(stato, piano, bersaglio.corsia, bersaglio.posto)
        );
    }
  }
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
    | "abilita"
    | "cura"
    | "turno"
    | "trappola"
    | "fine";
  lato: number | null;
}

/** Il nome di una carta in campo dal suo id (chi è appena entrato pagando un tributo). */
function nomeDaId(stato: StatoBasi, id: string): string {
  for (const c of stato.corsie)
    for (const lato of c.posti) for (const x of lato) if (x?.carta.id === id) return x.carta.nome;
  return "?";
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
    // una trappola che scatta porta il lato di chi l'ha messa, non quello della carta colpita
    if (typeof e.uid === "number" && typeof e.lato === "number" && e.t !== "scatta")
      lati[e.uid] = e.lato;
  const nomeTrappola = (tipo: unknown) =>
    (it.basi.trappole.nomi as Record<string, string>)[String(tipo)] ?? String(tipo);
  const latoDi = (uid: unknown): number | null =>
    lati[uid as number] ?? dove(stato, uid as number)?.lato ?? null;
  const out: RigaRacconto[] = [];
  const r = (tipo: RigaRacconto["tipo"], testo: string, lato: number | null) =>
    out.push({ tipo, testo, lato });
  for (const e of eventi) {
    const corsia = Number(e.corsia ?? 0) + 1;
    switch (e.t) {
      case "schiera":
        r(
          "schiera",
          fmt(e.guardia ? E.schieraDifesa : E.schiera, { chi: chi(e.lato), carta: nome(e.uid) }),
          Number(e.lato),
        );
        break;
      case "posizione":
        r(
          "difesa",
          fmt(e.guardia ? E.inDifesa : E.inAttacco, { carta: nome(e.uid) }),
          latoDi(e.uid),
        );
        break;
      case "argine":
        r("difesa", fmt(E.argine, { carta: nome(e.uid), n: Number(e.n) }), latoDi(e.uid));
        break;
      case "scarto": {
        // effetto dalla mano: la carta scartata e chi lo riceve
        const F = it.basi.posizioni.effetti;
        const v = e.carta_view as CartaBasi | undefined;
        r(
          "abilita",
          fmt((F.ev as Record<string, string>)[String(e.tipo)] ?? "", {
            chi: chi(e.lato),
            carta: v?.nome ?? nomeDaId(stato, String(e.carta)),
            effetto: v?.effetto ?? "",
            su: nome(e.bersaglio),
            n: Number(e.n),
          }),
          Number(e.lato),
        );
        break;
      }
      case "effetto": {
        const F = it.basi.posizioni.effetti;
        r(
          "abilita",
          fmt((F.ev as Record<string, string>)[String(e.tipo)] ?? "", {
            chi: chi(e.lato),
            carta: nome(e.uid),
            su: nome(e.per),
            n: Number(e.n),
          }),
          Number(e.lato),
        );
        break;
      }
      case "tributo": // regole a tributi: una mia carta lascia il campo per schierarne un'altra
        r(
          "movimento",
          fmt(
            e.torna ? it.basi.posizioni.effetti.ev.ritorno : it.basi.posizioni.tributi.ev.tributo,
            {
              chi: chi(e.lato),
              carta: nome(e.uid),
              per:
                (
                  eventi.find((x) => x.t === "schiera" && x.carta === e.per)?.carta_view as
                    CartaBasi | undefined
                )?.nome ?? nomeDaId(stato, String(e.per)),
            },
          ),
          Number(e.lato),
        );
        break;
      case "scudo": // una mossa ha consumato lo scudo del turno (regole a ranghi)
        r(
          "difesa",
          fmt(Number(e.passa) > 0 ? E.scudoMossaPassa : E.scudoMossa, {
            carta: nome(e.uid),
            n: Number(e.n),
          }),
          latoDi(e.uid),
        );
        break;
      case "colpo":
        if (e.base)
          r(
            "colpoBase",
            unDanno(fmt(E.colpoBase, { carta: nome(e.uid), n: Number(e.n) })),
            latoDi(e.uid),
          );
        else {
          // il colpo porta i danni veri; se sono meno di Attacco − Difesa dice anche il perché
          const motivi = (Array.isArray(e.motivi) ? (e.motivi as string[]) : [])
            .map((m) => (E.motivi as Record<string, string>)[m] ?? m)
            .join(", ");
          const v = {
            carta: nome(e.uid),
            bersaglio: nome(e.bersaglio),
            n: Number(e.n),
            pieno: Number(e.pieno ?? e.n),
            motivi,
          };
          // base semplice: il colpo porta Attacco e Difesa, e il racconto mostra il conto
          const conto = e.att != null && !motivi;
          const att = Number(e.att);
          const dif = Number(e.dif);
          // regole «posizioni»: il colpo si misura con lo scudo rimasto a chi lo prende
          const scudo = e.scudo != null && conto;
          const consumato =
            scudo && dif < Number(e.scudo) ? fmt(E.scudoConsumato, { scudo: Number(e.scudo) }) : "";
          const testo = scudo
            ? (v.n > 0 ? E.colpoScudo : E.colpoScudoParato) + consumato
            : conto
              ? att - dif >= 1
                ? E.colpoConto
                : v.n === 0
                  ? E.colpoParato // chi difende un alleato può parare tutto
                  : E.colpoMinimo
              : !motivi
                ? E.colpo
                : v.n > 0
                  ? E.colpoRidotto
                  : E.colpoNullo;
          r("colpo", unDanno(fmt(testo, { ...v, att, dif })), latoDi(e.uid));
        }
        break;
      case "abilita_persa":
        r(
          "abilita",
          fmt(e.motivo === "stordita" ? E.abilitaPersa.stordita : E.abilitaPersa.caduta, {
            carta: nome(e.uid),
            n: Number(e.n),
          }),
          Number(e.lato),
        );
        break;
      case "danno":
        if (e.fonte && e.fonte !== "colpo")
          r(
            "colpo",
            fmt(E.danno, {
              carta: nome(e.uid),
              n: Number(e.n),
              fonte: (E.fonti as Record<string, string>)[String(e.fonte)] ?? "",
            }),
            latoDi(e.uid),
          );
        break;
      case "schiva":
        r("schiva", fmt(E.schivata, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "abilita":
        r(
          "abilita",
          fmt(E.abilita, {
            carta: nome(e.uid),
            abilita: String(e.nome ?? ""),
            bersaglio: e.bersaglio != null ? fmt(E.su, { carta: nome(e.bersaglio) }) : "",
          }),
          Number(e.lato),
        );
        break;
      case "cura":
        r("cura", fmt(E.cura, { carta: nome(e.uid), n: Number(e.n) }), latoDi(e.uid));
        break;
      case "resiste":
        r("difesa", fmt(E.resiste, { carta: nome(e.uid) }), latoDi(e.uid));
        break;
      case "sfonda":
        r("colpoBase", fmt(E.sfonda, { carta: nome(e.uid), n: Number(e.n) }), latoDi(e.uid));
        break;
      case "ripara":
        r(
          "potere",
          fmt(E.ripara, { di: di(e.lato === 0 ? 0 : 1), corsia, n: Number(e.n) }),
          e.lato === 0 ? 0 : 1,
        );
        break;
      case "turno":
        r(
          "turno",
          fmt(E.turno, { n: Number(e.turno), chi: e.iniziativa === 0 ? it.basi.tu : it.basi.lui }),
          null,
        );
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
      case "ritirata":
        r(
          "movimento",
          e.n != null
            ? fmt(E.ritirataEnergia, { carta: nome(e.uid), n: Number(e.n) })
            : fmt(E.ritirata, { carta: nome(e.uid) }),
          latoDi(e.uid),
        );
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
          e.potere === "torneo"
            ? fmt(stato.tributi ? it.basi.posizioni.tributi.ev.potereTorneo : E.potereTorneo, {
                corsia,
                chi: chi(e.lato),
              })
            : fmt(E.potere, {
                potere: (it.basi.poteri as Record<string, string>)[String(e.potere)] ?? "",
              }),
          typeof e.lato === "number" ? e.lato : null,
        );
        break;
      case "trasforma":
        r(
          "forma",
          fmt(Number(e.n) > 0 ? E.trasforma : E.trasformaSenza, {
            carta: nome(e.uid),
            forma: String(e.nome ?? ""),
            n: Number(e.n),
          }),
          Number(e.lato),
        );
        break;
      case "trappola":
        r(
          "trappola",
          e.tipo
            ? fmt(E.trappolaMia, { nome: nomeTrappola(e.tipo), corsia })
            : fmt(E.trappolaSua, { corsia }),
          Number(e.lato),
        );
        break;
      case "scatta":
        r(
          "trappola",
          fmt(e.lato === 0 ? E.scattaTua : E.scattaSua, {
            corsia,
            nome: nomeTrappola(e.tipo),
            effetto: fmt((E.scatta as Record<string, string>)[String(e.tipo)] ?? "", {
              carta: e.uid != null ? nome(e.uid) : "",
            }),
          }),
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

// ---------------------------------------------------------------- turno a fasi (milestone 76)

/** Una carta caduta nell'ultimo turno: dove stava, per lasciare il segno «KO». */
export interface CadutaBasi {
  uid: number;
  lato: number; // 0 = mia
  corsia: number;
  posto: number;
  carta: CartaBasi | null;
}

/** Un passo del turno: un colpo o un'abilità con quello che ne segue. */
export interface PassoBasi {
  /** chi colpisce o usa l'abilità */
  attacca: number | null;
  /** base semplice: il conto del colpo, «5 − 2 = 3» */
  conto?: string;
  /** la carta colpita su cui il conto si può scrivere al posto del solo «−3» */
  contoSu?: number;
  /** il colpo è stato parato del tutto da chi difendeva un alleato: nessun danno */
  parato?: boolean;
  /** numeri da far comparire sulle carte: uid → «−4» o «+3» */
  segni: Record<number, string>;
  colpiti: number[];
  curati: number[];
  /** danni alle basi in questo passo: [corsia][lato] */
  basi: number[][];
  /** la situazione dopo il passo */
  vita: Record<number, number>;
  basiVita: number[][];
  basiCadute: boolean[][];
  /** le carte cadute fino a questo passo compreso */
  ko: number[];
}

const APRE_PASSO = new Set(["colpo", "abilita"]);
const NEL_PASSO = new Set(["danno", "cura", "base", "cade", "caduta_base", "sfonda", "esegue"]);

/**
 * Ricostruisce il turno appena giocato colpo per colpo, partendo dallo stato di prima.
 * Senza lo stato del turno prima (partita ripresa) non c'è niente da mostrare: nessun passo.
 */
export function passiTurno(
  prima: StatoBasi | null,
  dopo: StatoBasi,
  eventi: EventoBasi[],
): { passi: PassoBasi[]; cadute: CadutaBasi[] } {
  const cadute: CadutaBasi[] = eventi
    .filter((e) => e.t === "cade" && e.posto != null)
    .map((e) => ({
      uid: Number(e.uid),
      lato: Number(e.lato),
      corsia: Number(e.corsia),
      posto: Number(e.posto),
      carta: (e.carta_view as CartaBasi | undefined) ?? null,
    }));
  const seguente = prima && (prima.turno + 1 === dopo.turno || (dopo.finita && !prima.finita));
  if (!prima || !seguente || prima.corsie.length !== dopo.corsie.length)
    return { passi: [], cadute };
  const vita: Record<number, number> = {};
  for (const c of prima.corsie)
    for (const l of c.posti) for (const x of l) if (x) vita[x.uid] = x.vita;
  const basiVita = prima.corsie.map((c) => c.basi.map((b) => b.vita));
  const basiCadute = prima.corsie.map((c) => c.basi.map((b) => b.caduta));
  const ko: number[] = [];
  const passi: PassoBasi[] = [];
  let corrente: PassoBasi | null = null;
  const nuovo = (attacca: number | null): PassoBasi => {
    const p: PassoBasi = {
      attacca,
      segni: {},
      colpiti: [],
      curati: [],
      basi: dopo.corsie.map(() => [0, 0]),
      vita: {},
      basiVita: [],
      basiCadute: [],
      ko: [],
    };
    passi.push(p);
    return p;
  };
  /** base semplice: il conto del colpo va sulla carta colpita, al posto del solo «−3» */
  let sulla: { uid: number; segno?: string } | null = null;
  const chiudi = () => {
    if (!corrente) return;
    // solo se su quella carta non è arrivato altro nello stesso passo
    if (sulla?.segno && corrente.segni[sulla.uid] === sulla.segno) corrente.contoSu = sulla.uid;
    sulla = null;
    corrente.vita = { ...vita };
    corrente.basiVita = basiVita.map((b) => [...b]);
    corrente.basiCadute = basiCadute.map((b) => [...b]);
    corrente.ko = [...ko];
  };
  for (const e of eventi) {
    const uid = Number(e.uid);
    // prima dei colpi: le carte entrano, si spostano, si trasformano (la plancia le mostra già)
    if (e.t === "schiera" || e.t === "trasforma") {
      vita[uid] = Number(e.vita);
      continue;
    }
    if (APRE_PASSO.has(e.t)) {
      chiudi();
      corrente = nuovo(uid);
      if (e.t === "colpo" && e.att != null && !e.motivi) {
        const v = { att: Number(e.att), dif: Number(e.dif), n: Number(e.n) };
        corrente.parato = v.att - v.dif < 1 && v.n === 0;
        corrente.conto = fmt(
          v.att - v.dif >= 1
            ? it.basi.ui.contoColpo
            : corrente.parato
              ? it.basi.ui.contoParato
              : it.basi.ui.contoMinimo,
          v,
        );
        if (v.att - v.dif === v.n && e.bersaglio != null) sulla = { uid: Number(e.bersaglio) };
      }
      continue;
    }
    if (!NEL_PASSO.has(e.t)) continue;
    if (!corrente) corrente = nuovo(null);
    const p: PassoBasi = corrente;
    if (e.t === "danno") {
      const prec = p.segni[uid]?.startsWith("−") ? Number(p.segni[uid].slice(1)) : 0;
      p.segni[uid] = `−${prec + Number(e.n)}`;
      if (sulla && sulla.uid === uid && e.fonte === "colpo" && sulla.segno === undefined)
        sulla.segno = p.segni[uid];
      if (!p.colpiti.includes(uid)) p.colpiti.push(uid);
      vita[uid] = Number(e.vita);
    } else if (e.t === "cura") {
      p.segni[uid] = `+${Number(e.n)}`;
      p.curati.push(uid);
      vita[uid] = Number(e.vita);
    } else if (e.t === "base") {
      const c = Number(e.corsia);
      const l = e.lato === 0 ? 0 : 1;
      p.basi[c][l] += Number(e.n);
      basiVita[c][l] = Number(e.vita);
    } else if (e.t === "caduta_base") {
      basiCadute[Number(e.corsia)][e.lato === 0 ? 0 : 1] = true;
    } else if (e.t === "cade") {
      ko.push(uid);
    }
  }
  chiudi();
  // passi senza niente da vedere (un'abilità che non tocca nessuno) non meritano una pausa;
  // un colpo parato del tutto sì: si vede chi colpisce e la barra dice «parato»
  return {
    passi: passi.filter(
      (p) =>
        p.parato || p.colpiti.length + p.curati.length + p.basi.flat().filter(Boolean).length > 0,
    ),
    cadute,
  };
}

// ---------------------------------------------------------------- anteprima (milestone 87)

/** Cosa aspetta una carta in questo turno secondo l'anteprima. */
/** «1 danni» non si dice: al singolare è «1 danno». */
export function unDanno(testo: string): string {
  return testo.replace(/(^|\D)1 danni/g, "$11 danno");
}

export interface PrevistoBasi {
  /** Vita che perderebbe (0 = nessun danno) */
  danni: number;
  cade: boolean;
}

/** Il destino previsto della carta `uid`, o null se l'anteprima non dice niente su di lei. */
export function previstoDi(a: AnteprimaBasi | null, uid: number | undefined): PrevistoBasi | null {
  if (!a || uid === undefined) return null;
  const danni = Math.max(0, a.danni[String(uid)] ?? 0);
  const cade = a.cadono.includes(uid);
  return danni > 0 || cade ? { danni, cade } : null;
}

/** L'uid che l'anteprima ha dato alla carta che sto schierando in (pista, posto). */
export function uidNuova(
  a: AnteprimaBasi | null,
  corsia: number,
  posto: number,
): number | undefined {
  if (!a) return undefined;
  const k = Object.keys(a.nuove).find((u) => a.nuove[u][0] === corsia && a.nuove[u][1] === posto);
  return k === undefined ? undefined : Number(k);
}

/** Il colpo che la carta darebbe: su chi (null = la base) e quanti danni; undefined = non colpisce. */
export function colpoPrevisto(a: AnteprimaBasi | null, uid: number | undefined) {
  if (!a || uid === undefined) return undefined;
  return a.colpi.find((c) => c.uid === uid);
}
