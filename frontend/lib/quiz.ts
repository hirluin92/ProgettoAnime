// Tipi dell'API dei giochi a quiz (specchio di backend/app/quiz_api.py).
export interface VoceAnime {
  id: number;
  nome: string;
  alt: string;
  k: string;
  anno: number;
  /** Uguale per le stagioni della stessa serie (manca nei personaggi e nei server vecchi). */
  serie?: number | null;
}
export interface SoluzioneAnime {
  id: number;
  titolo: string;
  titolo_en: string;
  anno: number;
  cover: string;
}
export type Esito = "uguale" | "parziale" | "diverso" | "piu" | "meno";
export interface IndizioNumero {
  valore: number;
  esito: "uguale" | "piu" | "meno";
  vicino: boolean;
}
export interface IndizioInsieme {
  valori: string[];
  esito: "uguale" | "parziale" | "diverso";
  giusti: string[];
}
export interface IndizioTesto {
  valore: string;
  esito: "uguale" | "diverso";
}
export interface FeedbackAnimedle {
  anno: IndizioNumero;
  episodi: IndizioNumero;
  voto: IndizioNumero;
  studio: IndizioInsieme;
  generi: IndizioInsieme;
  formato: IndizioTesto;
  fonte: IndizioTesto;
  stagione: IndizioTesto;
}
export interface IndizioAnimedle {
  k: string;
  v: string;
}
export interface AnimedleStato {
  giorno: string;
  tentativi_max: number;
  tentativi_fatti: number;
  finito: boolean;
  vinto: boolean;
  serie: number;
  crediti: number;
  indizi: IndizioAnimedle[];
  bersaglio: SoluzioneAnime | null;
}
export interface AnimedleEsito {
  feedback: FeedbackAnimedle;
  giusto: boolean;
  tentativo: number;
  finito: boolean;
  crediti: number;
  indizi: IndizioAnimedle[];
  stessa_serie?: boolean;
  bersaglio: SoluzioneAnime | null;
}

/** Dopo quanti errori si sbloccano gli indizi di Animedle (come il server). */
export const SOGLIE_INDIZI_ANIMEDLE = [3, 5, 6];

