import type {
  AuctionFinished,
  BasiAggiornamento,
  BasiAnteprimaEsito,
  BidPlaced,
  DuelloAggiornamento,
  ErrorMsg,
  Joined,
  LotAssigned,
  LotSkipped,
  LotStarted,
  LotWon,
  Mission,
  PlayerPassed,
  QuizEsito,
  RoomState,
  TournamentResult,
} from "./types/server";

export type ServerMsg =
  | Joined
  | RoomState
  | Mission
  | LotStarted
  | BidPlaced
  | PlayerPassed
  | LotWon
  | LotAssigned
  | LotSkipped
  | AuctionFinished
  | TournamentResult
  | DuelloAggiornamento
  | BasiAggiornamento
  | BasiAnteprimaEsito
  | QuizEsito
  | ErrorMsg;

export type { BasiAggiornamento, DuelloAggiornamento, QuizEsito, QuizView } from "./types/server";
export type { RoomView, PlayerView, LotView, TournamentView, RoomSettings } from "./types/server";

export type ClientMsg =
  | { type: "join"; name?: string; token?: string | null }
  | { type: "spectate" }
  | { type: "start" }
  | { type: "ban"; character_id: string }
  | { type: "bid"; amount: number }
  | { type: "pass" }
  | { type: "assign_role"; role: string }
  | { type: "pick"; character_id: string; role: string }
  | { type: "quiz_risposta"; risposta_id: number; tipo?: "anime" | "brano" | "artista" }
  | { type: "quiz_lobby" }
  | { type: "rivincita" }
  | { type: "versione_prova"; carta: string }
  | { type: "serie_prova"; tipo: "singola" | "fissi" | "mercato" }
  | { type: "tecniche_prova"; attive: boolean }
  | { type: "risveglio_prova"; attivo: boolean }
  | { type: "arene_prova"; attive: boolean }
  | { type: "staffetta_prova"; attiva: boolean }
  | { type: "cambio_mercato"; tolta: string | null; presa: string | null }
  | { type: "mazzo_proprio"; profile_id?: string; indice: number | null; tieni?: string | null }
  | { type: "duello_mosse"; mosse: { carta: string; corsia: number }[] }
  | { type: "basi_prova"; attivo: boolean }
  | { type: "basi_regole"; regole: "classiche" | "nuove" }
  | { type: "mazzo_basi"; mazzo: string; forme?: Record<string, string> }
  | ({ type: "basi_piano"; turno?: number } & import("./basi").PianoBasi)
  | ({ type: "basi_anteprima"; rid: number } & import("./basi").PianoBasi)
  | { type: "update_settings"; settings: import("./types/server").RoomSettings };

export const ROLES = ["Capitano", "Vice", "Tank", "Danno", "Supporto", "Supporto II", "Guaritore"];
