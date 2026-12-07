"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useState } from "react";
import Carta from "@/components/carta/Carta";
import type { Segno3D } from "@/components/duello/Arene3D";
import it from "@/i18n/it.json";
import {
  CON_BERSAGLIO,
  PIANO_VUOTO,
  TIPI_ORDINE,
  bersaglioValido,
  energiaRimasta,
  manoRimasta,
  ordinePossibile,
  puoSchierare,
  racconto,
  trovaIstanza,
  type CartaBasi,
  type EventoBasi,
  type IstanzaBasi,
  type PianoBasi,
  type StatoBasi,
  type TipoOrdine,
} from "@/lib/basi";

const B = it.basi;

// la vista 3D (three.js + modello) si scarica solo quando qualcuno la apre
const Arene3D = dynamic(() => import("@/components/duello/Arene3D"), { ssr: false });
/** poteri di corsia che hanno un'arena nel modello «Inkiri · Tre arene» → luogo del modello */
export const ARENA_DEL_POTERE: Record<string, string> = {
  vulcano: "vulcano",
  fortezza: "ghiaccio",
  sorgente: "nebbia",
};

function SegnoBase({
  vita,
  max,
  caduta,
  mia,
}: {
  vita: number;
  max: number;
  caduta: boolean;
  mia: boolean;
}) {
  return (
    <span
      className={`whitespace-nowrap rounded-[3px] border-2 border-black px-1 text-[0.6rem] font-black uppercase leading-tight shadow-[2px_2px_0_#000] md:text-xs ${
        caduta
          ? "bg-[#3a1414] text-white"
          : mia
            ? "bg-[#3fa7ff] text-black"
            : "bg-[#ffd21f] text-black"
      }`}
    >
      {caduta ? (
        "✕"
      ) : (
        <>
          <span className="hidden sm:inline">{mia ? B.tu : B.lui} </span>
          {vita}/{max}
        </>
      )}
    </span>
  );
}

function SegnoCarte({ carte, mia }: { carte: (IstanzaBasi | null)[]; mia: boolean }) {
  const qui = carte.filter((x): x is IstanzaBasi => !!x);
  if (!qui.length) return null;
  return (
    <span className="flex gap-0.5">
      {qui.map((x) => (
        <span
          key={x.uid}
          className={`relative grid size-7 place-items-center overflow-hidden rounded-full border-2 bg-black md:size-9 ${
            mia ? "border-[#3fa7ff]" : "border-[#ffd21f]"
          }`}
          title={x.carta.nome}
        >
          {x.carta.immagine_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={x.carta.immagine_url}
              alt=""
              className="absolute inset-0 size-full object-cover"
            />
          )}
          <span className="relative bg-black/70 px-0.5 text-[0.6rem] font-black leading-none text-white">
            {x.vita}
          </span>
        </span>
      ))}
    </span>
  );
}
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
}