/** Minuscolo, senza accenti né punteggiatura: come fa il server per confrontare i titoli. */
export const normalizza = (s: string) =>
  s
    .normalize("NFKD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/**
 * Carica un elenco una volta sola e lo ricorda, ma NON ricorda i fallimenti (server che si sveglia,
 * rete lenta): un errore non deve lasciare la ricerca vuota per tutta la sessione. Riprova qualche
 * volta a distanza di un paio di secondi.
 */
export async function conRiprova<T>(
  carica: () => Promise<T>,
  tentativi = 5,
  attesa = 2000,
): Promise<T> {
  for (let i = 1; ; i++) {
    try {
      return await carica();
    } catch (e) {
      if (i >= tentativi) throw e;
      await new Promise((r) => setTimeout(r, attesa * i));
    }
  }
}

let cacheElenco: Promise<VoceAnime[]> | null = null;
export function caricaElenco(api: <T>(p: string) => Promise<T>): Promise<VoceAnime[]> {
  if (!cacheElenco) {
    const p = conRiprova(() => api<VoceAnime[]>("/api/quiz/anime/elenco"));
    p.catch(() => (cacheElenco = null));
    cacheElenco = p;
  }
  return cacheElenco;
}

/** Quadratini per condividere il risultato senza svelare nulla. */
export function quadratini(f: FeedbackAnimedle): string {
  const v = [f.anno, f.episodi, f.voto, f.studio, f.generi, f.formato, f.fonte, f.stagione];
  return v
    .map((x) =>
      x.esito === "uguale"
        ? "🟩"
        : x.esito === "parziale" || ("vicino" in x && x.vicino)
          ? "🟨"
          : "⬛",
    )
    .join("");
}

export const FORMATI: Record<string, string> = { TV: "TV", MOVIE: "Film" };
export const FONTI: Record<string, string> = {
  MANGA: "Manga",
  LIGHT_NOVEL: "Light novel",
  ORIGINAL: "Originale",
  VISUAL_NOVEL: "Visual novel",
  VIDEO_GAME: "Videogioco",
  OTHER: "Altro",
  NOVEL: "Romanzo",
  WEB_NOVEL: "Web novel",
  ANIME: "Anime",
};
export const STAGIONI: Record<string, string> = {
  WINTER: "Inverno",
  SPRING: "Primavera",
  SUMMER: "Estate",
  FALL: "Autunno",
};

export type GiocoZoom = "scorcio" | "personaggio" | "sigla";
/** Secondi di anteprima ascoltabili dopo 0, 1, 2… errori (come il server). */
export const SECONDI_SIGLA = [1, 2, 4, 8, 16, 30];
export interface IndizioZoom {
  k: string;
  v: string;
}
export interface SoluzioneZoom {
  id: number;
  nome: string;
  dettaglio: string;
  immagine: string;
}
export interface ZoomStato {
  giorno: string;
  tentativi_max: number;
  tentativi_fatti: number;
  finito: boolean;
  vinto: boolean;
  serie: number;
  crediti: number;
  immagine: string;
  fx: number;
  fy: number;
  indizi: IndizioZoom[];
  audio?: string | null;
  bersaglio: SoluzioneZoom | null;
}
export interface ZoomEsito {
  giusto: boolean;
  tentativo: number;
  finito: boolean;
  crediti: number;
  indizi: IndizioZoom[];
  stessa_serie?: boolean;
  bersaglio: SoluzioneZoom | null;
}
export interface ZoomNuovo {
  token: string;
  tentativi_max: number;
  immagine: string;
  fx: number;
  fy: number;
  audio?: string | null;
}

export type TipoRisposta = "anime" | "brano" | "artista";
export type Voce = VoceAnime & { tipo?: TipoRisposta };
export interface VoceSigla {
  tipo: "brano" | "artista";
  id: number;
  nome: string;
  alt: string;
  k: string;
}

let cacheSigle: Promise<VoceSigla[]> | null = null;
export function caricaSigle(api: <T>(p: string) => Promise<T>): Promise<VoceSigla[]> {
  if (!cacheSigle) {
    const p = conRiprova(() => api<VoceSigla[]>("/api/quiz/sigle/elenco"));
    p.catch(() => (cacheSigle = null));
    cacheSigle = p;
  }
  return cacheSigle;
}

let cachePersonaggi: Promise<VoceAnime[]> | null = null;
export function caricaPersonaggi(api: <T>(p: string) => Promise<T>): Promise<VoceAnime[]> {
  if (!cachePersonaggi) {
    const p = conRiprova(() => api<VoceAnime[]>("/api/quiz/personaggi/elenco"));
    p.catch(() => (cachePersonaggi = null));
    cachePersonaggi = p;
  }
  return cachePersonaggi;
}

/**
 * Allenamento: i token delle partite già giocate su questo dispositivo, dal più vecchio. Il server
 * li riceve quando si chiede una partita nuova e non ripropone ciò che è già uscito.
 */
const MAX_VISTI = 400;
const chiaveVisti = (gioco: string) => `quiz-visti-${gioco}`;
export function leggiVisti(gioco: string): string[] {
  try {
    const v: unknown = JSON.parse(window.localStorage.getItem(chiaveVisti(gioco)) ?? "[]");
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}
export function segnaVisto(gioco: string, token: string): void {
  try {
    const v = [...leggiVisti(gioco).filter((t) => t !== token), token].slice(-MAX_VISTI);
    window.localStorage.setItem(chiaveVisti(gioco), JSON.stringify(v));
  } catch {
    // memoria del browser piena o spenta: si gioca lo stesso, solo senza ricordare
  }
}
