"use client";

import Icon from "@/components/Icon";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState, type ReactNode } from "react";
import it from "@/i18n/it.json";
import { ARCH_NOMI } from "@/lib/battle/labels";
import { temaLuogo } from "@/lib/luoghiTema";
import {
  CON_CORSIA,
  costoIn,
  postiMax,
  type CartaView,
  type MossaIn,
  type StatoView,
} from "@/lib/duello";
import { corsiaUid, nomeUid, testoPreavviso, testoSegnale } from "@/lib/duelloProva";
import { CartaRetro } from "@/components/carta/Carta";
import DuelloCard, { DuelloTile } from "./DuelloCard";

interface Mossa {
  carta: CartaView;
  corsia: number;
  opzione?: number; // Duello sperimentale: corsia del segnale
}

/** Duello sperimentale: l'azione di forma scelta per questo turno (una sola). */
interface Forma {
  tipo: string; // azione della scheda (gear4, super_saiyan, ...)
  nome: string; // nome della forma
  effetto: string;
  preavviso: boolean;
  uid: number;
  corsia: number; // salto: dove resta o salta; altrimenti la corsia della base
  costo: number; // energia pagata in questo turno (con il preavviso: 0, paga il turno dopo)
  scambio?: [number, number];
}

/** Ogni corsia ha sempre 4 caselle della stessa misura: dove il luogo ne permette meno, le altre sono barrate. */
const POSTI_COLONNE = 4;

function Bloccato() {
  return (
    <div
      aria-hidden="true"
      title={it.duello.schedaBloccato}
      className="grid aspect-[1/1.2] place-items-center rounded-[3px] border-[1.5px] border-dashed border-white/10 bg-[repeating-linear-gradient(135deg,rgba(255,255,255,0.07)_0_3px,transparent_3px_7px)] text-white/25"
    >
      <Icon name="lock" className="size-[1.1em]" />
    </div>
  );
}

function Vuoto({ attivo }: { attivo?: boolean }) {
  return (
    <div
      aria-hidden="true"
      className={`aspect-[1/1.2] rounded-[3px] border-[1.5px] border-dashed ${
        attivo ? "border-[#ffd21f] bg-[#ffd21f]/10" : "border-white/20 bg-black/25"
      }`}
    />
  );
}

/** Il mazzo come pila di carte coperte: più carte restano, più è alta. */
function PilaMazzo({ n }: { n: number }) {
  const strati = Math.min(4, Math.max(0, Math.ceil(n / 2)));
  if (n <= 0) return null;
  return (
    <span className="pila w-6 sm:w-7" aria-hidden="true" title={String(n)}>
      {Array.from({ length: strati }, (_, i) => (
        <i
          key={i}
          style={{ transform: `translate(${(strati - i) * 2}px, ${(strati - i) * 2.5}px)` }}
        />
      ))}
      <CartaRetro />
    </span>
  );
}

/** Gemme a rombo: piene quelle disponibili, vuote quelle spese. */
function Gemme({ tot, piene, piccolo }: { tot: number; piene: number; piccolo?: boolean }) {
  return (
    <span className="inline-flex items-center gap-[0.45em] px-1" aria-hidden="true">
      {Array.from({ length: tot }, (_, i) => (
        <i
          key={i}
          className={`${piccolo ? "size-2" : "size-3"} rotate-45 border-[1.5px] border-black outline outline-1 outline-[#ffd21f]/60 ${
            i < piene ? "bg-[#ffd21f]" : "bg-transparent"
          }`}
        />
      ))}
    </span>
  );
}

