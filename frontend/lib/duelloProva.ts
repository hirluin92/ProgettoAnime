// Duello sperimentale: testi di segnali ed eventi (le regole stanno in backend/app/duello/motore.py).
import it from "@/i18n/it.json";
import type { PreavvisoView, SegnaleView, StatoView } from "./duello";

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/** Nome della carta in campo con questo uid (dalla plancia), o «una carta». */
export function nomeUid(stato: StatoView, uid: number): string {
  for (const corsia of stato.corsie)
    for (const lato of corsia) for (const i of lato) if (i.uid === uid) return i.carta.nome;
  return it.prova.unaCarta;
}

const chi = (lato: number, avversario: string) =>
  lato === 0 ? it.prova.tua : fmt(it.prova.dellAvv, { nome: avversario });

/** Il testo di un segnale pubblico, dal punto di vista di chi guarda. */
export function testoSegnale(s: SegnaleView, avversario: string): string {
  const modello = (it.prova.seg as Record<string, string>)[s.tipo] ?? s.tipo;
  const maschile = s.tipo === "portale" || s.tipo === "temporale" || s.tipo === "quaderno";
  return fmt(modello, {
    chi: maschile && s.lato === 0 ? it.prova.tuo : chi(s.lato, avversario),
    vittima: s.lato === 0 ? it.prova.rivale : it.prova.tuaVittima,
    vittime: s.lato === 0 ? it.prova.rivali : it.prova.tue,
    t: s.scade,
    verso: (s.verso ?? 0) + 1,
  });
}

export function testoPreavviso(p: PreavvisoView, stato: StatoView, avversario: string): string {
  const chiM = p.lato === 0 ? it.prova.tuo : fmt(it.prova.dellAvv, { nome: avversario });
  const base = { chiM, t: p.turno, forma: p.nome_forma || "Gear 5" };
  if (!p.scambio) return fmt(it.prova.seg.gear5, base);
  return fmt(it.prova.seg.gear5Scambio, {
    ...base,
    a: nomeUid(stato, p.scambio[0]),
    b: nomeUid(stato, p.scambio[1]),
  });
}

/** La corsia dove sta la carta con quell'uid (per mostrare il preavviso sotto Luffy). */
export function corsiaUid(stato: StatoView, uid: number): number | null {
  for (let k = 0; k < stato.corsie.length; k++)
    for (const lato of stato.corsie[k]) if (lato.some((i) => i.uid === uid)) return k;
  return null;
}

/** Le mosse nuove delle schede dedicate e le carte rimaste uguali per confronto. */
export const MOSSE_NUOVE = new Set([
  "capitano",
  "diretta",
  "trappola",
  "portale",
  "temporale",
  "pozione",
  // milestone 60: funzioni di ingegno, sostegno e tecnica
  "deduzione",
  "quaderno",
  "ombra",
  "regia",
  "alzata",
  "capsula",
  "scudo",
  "boogie",
  "taglio",
  "contromossa",
]);
export const CARTE_CONFRONTO = new Set(["tadashi-yamaguchi", "happy", "abel-walker", "lee-ju-hee"]);

type Evento = Record<string, unknown> & { t: string };

const EVENTI_PROVA = new Set([
  "segnale",
  "trappola",
  "pozione",
  "alzata",
  "funzione",
  "forma",
  "sposta",
  "bloccato",
  "scambio",
  "scambio_saltato",
  "preavviso",
  "decaduto",
  "temporale",
  "colpo",
  "orgoglio",
  "condivisione",
  "chakra",
  "dichiara",
  "tecnica",
  "finta",
  "tecnica_svanita",
  "risveglio",
  "arena_pronta",
  "passaggio",
  "svolta",
  "arena",
  "porto",
]);

export const eventoProva = (e: { t: string }) => EVENTI_PROVA.has(e.t);

/**
 * Didascalia di un evento del Duello sperimentale. `stato` è la plancia dopo il turno
 * (serve per i nomi delle carte); `nomi` aggiunge quelli delle carte appena svelate.
 */
