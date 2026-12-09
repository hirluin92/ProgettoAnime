"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useRef, useState } from "react";
import Carta from "@/components/carta/Carta";
import type { SegnoArena } from "@/components/basi/ArenaSantuario";
import it from "@/i18n/it.json";
import { Z_BASI_3D, costruisciBasi } from "@/lib/arena/basi3d";
import SegnalaProblema from "@/components/basi/SegnalaProblema";
import {
  Gettoni,
  PANNELLO,
  PalliniBasi,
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
  ManoCoperta,
  PannelloArena,
  TastoBarra,
} from "@/components/basi/BasiComandi";
import {
  PIANO_VUOTO,
  TIPI_ORDINE,
  conBersaglio,
  formaPossibile,
  ordinePossibile,
  bersaglioValido,
  energiaRimasta,
  manoRimasta,
  nomiCarte,
  puoSchierare,
  danniBasi,
  motivoOrdine,
  raccontoRicco,
  trovaIstanza,
  passiTurno,
  type CadutaBasi,
  type CartaBasi,
  type EventoBasi,
  type IstanzaBasi,
  type PianoBasi,
  type StatoBasi,
  type TipoOrdine,
} from "@/lib/basi";

const B = it.basi;
const U = it.basi.ui;
const VISTA = "inkiri-basi-vista";
/** quanto dura ogni colpo del turno a fasi */
const PASSO_MS = 750;
const GRANDE = "inkiri-basi-grande";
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
  /** turno a fasi: chi colpisce, chi è colpito o curato, e il numero che compare */
  colpo?: "attacca" | "colpito" | "curato";
  segno?: string;
  /** carta caduta in questo turno: in piedi finché il colpo non arriva (vita), poi «KO» */
  caduta?: { carta: CartaBasi | null; vita: number | null };
  /** numero del passo: rifà partire le animazioni quando la stessa carta è colpita di nuovo */
  passo?: number;
  testId: string;
  onClick: () => void;
}

/** Gli effetti del turno a fasi sopra una carta: bagliore di chi colpisce, lampo rosso o verde
 * di chi riceve, il numero che sale, il timbro «KO». */