export const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/** Plancia, mano e conferma: la stessa per la CPU, il rompicapo e i duelli in stanza. */
export default function DuelloBoard({
  stato,
  avversario,
  occupato,
  caption,
  onConferma,
  onSalta,
  attesa,
}: {
  stato: StatoView;
  avversario: string;
  occupato: boolean;
  caption: string | null;
  onConferma: (mosse: MossaIn[]) => void;
  onSalta?: () => void;
  attesa?: ReactNode; // es. timer del turno o «aspetto l'avversario»
}) {
  const [pending, setPending] = useState<Mossa[]>([]);
  const [sel, setSel] = useState<string | null>(null);
  const [dettaglio, setDettaglio] = useState<CartaView | null>(null);
  const [infoLuogo, setInfoLuogo] = useState<number | null>(null);
  // Duello sperimentale
  const [forma, setForma] = useState<Forma | null>(null);
  const [dove, setDove] = useState<string | null>(null); // carta in attesa della corsia del segnale
  const [pannello, setPannello] = useState<number | null>(null); // uid di Luffy con le forme aperte
  const [scambio, setScambio] = useState<number[] | null>(null); // scelta delle carte per Gear 5
  const [tecnica, setTecnica] = useState<{ corsia: number; vera: boolean } | null>(null);
  const [apriTecnica, setApriTecnica] = useState(false);
  const [arena, setArena] = useState<0 | 1 | null>(null); // upgrade C: ponte (0) o porto (1)
  const [ponte, setPonte] = useState<{ uid: number; corsia: number } | null>(null);
  const [apriPonte, setApriPonte] = useState(false);
  const [passa, setPassa] = useState<string | null>(null); // upgrade E: carta per il compagno
  const [apriPassa, setApriPassa] = useState(false);
  useEffect(() => {
    setPassa(null);
    setApriPassa(false);
    setArena(null);
    setPonte(null);
    setApriPonte(false);
    setTecnica(null);
    setApriTecnica(false);
    setPending([]);
    setSel(null);
    setForma(null);
    setDove(null);
    setPannello(null);
    setScambio(null);
  }, [stato.turno, stato.finita]);

  const speso =
    pending.reduce((s, m) => s + costoIn(m.carta, stato.luoghi[m.corsia], m.corsia), 0) +
    (forma?.costo ?? 0) +
    (tecnica && stato.tecnica ? stato.tecnica.costo : 0) +
    (ponte && stato.arena ? stato.arena.costo_ponte : 0) +
    (passa && stato.staffetta ? stato.staffetta.costo_passaggio : 0);
  const azioni = stato.azioni ?? [];
  const azioniDi = (uid: number) => azioni.filter((a) => a.uid === uid);
  const nomeLuogo = (k: number) =>
    `${fmt(it.prova.corsia, { n: k + 1 })} · ${stato.luoghi[k].nome}`;
  const inMano = stato.mano.filter(
    (c) => c.id !== passa && !pending.some((m) => m.carta.id === c.id),
  );
  const selCarta = inMano.find((c) => c.id === sel) ?? null;
  const posti = (k: number) =>
    postiMax(stato.luoghi[k]) -
    stato.corsie[k][0].length -
    pending.filter((m) => m.corsia === k).length;

  const gioca = (k: number) => {
    if (!selCarta || occupato) return;
    const costo = costoIn(selCarta, stato.luoghi[k], k);
    if (speso + costo > stato.energia || posti(k) <= 0) return;
    setPending([...pending, { carta: selCarta, corsia: k }]);
    setSel(null);
    if (stato.prova && CON_CORSIA[selCarta.mossa] && stato.turno < stato.turni)
      setDove(selCarta.id);
  };
  const mossaDove = pending.find((m) => m.carta.id === dove) ?? null;
  const corsieSegnale = (m: Mossa) =>
    stato.luoghi
      .map((_, k) => k)
      .filter((k) =>
        CON_CORSIA[m.carta.mossa] === "vicina" ? Math.abs(k - m.corsia) === 1 : true,
      );
  const scegliCorsia = (k: number) => {
    setPending(pending.map((m) => (m.carta.id === dove ? { ...m, opzione: k } : m)));
    setDove(null);
  };
  const tocca = (uid: number) => {
    if (!scambio) return false;
    const gia = scambio.includes(uid);
    const nuovo = gia ? scambio.filter((x) => x !== uid) : [...scambio, uid];
    if (nuovo.length === 2 && pannello !== null) {
      const [a, b] = nuovo;
      if (corsiaUid(stato, a) === corsiaUid(stato, b)) return true; // corsie diverse
      const az = azioniDi(pannello).find((x) => x.effetto === "scambio");
      if (az)
        setForma({
          tipo: az.forma,
          nome: az.nome ?? az.forma,
          effetto: az.effetto ?? "-",
          preavviso: !!az.preavviso,
          uid: pannello,
          corsia: corsiaUid(stato, pannello) ?? 0,
          costo: az.preavviso ? 0 : az.costo,
          scambio: [a, b],
        });
      setScambio(null);
      setPannello(null);
    } else setScambio(nuovo);
    return true;
  };
  const conferma = () => {
    const mosse: MossaIn[] = pending.map((m) => ({
      carta: m.carta.id,
      corsia: m.corsia,
      ...(m.opzione !== undefined ? { opzione: [m.opzione] } : {}),
    }));
    if (forma)
      mosse.push({
        carta: `!${forma.tipo}`,
        corsia: forma.corsia,
        opzione: [forma.uid, ...(forma.scambio ?? [])],
      });
    if (tecnica)
      mosse.push({ carta: "!tecnica", corsia: tecnica.corsia, opzione: [tecnica.vera ? 1 : 0] });
    if (arena !== null) mosse.push({ carta: "!arena", corsia: 1, opzione: [arena] });
    if (ponte) mosse.push({ carta: "!ponte", corsia: ponte.corsia, opzione: [ponte.uid] });
    if (passa)
      mosse.push({
        carta: "!passa",
        corsia: 0,
        opzione: [stato.mano.findIndex((c) => c.id === passa)],
      });
    onConferma(mosse);
  };

  const pulisci = (t: string) => t.replace(/^(Al rivelarsi|Continuo):\s*/i, "");
  const luogoInfo = infoLuogo !== null ? stato.luoghi[infoLuogo] : null;
  const didascalia =
    caption ??
    (stato.finita
      ? ""
      : selCarta
        ? `${selCarta.nome}: ${pulisci(selCarta.testo_mossa)} · ${pulisci(selCarta.testo_passiva)} — ${it.duello.sceltaCorsia}`
        : luogoInfo
          ? `${luogoInfo.nome}: ${luogoInfo.regola}${
              luogoInfo.favorisce.length
                ? ` (${luogoInfo.favorisce.map((a) => `+1 ${ARCH_NOMI[a] ?? a}`).join(", ")})`
                : ""
            }`
          : it.duello.sceltaCarta);

  return (
    <div className="space-y-2.5 md:space-y-4" data-testid="duello-gioco">
      <header className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-[1.7rem] leading-none sm:text-4xl" data-testid="duello-turno">
            {fmt(it.duello.turno, { n: Math.min(stato.turno, stato.turni), tot: stato.turni })}
          </h1>
          <span className="mt-1.5 flex gap-1" aria-hidden="true">
            {Array.from({ length: stato.turni }, (_, i) => (
              <i
                key={i}
                className={`h-1.5 w-5 -skew-x-[20deg] sm:w-8 ${
                  i < Math.min(stato.turno, stato.turni) ? "bg-[var(--accent)]" : "bg-white/15"
                }`}
              />
            ))}
          </span>
        </div>
        <div className="flex items-center gap-2.5 text-right text-xs font-bold leading-tight">
          <div>
            <div className="text-carta">
              {fmt(it.duello.oppMano, { nome: avversario, n: stato.mano_cpu })}
            </div>
            <div className="muted">{fmt(it.duello.mazzoRimasto, { n: stato.mazzo })}</div>
          </div>
          <PilaMazzo n={stato.mazzo} />
          <div className="flex pl-2" aria-hidden="true">
            {Array.from({ length: Math.min(5, stato.mano_cpu) }, (_, i) => (
              <span key={i} className="-ml-2 w-6 sm:w-7" style={{ rotate: `${(i - 2) * 5}deg` }}>
                <CartaRetro />
              </span>
            ))}
          </div>
        </div>
      </header>

      {/* le tre corsie stanno sempre affiancate, anche su telefono: tutta la partita in uno schermo */}
      <div className="grid grid-cols-3 gap-1.5 md:gap-4">
        {stato.luoghi.map((l, k) => {
          const [tu, cpu] = stato.totali[k];
          const mie = stato.corsie[k][0];
          const loro = stato.corsie[k][1];
          const prossime = pending.filter((m) => m.corsia === k);
          const tema = temaLuogo(l.id);
          const migliore = tu > cpu ? "tu" : cpu > tu ? "cpu" : "";
          const bordo = migliore === "tu" ? "#35d68a" : migliore === "cpu" ? "#ff5a45" : "#3a3842";
          const bloccati = Array.from(
            { length: Math.max(0, POSTI_COLONNE - postiMax(l)) },
            (_, n) => <Bloccato key={`bl${n}`} />,
          );
          const clsGriglia =
            "relative grid grid-cols-2 content-start gap-1 md:grid-cols-4 md:gap-1.5";
          return (
            <section
              key={l.id + k}
              className="relative isolate row-span-5 grid min-w-0 grid-rows-subgrid gap-1.5 overflow-hidden rounded-[5px] border-2 p-1.5 md:gap-2 md:p-3"
              style={{
                borderColor: bordo,
                boxShadow: `3px 3px 0 ${migliore ? bordo : "#000"}`,
                background: `linear-gradient(180deg, ${tema.da}, ${tema.a})`,
              }}
              data-testid={`corsia-${k}`}
            >
              <i
                aria-hidden="true"
                className="retino pointer-events-none absolute inset-x-0 top-0 -z-10 h-1/2 opacity-35"
                style={{
                  ["--accent" as string]: tema.accento,
                  WebkitMaskImage: "linear-gradient(#000, transparent)",
                  maskImage: "linear-gradient(#000, transparent)",
                }}
              />
              <span
                aria-hidden="true"
                className="pointer-events-none absolute left-1/2 top-1/2 -z-10 -translate-x-1/2 -translate-y-1/2 opacity-[0.1]"
                style={{ color: tema.accento }}
              >
                <Icon name={tema.simbolo} className="size-24 md:size-48" />
              </span>
              <div className="text-center">
                <button
                  type="button"
                  onClick={() => setInfoLuogo(infoLuogo === k ? null : k)}
                  aria-expanded={infoLuogo === k}
                  className="display flex min-h-8 w-full items-center justify-center gap-1 text-[0.95rem] leading-none md:pointer-events-none md:gap-2 md:text-2xl"
                  style={{ color: tema.accento }}
                >
                  <Icon name={tema.simbolo} className="size-[1em] shrink-0" />
                  <span className="truncate">{l.nome}</span>
                </button>
                <p
                  className="mt-1 line-clamp-4 text-[0.6rem] font-medium leading-tight text-white/85 md:line-clamp-none md:text-xs md:leading-snug"
                  data-testid={`regola-${k}`}
                >
                  {l.regola}
                </p>
                {l.favorisce.length > 0 && (
                  <p className="mt-1 flex flex-wrap justify-center gap-0.5 md:mt-1.5 md:gap-1">
                    {l.favorisce.map((a) => (
                      <span
                        key={a}
                        className="px-1 py-0.5 text-[0.52rem] font-black uppercase tracking-wide text-black md:px-1.5 md:text-[0.68rem]"
                        style={{ background: tema.accento }}
                      >
                        +1 {ARCH_NOMI[a] ?? a}
                      </span>
                    ))}
                  </p>
                )}
                {stato.prova && (
                  <ul className="mt-1 space-y-0.5 text-left" data-testid={`segnali-${k}`}>
                    {(stato.segnali ?? [])
                      .filter((sg) => sg.corsia === k)
                      .map((sg) => (
                        <li
                          key={`${sg.tipo}${sg.fonte}`}
                          data-testid="segnale"
                          className={`border-l-4 bg-black/55 px-1.5 py-0.5 text-[0.55rem] font-bold leading-tight md:text-[0.7rem] ${
                            sg.lato === 0 ? "border-[#35d68a]" : "border-[#ff5a45]"
                          }`}
                        >
                          {testoSegnale(sg, avversario)}
                        </li>
                      ))}
                    {(stato.preavvisi ?? [])
                      .filter((pv) => corsiaUid(stato, pv.uid) === k)
                      .map((pv) => (
                        <li
                          key={`g5${pv.uid}`}
                          data-testid="preavviso"
                          className={`border-l-4 bg-black/55 px-1.5 py-0.5 text-[0.55rem] font-bold leading-tight text-[#ffd21f] md:text-[0.7rem] ${
                            pv.lato === 0 ? "border-[#35d68a]" : "border-[#ff5a45]"
                          }`}
                        >
                          {testoPreavviso(pv, stato, avversario)}
                        </li>
                      ))}
                    {(stato.tecniche ?? [])
                      .filter((tc) => tc.corsia === k)
                      .map((tc) => (
                        <li
                          key={`tc${tc.lato}`}
                          data-testid="tecnica-segnale"
                          className={`border-l-4 bg-black/55 px-1.5 py-0.5 text-[0.55rem] font-bold leading-tight text-[#ffd21f] md:text-[0.7rem] ${
                            tc.lato === 0 ? "border-[#35d68a]" : "border-[#ff5a45]"
                          }`}
                        >
                          {tc.lato === 0
                            ? fmt(it.prova.tecnica.segnaleTua, {
                                tipo: tc.vera
                                  ? it.prova.tecnica.tipoVera
                                  : it.prova.tecnica.tipoFinta,
                                t: tc.turno,
                              })
                            : tc.vera === true || tc.vera === false
                              ? fmt(it.prova.tecnica.segnaleSvelata, {
                                  nome: avversario,
                                  tipo: tc.vera
                                    ? it.prova.tecnica.tipoVera
                                    : it.prova.tecnica.tipoFinta,
                                  t: tc.turno,
                                })
                              : fmt(it.prova.tecnica.segnaleSua, { nome: avversario, t: tc.turno })}
                        </li>
                      ))}
                  </ul>
                )}
              </div>
              <div className={clsGriglia}>
                {loro.map((i) => (
                  <DuelloTile
                    key={i.uid}
                    carta={i.carta}
                    potenza={i.potenza}
                    tinta="cpu"
                    forma={stato.prova}
                    onClick={() => setDettaglio(i.carta)}
                  />
                ))}
                {Array.from({ length: Math.max(0, postiMax(l) - loro.length) }, (_, n) => (
                  <Vuoto key={`vl${n}`} />
                ))}
                {bloccati}
              </div>
              {/* il punteggio della corsia: chi è avanti ha il numero su fondo pieno */}
              <div className="grid grid-cols-[1fr_auto_1fr] items-stretch border-2 border-black bg-black text-center">
                <span
                  className={`grid place-items-center px-1 py-0.5 leading-none ${
                    migliore === "tu" ? "bg-[#35d68a] text-black" : "text-[#6fe6ad]"
                  }`}
                >
                  <small className="text-[0.5rem] font-black uppercase tracking-[0.18em] opacity-80">
                    {it.duello.tu}
                  </small>
                  <span className="num text-lg md:text-3xl" data-testid={`tot-tu-${k}`}>
                    {tu}
                  </span>
                </span>
                <span className="display hidden items-center px-2 text-sm tracking-widest text-carta md:flex">
                  {tu > cpu ? it.duello.inVantaggio : cpu > tu ? it.duello.inSvantaggio : "PARI"}
                </span>
                <span
                  className={`col-start-3 grid place-items-center px-1 py-0.5 leading-none ${
                    migliore === "cpu" ? "bg-[#e0301f] text-white" : "text-[#ff9c8f]"
                  }`}
                >
                  <small className="max-w-full truncate text-[0.5rem] font-black uppercase tracking-[0.18em] opacity-80">
                    {it.duello.cpu}
                  </small>
                  <span className="num text-lg md:text-3xl" data-testid={`tot-cpu-${k}`}>
                    {cpu}
                  </span>
                </span>
              </div>
              <div className={clsGriglia}>
                {mie.map((i) => (
                  <div
                    key={i.uid}
                    className={`relative ${
                      scambio?.includes(i.uid)
                        ? "outline outline-2 outline-offset-1 outline-[#ffd21f]"
                        : scambio
                          ? "outline-dashed outline-1 outline-[#ffd21f]/60"
                          : ""
                    }`}
                    data-testid={`mia-${i.uid}`}
                  >
                    <DuelloTile
                      carta={i.carta}
                      potenza={i.potenza}
                      tinta="tu"
                      forma={stato.prova}
                      onClick={() => {
                        if (!tocca(i.uid)) setDettaglio(i.carta);
                      }}
                    />
                    {azioniDi(i.uid).length > 0 && !occupato && !scambio && (
                      <button
                        type="button"
                        className="absolute inset-x-0 -bottom-1 bg-[#ffd21f] px-0.5 text-[0.55rem] font-black uppercase tracking-wide text-black md:text-[0.65rem]"
                        onClick={() => {
                          setPannello(pannello === i.uid ? null : i.uid);
                          setSel(null);
                          setDove(null);
                        }}
                        data-testid="apri-forme"
                      >
                        {it.prova.forme}
                      </button>
                    )}
                  </div>
                ))}
                <AnimatePresence>
                  {prossime.map((m) => (
                    <motion.div
                      key={m.carta.id}
                      initial={{ opacity: 0, y: 16, scale: 1.25, rotate: -6 }}
                      animate={{ opacity: 1, y: 0, scale: 1, rotate: 0 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.22 }}
                      className="relative outline-dashed outline-2 outline-offset-1 outline-[#ffd21f]"
                    >
                      <DuelloTile
                        carta={m.carta}
                        potenza={m.carta.potenza}
                        tinta="tu"
                        onClick={() => {
                          setPending(pending.filter((x) => x !== m));
                          if (dove === m.carta.id) setDove(null);
                        }}
                      />
                      {m.opzione !== undefined && (
                        <span className="absolute inset-x-0 -bottom-1 bg-[#ffd21f] text-center text-[0.55rem] font-black text-black">
                          → {m.opzione + 1}
                        </span>
                      )}
                    </motion.div>
                  ))}
                </AnimatePresence>
                {Array.from({ length: Math.max(0, posti(k)) }, (_, n) => (
                  <Vuoto key={`vm${n}`} attivo={!!selCarta} />
                ))}
                {bloccati}
              </div>
              <button
                className={`btn mt-auto min-h-11 px-1 text-[0.8rem] md:text-base ${selCarta ? "btn-primary" : ""} ${stato.finita ? "hidden" : ""}`}
                disabled={
                  !selCarta ||
                  occupato ||
                  posti(k) <= 0 ||
                  speso + costoIn(selCarta, l, k) > stato.energia ||
                  stato.turno < (selCarta.dal_turno ?? 0)
                }
                onClick={() => gioca(k)}
                data-testid={`gioca-${k}`}
              >
                {selCarta && stato.turno < (selCarta.dal_turno ?? 0)
                  ? fmt(it.prova.dalTurno, { t: selCarta.dal_turno ?? 0 })
                  : selCarta && speso + costoIn(selCarta, l, k) > stato.energia
                    ? it.duello.troppoCara
                    : posti(k) <= 0
                      ? it.duello.corsiaPiena
                      : it.duello.gioca}
              </button>
            </section>
          );
        })}
      </div>

      {stato.finita && (
        <div
          className="min-h-6 text-center text-sm font-bold leading-snug text-amber-200"
          aria-live="polite"
          data-testid="duello-caption"
        >
          {didascalia}
        </div>
      )}

      {!stato.finita && (
        <section className="vetro barra-vetro sticky bottom-[3.75rem] z-30 space-y-1.5 rounded-[6px] !overflow-visible p-2 [--vetro:#15141a] sm:bottom-2 md:p-3">
          <div
            className={`line-clamp-2 min-h-[2.4em] text-[0.8rem] font-bold leading-[1.2] sm:text-sm ${
              caption ? "text-[#ffd21f]" : "text-[#dcd5c5]"
            }`}
            aria-live="polite"
            data-testid="duello-caption"
          >
            {caption && (
              <span key={caption} className="onoma colpo mr-2 text-base" aria-hidden="true">
                {it.duello.grido}
              </span>
            )}
            {didascalia}
          </div>
          {mossaDove && (
            <div className="space-y-1" data-testid="scegli-segnale">
              <p className="text-xs font-bold text-[#ffd21f]">
                {fmt((it.prova.dove as Record<string, string>)[mossaDove.carta.mossa] ?? "", {
                  carta: mossaDove.carta.nome,
                })}{" "}
                <span className="muted">{it.prova.automatica}</span>
              </p>
              <div className="flex flex-wrap gap-1.5">
                {corsieSegnale(mossaDove).map((k) => (
                  <button
                    key={k}
                    className="btn min-h-9 px-2 text-xs"
                    onClick={() => scegliCorsia(k)}
                    data-testid={`segnale-corsia-${k}`}
                  >
                    {nomeLuogo(k)}
                  </button>
                ))}
              </div>
            </div>
          )}
          {pannello !== null && !scambio && (
            <div className="space-y-1.5" data-testid="pannello-forme">
              <p className="text-xs font-bold text-[#ffd21f]">
                {fmt(it.prova.formeDi, { carta: nomeUid(stato, pannello) })}
              </p>
              {azioniDi(pannello).map((a) => {
                const nome = a.nome ?? a.forma;
                const scegli = (corsia: number, costo: number) => {
                  setForma({
                    tipo: a.forma,
                    nome,
                    effetto: a.effetto ?? "-",
                    preavviso: !!a.preavviso,
                    uid: a.uid,
                    corsia,
                    costo,
                  });
                  setPannello(null);
                };
                const troppo = speso - (forma?.costo ?? 0) + a.costo > stato.energia;
                const effetto = (it.prova.effetti as Record<string, string>)[a.effetto ?? "-"];
                const etichetta = fmt(a.preavviso ? it.prova.azioneAnnuncio : it.prova.azione, {
                  nome,
                  costo: a.costo,
                  potenza: a.potenza ?? 0,
                });
                return (
                  <div
                    key={a.forma}
                    className="flex flex-wrap items-center gap-1.5"
                    data-testid={`azione-${a.forma}`}
                  >
                    <span className="text-xs font-black">
                      {etichetta}
                      {effetto ? ` · ${effetto}` : ""}
                    </span>
                    {a.effetto === "salto" ? (
                      (a.corsie ?? []).map((k) => {
                        const qui = k === corsiaUid(stato, pannello);
                        return (
                          <button
                            key={k}
                            className="btn min-h-9 px-2 text-xs"
                            disabled={troppo}
                            onClick={() => scegli(k, a.costo)}
                            data-testid={`${a.forma}-${k}`}
                          >
                            {fmt(
                              qui
                                ? it.prova.resta
                                : posti(k) <= 0
                                  ? it.prova.saltaPiena
                                  : it.prova.salta,
                              { n: k + 1 },
                            )}
                          </button>
                        );
                      })
                    ) : a.effetto === "scambio" ? (
                      <>
                        <button
                          className="btn min-h-9 px-2 text-xs"
                          onClick={() =>
                            scegli(corsiaUid(stato, a.uid) ?? 0, a.preavviso ? 0 : a.costo)
                          }
                          data-testid={`${a.forma}-solo`}
                        >
                          {it.prova.soloTrasformazione}
                        </button>
                        <button
                          className="btn min-h-9 px-2 text-xs"
                          onClick={() => setScambio([])}
                          data-testid={`${a.forma}-scambio`}
                        >
                          {it.prova.scegliScambio}
                        </button>
                      </>
                    ) : (
                      <button
                        className="btn min-h-9 px-2 text-xs"
                        disabled={!a.preavviso && troppo}
                        onClick={() =>
                          scegli(corsiaUid(stato, a.uid) ?? 0, a.preavviso ? 0 : a.costo)
                        }
                        data-testid={`${a.forma}-vai`}
                      >
                        {a.preavviso ? it.prova.annuncia : it.prova.trasforma}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
          {scambio && (
            <div className="flex items-center justify-between gap-2" data-testid="scegli-scambio">
              <p className="text-xs font-bold text-[#ffd21f]">
                {fmt(it.prova.scegliDue, { n: scambio.length })}
              </p>
              <button
                className="btn min-h-9 px-2 text-xs"
                onClick={() => {
                  setScambio(null);
                  setPannello(null);
                }}
              >
                {it.prova.annulla}
              </button>
            </div>
          )}
          {stato.staffetta && !stato.finita && (
            <PannelloStaffetta
              stato={stato}
              occupato={occupato}
              inMano={inMano}
              passa={passa}
              setPassa={setPassa}
              apriPassa={apriPassa}
              setApriPassa={setApriPassa}
              libera={stato.energia - speso}
            />
          )}
          {stato.arena && !stato.finita && (
            <PannelloArena
              stato={stato}
              avversario={avversario}
              arena={arena}
              setArena={setArena}
              ponte={ponte}
              setPonte={setPonte}
              apriPonte={apriPonte}
              setApriPonte={setApriPonte}
              libera={stato.energia - speso}
            />
          )}
          {stato.tecnica && !tecnica && !apriTecnica && !stato.finita && (
            <button
              className="btn min-h-9 self-start px-2 text-xs"
              onClick={() => setApriTecnica(true)}
              data-testid="prepara-tecnica"
            >
              {fmt(it.prova.tecnica.prepara, {
                costo: stato.tecnica.costo,
                n: stato.tecnica.restanti,
              })}
            </button>
          )}
          {apriTecnica && stato.tecnica && (
            <div className="space-y-1.5" data-testid="pannello-tecnica">
              <p className="text-xs font-bold text-[#ffd21f]">
                {fmt(it.prova.tecnica.scegli, { danno: stato.tecnica.danno })}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {stato.tecnica.corsie.flatMap((k) =>
                  [true, false].map((vera) => (
                    <button
                      key={`${k}${vera}`}
                      className="btn min-h-9 px-2 text-xs"
                      disabled={speso + (stato.tecnica?.costo ?? 0) > stato.energia}
                      onClick={() => {
                        setTecnica({ corsia: k, vera });
                        setApriTecnica(false);
                      }}
                      data-testid={`tecnica-${vera ? "vera" : "finta"}-${k}`}
                    >
                      {fmt(vera ? it.prova.tecnica.vera : it.prova.tecnica.finta, { n: k + 1 })}
                    </button>
                  )),
                )}
                <button className="btn min-h-9 px-2 text-xs" onClick={() => setApriTecnica(false)}>
                  {it.prova.annulla}
                </button>
              </div>
            </div>
          )}
          {tecnica && stato.tecnica && (
            <div className="flex items-center justify-between gap-2" data-testid="tecnica-scelta">
              <p className="text-xs font-black text-[#ffd21f]">
                {fmt(tecnica.vera ? it.prova.tecnica.pendVera : it.prova.tecnica.pendFinta, {
                  n: tecnica.corsia + 1,
                  costo: stato.tecnica.costo,
                })}
              </p>
              <button className="btn min-h-9 px-2 text-xs" onClick={() => setTecnica(null)}>
                {it.prova.annulla}
              </button>
            </div>
          )}
          {forma && (
            <div className="flex items-center justify-between gap-2" data-testid="forma-scelta">
              <p className="text-xs font-black text-[#ffd21f]">
                {forma.scambio && !forma.preavviso
                  ? fmt(it.prova.pendScambioSubito, {
                      nome: forma.nome,
                      a: nomeUid(stato, forma.scambio[0]),
                      b: nomeUid(stato, forma.scambio[1]),
                      costo: forma.costo,
                    })
                  : forma.scambio
                    ? fmt(it.prova.pendScambio, {
                        nome: forma.nome,
                        a: nomeUid(stato, forma.scambio[0]),
                        b: nomeUid(stato, forma.scambio[1]),
                      })
                    : forma.preavviso
                      ? fmt(it.prova.pendAnnuncio, { nome: forma.nome })
                      : forma.effetto === "salto"
                        ? fmt(it.prova.pendSalto, {
                            nome: forma.nome,
                            n: forma.corsia + 1,
                            costo: forma.costo,
                          })
                        : fmt(it.prova.pendForma, { nome: forma.nome, costo: forma.costo })}
              </p>
              <button className="btn min-h-9 px-2 text-xs" onClick={() => setForma(null)}>
                {it.prova.annulla}
              </button>
            </div>
          )}
          {stato.risveglio && (
            <p className="text-xs font-bold" data-testid="risveglio">
              {fmt(it.prova.risveglio.contatore, {
                // il motore conta tutto (dato per la prova); qui basta arrivare alla soglia
                mio: Math.min(stato.risveglio.punti[0], stato.risveglio.soglia),
                suo: Math.min(stato.risveglio.punti[1], stato.risveglio.soglia),
                soglia: stato.risveglio.soglia,
                nome: avversario,
              })}
              {stato.risveglio.punti[0] >= stato.risveglio.soglia && (
                <span className="ml-2 text-[#ffd21f]">{it.prova.risveglio.pronto}</span>
              )}
            </p>
          )}
          <div className="flex items-center justify-between gap-2">
            <span className="flex items-center text-sm font-black" data-testid="duello-energia">
              <Icon name="bolt" className="size-[1.2em] text-amber-300" />
              <span className="sr-only sm:not-sr-only sm:ml-1">{it.duello.energia}:</span>
              <span className="num ml-1.5 text-base text-[#ffd21f]">
                {stato.energia - speso}/{stato.energia}
              </span>
              <span className="ml-1.5">
                <Gemme tot={Math.min(8, stato.energia)} piene={stato.energia - speso} />
              </span>
              {!!stato.riserva && (
                <span className="ml-1 text-xs text-amber-200" data-testid="duello-riserva">
                  {fmt(it.prova.riservata, { n: stato.riserva })}
                </span>
              )}
            </span>
            <div className="flex gap-2">
              {occupato && onSalta && (
                <button className="btn" onClick={onSalta}>
                  {it.duello.salta}
                </button>
              )}
              <button
                className="btn btn-primary px-4"
                disabled={occupato}
                onClick={conferma}
                data-testid="duello-conferma"
              >
                {pending.length || forma || tecnica || arena !== null || ponte || passa
                  ? it.duello.conferma
                  : it.duello.passa}
              </button>
            </div>
          </div>
          <div className="flex snap-x gap-2.5 overflow-x-auto px-1 pb-1.5 pt-2.5">
            {inMano.map((c) => (
              <div key={c.id} className="w-[5.4rem] shrink-0 snap-start sm:w-32 lg:w-36">
                <DuelloCard
                  mano
                  conScheda
                  carta={c}
                  selected={sel === c.id}
                  dim={c.costo > stato.energia - speso}
                  onClick={() => setSel(sel === c.id ? null : c.id)}
                  testId="duello-mano"
                />
              </div>
            ))}
          </div>
        </section>
      )}
      {attesa}
      {dettaglio && (
        <div
          className="fixed inset-0 z-[60] grid place-items-center bg-black/85 p-4"
          onClick={() => setDettaglio(null)}
          data-testid="duello-dettaglio"
        >
          <div className="w-64 max-w-full" onClick={(e) => e.stopPropagation()}>
            <DuelloCard carta={dettaglio} />
            <button className="btn mt-5 w-full" onClick={() => setDettaglio(null)}>
              {it.duello.chiudi}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

/** Upgrade C: stato dell'arena centrale, scelta di chi tiene il centro e passaggio sul ponte. */
function PannelloArena({
  stato,
  avversario,
  arena,
  setArena,
  ponte,
  setPonte,
  apriPonte,
  setApriPonte,
  libera,
}: {
  stato: StatoView;
  avversario: string;
  arena: 0 | 1 | null;
  setArena: (v: 0 | 1 | null) => void;
  ponte: { uid: number; corsia: number } | null;
  setPonte: (v: { uid: number; corsia: number } | null) => void;
  apriPonte: boolean;
  setApriPonte: (v: boolean) => void;
  libera: number;
}) {
  const A = it.prova.arene;
  const a = stato.arena!;
  const trasformato = ["ponte", "porto"].includes(stato.luoghi[1]?.id ?? "");
  const nome = (uid: number) => nomeUid(stato, uid);
  const mobili = a.ponte ?? [];
  return (
    <div className="space-y-1.5" data-testid="arena">
      {!trasformato && stato.turno <= a.turno_scelta && (
        <p className="text-xs muted" data-testid="arena-attesa">
          {fmt(A.attesa, { turno: a.turno_scelta })}
        </p>
      )}
      {!trasformato && stato.turno > a.turno_scelta && a.sceglie == null && (
        <p className="text-xs muted" data-testid="arena-resta">
          {A.resta}
        </p>
      )}
      {a.sceglie === 1 && (
        <p className="text-xs font-bold" data-testid="arena-rivale">
          {fmt(A.sceglieRivale, { nome: avversario })}
        </p>
      )}
      {a.da_scegliere && arena === null && (
        <div className="space-y-1.5" data-testid="arena-scelta">
          <p className="text-xs font-bold text-[#ffd21f]">{A.scegli}</p>
          <div className="grid grid-cols-2 gap-1.5">
            {([0, 1] as const).map((k) => (
              <button
                key={k}
                className="btn min-h-11 flex-col px-2 text-xs"
                onClick={() => setArena(k)}
                data-testid={`arena-${k ? "porto" : "ponte"}`}
              >
                <span className="font-black">{k ? A.porto : A.ponte}</span>
                <span className="muted">
                  {k
                    ? fmt(A.spiegaPorto, { energia: a.energia_porto })
                    : fmt(A.spiegaPonte, { costo: a.costo_ponte })}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
      {arena !== null && (
        <div className="flex items-center justify-between gap-2" data-testid="arena-pend">
          <p className="text-xs font-black text-[#ffd21f]">
            {fmt(A.pendArena, { tipo: arena ? A.porto : A.ponte })}
          </p>
          <button className="btn min-h-9 px-2 text-xs" onClick={() => setArena(null)}>
            {it.prova.annulla}
          </button>
        </div>
      )}
      {mobili.length > 0 && !ponte && !apriPonte && (
        <button
          className="btn min-h-9 self-start px-2 text-xs"
          disabled={libera < a.costo_ponte}
          onClick={() => setApriPonte(true)}
          data-testid="apri-ponte"
        >
          {fmt(A.attraversa, { costo: a.costo_ponte })}
        </button>
      )}
      {apriPonte && (
        <div className="space-y-1.5" data-testid="pannello-ponte">
          <p className="text-xs font-bold text-[#ffd21f]">{A.attraversaScegli}</p>
          <div className="flex flex-wrap gap-1.5">
            {mobili.flatMap((uid) => {
              const da = corsiaUid(stato, uid) ?? 1;
              return (da === 1 ? [0, 2] : [1]).map((k) => (
                <button
                  key={`${uid}-${k}`}
                  className="btn min-h-9 px-2 text-xs"
                  onClick={() => {
                    setPonte({ uid, corsia: k });
                    setApriPonte(false);
                  }}
                  data-testid={`ponte-${uid}-${k}`}
                >
                  {fmt(A.verso, { nome: nome(uid), n: k + 1 })}
                </button>
              ));
            })}
            <button className="btn min-h-9 px-2 text-xs" onClick={() => setApriPonte(false)}>
              {it.prova.annulla}
            </button>
          </div>
        </div>
      )}
      {ponte && (
        <div className="flex items-center justify-between gap-2" data-testid="ponte-pend">
          <p className="text-xs font-black text-[#ffd21f]">
            {fmt(A.pendPonte, { nome: nome(ponte.uid), n: ponte.corsia + 1, costo: a.costo_ponte })}
          </p>
          <button className="btn min-h-9 px-2 text-xs" onClick={() => setPonte(null)}>
            {it.prova.annulla}
          </button>
        </div>
      )}
    </div>
  );
}

/** Upgrade E: di chi è il turno nella squadra, la mano del compagno e il passaggio di una carta. */
function PannelloStaffetta({
  stato,
  occupato,
  inMano,
  passa,
  setPassa,
  apriPassa,
  setApriPassa,
  libera,
}: {
  stato: StatoView;
  occupato: boolean;
  inMano: CartaView[];
  passa: string | null;
  setPassa: (v: string | null) => void;
  apriPassa: boolean;
  setApriPassa: (v: boolean) => void;
  libera: number;
}) {
  const S = it.prova.staffetta;
  const sf = stato.staffetta!;
  const compagno = sf.nomi?.[0]?.[1 - sf.membro] ?? "?";
  const svolte = (sf.nomi ?? [])
    .flatMap((sq, i) => sq.map((n, k) => fmt(S.voce, { nome: n, n: sf.svolte[i]?.[k] ?? 0 })))
    .join(" · ");
  const nomeCarta = (id: string) => stato.mano.find((c) => c.id === id)?.nome ?? id;
  return (
    <div className="space-y-1.5" data-testid="staffetta">
      <p
        className={`text-xs font-black ${sf.tocca_a_te ? "text-[#ffd21f]" : ""}`}
        data-testid="staffetta-turno"
      >
        {sf.tocca_a_te
          ? fmt(S.toccaATe, { compagno })
          : fmt(S.toccaA, { compagno, t: stato.turno + 1 })}
      </p>
      <p className="text-xs muted">
        {fmt(S.carteCompagno, { compagno, n: sf.carte_compagno })}
        {svolte && <> · {fmt(S.svolte, { elenco: svolte })}</>}
      </p>
      {sf.tocca_a_te && stato.turno < 6 && !passa && !apriPassa && !occupato && (
        <button
          className="btn min-h-9 self-start px-2 text-xs"
          disabled={libera < sf.costo_passaggio || inMano.length === 0}
          onClick={() => setApriPassa(true)}
          data-testid="apri-passa"
        >
          {fmt(S.passa, { compagno, costo: sf.costo_passaggio })}
        </button>
      )}
      {apriPassa && (
        <div className="space-y-1.5" data-testid="pannello-passa">
          <p className="text-xs font-bold text-[#ffd21f]">{fmt(S.passaScegli, { compagno })}</p>
          <div className="flex flex-wrap gap-1.5">
            {inMano.map((c) => (
              <button
                key={c.id}
                className="btn min-h-9 px-2 text-xs"
                onClick={() => {
                  setPassa(c.id);
                  setApriPassa(false);
                }}
                data-testid={`passa-${c.id}`}
              >
                {c.nome}
              </button>
            ))}
            <button className="btn min-h-9 px-2 text-xs" onClick={() => setApriPassa(false)}>
              {it.prova.annulla}
            </button>
          </div>
        </div>
      )}
      {passa && (
        <div className="flex items-center justify-between gap-2" data-testid="passa-pend">
          <p className="text-xs font-black text-[#ffd21f]">
            {fmt(S.pendPassa, { carta: nomeCarta(passa), compagno, costo: sf.costo_passaggio })}
          </p>
          <button className="btn min-h-9 px-2 text-xs" onClick={() => setPassa(null)}>
            {it.prova.annulla}
          </button>
        </div>
      )}
    </div>
  );
}