export function testoEvento(
  e: Evento,
  stato: StatoView,
  avversario: string,
  nomi: Record<number, string> = {},
): string | null {
  const ev = it.prova.ev;
  const lato = e.lato as number | undefined;
  const chiE = lato === 0 ? it.prova.tu : avversario;
  const nome = (uid: unknown) => nomi[uid as number] ?? nomeUid(stato, uid as number);
  const n1 = (k: unknown) => (k as number) + 1;
  const forma = String(e.nome_forma ?? "");
  const bers = (e.bers as { uid: number; delta: number; schivata?: boolean }[] | undefined) ?? [];
  switch (e.t) {
    case "segnale":
      if (e.nullo) return fmt(ev.segnaleNullo, { chi: chiE, carta: nome(e.uid) });
      return fmt(ev.segnale, {
        chi: chiE,
        cosa: (ev.nomi as Record<string, string>)[e.tipo as string] ?? String(e.tipo),
        n: n1(e.corsia),
      });
    case "trappola": {
      const colpita = ((e.bers as { delta: number }[]) ?? []).some((b) => b.delta < 0);
      return fmt(colpita ? ev.trappola : ev.trappolaSchivata, { carta: nome(e.uid) });
    }
    case "pozione":
      return fmt(ev.pozione, { carta: nome(e.uid) });
    case "alzata":
      return fmt(ev.alzata, { carta: nome(e.uid) });
    case "funzione": {
      const modello = (ev.funzioni as Record<string, string>)[e.cosa as string];
      if (!modello) return null;
      const b = bers[0];
      return fmt(modello, {
        chi: chiE,
        carta: nome(e.uid),
        bers: b ? nome(b.uid) : "",
        n: n1(e.corsia),
        con: e.con !== undefined ? nome(e.con) : "",
        quanti: bers.length,
        annullati: (e.annullati as number) ?? 0,
        a: e.a !== undefined ? n1(e.a) : "",
      });
    }
    case "forma": {
      const c = e.carta_view as { nome: string; forma?: string | null } | undefined;
      return fmt(ev.forma, { chi: chiE, carta: c?.nome ?? nome(e.uid), forma: c?.forma ?? "" });
    }
    case "sposta":
      return fmt(e.motivo === "portale" ? ev.portale : e.motivo === "ponte" ? ev.ponte : ev.salto, {
        chi: chiE,
        carta: nome(e.uid),
        da: n1(e.da),
        a: n1(e.a),
      });
    case "bloccato":
      return fmt(ev.bloccato, { chi: chiE, carta: nome(e.uid), n: n1(e.corsia) });
    case "scambio": {
      const [a, b] = e.carte as number[];
      return fmt(ev.scambio, { chi: chiE, forma, a: nome(a), b: nome(b) });
    }
    case "scambio_saltato":
      return fmt(ev.scambioSaltato, { chi: chiE, forma });
    case "preavviso":
      return fmt(ev.preavviso, { chi: chiE, forma, t: e.turno as number });
    case "decaduto":
      return fmt(ev.decaduto, { chi: chiE, forma });
    case "colpo": {
      const b = bers[0];
      if (!b) return fmt(ev.colpoVuoto, { chi: chiE, carta: nome(e.uid) });
      return fmt(b.schivata ? ev.colpoSchivato : ev.colpo, {
        chi: chiE,
        carta: nome(e.uid),
        bers: nome(b.uid),
      });
    }
    case "orgoglio":
      return fmt(e.attivo ? ev.orgoglio : ev.orgoglioNo, { chi: chiE, carta: nome(e.uid) });
    case "condivisione":
      return fmt(ev.condivisione, { chi: chiE, carta: nome(e.uid), quanti: bers.length });
    case "dichiara":
      return fmt(ev.dichiara, { chi: chiE, n: n1(e.corsia), t: e.turno as number });
    case "tecnica": {
      const b = bers[0];
      if (!b) return fmt(ev.tecnicaVuota, { chi: chiE });
      return fmt(b.schivata ? ev.tecnicaSchivata : ev.tecnica, { chi: chiE, bers: nome(b.uid) });
    }
    case "finta":
      return fmt(ev.finta, { chi: chiE, n: n1(e.corsia) });
    case "tecnica_svanita":
      return fmt(ev.tecnicaSvanita, { chi: chiE, n: n1(e.corsia) });
    case "passaggio":
      return fmt(ev.passaggio, { chi: chiE });
    case "svolta": {
      const nomi = stato.staffetta?.nomi?.[e.lato === 0 ? 0 : 1];
      return fmt(ev.svolta, {
        chi: chiE,
        nome: nomi?.[e.membro as number] ?? "",
        corsie: (e.corsie as number[]).map((c) => c + 1).join(", "),
      });
    }
    case "arena_pronta":
      return e.lato === null || e.lato === undefined
        ? ev.arenaPari
        : fmt(ev.arenaPronta, { chi: chiE });
    case "arena":
      return fmt(ev.arena, {
        chi: chiE,
        luogo: e.luogo === "ponte" ? it.prova.arene.ponte : it.prova.arene.porto,
      });
    case "porto":
      return fmt(ev.porto, { chi: chiE, energia: e.energia as number });
    case "risveglio":
      if (e.pronto) return fmt(ev.risveglioPronto, { chi: chiE });
      return fmt(ev.risveglio, {
        chi: chiE,
        perse: e.perse as number,
        punti: e.punti as number,
        soglia: stato.risveglio?.soglia ?? "?",
      });
    case "chakra":
      return fmt(ev.chakra, { chi: chiE, carta: nome(e.uid) });
    case "temporale": {
      const quanti = ((e.bers as unknown[]) ?? []).length;
      return fmt(quanti ? ev.temporale : ev.temporaleVuoto, { n: n1(e.corsia), quanti });
    }
    default:
      return null;
  }
}
