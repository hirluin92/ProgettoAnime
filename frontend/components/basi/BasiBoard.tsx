"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useRef, useState } from "react";
import Carta from "@/components/carta/Carta";
import type { SegnoArena } from "@/components/basi/ArenaSantuario";
import it from "@/i18n/it.json";
import { Z_BASI_3D, costruisciBasi } from "@/lib/arena/basi3d";
import SegnalaProblema from "@/components/basi/SegnalaProblema";
import { Tributi } from "@/components/basi/regole";
import {
  Frecce,
  Guida,
  SegnoPrevisto,
  chiudiGuida,
  guidaDaFare,
  riapriGuida,
  type Freccia,
} from "@/components/basi/BasiAnteprima";
import {
  CartaMano,
  Gemma,
  Lanterne,
  Medaglione,
  Pagode,
  PulsanteConferma,
  TargaTurno,
  Trave,
} from "@/components/basi/BasiCornice";
import {
  PANNELLO,
  Icona,
  ORO,
  PulsanteForma,
  RIVALE,
  SegnoForma,
  Racconto,
  TU,
  SchedaCarta,
  SchedePiste,
  StemmaBase,
  AvvisoSenzaOrdini,
  AttDif,
  TargaPista,
} from "@/components/basi/BasiHud";
import {
  IconaAbilita,
  IconaForma,
  IconaOrdine,
  SchedeTrappole,
  ManoCoperta,
  PannelloArena,
  TastoBarra,
} from "@/components/basi/BasiComandi";
import {
  PIANO_VUOTO,
  TIPI_ORDINE,
  conBersaglio,
  senzaBersaglio,
  bersaglioValido,
  colpoPrevisto,
  dove,
  postoLibero,
  previstoDi,
  uidNuova,
  energiaRimasta,
  manoRimasta,
  puoScartare,
  nomiCarte,
  puoSchierare,
  motivoSchiera,
  tributiDelPiano,
  danniBasi,
  motivoOrdine,
  raccontoRicco,
  trovaIstanza,
  passiTurno,
  type AnteprimaBasi,
  type CadutaBasi,
  type CartaBasi,
  type EventoBasi,
  type IstanzaBasi,
  type PianoBasi,
  type PrevistoBasi,
  type StatoBasi,
  type TipoOrdine,
  unDanno,
} from "@/lib/basi";

const B = it.basi;
const U = it.basi.ui;
const T = it.basi.posizioni.tributi;
const F = it.basi.posizioni.effetti;
const VISTA = "inkiri-basi-vista";
/** quanto dura ogni colpo del turno a fasi */
const PASSO_MS = 750;
/** un colpo col conto «5 − 2 = 3» resta un po' di più: va letto */
const PASSO_CONTO_MS = 1100;
const GRANDE = "inkiri-basi-grande";
/** l'avviso sul turno vuoto si vede una volta sola, poi mai più */
const AVVISO = "inkiri-basi-avviso";
const S = it.basi.ui.schermo;

// l'arena «Santuario della marea» (motore WebGL del committente) si scarica solo quando si apre;
// le tre corsie sono sempre basalto, ghiaccio e guado nella nebbia, il potere è scritto sopra
const ArenaSantuario = dynamic(() => import("@/components/basi/ArenaSantuario"), { ssr: false });

interface PostoProps {
  ist: IstanzaBasi | null;
  nuova?: CartaBasi;
  arriva?: string;
  etichetta?: string | null;
  scelto?: boolean;
  attenuato?: boolean;
  bersaglio?: boolean;
  rivale?: boolean;
  /** la carta si è appena trasformata: lampo dorato */
  lampo?: boolean;
  /** regole «posizioni»: la carta è (o entra) in difesa */
  guardia?: boolean;
  /** turno a fasi: chi colpisce, chi è colpito o curato, e il numero che compare */
  colpo?: "attacca" | "colpito" | "curato";
  segno?: string;
  /** base semplice: il conto del colpo, «5 − 2 = 3», scritto sulla carta colpita */
  conto?: string;
  /** carta caduta in questo turno: in piedi finché il colpo non arriva (vita), poi «KO» */
  caduta?: { carta: CartaBasi | null; vita: number | null };
  /** numero del passo: rifà partire le animazioni quando la stessa carta è colpita di nuovo */
  passo?: number;
  /** anteprima: quanta Vita perderebbe e se cadrebbe, se il rivale non cambia nulla */
  previsto?: PrevistoBasi | null;
  testId: string;
  onClick: () => void;
}

/** Gli effetti del turno a fasi sopra una carta: bagliore di chi colpisce, lampo rosso o verde
 * di chi riceve, il numero che sale, il timbro «KO». */
function EffettiColpo({
  colpo,
  segno,
  conto,
  ko,
  passo,
}: {
  colpo?: PostoProps["colpo"];
  segno?: string;
  conto?: string;
  ko?: boolean;
  passo?: number;
}) {
  return (
    <>
      {colpo && <span key={`c${passo}`} className={`basi-${colpo}`} aria-hidden="true" />}
      {segno && (
        <span
          key={`s${passo}`}
          className={`basi-segno num ${segno.startsWith("+") ? "bg-[#0f6b3a]" : "bg-[#b3180a]"}`}
          data-testid="basi-segno"
        >
          {/* sul telefono le carte sono strette: il conto resta nella barra in alto */}
          {conto ? (
            <>
              <span className="sm:hidden">{segno}</span>
              <span className="hidden sm:inline">{conto}</span>
            </>
          ) : (
            segno
          )}
        </span>
      )}
      {ko && (
        <span className="basi-ko" data-testid="basi-ko">
          {U.ko}
        </span>
      )}
    </>
  );
}

/** Un posto sull'arena 3D: cerchio con la faccia del personaggio e la vita, oppure vuoto. */
function Posto3D({
  ist,
  nuova,
  arriva,
  etichetta,
  scelto,
  attenuato,
  bersaglio,
  rivale,
  lampo,
  guardia,
  colpo,
  segno,
  conto,
  caduta,
  passo,
  previsto,
  testId,
  onClick,
}: PostoProps) {
  const ko = !ist && !nuova && !!caduta && caduta.vita == null;
  const carta = ist?.carta ?? nuova ?? caduta?.carta ?? undefined;
  const vitaVista = ist ? ist.vita : caduta && !nuova ? (caduta.vita ?? 0) : carta?.vita;
  const anello = bersaglio
    ? "ring-2 ring-[#ffd21f] ring-offset-1 ring-offset-black animate-pulse"
    : scelto
      ? "ring-2 ring-white ring-offset-1 ring-offset-black"
      : "";
  const bordo = ist?.trasformata
    ? "border-2 border-[#ffd21f] shadow-[0_0_12px_#ffd21f]"
    : guardia
      ? "border-2 border-[#5fb6ff] shadow-[0_0_10px_#2f8fe0]"
      : rivale
        ? "border-[#ffb494]"
        : "border-[#a3f4db]";
  return (
    <button
      type="button"
      data-guardia={guardia && carta ? "" : undefined}
      className={`pointer-events-auto relative grid h-[calc(var(--u,30px)*2.05)] w-[calc(var(--u,30px)*1.42)] place-items-center rounded-[4px] ${anello} ${
        carta
          ? `overflow-visible border bg-[#23313b] shadow-[0_3px_4px_#000a] ${bordo}`
          : "border border-dashed border-white/45 bg-[#0b1a20]/35"
      } ${attenuato || nuova ? "opacity-60" : ""} ${ko ? "basi-caduta" : ""}`}
      data-testid={testId}
      data-carta={ist || nuova ? "" : undefined}
      data-ko={ko ? "" : undefined}
      aria-label={
        ko && carta
          ? fmt(U.koDi, { nome: carta.nome })
          : carta
            ? `${carta.nome}, ${fmt(U.numeriCarta, { att: ist ? ist.att : carta.att, dif: ist ? ist.dif : carta.dif, vita: vitaVista ?? 0 })}${guardia ? `, ${B.posizioni.inDifesa}` : ""}`
            : B.postoLibero
      }
      title={carta?.nome}
      onClick={onClick}
    >
      {carta?.immagine_url && (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={carta.immagine_url}
          alt=""
          className="absolute inset-0 size-full rounded-[3px] object-cover object-[50%_30%]"
        />
      )}
      {carta && !ko && (
        <span className="num absolute right-0 top-0 rounded-bl-[5px] bg-[#101d26f2] px-1 py-0.5 text-[calc(var(--u,30px)*0.5)] leading-none text-[#fff8db]">
          {vitaVista}
        </span>
      )}
      {carta && !ko && (
        <span
          className="pointer-events-none absolute inset-x-0 bottom-0 z-10 flex justify-center gap-0.5 text-[calc(var(--u,30px)*0.4)] font-black leading-none"
          aria-hidden="true"
          data-testid="basi-attdif"
        >
          <span
            className={`rounded-[3px] bg-[#c4210f] px-[3px] py-px text-white ${guardia ? "opacity-45" : ""}`}
          >
            {ist ? ist.att : carta.att}
            {carta.segno_passiva === "att" && <SegnoPassiva />}
          </span>
          <span
            className={`rounded-[3px] bg-[#1f6fb5] px-[3px] py-px text-white ${guardia ? "ring-1 ring-white" : ""}`}
          >
            {ist ? ist.dif : carta.dif}
            {carta.segno_passiva === "dif" && <SegnoPassiva />}
          </span>
        </span>
      )}
      {carta && !ko && guardia && <SegnoGuardia />}
      {carta && !ko && previsto && <SegnoPrevisto previsto={previsto} nome={carta.nome} />}
      {!carta && arriva && <span className="text-[0.5rem] font-black text-white">→</span>}
      {ist && <SegnoForma uid={ist.uid} trasformata={ist.trasformata} />}
      {lampo && <span className="basi-lampo" aria-hidden="true" />}
      <EffettiColpo colpo={colpo} segno={segno} conto={conto} ko={ko} passo={passo} />
      {etichetta && (
        <span
          className="absolute bottom-full left-1/2 mb-2.5 w-max max-w-[max(5.5rem,calc(var(--u,30px)*4))] -translate-x-1/2 rounded-[3px] border border-black bg-[#fff3d4] px-1 text-center text-[0.62rem] font-black uppercase leading-[1.15] text-[#12282b] shadow md:text-[0.7rem]"
          data-testid="basi-etichetta"
        >
          {etichetta}
        </span>
      )}
    </button>
  );
}

