/** Filtri e ordine della collezione nell'editor dei mazzi a basi (milestone 85): funzioni pure. */
import { paletteFor } from "@/lib/animePalette";
import type { CartaBasi } from "@/lib/basi";

export const ORDINI = ["costo", "nome", "anime"] as const;
export type Ordine = (typeof ORDINI)[number];

export type Filtri = {
  anime: string | null;
  costo: number | null;
  ruolo: string | null;
  cerca: string;
};
export const SENZA_FILTRI: Filtri = { anime: null, costo: null, ruolo: null, cerca: "" };

export const nomeAnime = (a: string) => paletteFor(a).label;
/** il costo 6 vale «6 o più» */
export const fasciaCosto = (c: number) => Math.min(c, 6);

/** Le carte che passano i filtri, nell'ordine scelto (pura: niente stato). */
export function filtraCarte(carte: CartaBasi[], f: Filtri, ordine: Ordine): CartaBasi[] {
  const q = f.cerca.trim().toLowerCase();
  const out = carte.filter(
    (c) =>
      (!f.anime || c.anime === f.anime) &&
      (f.costo === null || fasciaCosto(c.costo) === f.costo) &&
      (!f.ruolo || c.ruolo === f.ruolo) &&
      (!q || c.nome.toLowerCase().includes(q)),
  );
  const perNome = (a: CartaBasi, b: CartaBasi) => a.nome.localeCompare(b.nome, "it");
  return out.sort((a, b) =>
    ordine === "nome"
      ? perNome(a, b)
      : ordine === "anime"
        ? nomeAnime(a.anime).localeCompare(nomeAnime(b.anime), "it") || a.costo - b.costo
        : a.costo - b.costo || perNome(a, b),
  );
}
