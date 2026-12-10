import it from "../i18n/it.json";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export const SHOW_IMAGES = process.env.NEXT_PUBLIC_SHOW_IMAGES !== "false";

export function wsUrl(path: string): string {
  return API_URL.replace(/^http/, "ws") + path;
}

/** Un errore del server (con il suo codice HTTP) o della rete (`status` 0). */
export class ErroreApi extends Error {
  status: number;
  constructor(messaggio: string, status: number) {
    super(messaggio);
    this.name = "ErroreApi";
    this.status = status;
  }
}

/** oltre questo tempo la richiesta si considera persa (il server gratuito si sveglia in ~1 minuto) */
const TEMPO_MASSIMO_MS = 70_000;

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const ctl = new AbortController();
  const scade = setTimeout(() => ctl.abort(), TEMPO_MASSIMO_MS);
  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      ...init,
      signal: init?.signal ?? ctl.signal,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    // rete assente, server che dorme o tempo scaduto: un messaggio in italiano, non «Failed to fetch»
    throw new ErroreApi(it.errori.serverNonRaggiungibile, 0);
  } finally {
    clearTimeout(scade);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    // gli errori di validazione (422) hanno `detail` come lista: non è un testo da mostrare
    throw new ErroreApi(
      typeof body.detail === "string" ? body.detail : it.errori.richiestaNonValida,
      res.status,
    );
  }
  return res.json() as Promise<T>;
}