/** Regole «posizioni»: lo scudo sulla carta che è in difesa. */
function SegnoGuardia() {
  return (
    <span
      className="absolute left-0 top-0 z-10 grid place-items-center rounded-br-[5px] bg-[#1f6fb5] p-[2px] text-white shadow"
      title={B.posizioni.inDifesa}
      data-testid="basi-guardia"
    >
      <Icona nome="difendi" className="size-[calc(var(--u,30px)*0.5)] min-h-3 min-w-3" />
    </span>
  );
}

/** La passiva cambia i colpi oltre i numeri scritti: un segno accanto al numero che riguarda. */
function SegnoPassiva() {
  return (
    <span className="ml-px align-top text-[0.7em] text-[#ffe9a0]" data-testid="basi-segno-passiva">
      ✦
    </span>
  );
}

/** dove stanno i posti sull'arena: in fondo i 3 del rivale, davanti i 3 tuoi */
const X_POSTO = [-1.38, 0, 1.38];
const Z_POSTI = [3.3, -3.3];

export const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

type Sel =
  | null
  // `tributi`: le mie carte in campo già scelte da sacrificare per schierarla (regole a tributi)
  | { k: "mano"; carta: CartaBasi; tributi?: number[] }
  | { k: "campo"; uid: number }
  | { k: "rivale"; uid: number }
  | { k: "ordine"; uid: number; tipo: TipoOrdine };

interface Props {
  stato: StatoBasi;
  eventi: EventoBasi[];
  onConferma: (piano: PianoBasi) => void;
  /** il piano è già stato consegnato: si aspetta il rivale */
  inviato?: boolean;
  occupato?: boolean;
  rivalePronto?: boolean;
  /** secondi rimasti (stanze fra amici) */
  secondi?: number | null;
  nomeRivale?: string;
  /** codice del registro della partita, per «Segnala un problema» (milestone 71) */
  codice?: string | null;
  /** chiede al server cosa succederebbe con questo piano se il rivale non facesse nulla */
  anteprima?: (piano: PianoBasi) => Promise<AnteprimaBasi | null>;
  /** un errore da mostrare sopra la plancia (a tutto schermo la pagina sotto non si vede) */
  errore?: string | null;
  /** un avviso che non è un errore (partita ripresa dopo una ricarica) */
  nota?: string | null;
}