function EffettiColpo({
  colpo,
  segno,
  ko,
  passo,
}: {
  colpo?: PostoProps["colpo"];
  segno?: string;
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
          {segno}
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
  colpo,
  segno,
  caduta,
  passo,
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
    : rivale
      ? "border-[#ffb494]"
      : "border-[#a3f4db]";
  return (
    <button
      type="button"
      className={`pointer-events-auto relative grid h-[calc(var(--u,30px)*1.7)] w-[calc(var(--u,30px)*1.3)] place-items-center rounded-[4px] ${anello} ${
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
            ? `${carta.nome}, ${fmt(U.numeriCarta, { att: ist ? ist.att : carta.att, dif: ist ? ist.dif : carta.dif, vita: vitaVista ?? 0 })}`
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
        <span className="absolute left-0 top-0 rounded-br-[4px] bg-[#101d26f2] px-1 py-0.5 text-[0.65rem] font-black leading-none text-[#fff8db] md:text-sm">
          {vitaVista}
        </span>
      )}
      {carta && !ko && (
        <AttDif att={ist ? ist.att : carta.att} dif={ist ? ist.dif : carta.dif} piccola />
      )}
      {!carta && arriva && <span className="text-[0.5rem] font-black text-white">→</span>}
      {ist && <SegnoForma uid={ist.uid} trasformata={ist.trasformata} />}
      {lampo && <span className="basi-lampo" aria-hidden="true" />}
      <EffettiColpo colpo={colpo} segno={segno} ko={ko} passo={passo} />
      {etichetta && (
        <span
          className="absolute -top-3 left-1/2 max-w-24 -translate-x-1/2 truncate whitespace-nowrap rounded-[3px] border border-black bg-[#fff3d4] px-1 text-[0.5rem] font-black uppercase text-[#12282b] shadow md:text-[0.65rem]"
          data-testid="basi-etichetta"
        >
          {etichetta}
        </span>
      )}
    </button>
  );
}

/** dove stanno i posti sull'arena: in fondo i 3 del rivale, davanti i 3 tuoi */
const X_POSTO = [-1.38, 0, 1.38];
const Z_POSTI = [3.3, -3.3];

export const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

type Sel =
  | null
  | { k: "mano"; carta: CartaBasi }
  | { k: "campo"; uid: number }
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
}: Props) {
  const [piano, setPiano] = useState<PianoBasi>(PIANO_VUOTO);
  const [sel, setSel] = useState<Sel>(null);
  // la plancia 3D è la vista principale; quella piatta resta come alternativa (e se manca WebGL)
  const [vista, setVista] = useState<"3d" | "piatta">("3d");
  const [fuoco, setFuoco] = useState<number | null>(null);
  const [avviso, setAvviso] = useState(false);
  // partita a tutto schermo (milestone 69): si può tornare alla pagina con il sito intorno
  const [grandePref, setGrandePref] = useState(true);
  const [pannello, setPannello] = useState<null | "racconto" | "piste" | "carta">(null);
  const [suggerimento, setSuggerimento] = useState<string | null>(null);
  const [intero, setIntero] = useState(false);
  const [schermoPossibile, setSchermoPossibile] = useState(false);
  useEffect(() => {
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
  useEffect(() => {
    if (pannello === "racconto") setDaLeggere(false);
  }, [pannello]);
  // toccare una carta chiude il racconto e le piste, per lasciar vedere l'arena
  useEffect(() => {
    if (sel) setPannello((p) => (p === "carta" ? p : null));
    else setPannello((p) => (p === "carta" ? null : p));
    setSuggerimento(null);
  }, [sel]);

  const mano = manoRimasta(stato, piano);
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
      PASSO_MS,
    );
    return () => clearTimeout(t);
  }, [passo, turnoRivisto]);
  const fase = passo === null ? null : (turnoRivisto.passi[passo] ?? null);
  const cadutaIn = (lato: number, c: number, p: number): CadutaBasi | undefined =>
    turnoRivisto.cadute.find((x) => x.lato === lato && x.corsia === c && x.posto === p);
  /** gli effetti del passo e la carta caduta per un posto (uguali per plancia piatta e 3D) */
  const effettiPosto = (
    lato: number,
    c: number,
    p: number,
    ist: IstanzaBasi | null,
  ): Pick<PostoProps, "ist" | "colpo" | "segno" | "caduta" | "passo"> => {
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

  const toccaMio = (c: number, p: number, ist: IstanzaBasi | null) => {
    if (bloccato) return;
    if (sel?.k === "mano" && puoSchierare(stato, piano, sel.carta, c, p)) {
      setPiano((x) => ({
        ...x,
        schiera: [...x.schiera, { carta: sel.carta.id, corsia: c, posto: p }],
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
          : { tipo: sel.tipo, uid: sel.uid, bersaglio: ist!.uid },
      );
      return;
    }
    const nuova = nuovaIn(c, p);
    if (nuova) {
      setPiano((x) => ({ ...x, schiera: x.schiera.filter((y) => y !== nuova) }));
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
    if (bloccato || !ist) return;
    if (
      sel?.k === "ordine" &&
      bersaglioValido(stato, piano, sel.uid, sel.tipo, {
        uid: ist.uid,
        corsia: c,
        posto: p,
        lato: 1,
      })
    )
      aggiungiOrdine({ tipo: sel.tipo, uid: sel.uid, bersaglio: ist.uid });
  };

  const scegliOrdine = (uid: number, tipo: TipoOrdine) => {
    if (conBersaglio(tipo, trovaIstanza(stato, uid)?.carta)) setSel({ k: "ordine", uid, tipo });
    else aggiungiOrdine({ tipo, uid });
  };

  const etichettaOrdine = (uid: number) => {
    const o = ordineDi(uid);
    if (!o) return null;
    const bers = o.bersaglio ? trovaIstanza(stato, o.bersaglio)?.carta.nome : null;
    const nomeOrdine =
      o.tipo === "abilita" ? (trovaIstanza(stato, uid)?.carta.attiva ?? "") : B.ordini[o.tipo];
    const dove =
      (o.tipo === "sposta" || o.tipo === "abilita") && o.corsia != null
        ? ` → ${Number(o.corsia) + 1}`
        : bers
          ? ` → ${bers}`
          : "";
    return `${nomeOrdine}${dove}`;
  };

  const istruzione =
    sel?.k === "mano"
      ? fmt(B.selezionaPosto, { nome: sel.carta.nome })
      : sel?.k === "ordine"
        ? sel.tipo === "abilita"
          ? fmt(
              (B.scegliBersaglio as Record<string, string>)[
                trovaIstanza(stato, sel.uid)?.carta.bersaglio_attiva ?? "nemico"
              ] ?? "",
              { abilita: trovaIstanza(stato, sel.uid)?.carta.attiva ?? "" },
            )
          : (B.scegliBersaglio as Record<string, string>)[sel.tipo]
        : sel?.k === "campo"
          ? fmt(U.scegliOrdine, { nome: trovaIstanza(stato, sel.uid)?.carta.nome ?? "" })
          : B.selezionaCarta;
  const selCampo = sel?.k === "campo" ? trovaIstanza(stato, sel.uid) : null;
  // le carte che si sono appena trasformate (lampo dorato sull'arena)
  const trasformate = new Set(eventi.filter((e) => e.t === "trasforma").map((e) => Number(e.uid)));
  const assedio = stato.turno >= stato.assedio_dal;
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
        bersaglio:
          sel?.k === "ordine" &&
          !!ist &&
          bersaglioValido(stato, piano, sel.uid, sel.tipo, {
            uid: ist.uid,
            corsia: c,
            posto: p,
            lato: 1,
          }),
        lampo: !!ist && trasformate.has(ist.uid),
        onClick: () => toccaSuo(c, p, ist),
      };
    const nuova = nuovaIn(c, p);
    const arriva = arrivaIn(c, p);
    const suo = ist ? ordineDi(ist.uid) : undefined;
    const via =
      !!suo &&
      (["sposta", "ritirata"].includes(suo.tipo) || (suo.tipo === "abilita" && suo.corsia != null));
    const valido =
      (sel?.k === "mano" && puoSchierare(stato, piano, sel.carta, c, p)) ||
      (sel?.k === "ordine" &&
        bersaglioValido(stato, piano, sel.uid, sel.tipo, {
          uid: ist?.uid,
          corsia: c,
          posto: p,
          lato: 0,
        }));
    return {
      ...effetti,
      testId,
      nuova: nuova ? cartaDi(nuova.carta) : undefined,
      arriva: arriva ? trovaIstanza(stato, arriva.uid)?.carta.nome : undefined,
      etichetta: ist ? etichettaOrdine(ist.uid) : null,
      scelto: sel?.k !== "mano" && !!ist && sel?.uid === ist.uid,
      attenuato: !!via,
      bersaglio: !!valido,
      lampo: !!ist && trasformate.has(ist.uid),
      onClick: () => toccaMio(c, p, ist),
    };
  };
  // nessun ordine dato, ma qualche carta in campo poteva riceverne: chiedi prima di confermare
  const senzaOrdini =
    piano.ordini.length === 0 &&
    stato.corsie.some((c) =>
      c.posti[0].some(
        (ist) =>
          ist &&
          ([...TIPI_ORDINE, "abilita" as const].some((t) =>
            ordinePossibile(stato, piano, ist.uid, t),
          ) ||
            formaPossibile(stato, piano, ist)),
      ),
    );
  const conferma = () => {
    if (senzaOrdini) setAvviso(true);
    else onConferma(piano);
  };

  const nomePotere = (potere: string) => (B.poteri as Record<string, string>)[potere] ?? potere;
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
      contenuto: <TargaPista nome={nomePotere(c.potere)} corsia={k} />,
    },
  ]);
  const cartaMano = sel?.k === "mano" ? sel.carta : null;
  // partita a tutto schermo: la plancia copre il sito; finita la partita si torna alla pagina
  const grande = grandePref && !stato.finita;
  const forma = selCampo?.forma ?? null;
  const tipoForma: TipoOrdine = "trasforma";
  const motivoForma = selCampo ? motivoOrdine(stato, piano, selCampo.uid, tipoForma) : null;
  const cartaInfo = selCampo?.carta ?? cartaMano;

  return (
    <div
      className={
        grande
          ? "fixed inset-0 z-[55] bg-[radial-gradient(ellipse_at_top,#183039,#081217_70%)] px-1.5 pb-[calc(0.375rem+env(safe-area-inset-bottom))] pt-[calc(0.375rem+env(safe-area-inset-top))]"
          : "h-[calc(100dvh-7rem)] min-h-[600px]"
      }
      data-testid="basi-gioco"
      data-grande={grande ? "" : undefined}
    >
      <div className="mx-auto flex h-full w-full max-w-5xl flex-col gap-1.5">
        {/* in alto: turno, comandi della vista e il rivale */}
        <div className={`${PANNELLO} space-y-1 px-2 py-1.5`}>
          <div className="flex items-center gap-2">
            <h1
              className="whitespace-nowrap font-serif text-base font-bold leading-none text-[#fff3d4] md:text-xl"
              data-testid="basi-turno"
            >
              {fmt(B.turno, { n: stato.turno, max: stato.turni_max })}
            </h1>
            {!stato.finita && (
              <span
                className="shrink-0 whitespace-nowrap rounded-[3px] bg-[#101d26] px-1 py-px text-[0.6rem] font-black"
                style={{ color: stato.iniziativa === 0 ? TU : RIVALE }}
                title={U.iniziativa.spiega}
                data-testid="basi-iniziativa"
              >
                <span className="sm:hidden">
                  {stato.iniziativa === 0 ? U.iniziativa.tuBreve : U.iniziativa.luiBreve}
                </span>
                <span className="hidden sm:inline">
                  {stato.iniziativa === 0 ? U.iniziativa.tu : U.iniziativa.lui}
                </span>
              </span>
            )}
            <span
              className={`truncate text-[0.65rem] font-bold ${assedio ? "text-[#ff5a5a]" : "hidden text-[#9aa5a0] sm:inline"}`}
            >
              {assedio ? B.assedio : fmt(B.assedioDal, { n: stato.assedio_dal })}
            </span>
            <span className="flex-1" />
            {secondi !== undefined && secondi !== null && !stato.finita && (
              <span className="num text-base text-[#fff3d4]" data-testid="basi-tempo">
                {fmt(B.tempo, { s: Math.max(0, Math.ceil(secondi)) })}
              </span>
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
              etichetta={vista === "3d" ? B.vistaPiatta : B.vista3d}
              testId="basi-vista"
              onClick={() => cambiaVista(vista === "3d" ? "piatta" : "3d")}
            >
              {vista === "3d" ? "2D" : "3D"}
            </TastoBarra>
            {schermoPossibile && (
              <TastoBarra
                icona={intero ? "riduci" : "schermo"}
                etichetta={intero ? S.esciIntero : S.intero}
                attivo={intero}
                testId="basi-schermo-intero"
                onClick={schermoIntero}
              />
            )}
            {!stato.finita && (
              <TastoBarra
                icona={grande ? "riduci" : "schermo"}
                etichetta={grande ? S.piccola : S.grande}
                testId="basi-grande"
                onClick={() => cambiaGrande(!grandePref)}
              />
            )}
          </div>
          <div
            className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs font-bold text-[#e8e6d6]"
            data-testid="basi-riga-rivale"
          >
            <span className="flex items-center gap-1.5" style={{ color: RIVALE }}>
              <span aria-hidden="true">◆</span>
              <span className="font-serif text-sm">{nomeRivale ?? B.lui}</span>
            </span>
            <span className="flex items-center gap-1 text-[#ffd21f]">
              <Gettoni rimasta={stato.energia_rivale} totale={stato.energia_rivale} />
              <span>{fmt(U.energiaRivale, { n: stato.energia_rivale })}</span>
            </span>
            <ManoCoperta n={stato.mano_rivale} />
            <PalliniBasi in_piedi={stato.corsie.map((c) => !c.basi[1].caduta)} mia={false} />
          </div>
        </div>

        {/* l'arena, con sopra le icone degli ordini e i pannelli */}
        <div className="relative min-h-0 flex-1">
          {vista === "3d" ? (
            <div className="h-full" data-testid="basi-plancia-3d">
              <ArenaSantuario
                className="h-full"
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
                    <TargaPista nome={nomePotere(corsia.potere)} corsia={c} />
                  </div>
                  <div className="flex justify-center">
                    <StemmaBase
                      {...baseVista(1, c)}
                      max={corsia.basi[1].vita_max}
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
                      mia
                      testId={`basi-base-0-${c}`}
                    />
                  </div>
                </section>
              ))}
            </div>
          )}

          <div className="pointer-events-none absolute inset-0 z-20">
            {/* turno a fasi: a che colpo si è e il tasto per vedere subito la fine */}
            {passo !== null && (
              <div className="absolute inset-x-0 top-1.5 z-30 flex justify-center">
                <div className="pointer-events-auto flex items-center gap-2 rounded-full border border-[#e6d6a955] bg-[#101d26ee] py-1 pl-3 pr-1 shadow">
                  <span className="text-xs font-bold text-[#fff3d4]" data-testid="basi-fase">
                    {fmt(U.turnoInCorso, { n: passo + 1, tot: turnoRivisto.passi.length })}
                  </span>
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
            {!stato.finita && !pannello && passo === null && (
              <div className="absolute inset-x-0 top-1.5 flex flex-col items-center gap-1 px-[4.2rem] md:px-24">
                <p
                  className={`max-w-md rounded-full border px-3 py-1 text-center text-[0.72rem] font-bold leading-snug shadow-[0_3px_8px_#000b] backdrop-blur md:text-sm ${
                    suggerimento
                      ? "border-[#ff9a8a] bg-[#2a1210ee] text-[#ffd0c8]"
                      : "border-[#e6d6a955] bg-[#101d26e6] text-[#fff3d4]"
                  }`}
                  data-testid="basi-istruzione"
                  aria-live="polite"
                >
                  {suggerimento ?? istruzione}
                </p>
                {cartaInfo && (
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
                    testo: c.testo_potere,
                  }))}
                  fuoco={fuoco}
                  onFuoco={setFuoco}
                />
                <div className="mt-2 border-t border-[#e6d6a92e] pt-2">
                  <SegnalaProblema codice={codice} />
                </div>
              </PannelloArena>
            )}
            {pannello === "carta" && cartaInfo && (
              <PannelloArena
                titolo={S.dettagli}
                onChiudi={() => setPannello(null)}
                testId="basi-pannello-carta"
              >
                <SchedaCarta
                  carta={cartaInfo}
                  vita={selCampo?.vita}
                  vitaMax={selCampo?.vita_max}
                  att={selCampo?.att}
                  dif={selCampo?.dif}
                  costo={cartaMano ? cartaMano.costo : undefined}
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

        {/* in basso: tu, la tua mano e la conferma */}
        <div className={`${PANNELLO} space-y-1.5 px-2 py-1.5`}>
          <div
            className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs font-bold text-[#e8e6d6]"
            data-testid="basi-riga-tu"
          >
            <span className="flex items-center gap-1.5" style={{ color: TU }}>
              <span aria-hidden="true">▲</span>
              <span className="font-serif text-sm">{B.tu}</span>
            </span>
            <span className="flex items-center gap-1.5 text-[#ffd21f]" data-testid="basi-energia">
              <Gettoni rimasta={energia} totale={stato.energia} />
              <span>{fmt(B.energia, { n: energia })}</span>
            </span>
            <span data-testid="basi-ordini">
              {fmt(B.ordiniRimasti, { n: piano.ordini.length, max: stato.ordini_max })}
            </span>
            <span className="text-[#c7cabc]">{fmt(U.mazzo, { n: stato.mazzo[0] })}</span>
            <PalliniBasi in_piedi={stato.corsie.map((c) => !c.basi[0].caduta)} mia />
            {inviato && (
              <span className="text-[#fff3d4]" data-testid="basi-inviato">
                {B.inviato} · {B.attesa}
              </span>
            )}
            {!inviato && rivalePronto && <span className="text-[#c7cabc]">{B.rivalePronto}</span>}
          </div>
          {!stato.finita && (
            <div className="flex items-stretch gap-1.5">
              <div
                className="flex min-w-0 flex-1 gap-1 overflow-x-auto pb-0.5"
                data-testid="basi-mano"
              >
                {mano.map((carta, k) => (
                  <div key={`${carta.id}-${k}`} className="relative w-[3.7rem] shrink-0 md:w-20">
                    <Carta
                      nome={carta.nome}
                      anime={carta.anime}
                      rating={carta.rating}
                      immagine={carta.immagine_url}
                      costo={carta.costo}
                      potenza={carta.vita}
                      misura="mano"
                      scelta={sel?.k === "mano" && sel.carta === carta}
                      className={carta.costo > energia ? "opacity-40 grayscale" : ""}
                      testId={`basi-mano-${k}`}
                      ariaLabel={`${carta.nome}, ${fmt(B.costa, { n: carta.costo })}, ${fmt(U.numeriCarta, { att: carta.att, dif: carta.dif, vita: carta.vita })}`}
                      onClick={() =>
                        !bloccato &&
                        setSel(
                          sel?.k === "mano" && sel.carta === carta ? null : { k: "mano", carta },
                        )
                      }
                    />
                    <AttDif att={carta.att} dif={carta.dif} />
                  </div>
                ))}
              </div>
              <button
                className="btn btn-primary w-24 shrink-0 whitespace-normal px-1.5 text-sm leading-tight md:w-36"
                data-testid="basi-conferma"
                disabled={bloccato}
                onClick={conferma}
              >
                {B.conferma}
              </button>
            </div>
          )}
        </div>
      </div>

      {avviso && !bloccato && (
        <AvvisoSenzaOrdini
          schierate={piano.schiera.length}
          onIndietro={() => setAvviso(false)}
          onConferma={() => {
            setAvviso(false);
            onConferma(piano);
          }}
        />
      )}
    </div>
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
  colpo,
  segno,
  caduta,
  passo,
  testId,
  onClick,
}: PostoProps) {
  const cornice = bersaglio ? "outline outline-2 outline-[#ffd21f]" : "";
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
        <EffettiColpo colpo={colpo} segno={segno} ko={ko} passo={passo} />
        <Carta
          nome={c.nome}
          anime={c.anime}
          rating={c.rating}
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
    >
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
      <EffettiColpo colpo={colpo} segno={segno} passo={passo} />
      <AttDif att={ist ? ist.att : carta.att} dif={ist ? ist.dif : carta.dif} piccola />
      <Carta
        nome={carta.nome}
        anime={carta.anime}
        rating={carta.rating}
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