function BarraBase({
  vita,
  max,
  caduta,
  mia,
  testId,
}: {
  vita: number;
  max: number;
  caduta: boolean;
  mia: boolean;
  testId: string;
}) {
  const chi = mia ? B.tu : B.lui;
  return (
    <div
      className={`relative h-5 border-2 border-black ${caduta ? "bg-[#3a1414]" : "bg-black"}`}
      data-testid={testId}
      aria-label={caduta ? B.baseCaduta : `${B.base} ${chi}: ${fmt(B.vita, { n: vita })}`}
    >
      {!caduta && (
        <div
          className={`absolute inset-y-0 left-0 ${mia ? "bg-[#3fa7ff]" : "bg-[#ffd21f]"}`}
          style={{ width: `${(100 * vita) / max}%` }}
        />
      )}
      <span className="absolute inset-0 grid place-items-center">
        <span className="whitespace-nowrap bg-black px-1 text-[0.6rem] font-black uppercase leading-tight text-white md:text-xs">
          {caduta ? B.baseCaduta : `${chi} ${vita}/${max}`}
        </span>
      </span>
    </div>
  );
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
}: Props) {
  const [piano, setPiano] = useState<PianoBasi>(PIANO_VUOTO);
  const [sel, setSel] = useState<Sel>(null);
  const [arena3d, setArena3d] = useState(false);
  useEffect(() => {
    setPiano(PIANO_VUOTO);
    setSel(null);
  }, [stato.turno, stato.finita]);

  const mano = manoRimasta(stato, piano);
  const energia = energiaRimasta(stato, piano);
  const righe = useMemo(() => racconto(stato, eventi), [stato, eventi]);
  const bloccato = inviato || occupato || stato.finita;
  const ordineDi = (uid: number) => piano.ordini.find((o) => o.uid === uid);
  const nuovaIn = (c: number, p: number) =>
    piano.schiera.find((x) => x.corsia === c && x.posto === p);
  const cartaDi = (id: string) => stato.mano.find((c) => c.id === id);
  const arrivaIn = (c: number, p: number) =>
    piano.ordini.find((o) => o.tipo === "sposta" && o.corsia === c && o.posto === p);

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
        sel.tipo === "sposta"
          ? { tipo: "sposta", uid: sel.uid, corsia: c, posto: p }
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
    if (CON_BERSAGLIO.includes(tipo)) setSel({ k: "ordine", uid, tipo });
    else aggiungiOrdine({ tipo, uid });
  };

  const etichettaOrdine = (uid: number) => {
    const o = ordineDi(uid);
    if (!o) return null;
    const bers = o.bersaglio ? trovaIstanza(stato, o.bersaglio)?.carta.nome : null;
    const dove = o.tipo === "sposta" ? ` → ${Number(o.corsia) + 1}` : bers ? ` → ${bers}` : "";
    return `${B.ordini[o.tipo]}${dove}`;
  };

  const istruzione =
    sel?.k === "mano"
      ? fmt(B.selezionaPosto, { nome: sel.carta.nome })
      : sel?.k === "ordine"
        ? (B.scegliBersaglio as Record<string, string>)[sel.tipo]
        : B.selezionaCarta;
  const selCampo = sel?.k === "campo" ? trovaIstanza(stato, sel.uid) : null;
  const assedio = stato.turno >= stato.assedio_dal;
  const luoghi3d = stato.corsie.map((c) => ARENA_DEL_POTERE[c.potere] ?? "");
  const conArena = luoghi3d.some(Boolean);
  const segni: Segno3D[] = stato.corsie.flatMap((c, k) => [
    {
      chiave: `base-1-${k}`,
      corsia: k,
      z: -7,
      contenuto: <SegnoBase {...c.basi[1]} max={c.basi[1].vita_max} mia={false} />,
    },
    {
      chiave: `carte-1-${k}`,
      corsia: k,
      z: -3.2,
      contenuto: <SegnoCarte carte={c.posti[1]} mia={false} />,
    },
    { chiave: `carte-0-${k}`, corsia: k, z: 2.6, contenuto: <SegnoCarte carte={c.posti[0]} mia /> },
    {
      chiave: `base-0-${k}`,
      corsia: k,
      z: 6.6,
      contenuto: <SegnoBase {...c.basi[0]} max={c.basi[0].vita_max} mia />,
    },
  ]);

  return (
    <div className="space-y-3" data-testid="basi-gioco">
      <header className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl leading-none sm:text-4xl" data-testid="basi-turno">
            {fmt(B.turno, { n: stato.turno, max: stato.turni_max })}
          </h1>
          <p className={`text-xs font-bold ${assedio ? "text-[#ff5a5a]" : "muted"}`}>
            {assedio ? B.assedio : fmt(B.assedioDal, { n: stato.assedio_dal })}
          </p>
        </div>
        <div className="text-right text-xs font-bold leading-tight">
          {nomeRivale && <div>{fmt(B.contro, { nome: nomeRivale })}</div>}
          <div className="muted">
            {fmt(B.energiaRivale, { n: stato.energia_rivale })} ·{" "}
            {fmt(B.manoRivale, { n: stato.mano_rivale })}
          </div>
          {secondi !== undefined && secondi !== null && !stato.finita && (
            <div className="num text-lg" data-testid="basi-tempo">
              {fmt(B.tempo, { s: Math.max(0, Math.ceil(secondi)) })}
            </div>
          )}
        </div>
      </header>

      {conArena && (
        <div className="space-y-2">
          <button
            type="button"
            className="btn px-2 py-1 text-xs"
            data-testid="basi-arena3d"
            aria-pressed={arena3d}
            onClick={() => setArena3d(!arena3d)}
          >
            {arena3d ? it.prova.arena3d.nascondi : it.prova.arena3d.mostra}
          </button>
          {arena3d && (
            <>
              <Arene3D
                luoghi={luoghi3d}
                segni={segni}
                proporzione={0.75}
                altezzaMax={540}
                inquadratura="campo"
              />
              <p className="text-xs muted">{B.arena3d}</p>
            </>
          )}
        </div>
      )}

      <div className="grid grid-cols-3 gap-1.5 md:gap-3">
        {stato.corsie.map((corsia, c) => (
          <section
            key={c}
            className="min-w-0 space-y-1.5 rounded-[5px] border-2 border-[var(--line-forte)] p-1.5 md:p-2"
            data-testid={`basi-corsia-${c}`}
          >
            <div className="text-center">
              <div className="display text-sm md:text-xl">
                {(B.poteri as Record<string, string>)[corsia.potere] ?? corsia.potere}
              </div>
              <p className="line-clamp-3 text-[0.6rem] leading-tight muted md:text-xs">
                {corsia.testo_potere}
              </p>
            </div>
            <BarraBase
              {...corsia.basi[1]}
              max={corsia.basi[1].vita_max}
              mia={false}
              testId={`basi-base-1-${c}`}
            />
            <div className="grid grid-cols-3 gap-1">
              {corsia.posti[1].map((ist, p) => (
                <Posto
                  key={p}
                  ist={ist}
                  testId={`basi-posto-1-${c}-${p}`}
                  bersaglio={
                    sel?.k === "ordine" &&
                    !!ist &&
                    bersaglioValido(stato, piano, sel.uid, sel.tipo, {
                      uid: ist.uid,
                      corsia: c,
                      posto: p,
                      lato: 1,
                    })
                  }
                  onClick={() => toccaSuo(c, p, ist)}
                  rivale
                />
              ))}
            </div>
            <div className="h-px bg-[var(--line-forte)]" />
            <div className="grid grid-cols-3 gap-1">
              {corsia.posti[0].map((ist, p) => {
                const nuova = nuovaIn(c, p);
                const arriva = arrivaIn(c, p);
                const via =
                  ist && ["sposta", "passa", "ritirata"].includes(ordineDi(ist.uid)?.tipo ?? "");
                const valido =
                  (sel?.k === "mano" && puoSchierare(stato, piano, sel.carta, c, p)) ||
                  (sel?.k === "ordine" &&
                    bersaglioValido(stato, piano, sel.uid, sel.tipo, {
                      uid: ist?.uid,
                      corsia: c,
                      posto: p,
                      lato: 0,
                    }));
                return (
                  <Posto
                    key={p}
                    ist={ist}
                    nuova={nuova ? cartaDi(nuova.carta) : undefined}
                    arriva={arriva ? trovaIstanza(stato, arriva.uid)?.carta.nome : undefined}
                    etichetta={ist ? etichettaOrdine(ist.uid) : null}
                    scelto={sel?.k !== "mano" && !!ist && sel?.uid === ist.uid}
                    attenuato={!!via}
                    bersaglio={!!valido}
                    testId={`basi-posto-0-${c}-${p}`}
                    onClick={() => toccaMio(c, p, ist)}
                  />
                );
              })}
            </div>
            <BarraBase
              {...corsia.basi[0]}
              max={corsia.basi[0].vita_max}
              mia
              testId={`basi-base-0-${c}`}
            />
          </section>
        ))}
      </div>

      {!stato.finita && (
        <div className="panel space-y-2 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm font-bold">
            <span data-testid="basi-energia">
              {fmt(B.energia, { n: energia })}{" "}
              <span className="muted">({fmt(B.riserva, { n: stato.riserva_max })})</span>
            </span>
            <span data-testid="basi-ordini">
              {fmt(B.ordiniRimasti, { n: piano.ordini.length, max: stato.ordini_max })}
            </span>
            <span className="muted">{fmt(B.mazzo, { n: stato.mazzo[0] })}</span>
          </div>
          <p className="text-xs muted" data-testid="basi-istruzione">
            {istruzione}
          </p>
          {selCampo && (
            <div className="space-y-1" data-testid="basi-menu-ordini">
              <p className="text-sm font-bold">{fmt(B.ordineSu, { nome: selCampo.carta.nome })}</p>
              <div className="flex flex-wrap gap-1">
                {TIPI_ORDINE.map((t) => (
                  <button
                    key={t}
                    className="btn px-2 py-1 text-xs"
                    disabled={!ordinePossibile(stato, piano, selCampo.uid, t)}
                    title={(B.spiegaOrdini as Record<string, string>)[t]}
                    data-testid={`basi-ordine-${t}`}
                    onClick={() => scegliOrdine(selCampo.uid, t)}
                  >
                    {B.ordini[t]}
                  </button>
                ))}
                <button className="btn px-2 py-1 text-xs" onClick={() => setSel(null)}>
                  {B.annulla}
                </button>
              </div>
              <p className="text-[0.7rem] muted">
                {selCampo.carta.testo_mossa} {selCampo.carta.testo_passiva}
              </p>
            </div>
          )}
          {sel?.k === "mano" && (
            <p className="text-[0.7rem] muted">
              {sel.carta.testo_mossa} {sel.carta.testo_passiva}
            </p>
          )}
          <div className="flex gap-1.5 overflow-x-auto pb-1" data-testid="basi-mano">
            {mano.map((carta, k) => (
              <div key={`${carta.id}-${k}`} className="w-20 shrink-0 sm:w-24">
                <Carta
                  nome={carta.nome}
                  anime={carta.anime}
                  rating={carta.rating}
                  immagine={carta.immagine_url}
                  costo={carta.costo}
                  potenza={carta.potenza}
                  misura="mano"
                  scelta={sel?.k === "mano" && sel.carta === carta}
                  className={carta.costo > energia ? "opacity-45" : ""}
                  testId={`basi-mano-${k}`}
                  ariaLabel={`${carta.nome}, ${fmt(B.costa, { n: carta.costo })}`}
                  onClick={() =>
                    !bloccato &&
                    setSel(sel?.k === "mano" && sel.carta === carta ? null : { k: "mano", carta })
                  }
                />
              </div>
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              className="btn btn-primary"
              data-testid="basi-conferma"
              disabled={bloccato}
              onClick={() => onConferma(piano)}
            >
              {B.conferma}
            </button>
            {inviato && (
              <span className="text-sm font-bold" data-testid="basi-inviato">
                {B.inviato} · {B.attesa}
              </span>
            )}
            {!inviato && rivalePronto && <span className="text-sm muted">{B.rivalePronto}</span>}
          </div>
        </div>
      )}

      {righe.length > 0 && (
        <div className="panel p-3" data-testid="basi-racconto">
          <p className="mb-1 text-sm font-bold">{B.racconto}</p>
          <ul className="max-h-48 space-y-0.5 overflow-y-auto text-xs">
            {righe.map((r, k) => (
              <li key={k}>{r}</li>
            ))}
          </ul>
        </div>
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
  testId,
  onClick,
}: {
  ist: IstanzaBasi | null;
  nuova?: CartaBasi;
  arriva?: string;
  etichetta?: string | null;
  scelto?: boolean;
  attenuato?: boolean;
  bersaglio?: boolean;
  rivale?: boolean;
  testId: string;
  onClick: () => void;
}) {
  const cornice = bersaglio ? "outline outline-2 outline-[#ffd21f]" : "";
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
    >
      {etichetta && (
        <span
          className="pointer-events-none absolute inset-x-0 -top-1 z-10 truncate bg-[#ffd21f] px-0.5 text-center text-[0.5rem] font-black uppercase text-black md:text-[0.6rem]"
          data-testid="basi-etichetta"
        >
          {etichetta}
        </span>
      )}
      <Carta
        nome={carta.nome}
        anime={carta.anime}
        rating={carta.rating}
        immagine={carta.immagine_url}
        potenza={ist ? ist.vita : carta.potenza}
        base={carta.potenza}
        misura="mini"
        fermo
        scelta={scelto}
        title=""
        className={rivale ? "tile-cpu" : "tile-tu"}
        ariaLabel={`${carta.nome}, ${fmt(B.vita, { n: ist ? ist.vita : carta.potenza })}`}
        onClick={onClick}
      />
    </div>
  );
}