export default function BasiBoard({
  stato,
  eventi,
  onConferma,
  inviato,
  occupato,
  rivalePronto,
  secondi,
  nomeRivale,
  codice,
  anteprima,
  errore,
  nota,
}: Props) {
  const [piano, setPiano] = useState<PianoBasi>(PIANO_VUOTO);
  const [sel, setSel] = useState<Sel>(null);
  // la plancia 3D è la vista principale; quella piatta resta come alternativa (e se manca WebGL)
  const [vista, setVista] = useState<"3d" | "piatta">("3d");
  const [fuoco, setFuoco] = useState<number | null>(null);
  const [avviso, setAvviso] = useState(false);
  // partita a tutto schermo (milestone 69): si può tornare alla pagina con il sito intorno
  const [grandePref, setGrandePref] = useState(true);
  const [pannello, setPannello] = useState<null | "racconto" | "piste" | "carta" | "trappole">(
    null,
  );
  const [menu, setMenu] = useState(false);
  const [suggerimento, setSuggerimento] = useState<string | null>(null);
  const [intero, setIntero] = useState(false);
  const [schermoPossibile, setSchermoPossibile] = useState(false);
  // la guida dei primi turni: un consiglio per turno, finché non l'hai finita o saltata
  const [guida, setGuida] = useState(false);
  const [guidaPasso, setGuidaPasso] = useState(0);
  // l'errore si chiude con un tocco (sul telefono copre i pulsanti degli ordini)
  const [erroreChiuso, setErroreChiuso] = useState(false);
  useEffect(() => setErroreChiuso(false), [errore]);
  const [guidaTurno, setGuidaTurno] = useState(0);
  const arena = useRef<HTMLDivElement>(null);
  useEffect(() => {
    setGuida(guidaDaFare());
    if (localStorage.getItem(VISTA) === "piatta") setVista("piatta");
    if (localStorage.getItem(GRANDE) === "no") setGrandePref(false);
    setSchermoPossibile(!!document.fullscreenEnabled);
    const cambio = () => setIntero(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", cambio);
    return () => document.removeEventListener("fullscreenchange", cambio);
  }, []);
  const cambiaGrande = (v: boolean) => {
    setGrandePref(v);
    localStorage.setItem(GRANDE, v ? "si" : "no");
  };
  const schermoIntero = () => {
    if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
    else void document.documentElement.requestFullscreen?.().catch(() => undefined);
  };
  // a tutto schermo la pagina sotto non scorre
  useEffect(() => {
    if (!grandePref || stato.finita) return;
    const prima = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prima;
    };
  }, [grandePref, stato.finita]);
  // il perché di un'icona spenta resta qualche secondo
  useEffect(() => {
    if (!suggerimento) return;
    const t = setTimeout(() => setSuggerimento(null), 3500);
    return () => clearTimeout(t);
  }, [suggerimento]);
  const spiega = (testo: string) => setSuggerimento(testo);
  const cambiaVista = (v: "3d" | "piatta") => {
    setVista(v);
    localStorage.setItem(VISTA, v);
  };
  useEffect(() => {
    setPiano(PIANO_VUOTO);
    setSel(null);
    setSuggerimento(null);
  }, [stato.turno, stato.finita]);
  // il racconto non si apre da solo: dopo ogni turno il suo tasto ha un pallino finché non lo leggi
  const ciSonoEventi = eventi.length > 0;
  const [daLeggere, setDaLeggere] = useState(false);
  useEffect(() => {
    setDaLeggere(ciSonoEventi);
  }, [stato.turno, stato.finita, ciSonoEventi]);
  // anche se il turno nuovo arriva mentre il racconto è già aperto, il pallino non torna
  useEffect(() => {
    if (pannello === "racconto" && daLeggere) setDaLeggere(false);
  }, [pannello, daLeggere]);
  // toccare una carta chiude il racconto e le piste, per lasciar vedere l'arena
  useEffect(() => {
    if (sel) setPannello((p) => (p === "carta" ? p : null));
    else setPannello((p) => (p === "carta" ? null : p));
    setSuggerimento(null);
  }, [sel]);

  const mano = manoRimasta(stato, piano);
  // i ritratti dei medaglioni: la prima carta vista di ciascuno, poi restano fermi
  const ritratti = useRef<[string | null, string | null]>([null, null]);
  if (!ritratti.current[0]) ritratti.current[0] = stato.mano[0]?.immagine_url ?? null;
  if (!ritratti.current[1]) {
    for (const c of stato.corsie)
      for (const i of c.posti[1])
        if (i && !ritratti.current[1]) ritratti.current[1] = i.carta.immagine_url ?? null;
  }
  const energia = energiaRimasta(stato, piano);
  // nomi delle carte viste nei turni prima: chi si ritira o cade non è più in campo
  const noti = useRef<Record<number, string>>({});
  const righe = useMemo(() => {
    if (stato.turno === 1) noti.current = {}; // partita nuova
    const r = raccontoRicco(stato, eventi, noti.current);
    noti.current = { ...noti.current, ...nomiCarte(stato, eventi) };
    return r;
  }, [stato, eventi]);
  // turno a fasi (milestone 76): i colpi si rivedono uno alla volta sull'arena, partendo dallo
  // stato di prima del turno; chi cade lascia il segno «KO» fino al turno dopo
  const ultimoStato = useRef<StatoBasi | null>(null);
  const turnoRivisto = useMemo(
    () => passiTurno(ultimoStato.current, stato, eventi),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- solo a turno nuovo: nelle stanze lo stesso stato può arrivare più volte
    [stato.turno, stato.finita],
  );
  useEffect(() => {
    ultimoStato.current = stato;
  }, [stato]);
  const [passo, setPasso] = useState<number | null>(null);
  useEffect(() => {
    const quieto = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    setPasso(turnoRivisto.passi.length > 0 && !quieto ? 0 : null);
  }, [turnoRivisto]);
  useEffect(() => {
    if (passo === null) return;
    const t = setTimeout(
      () => setPasso((p) => (p === null || p + 1 >= turnoRivisto.passi.length ? null : p + 1)),
      turnoRivisto.passi[passo]?.conto ? PASSO_CONTO_MS : PASSO_MS,
    );
    return () => clearTimeout(t);
  }, [passo, turnoRivisto]);
  const fase = passo === null ? null : (turnoRivisto.passi[passo] ?? null);
  // anteprima (milestone 87): a ogni cambio del piano il server simula il turno col rivale fermo
  const [prevista, setPrevista] = useState<AnteprimaBasi | null>(null);
  const chiedi = useRef(anteprima);
  chiedi.current = anteprima;
  const chiavePiano = JSON.stringify(piano);
  useEffect(() => {
    const f = chiedi.current;
    if (!f || stato.finita) {
      setPrevista(null);
      return;
    }
    let vivo = true;
    const t = setTimeout(() => {
      f(JSON.parse(chiavePiano) as PianoBasi)
        .then((a) => vivo && setPrevista(a && a.turno === stato.turno ? a : null))
        .catch(() => vivo && setPrevista(null));
    }, 160);
    return () => {
      vivo = false;
      clearTimeout(t);
    };
  }, [chiavePiano, stato.turno, stato.finita]);
  // mentre il turno si rivede colpo per colpo la previsione non serve
  const vp = passo === null && !stato.finita && prevista?.turno === stato.turno ? prevista : null;
  const cadutaIn = (lato: number, c: number, p: number): CadutaBasi | undefined =>
    turnoRivisto.cadute.find((x) => x.lato === lato && x.corsia === c && x.posto === p);
  /** gli effetti del passo e la carta caduta per un posto (uguali per plancia piatta e 3D) */
  const effettiPosto = (
    lato: number,
    c: number,
    p: number,
    ist: IstanzaBasi | null,
  ): Pick<PostoProps, "ist" | "colpo" | "segno" | "conto" | "caduta" | "passo"> => {
    const morta = ist ? undefined : cadutaIn(lato, c, p);
    const uid = ist?.uid ?? morta?.uid;
    const caduta = morta
      ? {
          carta: morta.carta,
          vita: fase && !fase.ko.includes(morta.uid) ? (fase.vita[morta.uid] ?? null) : null,
        }
      : undefined;
    if (!fase || uid === undefined) return { ist, caduta };
    const v = ist ? fase.vita[ist.uid] : undefined;
    return {
      ist: ist && v !== undefined ? { ...ist, vita: v } : ist,
      caduta,
      passo: passo ?? undefined,
      segno: fase.segni[uid],
      conto: fase.contoSu === uid ? fase.conto : undefined,
      colpo:
        fase.attacca === uid
          ? "attacca"
          : fase.colpiti.includes(uid)
            ? "colpito"
            : fase.curati.includes(uid)
              ? "curato"
              : undefined,
    };
  };
  const bloccato = inviato || occupato || stato.finita;
  const ordineDi = (uid: number) => piano.ordini.find((o) => o.uid === uid);
  const nuovaIn = (c: number, p: number) =>
    piano.schiera.find((x) => x.corsia === c && x.posto === p);
  const cartaDi = (id: string) => stato.mano.find((c) => c.id === id);
  const arrivaIn = (c: number, p: number) =>
    piano.ordini.find(
      (o) => (o.tipo === "sposta" || o.tipo === "abilita") && o.corsia === c && o.posto === p,
    );

  const aggiungiOrdine = (o: PianoBasi["ordini"][number]) => {
    setPiano((p) => ({ ...p, ordini: [...p.ordini, o] }));
    setSel(null);
  };

  /** effetto dalla mano: la carta scelta si scarta su questa carta in campo */
  const scarta = (carta: CartaBasi, uid: number) => {
    setPiano((x) => ({ ...x, scarti: [{ carta: carta.id, bersaglio: uid }] }));
    setSel(null);
  };
  const scarto = (piano.scarti ?? [])[0];
  const effettoScartato = scarto ? stato.mano.find((x) => x.id === scarto.carta) : undefined;

  const toccaMio = (c: number, p: number, ist: IstanzaBasi | null) => {
    if (bloccato) return;
    if (sel?.k === "mano" && ist && puoScartare(stato, piano, sel.carta, ist, 0)) {
      scarta(sel.carta, ist.uid);
      return;
    }
    // regole a tributi: prima si toccano le proprie carte da sacrificare, poi il posto
    const scelti = sel?.k === "mano" ? (sel.tributi ?? []) : [];
    if (sel?.k === "mano" && stato.tributi && ist && piano.schiera.length === 0) {
      const servono = sel.carta.tributi ?? 0;
      if (scelti.includes(ist.uid)) {
        if (scelti.length < servono) {
          setSel({ ...sel, tributi: scelti.filter((u) => u !== ist.uid) });
          return;
        } // altrimenti la carta nuova entra al suo posto (qui sotto)
      } else if (scelti.length < servono) {
        setSel({ ...sel, tributi: [...scelti, ist.uid] });
        return;
      }
    }
    if (sel?.k === "mano" && puoSchierare(stato, piano, sel.carta, c, p, scelti)) {
      setPiano((x) => ({
        ...x,
        ordini: x.ordini.filter((o) => !scelti.includes(o.uid)), // chi è sacrificato non ha ordini
        schiera: [
          ...x.schiera,
          {
            carta: sel.carta.id,
            corsia: c,
            posto: p,
            ...(scelti.length ? { tributi: scelti } : {}),
          },
        ],
      }));
      setSel(null);
      return;
    }
    if (
      sel?.k === "ordine" &&
      bersaglioValido(stato, piano, sel.uid, sel.tipo, {
        uid: ist?.uid,
        corsia: c,
        posto: p,
        lato: 0,
      })
    ) {
      aggiungiOrdine(
        sel.tipo === "sposta" ||
          (sel.tipo === "abilita" &&
            trovaIstanza(stato, sel.uid)?.carta.bersaglio_attiva === "posto")
          ? { tipo: sel.tipo, uid: sel.uid, corsia: c, posto: p }
          : sel.tipo === "difendi" && ist!.uid === sel.uid
            ? { tipo: sel.tipo, uid: sel.uid } // posizioni: solo in difesa, senza coprire nessuno
            : { tipo: sel.tipo, uid: sel.uid, bersaglio: ist!.uid },
      );
      return;
    }
    const nuova = nuovaIn(c, p);
    if (nuova) {
      // posizioni: il primo tocco la gira in difesa, il secondo la toglie dal piano
      if (stato.posizioni && !nuova.difesa)
        setPiano((x) => ({
          ...x,
          schiera: x.schiera.map((y) => (y === nuova ? { ...y, difesa: true } : y)),
        }));
      else setPiano((x) => ({ ...x, schiera: x.schiera.filter((y) => y !== nuova) }));
      return;
    }
    if (ist && tributiDelPiano(piano).includes(ist.uid)) {
      // toccare la carta sacrificata annulla lo schieramento che la chiedeva
      setPiano((x) => ({
        ...x,
        schiera: x.schiera.filter((y) => !(y.tributi ?? []).includes(ist.uid)),
      }));
      setSel(null);
      return;
    }
    if (ist) {
      if (ordineDi(ist.uid)) {
        setPiano((x) => ({ ...x, ordini: x.ordini.filter((o) => o.uid !== ist.uid) }));
        setSel(null);
        return;
      }
      setSel({ k: "campo", uid: ist.uid });
    }
  };

  const toccaSuo = (c: number, p: number, ist: IstanzaBasi | null) => {
    if (!ist || stato.finita) return;
    if (sel?.k === "mano" && !bloccato && puoScartare(stato, piano, sel.carta, ist, 1)) {
      scarta(sel.carta, ist.uid);
      return;
    }
    if (sel?.k === "ordine") {
      if (
        !bloccato &&
        bersaglioValido(stato, piano, sel.uid, sel.tipo, {
          uid: ist.uid,
          corsia: c,
          posto: p,
          lato: 1,
        })
      )
        aggiungiOrdine({ tipo: sel.tipo, uid: sel.uid, bersaglio: ist.uid });
      return;
    }
    // nessun ordine in corso: toccare una carta del rivale apre la sua scheda
    if (sel?.k === "rivale" && sel.uid === ist.uid) {
      setSel(null);
      return;
    }
    setSel({ k: "rivale", uid: ist.uid });
    setPannello("carta");
  };

  const scegliOrdine = (uid: number, tipo: TipoOrdine) => {
    if (senzaBersaglio(stato, uid, tipo)) aggiungiOrdine({ tipo, uid });
    else if (conBersaglio(tipo, trovaIstanza(stato, uid)?.carta))
      setSel({ k: "ordine", uid, tipo });
    else aggiungiOrdine({ tipo, uid });
  };

  /** posizioni: «Difendi» mette in difesa, «Attacca» riporta in attacco chi è in difesa */
  const nomiPosizione = (t: TipoOrdine, ist: IstanzaBasi) => {
    const P = B.posizioni;
    if (!stato.posizioni) return {};
    if (t === "difendi")
      return ist.guardia
        ? { cosaFa: P.spiega.copri }
        : { nome: P.inDifesa, cosaFa: P.spiega.difesa };
    if (t === "attacca")
      return ist.guardia
        ? { nome: P.inAttacco, cosaFa: P.spiega.attacco }
        : { cosaFa: P.spiega.mira };
    return {};
  };

  const etichettaOrdine = (uid: number) => {
    const o = ordineDi(uid);
    if (!o) return null;
    const bers = o.bersaglio ? trovaIstanza(stato, o.bersaglio)?.carta.nome : null;
    // posizioni: l'ordine senza bersaglio è solo il cambio di posizione
    if (stato.posizioni && !bers && (o.tipo === "attacca" || o.tipo === "difendi"))
      return o.tipo === "attacca" ? B.posizioni.inAttacco : B.posizioni.inDifesa;
    const nomeOrdine =
      o.tipo === "abilita"
        ? (trovaIstanza(stato, uid)?.carta.attiva ?? "")
        : o.tipo === "trasforma" && stato.risveglio
          ? B.ordiniNuove.trasforma
          : B.ordini[o.tipo];
    const dove =
      (o.tipo === "sposta" || o.tipo === "abilita") && o.corsia != null
        ? ` → ${Number(o.corsia) + 1}`
        : bers
          ? ` → ${bers}`
          : "";
    return `${nomeOrdine}${dove}`;
  };

  const istruzioneMano = (carta: CartaBasi, scelti: number[]) => {
    const no = motivoSchiera(stato, piano, carta);
    // una scarsa con l'effetto dalla mano: si schiera o si scarta su una carta in campo
    if (stato.effetti && carta.effetto_mano && !scarto && no !== "tributi")
      return fmt((no ? F.soloScarto : F.scegli)[carta.effetto_mano], {
        nome: carta.nome,
        effetto: carta.effetto ?? "",
      });
    if (no) return fmt(T.no[no], { nome: carta.nome });
    if (!stato.tributi || !carta.tributi) return fmt(B.selezionaPosto, { nome: carta.nome });
    return fmt(scelti.length < carta.tributi ? T.scegli : T.posto, { nome: carta.nome });
  };
  const istruzione =
    sel?.k === "mano"
      ? istruzioneMano(sel.carta, sel.tributi ?? [])
      : sel?.k === "ordine"
        ? sel.tipo === "abilita"
          ? fmt(
              (B.scegliBersaglio as Record<string, string>)[
                trovaIstanza(stato, sel.uid)?.carta.bersaglio_attiva ?? "nemico"
              ] ?? "",
              { abilita: trovaIstanza(stato, sel.uid)?.carta.attiva ?? "" },
            )
          : stato.posizioni && sel.tipo === "difendi"
            ? B.posizioni.scegliDifendi
            : (B.scegliBersaglio as Record<string, string>)[sel.tipo]
        : sel?.k === "campo"
          ? fmt(U.scegliOrdine, { nome: trovaIstanza(stato, sel.uid)?.carta.nome ?? "" })
          : B.selezionaCarta;
  const selCampo = sel?.k === "campo" ? trovaIstanza(stato, sel.uid) : null;
  const selRivale = sel?.k === "rivale" ? trovaIstanza(stato, sel.uid) : null;
  // le carte che si sono appena trasformate (lampo dorato sull'arena)
  const trasformate = new Set(eventi.filter((e) => e.t === "trasforma").map((e) => Number(e.uid)));
  const assedio = stato.turno >= stato.assedio_dal;
  /** la mia trappola in una pista: quella già coperta, o quella che sto piazzando adesso */
  const trappolaMia = (c: number): string | undefined => {
    const nomi = B.trappole.nomi as Record<string, string>;
    const mia = stato.corsie[c].trappola_mia;
    if (mia) return nomi[mia] ?? mia;
    const nuova = (piano.trappole ?? []).find((t) => t.corsia === c);
    return nuova ? `${nomi[nuova.tipo] ?? nuova.tipo} …` : undefined;
  };
  /** proprietà del posto (lato 0 = mio), uguali per la plancia piatta e per quella 3D */
  const infoPosto = (lato: number, c: number, p: number): PostoProps => {
    const ist = stato.corsie[c].posti[lato][p];
    const testId = `basi-posto-${lato}-${c}-${p}`;
    const effetti = effettiPosto(lato, c, p, ist);
    if (lato === 1)
      return {
        ...effetti,
        testId,
        rivale: true,
        previsto: previstoDi(vp, ist?.uid),
        scelto: sel?.k === "rivale" && !!ist && sel.uid === ist.uid,
        etichetta: ist && scarto?.bersaglio === ist.uid ? (effettoScartato?.effetto ?? null) : null,
        bersaglio:
          (sel?.k === "mano" && puoScartare(stato, piano, sel.carta, ist, 1)) ||
          (sel?.k === "ordine" &&
            !!ist &&
            bersaglioValido(stato, piano, sel.uid, sel.tipo, {
              uid: ist.uid,
              corsia: c,
              posto: p,
              lato: 1,
            })),
        lampo: !!ist && trasformate.has(ist.uid),
        guardia: !!ist?.guardia,
        onClick: () => toccaSuo(c, p, ist),
      };
    const nuova = nuovaIn(c, p);
    const arriva = arrivaIn(c, p);
    const suo = ist ? ordineDi(ist.uid) : undefined;
    const via =
      !!suo &&
      (["sposta", "ritirata"].includes(suo.tipo) || (suo.tipo === "abilita" && suo.corsia != null));
    // regole a tributi: la carta che il piano sacrifica, o che sto scegliendo di sacrificare
    const sceltiOra = sel?.k === "mano" ? (sel.tributi ?? []) : [];
    const sacrificata = !!ist && tributiDelPiano(piano).includes(ist.uid);
    const inScelta = !!ist && sceltiOra.includes(ist.uid);
    const cercoTributo =
      sel?.k === "mano" &&
      !!stato.tributi &&
      piano.schiera.length === 0 &&
      sceltiOra.length < (sel.carta.tributi ?? 0);
    const valido =
      (sel?.k === "mano" && puoScartare(stato, piano, sel.carta, ist, 0)) ||
      (cercoTributo && !!ist && !inScelta) ||
      (sel?.k === "mano" &&
        !cercoTributo &&
        puoSchierare(stato, piano, sel.carta, c, p, sceltiOra)) ||
      (sel?.k === "ordine" &&
        bersaglioValido(stato, piano, sel.uid, sel.tipo, {
          uid: ist?.uid,
          corsia: c,
          posto: p,
          lato: 0,
        }));
    // la carta nuova prende il posto di quella sacrificata: lì si vede solo la nuova
    const vista = sacrificata && nuova ? null : ist;
    return {
      ...effetti,
      ist: vista,
      testId,
      nuova: nuova ? cartaDi(nuova.carta) : undefined,
      previsto: previstoDi(vp, vista?.uid ?? (nuova ? uidNuova(vp, c, p) : undefined)),
      arriva: arriva ? trovaIstanza(stato, arriva.uid)?.carta.nome : undefined,
      etichetta: vista
        ? sacrificata || inScelta
          ? T.etichetta
          : scarto?.bersaglio === vista.uid && effettoScartato?.effetto
            ? [effettoScartato.effetto, etichettaOrdine(vista.uid)].filter(Boolean).join(" · ")
            : etichettaOrdine(vista.uid)
        : nuova && stato.posizioni && !bloccato
          ? nuova.difesa
            ? B.posizioni.entraDifesa
            : B.posizioni.entraAttacco
          : null,
      scelto: inScelta || (sel?.k !== "mano" && !!ist && sel?.uid === ist.uid),
      attenuato: !!via || (sacrificata && !!vista),
      bersaglio: !!valido,
      lampo: !!ist && trasformate.has(ist.uid),
      guardia: vista ? !!vista.guardia : !!nuova?.difesa,
      onClick: () => toccaMio(c, p, ist),
    };
  };
  // turno del tutto vuoto pur potendo schierare: lo si chiede una volta sola (poi mai più:
  // risparmiare energia è una scelta, non un errore)
  const turnoVuoto =
    piano.ordini.length === 0 &&
    piano.schiera.length === 0 &&
    (piano.trappole ?? []).length === 0 &&
    (piano.scarti ?? []).length === 0 &&
    stato.mano.some((c) =>
      stato.tributi ? motivoSchiera(stato, piano, c) === null : c.costo <= stato.energia,
    ) &&
    stato.corsie.some((_, c) => [0, 1, 2].some((p) => postoLibero(stato, piano, c, p)));
  const conferma = () => {
    if (turnoVuoto && localStorage.getItem(AVVISO) !== "visto") {
      localStorage.setItem(AVVISO, "visto");
      setAvviso(true);
    } else onConferma(piano);
  };
  // Esc chiude, nell'ordine: il menu, il pannello aperto, la scelta in corso
  useEffect(() => {
    const esc = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || avviso) return;
      if (menu) setMenu(false);
      else if (pannello) setPannello(null);
      else if (sel) setSel(null);
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [avviso, menu, pannello, sel]);

  const nomePotere = (potere: string) => (B.poteri as Record<string, string>)[potere] ?? potere;
  // con la scala larga i numeri di piste e ruolo favorito sono a centinaia
  const scala = stato.scala ?? 1;
  const effettoPotere = (potere: string) =>
    fmt(
      ({ ...U.poteriBreve, ...(stato.tributi ? T.poteriBreve : {}) } as Record<string, string>)[
        potere
      ] ?? "",
      { n: scala, n2: 2 * scala },
    );
  const nomeRuolo = (ruolo: string) =>
    (({ ...U.ruoli, ...U.ruoliNuove }) as Record<string, string>)[ruolo] ?? ruolo;
  const favoritoBreve = (ruolo?: string | null) =>
    ruolo
      ? fmt(scala > 1 ? T.favoritoBreve : U.favoritoBreve, { ruolo: nomeRuolo(ruolo), n: scala })
      : undefined;
  const danni = danniBasi(eventi, stato.corsie.length);
  /** la base com'è al passo che si sta guardando (a turno rivisto: com'è adesso) */
  const baseVista = (lato: number, c: number) => {
    const b = stato.corsie[c].basi[lato];
    if (!fase) return { ...b, danno: danni[c]?.[lato] ?? 0 };
    return {
      ...b,
      vita: fase.basiVita[c]?.[lato] ?? b.vita,
      caduta: fase.basiCadute[c]?.[lato] ?? b.caduta,
      danno: fase.basi[c]?.[lato] ?? 0,
    };
  };
  const cadute = stato.corsie.map((_, c) => [baseVista(0, c).caduta, baseVista(1, c).caduta]);
  const segni: SegnoArena[] = stato.corsie.flatMap((c, k) => [
    ...[1, 0].map((lato) => ({
      chiave: `base-${lato}-${k}`,
      corsia: k,
      z: Z_BASI_3D[lato] + 1.05,
      contenuto: (
        <StemmaBase
          {...baseVista(lato, k)}
          max={c.basi[lato].vita_max}
          mia={lato === 0}
          previsto={vp?.basi[k]?.[lato] ?? 0}
          testId={`basi-base-${lato}-${k}`}
          soloBarra
        />
      ),
    })),
    ...[1, 0].flatMap((lato) =>
      X_POSTO.map((x, p) => ({
        chiave: `posto-${lato}-${k}-${p}`,
        corsia: k,
        z: Z_POSTI[lato],
        x,
        contenuto: <Posto3D {...infoPosto(lato, k, p)} />,
      })),
    ),
    {
      chiave: `potere-${k}`,
      corsia: k,
      z: 0,
      contenuto: (
        <TargaPista
          nome={nomePotere(c.potere)}
          effetto={effettoPotere(c.potere)}
          favorito={favoritoBreve(c.favorito)}
          trappolaMia={trappolaMia(k)}
          trappolaSua={c.trappola_sua}
          corsia={k}
        />
      ),
    },
  ]);
  const cartaMano = sel?.k === "mano" ? sel.carta : null;
  // partita a tutto schermo: la plancia copre il sito; finita la partita si torna alla pagina
  const grande = grandePref && !stato.finita;
  const forma = selCampo?.forma ?? null;
  const tipoForma: TipoOrdine = "trasforma";
  const motivoForma = selCampo ? motivoOrdine(stato, piano, selCampo.uid, tipoForma) : null;
  const inCampo = selCampo ?? selRivale;
  const cartaInfo = inCampo?.carta ?? cartaMano;
  // dove sta sull'arena una carta: in campo, oppure nel posto dove la sto schierando
  const idPosto = (uid: number | null | undefined): string | null => {
    if (uid == null) return null;
    const d = dove(stato, uid);
    if (d) return `basi-posto-${d.lato}-${d.corsia}-${d.posto}`;
    const n = vp?.nuove[String(uid)];
    return n ? `basi-posto-0-${n[0]}-${n[1]}` : null;
  };
  const nomeDi = (uid: number): string => {
    const n = vp?.nuove[String(uid)];
    const nuova = n ? piano.schiera.find((x) => x.corsia === n[0] && x.posto === n[1]) : undefined;
    return trovaIstanza(stato, uid)?.carta.nome ?? (nuova ? cartaDi(nuova.carta)?.nome : "") ?? "";
  };
  // frecce: gli ordini dati (da chi a chi) e il colpo previsto della carta che stai guardando
  const frecce: Freccia[] = [];
  let previsione: string | null = null;
  if (passo === null && !stato.finita && !pannello) {
    for (const o of piano.ordini) {
      const da = idPosto(o.uid);
      if (!da) continue;
      if ((o.tipo === "sposta" || o.tipo === "abilita") && o.corsia != null && o.posto != null)
        frecce.push({ da, a: `basi-posto-0-${o.corsia}-${o.posto}`, tipo: "sposta" });
      else if (o.bersaglio != null) {
        const a = idPosto(o.bersaglio);
        const tipo =
          o.tipo === "difendi" ? "difendi" : o.tipo === "attacca" ? "attacca" : "abilita";
        if (a && a !== da) frecce.push({ da, a, tipo });
      }
    }
    if (inCampo && vp) {
      const colpo = colpoPrevisto(vp, inCampo.uid);
      const A = U.anteprima;
      const nome = inCampo.carta.nome;
      if (!colpo) previsione = fmt(A.nonColpisce, { nome });
      else {
        const da = idPosto(inCampo.uid);
        const a =
          colpo.bersaglio != null
            ? idPosto(colpo.bersaglio)
            : `basi-base-${selRivale ? 0 : 1}-${colpo.corsia}`;
        previsione = unDanno(
          colpo.bersaglio != null
            ? fmt(A.colpira, { nome, bersaglio: nomeDi(colpo.bersaglio), n: colpo.n })
            : fmt(A.colpiraBase, { nome, n: colpo.n }),
        );
        if (da && a && !frecce.some((f) => f.da === da && f.a === a))
          frecce.push({ da, a, tipo: "previsto", testo: `−${colpo.n}` });
      }
    }
  }
  const mostraGuida =
    guida &&
    guidaTurno !== stato.turno &&
    !stato.finita &&
    !sel &&
    !pannello &&
    !menu &&
    passo === null;
  const guidaCapita = () => {
    if (guidaPasso >= U.guida.passi.length - 1) {
      chiudiGuida();
      setGuida(false);
    } else {
      setGuidaPasso(guidaPasso + 1);
      setGuidaTurno(stato.turno);
    }
  };

  return (
    <Tributi.Provider value={!!stato.tributi}>
      <div
        className={
          grande
            ? "fixed inset-0 z-[55] bg-[#05090c] px-1.5 pb-[calc(0.375rem+env(safe-area-inset-bottom))] pt-[calc(0.375rem+env(safe-area-inset-top))]"
            : "h-[calc(100dvh-7rem)] min-h-[600px]"
        }
        data-testid="basi-gioco"
        data-grande={grande ? "" : undefined}
      >
        <div className="mx-auto flex h-full w-full max-w-5xl flex-col">
          {/* in alto: la trave del santuario, il rivale, la targa del turno e i tasti a moneta */}
          <div className="relative z-40 flex h-[6.6rem] shrink-0 items-start pt-6 md:h-[6.2rem] md:pt-5">
            <Trave />
            <div
              className="relative flex min-w-0 items-center gap-1.5 text-[#f3e6d6]"
              data-testid="basi-riga-rivale"
            >
              <Medaglione immagine={ritratti.current[1]} mia={false} />
              <div className="min-w-0">
                <div className="truncate text-[0.8rem] font-black tracking-wide text-[#ffb494] [text-shadow:0_1px_0_#000] md:text-sm">
                  ◆ {(nomeRivale ?? B.lui).toUpperCase()}
                </div>
                <div className="mt-0.5 flex items-center gap-1.5 text-xs font-bold">
                  {!stato.tributi && (
                    <>
                      <Gemma n={stato.energia_rivale} />
                      <span className="sr-only">
                        {fmt(U.energiaRivale, { n: stato.energia_rivale })}
                      </span>
                    </>
                  )}
                  <ManoCoperta n={stato.mano_rivale} compatta />
                </div>
                <div className="mt-0.5">
                  <Pagode
                    in_piedi={stato.corsie.map((c) => !c.basi[1].caduta)}
                    mia={false}
                    etichetta={fmt(U.basiInPiedi, {
                      n: stato.corsie.filter((c) => !c.basi[1].caduta).length,
                    })}
                  />
                </div>
              </div>
            </div>
            <div className="absolute left-1/2 top-[1.35rem] flex -translate-x-1/2 flex-col items-center gap-1 md:top-5">
              <TargaTurno
                n={stato.turno}
                max={stato.turni_max}
                assedioDal={stato.assedio_dal}
                testo={fmt(B.turno, { n: stato.turno, max: stato.turni_max })}
                etichetta={B.turnoBreve}
              />
              {!stato.finita && (
                <span
                  className="whitespace-nowrap rounded-full border bg-[#140b07] px-2 py-px text-[0.55rem] font-black uppercase tracking-wider"
                  style={{
                    color: assedio ? "#ff5a5a" : stato.iniziativa === 0 ? TU : RIVALE,
                    borderColor: assedio
                      ? "#ff5a5a88"
                      : stato.iniziativa === 0
                        ? `${TU}66`
                        : `${RIVALE}66`,
                  }}
                  title={stato.regole === "nuove" ? U.iniziativa.spiegaNuove : U.iniziativa.spiega}
                  data-testid="basi-iniziativa"
                >
                  {assedio ? (
                    B.assedio
                  ) : (
                    <>
                      <span className="sm:hidden">
                        {stato.iniziativa === 0 ? U.iniziativa.tuBreve : U.iniziativa.luiBreve}
                      </span>
                      <span className="hidden sm:inline">
                        {stato.iniziativa === 0 ? U.iniziativa.tu : U.iniziativa.lui}
                      </span>
                    </>
                  )}
                </span>
              )}
            </div>
            <div className="relative ml-auto mt-1 flex items-center justify-end gap-1">
              {secondi !== undefined && secondi !== null && !stato.finita && (
                <span className="num mr-1 text-base text-[#fff3d4]" data-testid="basi-tempo">
                  {fmt(B.tempo, { s: Math.max(0, Math.ceil(secondi)) })}
                </span>
              )}
              {(stato.trappole ?? []).length > 0 && !stato.finita && (
                <TastoBarra
                  icona="trappola"
                  etichetta={B.trappole.apri}
                  attivo={pannello === "trappole"}
                  testId="basi-apri-trappole"
                  onClick={() => {
                    setSel(null);
                    setPannello(pannello === "trappole" ? null : "trappole");
                  }}
                />
              )}
              <TastoBarra
                icona="info"
                etichetta={S.piste}
                attivo={pannello === "piste"}
                testId="basi-apri-piste"
                onClick={() => setPannello(pannello === "piste" ? null : "piste")}
              />
              {righe.length > 0 && (
                <TastoBarra
                  icona="racconto"
                  etichetta={S.racconto}
                  attivo={pannello === "racconto"}
                  testId="basi-apri-racconto"
                  nuovo={daLeggere}
                  onClick={() => setPannello(pannello === "racconto" ? null : "racconto")}
                />
              )}
              <TastoBarra
                etichetta={S.menu}
                attivo={menu}
                testId="basi-menu"
                onClick={() => setMenu(!menu)}
              >
                <span aria-hidden="true" className="text-base leading-none">
                  ☰
                </span>
              </TastoBarra>
              {menu && (
                <div
                  className="absolute right-0 top-full mt-1.5 flex flex-col gap-1 rounded-[10px] border border-[#e2bd62aa] bg-[#140b07f5] p-1.5 shadow-[0_6px_18px_#000c]"
                  data-testid="basi-menu-aperto"
                >
                  {[
                    {
                      id: "basi-vista",
                      testo: vista === "3d" ? B.vistaPiatta : B.vista3d,
                      fai: () => cambiaVista(vista === "3d" ? "piatta" : "3d"),
                    },
                    ...(schermoPossibile
                      ? [
                          {
                            id: "basi-schermo-intero",
                            testo: intero ? S.esciIntero : S.intero,
                            fai: schermoIntero,
                          },
                        ]
                      : []),
                    ...(!stato.finita
                      ? [
                          {
                            id: "basi-rivedi-guida",
                            testo: S.guida,
                            fai: () => {
                              riapriGuida();
                              setGuidaPasso(0);
                              setGuidaTurno(0);
                              setGuida(true);
                              setSel(null);
                              setPannello(null);
                            },
                          },
                          {
                            id: "basi-grande",
                            testo: grande ? S.piccola : S.grande,
                            fai: () => cambiaGrande(!grandePref),
                          },
                        ]
                      : []),
                  ].map((v) => (
                    <button
                      key={v.id}
                      type="button"
                      className="whitespace-nowrap rounded-[6px] px-3 py-1.5 text-left text-xs font-bold text-[#f7ead0] hover:bg-[#ffffff14]"
                      data-testid={v.id}
                      onClick={() => {
                        setMenu(false);
                        v.fai();
                      }}
                    >
                      {v.testo}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* l'arena, con sopra le icone degli ordini e i pannelli */}
          <div ref={arena} className="relative min-h-0 flex-1">
            {vista === "3d" ? (
              <div
                className="h-full [mask-image:linear-gradient(transparent,#000_28px,#000_calc(100%-18px),transparent)]"
                data-testid="basi-plancia-3d"
              >
                <ArenaSantuario
                  className="h-full"
                  senzaCornice
                  segni={segni}
                  fuoco={fuoco}
                  mondo={(g) => costruisciBasi(g, cadute)}
                  chiaveMondo={cadute.flat().map(Number).join("")}
                  onErrore={() => setVista("piatta")}
                />
              </div>
            ) : (
              <div className="grid h-full grid-cols-3 gap-1.5 overflow-y-auto md:gap-3">
                {stato.corsie.map((corsia, c) => (
                  <section
                    key={c}
                    className={`${PANNELLO} flex min-w-0 flex-col justify-center gap-1.5 p-1.5 md:p-2 ${fuoco === c ? "ring-2 ring-[#fff3d4]" : ""}`}
                  >
                    <div className="flex justify-center">
                      <TargaPista
                        nome={nomePotere(corsia.potere)}
                        effetto={effettoPotere(corsia.potere)}
                        favorito={favoritoBreve(corsia.favorito)}
                        trappolaMia={trappolaMia(c)}
                        trappolaSua={corsia.trappola_sua}
                        corsia={c}
                      />
                    </div>
                    <div className="flex justify-center">
                      <StemmaBase
                        {...baseVista(1, c)}
                        max={corsia.basi[1].vita_max}
                        previsto={vp?.basi[c]?.[1] ?? 0}
                        mia={false}
                        testId={`basi-base-1-${c}`}
                      />
                    </div>
                    <div className="grid grid-cols-3 gap-1">
                      {corsia.posti[1].map((_, p) => (
                        <Posto key={p} {...infoPosto(1, c, p)} />
                      ))}
                    </div>
                    <div className="h-px bg-[#e6d6a933]" />
                    <div className="grid grid-cols-3 gap-1">
                      {corsia.posti[0].map((_, p) => (
                        <Posto key={p} {...infoPosto(0, c, p)} />
                      ))}
                    </div>
                    <div className="flex justify-center">
                      <StemmaBase
                        {...baseVista(0, c)}
                        max={corsia.basi[0].vita_max}
                        previsto={vp?.basi[c]?.[0] ?? 0}
                        mia
                        testId={`basi-base-0-${c}`}
                      />
                    </div>
                  </section>
                ))}
              </div>
            )}

            <div className="pointer-events-none absolute inset-0 z-20">
              <Frecce contenitore={arena} frecce={frecce} />
              {nota && !errore && !sel && (
                <p
                  role="status"
                  className="absolute inset-x-2 bottom-1.5 z-40 mx-auto max-w-md rounded-[8px] border border-[#a3f4db88] bg-[#0f2a26f7] px-3 py-1.5 text-center text-xs font-bold text-[#c9f7e8] shadow"
                  data-testid="basi-nota"
                >
                  {nota}
                </p>
              )}
              {errore && !erroreChiuso && (
                <button
                  type="button"
                  role="alert"
                  className="pointer-events-auto absolute inset-x-2 bottom-1.5 z-40 mx-auto block max-w-md rounded-[8px] border border-[#ff9a8a] bg-[#2a1210f7] px-3 py-1.5 text-center text-xs font-bold text-[#ffd0c8] shadow"
                  data-testid="basi-errore"
                  onClick={() => setErroreChiuso(true)}
                >
                  {errore} <span aria-hidden>✕</span>
                </button>
              )}
              {mostraGuida && (
                <div className="absolute inset-x-2 top-1.5 z-30">
                  <Guida
                    passo={guidaPasso}
                    onCapito={guidaCapita}
                    onSalta={() => {
                      chiudiGuida();
                      setGuida(false);
                    }}
                  />
                </div>
              )}
              {/* turno a fasi: a che colpo si è e il tasto per vedere subito la fine */}
              {passo !== null && (
                <div className="absolute inset-x-0 top-1.5 z-30 flex justify-center">
                  <div className="pointer-events-auto flex items-center gap-2 rounded-full border border-[#e6d6a955] bg-[#101d26ee] py-1 pl-3 pr-1 shadow">
                    <span className="text-xs font-bold text-[#fff3d4]" data-testid="basi-fase">
                      {fmt(U.turnoInCorso, { n: passo + 1, tot: turnoRivisto.passi.length })}
                    </span>
                    {fase?.conto && (
                      <span
                        className="num rounded-full bg-[#2a1210] px-2 py-0.5 text-xs font-black text-[#ffb494]"
                        data-testid="basi-conto"
                      >
                        {fase.conto}
                      </span>
                    )}
                    <button
                      type="button"
                      className="rounded-full bg-[#ffd21f] px-3 py-1 text-xs font-black text-black"
                      title={U.saltaSpiega}
                      data-testid="basi-salta"
                      onClick={() => setPasso(null)}
                    >
                      {U.salta}
                    </button>
                  </div>
                </div>
              )}
              {/* cosa fare adesso, e il perché di un'icona spenta */}
              {!stato.finita && !pannello && passo === null && !mostraGuida && (
                <div className="absolute inset-x-0 top-1.5 flex flex-col items-center gap-1 px-[4.2rem] md:px-24">
                  <p
                    className={`max-w-md rounded-[14px] border px-3 py-1 text-center text-[0.72rem] font-bold leading-snug shadow-[0_3px_8px_#000b] backdrop-blur md:text-sm ${
                      suggerimento
                        ? "border-[#ff9a8a] bg-[#2a1210ee] text-[#ffd0c8]"
                        : "border-[#e6d6a955] bg-[#101d26e6] text-[#fff3d4]"
                    }`}
                    data-testid="basi-istruzione"
                    aria-live="polite"
                  >
                    {suggerimento ?? previsione ?? istruzione}
                  </p>
                  {cartaInfo && !selRivale && (
                    <button
                      type="button"
                      className="pointer-events-auto flex items-center gap-1.5 rounded-full border border-[#e6d6a955] bg-[#101d26e6] py-0.5 pl-0.5 pr-2.5 text-[0.7rem] font-black text-[#fff3d4] shadow backdrop-blur"
                      data-testid="basi-dettagli"
                      aria-label={`${S.dettagli}: ${cartaInfo.nome}`}
                      onClick={() => setPannello("carta")}
                    >
                      {cartaInfo.immagine_url && (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={cartaInfo.immagine_url}
                          alt=""
                          className="size-6 rounded-full object-cover object-top"
                        />
                      )}
                      {cartaInfo.nome}
                      {cartaInfo.forma && <span style={{ color: ORO }}>· {cartaInfo.forma}</span>}
                      <Icona nome="info" className="size-3.5 text-[#8fd8ff]" />
                    </button>
                  )}
                </div>
              )}

              {/* le icone degli ordini, in fondo all'arena (nell'acqua: non coprono mai le carte),
                quando tocchi una tua carta in campo */}
              {selCampo && !pannello && !stato.finita && (
                <div
                  className="absolute inset-x-0 bottom-0 flex flex-col items-center gap-1.5 rounded-b-[6px] bg-[linear-gradient(transparent,#081217e6_22%)] px-1.5 pb-1.5 pt-4"
                  data-testid="basi-menu-ordini"
                >
                  {forma && (
                    <div
                      className="flex w-full max-w-[16.5rem] gap-1.5 md:max-w-xl"
                      data-testid="basi-forma"
                    >
                      <IconaForma
                        forma={forma}
                        vita={selCampo.vita}
                        tipo={tipoForma}
                        motivo={motivoForma}
                        max={stato.ordini_max}
                        onClick={() => scegliOrdine(selCampo.uid, tipoForma)}
                        onSpiega={spiega}
                      />
                    </div>
                  )}
                  {selCampo.carta.attiva && (
                    <div className="flex w-full max-w-[16.5rem] md:max-w-xl">
                      <IconaAbilita
                        carta={selCampo.carta}
                        motivo={motivoOrdine(stato, piano, selCampo.uid, "abilita")}
                        max={stato.ordini_max}
                        onClick={() => scegliOrdine(selCampo.uid, "abilita")}
                        onSpiega={spiega}
                      />
                    </div>
                  )}
                  <div className="grid grid-cols-5 gap-1.5 md:flex">
                    {TIPI_ORDINE.map((t) => (
                      <IconaOrdine
                        key={t}
                        tipo={t}
                        motivo={motivoOrdine(stato, piano, selCampo.uid, t)}
                        max={stato.ordini_max}
                        {...nomiPosizione(t, selCampo)}
                        onClick={() => scegliOrdine(selCampo.uid, t)}
                        onSpiega={spiega}
                      />
                    ))}
                    <button
                      type="button"
                      className="pointer-events-auto grid w-[3.7rem] place-items-center rounded-[10px] border border-[#e6d6a955] bg-[#101d26ee] text-[0.6rem] font-black text-[#fff3d4] shadow md:w-20"
                      aria-label={S.annulla}
                      title={S.annulla}
                      data-testid="basi-annulla"
                      onClick={() => setSel(null)}
                    >
                      <Icona nome="cade" className="size-5" />
                      {S.annulla}
                    </button>
                  </div>
                </div>
              )}

              {pannello === "racconto" && righe.length > 0 && (
                <PannelloArena titolo={B.racconto} onChiudi={() => setPannello(null)}>
                  <Racconto righe={righe} nudo />
                  <div className="mt-2 border-t border-[#e6d6a92e] pt-2">
                    <SegnalaProblema codice={codice} />
                  </div>
                </PannelloArena>
              )}
              {pannello === "piste" && (
                <PannelloArena titolo={S.piste} onChiudi={() => setPannello(null)}>
                  <SchedePiste
                    corsie={stato.corsie.map((c) => ({
                      nome: nomePotere(c.potere),
                      testo: c.favorito
                        ? `${c.testo_potere} ${fmt(scala > 1 ? T.favoritoLungo : U.favoritoLungo, { ruolo: nomeRuolo(c.favorito), n: scala })}`
                        : c.testo_potere,
                    }))}
                    fuoco={fuoco}
                    onFuoco={setFuoco}
                  />
                  <div className="mt-2 border-t border-[#e6d6a92e] pt-2">
                    <SegnalaProblema codice={codice} />
                  </div>
                </PannelloArena>
              )}
              {pannello === "trappole" && (
                <PannelloArena
                  titolo={B.trappole.titolo}
                  onChiudi={() => setPannello(null)}
                  testId="basi-pannello-trappole"
                >
                  <SchedeTrappole
                    stato={stato}
                    piano={piano}
                    fermo={bloccato}
                    onMetti={(tipo, corsia) =>
                      setPiano((x) => ({
                        ...x,
                        trappole: [...(x.trappole ?? []), { tipo, corsia }],
                      }))
                    }
                    onTogli={(tipo) =>
                      setPiano((x) => ({
                        ...x,
                        trappole: (x.trappole ?? []).filter((t) => t.tipo !== tipo),
                      }))
                    }
                  />
                </PannelloArena>
              )}
              {pannello === "carta" && cartaInfo && (
                <PannelloArena
                  titolo={selRivale ? S.rivale : S.dettagli}
                  onChiudi={() => setPannello(null)}
                  testId="basi-pannello-carta"
                >
                  <SchedaCarta
                    carta={cartaInfo}
                    vita={inCampo?.vita}
                    vitaMax={inCampo?.vita_max}
                    att={inCampo?.att}
                    dif={inCampo?.dif}
                    rivale={!!selRivale}
                    costo={cartaMano ? cartaMano.costo : undefined}
                    ranghi={!!stato.posizioni}
                  />
                  {selCampo?.forma && (
                    <div className="mt-2">
                      <PulsanteForma
                        forma={selCampo.forma}
                        vita={selCampo.vita}
                        tipo={tipoForma}
                        motivo={motivoForma}
                        max={stato.ordini_max}
                        onClick={() => {
                          setPannello(null);
                          scegliOrdine(selCampo.uid, tipoForma);
                        }}
                      />
                    </div>
                  )}
                </PannelloArena>
              )}
            </div>
          </div>

          {/* in basso: il tuo medaglione, la mano a ventaglio e la conferma */}
          <div className="relative z-30 -mt-4 shrink-0 pb-1 md:mt-0">
            <div className="flex items-center gap-2 px-1" data-testid="basi-riga-tu">
              <Medaglione immagine={ritratti.current[0]} mia piccolo />
              <div className="min-w-0 text-[#d8e8e0]">
                <div className="flex items-center gap-1.5">
                  <span className="text-xs font-black text-[#7effd0] [text-shadow:0_1px_0_#000]">
                    ▲ {B.tu.toUpperCase()}
                  </span>
                  {stato.tributi ? (
                    <>
                      <span
                        className={`rounded-full border px-1.5 py-px text-[0.62rem] font-black uppercase tracking-wide md:text-[0.7rem] ${
                          piano.schiera.length
                            ? "border-[#7effd0] bg-[#0d3b2e] text-[#7effd0]"
                            : "border-[#ffd34a] bg-[#3a2a05] text-[#ffd34a]"
                        }`}
                        data-testid="basi-una-carta"
                      >
                        {piano.schiera.length ? T.schierata : T.unaCarta}
                      </span>
                      {scarto && effettoScartato && (
                        // l'effetto dalla mano del turno: toccarlo lo toglie e la carta torna in mano
                        <button
                          type="button"
                          className="min-w-0 truncate rounded-full border border-[#ffb36b] bg-[#3a1c05] px-1.5 py-px text-[0.62rem] font-black uppercase tracking-wide text-[#ffb36b] md:text-[0.7rem]"
                          data-testid="basi-scarto"
                          aria-label={fmt(F.togli, { carta: effettoScartato.nome })}
                          title={fmt(F.togli, { carta: effettoScartato.nome })}
                          disabled={bloccato}
                          onClick={() => setPiano((x) => ({ ...x, scarti: [] }))}
                        >
                          {fmt(F.usato, {
                            effetto: effettoScartato.effetto ?? "",
                            su: trovaIstanza(stato, scarto.bersaglio)?.carta.nome ?? "",
                          })}{" "}
                          ✕
                        </button>
                      )}
                    </>
                  ) : (
                    <span className="flex items-center gap-0.5" data-testid="basi-energia">
                      {Array.from({ length: Math.max(stato.energia, energia) }, (_, k) => (
                        <Gemma key={k} className="size-[1.15rem] md:size-5" spenta={k >= energia} />
                      ))}
                      <span className="sr-only">{fmt(B.energia, { n: energia })}</span>
                    </span>
                  )}
                </div>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-2.5 text-[0.65rem] font-black uppercase tracking-wide [text-shadow:0_1px_0_#000]">
                  <span className="flex items-center gap-1" data-testid="basi-ordini">
                    <Lanterne
                      restano={stato.ordini_max - piano.ordini.length}
                      max={stato.ordini_max}
                    />
                    <span aria-hidden="true">{B.ordiniBreve}</span>
                    <span className="sr-only">
                      {fmt(B.ordiniRimasti, { n: piano.ordini.length, max: stato.ordini_max })}
                    </span>
                  </span>
                  <span>{fmt(U.mazzo, { n: stato.mazzo[0] })}</span>
                  <Pagode
                    in_piedi={stato.corsie.map((c) => !c.basi[0].caduta)}
                    mia
                    etichetta={fmt(U.basiInPiedi, {
                      n: stato.corsie.filter((c) => !c.basi[0].caduta).length,
                    })}
                  />
                  {inviato && (
                    <span className="normal-case text-[#fff3d4]" data-testid="basi-inviato">
                      {B.inviato} · {B.attesa}
                    </span>
                  )}
                  {!inviato && rivalePronto && (
                    <span className="normal-case text-[#c7cabc]">{B.rivalePronto}</span>
                  )}
                </div>
              </div>
            </div>
            {!stato.finita && (
              <div className="flex items-end gap-2 pr-1">
                <div
                  className="flex min-w-0 flex-1 items-end justify-center pb-2 pl-2 pt-5"
                  data-testid="basi-mano"
                >
                  {mano.map((carta, k) => {
                    const scelta = sel?.k === "mano" && sel.carta === carta;
                    const d = k - (mano.length - 1) / 2;
                    // sul telefono le carte si stringono e si sovrappongono quanto basta per
                    // starci tutte: i numeri stanno a sinistra, sempre scoperti
                    const n = mano.length;
                    const larga = n <= 4 ? "w-[4.4rem]" : n === 5 ? "w-[4.1rem]" : "w-[3.7rem]";
                    const stretta =
                      n <= 4
                        ? "-ml-2 md:ml-1"
                        : n === 5
                          ? "-ml-2 md:-ml-1"
                          : n === 6
                            ? "-ml-4 md:-ml-2"
                            : n === 7
                              ? "-ml-7 md:-ml-2"
                              : "-ml-8 md:-ml-3";
                    return (
                      <div
                        key={`${carta.id}-${k}`}
                        className={`relative ${larga} shrink-0 transition-transform duration-150 first:ml-0 md:w-24 ${stretta} ${scelta ? "z-10" : ""}`}
                        style={{
                          transform: scelta
                            ? "translateY(-14px) rotate(-1deg) scale(1.06)"
                            : `translateY(${(d * d * 3).toFixed(1)}px) rotate(${(d * 4).toFixed(1)}deg)`,
                        }}
                      >
                        <CartaMano
                          carta={carta}
                          scelta={scelta}
                          spenta={
                            stato.tributi
                              ? motivoSchiera(stato, piano, carta) !== null &&
                                !(stato.effetti && carta.effetto_mano && !scarto)
                              : carta.costo > energia
                          }
                          effetto={stato.effetti ? carta.effetto : null}
                          effettoMano={!!carta.effetto_mano}
                          stelle={stato.tributi ? (carta.livello ?? 0) : undefined}
                          tributo={stato.tributi && carta.tributi ? T.etichetta : null}
                          testId={`basi-mano-${k}`}
                          ariaLabel={`${carta.nome}, ${
                            stato.tributi
                              ? `${fmt(T.stelle, { n: carta.livello ?? 0 })}, ${carta.tributi ? T.chiede : T.libera}${
                                  stato.effetti && carta.effetto
                                    ? ` ${fmt(F.scheda, { nome: carta.effetto })}. ${carta.testo_effetto ?? ""}`
                                    : ""
                                }`
                              : fmt(B.costa, { n: carta.costo })
                          }, ${fmt(U.numeriCarta, { att: carta.att, dif: carta.dif, vita: carta.vita })}`}
                          onClick={() => !bloccato && setSel(scelta ? null : { k: "mano", carta })}
                        />
                      </div>
                    );
                  })}
                </div>
                <div className="pb-3">
                  <PulsanteConferma
                    testo={B.confermaBreve.toUpperCase()}
                    sotto={B.confermaSotto.toUpperCase()}
                    etichetta={B.conferma}
                    disabled={bloccato}
                    onClick={conferma}
                  />
                </div>
              </div>
            )}
          </div>
        </div>

        {avviso && !bloccato && (
          <AvvisoSenzaOrdini
            onIndietro={() => setAvviso(false)}
            onConferma={() => {
              setAvviso(false);
              onConferma(piano);
            }}
          />
        )}
      </div>
    </Tributi.Provider>
  );
}

function Posto({
  ist,
  nuova,
  arriva,
  etichetta,
  scelto,
  attenuato,
  bersaglio,
  rivale,
  lampo,
  guardia,
  colpo,
  segno,
  conto,
  caduta,
  passo,
  previsto,
  testId,
  onClick,
}: PostoProps) {
  const cornice = bersaglio
    ? "outline outline-2 outline-[#ffd21f]"
    : guardia
      ? "outline outline-2 outline-[#5fb6ff]"
      : "";
  // carta caduta in questo turno: resta visibile (in piedi finché il colpo arriva, poi «KO»);
  // il posto però è libero e si tocca come un posto vuoto
  if (!ist && !nuova && caduta?.carta) {
    const ko = caduta.vita == null;
    const c = caduta.carta;
    return (
      <button
        type="button"
        className={`relative text-left ${cornice} ${ko ? "basi-caduta" : ""}`}
        data-testid={testId}
        data-ko={ko ? "" : undefined}
        aria-label={ko ? fmt(U.koDi, { nome: c.nome }) : c.nome}
        onClick={onClick}
      >
        <EffettiColpo colpo={colpo} segno={segno} conto={conto} ko={ko} passo={passo} />
        <Carta
          nome={c.nome}
          anime={c.anime}
          rating={c.rating}
          idCarta={c.id}
          immagine={c.immagine_url}
          potenza={caduta.vita ?? 0}
          base={c.vita}
          misura="mini"
          fermo
          title=""
          className={rivale ? "tile-cpu" : "tile-tu"}
          ariaLabel=""
        />
      </button>
    );
  }
  if (!ist && !nuova)
    return (
      <button
        type="button"
        className={`grid aspect-[1/1.2] place-items-center rounded-[3px] border-[1.5px] border-dashed border-white/15 text-[0.55rem] text-white/40 ${cornice}`}
        data-testid={testId}
        aria-label={B.postoLibero}
        onClick={onClick}
      >
        {arriva ? `→ ${arriva}` : ""}
      </button>
    );
  const carta = ist?.carta ?? nuova!;
  return (
    <div
      className={`relative ${cornice} ${attenuato || nuova ? "opacity-60" : ""}`}
      data-testid={testId}
      data-carta=""
      data-guardia={guardia ? "" : undefined}
    >
      {guardia && <SegnoGuardia />}
      {etichetta && (
        <span
          className="pointer-events-none absolute inset-x-0 -top-1 z-10 truncate bg-[#ffd21f] px-0.5 text-center text-[0.5rem] font-black uppercase text-black md:text-[0.6rem]"
          data-testid="basi-etichetta"
        >
          {etichetta}
        </span>
      )}
      {ist && <SegnoForma uid={ist.uid} trasformata={ist.trasformata} />}
      {lampo && <span className="basi-lampo" aria-hidden="true" />}
      <EffettiColpo colpo={colpo} segno={segno} conto={conto} passo={passo} />
      {previsto && <SegnoPrevisto previsto={previsto} nome={carta.nome} />}
      <AttDif att={ist ? ist.att : carta.att} dif={ist ? ist.dif : carta.dif} piccola />
      <Carta
        nome={carta.nome}
        anime={carta.anime}
        rating={carta.rating}
        idCarta={carta.id}
        immagine={carta.immagine_url}
        potenza={ist ? ist.vita : carta.vita}
        base={ist ? ist.vita_max : carta.vita}
        misura="mini"
        fermo
        scelta={scelto}
        title=""
        className={rivale ? "tile-cpu" : "tile-tu"}
        ariaLabel={`${carta.nome}, ${fmt(U.numeriCarta, { att: ist ? ist.att : carta.att, dif: ist ? ist.dif : carta.dif, vita: ist ? ist.vita : carta.vita })}`}
        onClick={onClick}
      />
    </div>
  );
}
