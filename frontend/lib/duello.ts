import type { Premio } from "./profile";
import type { RankedEsito } from "./ranked";
import type { ScalaEsito } from "./scalaDuelli";

// Tipi dell'API del Duello (specchio di backend/app/duello_api.py).
export interface CartaView {
  id: string;
  nome: string;
  anime: string;
  arch: string;
  potenza: number;
  costo: number;
  mossa: string;
  passiva: string;
  testo_mossa: string;
  testo_passiva: string;
  forma: string | null;
  rating: number;
  immagine_url: string | null;
  dal_turno?: number | null; // Duello sperimentale: forma giocabile dalla mano da questo turno
  costi?: number[] | null; // carte in mano: energia per corsia (Gravità, amico già in campo)
}
export interface LuogoView {
  id: string;
  nome: string;
  regola: string;
  favorisce: string[];
}
export interface IstanzaView {
  uid: number;
  carta: CartaView;
  lato: number;
  corsia: number;
  potenza: number;
  mod: number;
}
export interface StatoView {
  turno: number;
  turni: number;
  energia: number;
  energia_cpu: number;
  mano: CartaView[];
  mano_cpu: number;
  mazzo: number;
  mazzo_cpu: number;
  luoghi: LuogoView[];
  corsie: IstanzaView[][][]; // [corsia][lato]
  totali: number[][];
  corsie_vinte: number[];
  finita: boolean;
  vincitore: number | null;
  // Duello sperimentale (assenti o vuoti nel Duello normale)
  prova?: boolean;
  riserva?: number; // energia già impegnata per Gear 5 in questo turno
  segnali?: SegnaleView[];
  preavvisi?: PreavvisoView[];
  azioni?: AzioneFormaView[];
  tecniche?: TecnicaView[]; // upgrade A: tecniche preparate in attesa
  risveglio?: { soglia: number; punti: number[] } | null; // upgrade B: [tuoi, del rivale]
  arena?: ArenaView | null; // upgrade C: arene trasformabili
  staffetta?: StaffettaView | null; // upgrade E: staffetta due contro due
  tecnica?: { corsie: number[]; costo: number; danno: number; restanti: number } | null;
}
export interface SegnaleView {
  tipo: string; // trappola | portale | temporale | pozione
  lato: number; // 0 = tuo, 1 = dell'avversario
  corsia: number;
  verso: number | null;
  da: number;
  scade: number;
  fonte: number;
}
export interface PreavvisoView {
  lato: number;
  uid: number;
  turno: number;
  scambio: number[] | null;
  forma?: string;
  nome_forma?: string; // es. «Gear 5»
}
/** Upgrade A: una tecnica preparata; il rivale non sa se è vera (vera = null). */
export interface StaffettaView {
  membro: number;
  attivo: number;
  tocca_a_te: boolean;
  carte_compagno: number;
  costo_passaggio: number;
  nomi?: string[][]; // [[tua squadra], [squadra rivale]]
  svolte: number[][]; // [[tua squadra per membro], [rivale per membro]]
}

export interface ArenaView {
  turno_scelta: number;
  sceglie?: number | null; // 0 = tu, 1 = il rivale
  da_scegliere?: boolean;
  ponte?: number[]; // le tue carte che possono attraversare il ponte
  costo_ponte: number;
  energia_porto: number;
}

export interface TecnicaView {
  lato: number; // 0 = tua, 1 = del rivale
  corsia: number;
  turno: number;
  vera?: boolean | null;
}
export interface AzioneFormaView {
  uid: number;
  forma: string; // azione della scheda: gear4, gear5, super_saiyan, ...
  costo: number;
  nome?: string;
  potenza?: number;
  effetto?: string; // salto | scambio | colpo | orgoglio | condivisione | energia | -
  preavviso?: boolean;
  corsie?: number[];
  bersagli?: number[];
}
export interface DraftDuello {
  seed: number;
  mazzo: number;
  rilanci: number;
  mani: CartaView[][];
}
export interface DuelloState {
  id: string;
  livello: string;
  stato: StatoView;
}
export interface MossaIn {
  carta: string;
  corsia: number;
  /** Duello sperimentale: corsia del segnale, oppure uid di Luffy (+ due uid per lo scambio). */
  opzione?: number[];
}

/** Duello sperimentale: le mosse d'ingresso che chiedono una corsia, e quale. */
export const CON_CORSIA: Record<string, "vicina" | "qualsiasi"> = {
  trappola: "vicina",
  portale: "vicina",
  temporale: "qualsiasi",
  quaderno: "qualsiasi",
};
export interface EventoDuello {
  t: "turno" | "rivela" | "effetto" | "luogo" | "punteggi" | "fine";
  lato?: number;
  corsia?: number;
  carta?: string;
  carta_view?: CartaView;
  primo?: number;
}
export interface TurnoOut {
  id: string;
  eventi: EventoDuello[];
  stato: StatoView;
  mosse_cpu: MossaIn[];
  finita: boolean;
  vinto: boolean | null;
  premio: Premio | null;
  ranked?: RankedEsito | null;
  scala?: ScalaEsito | null;
}
export interface PickDuello {
  id: string;
  hand: number;
}

export const LIVELLI = ["facile", "normale", "difficile"] as const;

/** Costo reale di una carta in una corsia: quello calcolato dal server per le carte in mano
 * (Gravità +1, un amico già in quella corsia −1); altrimenti costo base più la Gravità. */
export function costoIn(c: CartaView, l: LuogoView, k?: number): number {
  if (k !== undefined && c.costi?.[k] !== undefined) return c.costi[k];
  return c.costo + (l.id === "gravita" ? 1 : 0);
}

const COSTO_PER_POTENZA = [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6]; // potenza 1..11, come backend/app/duello/carte.py

/** Potenza e costo dal voto: la vecchia formula del server, solo per i personaggi senza scheda. */
export function potenzaCostoDaVoto(rating: number): { potenza: number; costo: number } {
  const potenza = Math.max(1, Math.min(11, Math.round((rating - 50) / 4.5)));
  return { potenza, costo: COSTO_PER_POTENZA[potenza - 1] };
}

/** Potenza e costo che la carta ha nel Duello: la sua scheda, separata dal voto. */
export function schedaDuello(c: {
  rating: number;
  duello_costo?: number | null;
  duello_potenza?: number | null;
}): { potenza: number; costo: number } {
  if (c.duello_costo != null && c.duello_potenza != null)
    return { potenza: c.duello_potenza, costo: c.duello_costo };
  return potenzaCostoDaVoto(c.rating);
}

/** Posti massimi per lato in una corsia (il Ghiaccio ne concede 3). */
export function postiMax(l: LuogoView): number {
  return l.id === "ghiaccio" ? 3 : 4;
}

export const TUTORIAL_KEY = "arena.duello.regole";

export interface GiornoRiga {
  nome: string;
  stelle: number;
  punteggio: number;
}
export interface GiornoInfo {
  day: string;
  mazzo: CartaView[];
  mazzo_cpu: CartaView[];
  classifica: GiornoRiga[];
}
export interface GiornoEsito {
  stelle: number;
  punteggio: number;
  posizione: number;
  classifica: GiornoRiga[];
}

/** Energia totale disponibile in una partita: 1+2+…+6. */
export const ENERGIA_TOTALE = 27; // milestone 61: 2+3+4+5+6+7
