/** ID di misurazione dello stream «inkiri.it» (pubblico: compare in ogni pagina che usa il tag). */
export const GA_ID = "G-9WXZ4R1EN1";

/** Solo sul sito vero: niente dati da anteprime Vercel, sviluppo e test automatici. */
export function sitoVero(host: string): boolean {
  return host === "inkiri.it" || host.endsWith(".inkiri.it");
}
