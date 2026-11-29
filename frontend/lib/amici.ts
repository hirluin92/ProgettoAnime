// Tipi e chiamate dell'API amici (specchio di backend/app/amici.py).
import { api } from "@/lib/api";
import { getProfileId } from "@/lib/profile";

export interface Amico {
  username: string;
  nome: string;
  livello: number;
  elo: number;
}
export interface Amici {
  amici: Amico[];
  ricevute: Amico[];
  inviate: Amico[];
}
export interface Invito {
  id: number;
  da_username: string;
  da_nome: string;
  codice: string;
}

const post = <T>(percorso: string, corpo: object) =>
  api<T>(`/api/amici/${percorso}`, {
    method: "POST",
    body: JSON.stringify({ profile_id: getProfileId(), ...corpo }),
  });

export const elencoAmici = () => api<Amici>(`/api/amici/${getProfileId()}`);
export const chiediAmicizia = (username: string) => post<Amici>("richiesta", { username });
export const rispondiAmicizia = (username: string, accetta: boolean) =>
  post<Amici>("rispondi", { username, accetta });
export const rimuoviAmico = (username: string) => post<Amici>("rimuovi", { username });
export const invitaAmico = (username: string, codice: string) =>
  post<{ id: number }>("sfida", { username, codice });
export const invitiRicevuti = () => api<Invito[]>(`/api/amici/${getProfileId()}/inviti`);
export const chiudiInvito = (id: number) => post<{ ok: boolean }>(`inviti/${id}/chiudi`, {});
