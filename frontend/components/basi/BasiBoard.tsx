"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useRef, useState } from "react";
import Carta from "@/components/carta/Carta";
import type { SegnoArena } from "@/components/basi/ArenaSantuario";
import it from "@/i18n/it.json";
import { Z_BASI_3D, costruisciBasi } from "@/lib/arena/basi3d";
import {
  Gettoni,
  PANNELLO,
  PalliniBasi,
  PulsanteForma,
  PulsanteOrdine,
  SegnoForma,
  Racconto,
  RigaGiocatore,
  SchedaCarta,
  SchedePiste,
  StemmaBase,
  AvvisoSenzaOrdini,
  TargaPista,
} from "@/components/basi/BasiHud";
import {
  CON_BERSAGLIO,
  PIANO_VUOTO,
  TIPI_ORDINE,
  formaPossibile,
  puoBalzare,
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
  testId: string;
  onClick: () => void;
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
  testId,
  onClick,
}: PostoProps) {
  const carta = ist?.carta ?? nuova;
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
      } ${attenuato || nuova ? "opacity-60" : ""}`}
      data-testid={testId}
      data-carta={carta ? "" : undefined}
      aria-label={
        carta
          ? `${carta.nome}, ${fmt(B.vita, { n: ist ? ist.vita : carta.potenza })}`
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
      {carta && (
        <span className="absolute left-0 top-0 rounded-br-[4px] bg-[#101d26f2] px-1 py-0.5 text-[0.65rem] font-black leading-none text-[#fff8db] md:text-sm">
          {ist ? ist.vita : carta.potenza}
        </span>
      )}
      {!carta && arriva && <span className="text-[0.5rem] font-black text-white">→</span>}
      {ist && (
        <SegnoForma uid={ist.uid} trasformata={ist.trasformata} annunciata={ist.annunciata} />
      )}
      {lampo && <span className="basi-lampo" aria-hidden="true" />}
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
  // la plancia 3D è la vista principale; quella piatta resta come alternativa (e se manca WebGL)
  const [vista, setVista] = useState<"3d" | "piatta">("3d");
  const [fuoco, setFuoco] = useState<number | null>(null);
  const [avviso, setAvviso] = useState(false);
  useEffect(() => {
    if (localStorage.getItem(VISTA) === "piatta") setVista("piatta");
  }, []);
  const cambiaVista = (v: "3d" | "piatta") => {
    setVista(v);
    localStorage.setItem(VISTA, v);
  };
  useEffect(() => {
    setPiano(PIANO_VUOTO);
    setSel(null);
  }, [stato.turno, stato.finita]);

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
  const bloccato = inviato || occupato || stato.finita;
  const ordineDi = (uid: number) => piano.ordini.find((o) => o.uid === uid);
  const nuovaIn = (c: number, p: number) =>
    piano.schiera.find((x) => x.corsia === c && x.posto === p);
  const cartaDi = (id: string) => stato.mano.find((c) => c.id === id);
  const arrivaIn = (c: number, p: number) =>
    piano.ordini.find(
      (o) => (o.tipo === "sposta" || o.tipo === "trasforma") && o.corsia === c && o.posto === p,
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
        sel.tipo === "sposta" || sel.tipo === "trasforma"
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
    if (CON_BERSAGLIO.includes(tipo)) setSel({ k: "ordine", uid, tipo });
    else aggiungiOrdine({ tipo, uid });
  };
  // la forma che balza (Gear 4): prima si sceglie il posto libero nella corsia vicina
  const balza = (uid: number) => setSel({ k: "ordine", uid, tipo: "trasforma" });

  const etichettaOrdine = (uid: number) => {
    const o = ordineDi(uid);
    if (!o) return null;
    const bers = o.bersaglio ? trovaIstanza(stato, o.bersaglio)?.carta.nome : null;
    const dove =
      (o.tipo === "sposta" || o.tipo === "trasforma") && o.corsia != null
        ? ` → ${Number(o.corsia) + 1}`
        : bers
          ? ` → ${bers}`
          : "";
    return `${B.ordini[o.tipo]}${dove}`;
  };

  const istruzione =
    sel?.k === "mano"
      ? fmt(B.selezionaPosto, { nome: sel.carta.nome })
      : sel?.k === "ordine"
        ? (B.scegliBersaglio as Record<string, string>)[sel.tipo]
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
    if (lato === 1)
      return {
        ist,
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
      (["sposta", "passa", "ritirata"].includes(suo.tipo) ||
        (suo.tipo === "trasforma" && suo.corsia != null));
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
      ist,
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
          (TIPI_ORDINE.some((t) => ordinePossibile(stato, piano, ist.uid, t)) ||
            formaPossibile(stato, piano, ist)),
      ),
    );
  const conferma = () => {
    if (senzaOrdini) setAvviso(true);
    else onConferma(piano);
  };

  const nomePotere = (potere: string) => (B.poteri as Record<string, string>)[potere] ?? potere;
  const danni = danniBasi(eventi, stato.corsie.length);
  const cadute = stato.corsie.map((c) => [c.basi[0].caduta, c.basi[1].caduta]);
  const segni: SegnoArena[] = stato.corsie.flatMap((c, k) => [
    ...[1, 0].map((lato) => ({
      chiave: `base-${lato}-${k}`,
      corsia: k,
      z: Z_BASI_3D[lato] + 1.05,
      contenuto: (
        <StemmaBase
          {...c.basi[lato]}
          max={c.basi[lato].vita_max}
          mia={lato === 0}
          danno={danni[k]?.[lato] ?? 0}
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

  return (
    <div className="space-y-2.5 md:space-y-3" data-testid="basi-gioco">
      <header className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl leading-none sm:text-4xl" data-testid="basi-turno">
            {fmt(B.turno, { n: stato.turno, max: stato.turni_max })}
          </h1>
          <p className={`text-xs font-bold ${assedio ? "text-[#ff5a5a]" : "muted"}`}>
            {assedio ? B.assedio : fmt(B.assedioDal, { n: stato.assedio_dal })}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {secondi !== undefined && secondi !== null && !stato.finita && (
            <div className="num text-lg" data-testid="basi-tempo">
              {fmt(B.tempo, { s: Math.max(0, Math.ceil(secondi)) })}
            </div>
          )}
          <button
            type="button"
            className="btn px-2 py-1 text-xs"
            data-testid="basi-vista"
            onClick={() => cambiaVista(vista === "3d" ? "piatta" : "3d")}
          >
            {vista === "3d" ? B.vistaPiatta : B.vista3d}
          </button>
        </div>
      </header>

      <RigaGiocatore mia={false} nome={nomeRivale ?? B.lui} testId="basi-riga-rivale">
        <span className="flex items-center gap-1 text-[#ffd21f]">
          <Gettoni rimasta={stato.energia_rivale} totale={stato.energia_rivale} />
          <span>{fmt(U.energiaRivale, { n: stato.energia_rivale })}</span>
        </span>
        <span>{fmt(U.manoRivale, { n: stato.mano_rivale })}</span>
        <PalliniBasi in_piedi={stato.corsie.map((c) => !c.basi[1].caduta)} mia={false} />
      </RigaGiocatore>

      <SchedePiste
        corsie={stato.corsie.map((c) => ({ nome: nomePotere(c.potere), testo: c.testo_potere }))}
        fuoco={fuoco}
        onFuoco={setFuoco}
      />

      {vista === "3d" ? (
        <div data-testid="basi-plancia-3d">
          <ArenaSantuario
            segni={segni}
            fuoco={fuoco}
            mondo={(g) => costruisciBasi(g, cadute)}
            chiaveMondo={cadute.flat().map(Number).join("")}
            onErrore={() => setVista("piatta")}
          />
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-1.5 md:gap-3">
          {stato.corsie.map((corsia, c) => (
            <section
              key={c}
              className={`${PANNELLO} min-w-0 space-y-1.5 p-1.5 md:p-2 ${fuoco === c ? "ring-2 ring-[#fff3d4]" : ""}`}
            >
              <div className="flex justify-center">
                <TargaPista nome={nomePotere(corsia.potere)} corsia={c} />
              </div>
              <div className="flex justify-center">
                <StemmaBase
                  {...corsia.basi[1]}
                  max={corsia.basi[1].vita_max}
                  mia={false}
                  danno={danni[c]?.[1] ?? 0}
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
                  {...corsia.basi[0]}
                  max={corsia.basi[0].vita_max}
                  mia
                  danno={danni[c]?.[0] ?? 0}
                  testId={`basi-base-0-${c}`}
                />
              </div>
            </section>
          ))}
        </div>
      )}

      <RigaGiocatore mia nome={B.tu} testId="basi-riga-tu">
        <span className="flex items-center gap-1.5 text-[#ffd21f]" data-testid="basi-energia">
          <Gettoni rimasta={energia} totale={stato.energia} />
          <span>{fmt(B.energia, { n: energia })}</span>
          <span className="hidden text-[0.7rem] font-semibold text-[#c7cabc] sm:inline">
            ({fmt(B.riserva, { n: stato.riserva_max })})
          </span>
        </span>
        <span data-testid="basi-ordini">
          {fmt(B.ordiniRimasti, { n: piano.ordini.length, max: stato.ordini_max })}
        </span>
        <span className="text-[#c7cabc]">{fmt(U.mazzo, { n: stato.mazzo[0] })}</span>
        <PalliniBasi in_piedi={stato.corsie.map((c) => !c.basi[0].caduta)} mia />
      </RigaGiocatore>

      {!stato.finita && (
        <div className={`${PANNELLO} space-y-3 p-3`}>
          <p
            className="flex items-center gap-2 text-sm font-bold text-[#fff3d4]"
            data-testid="basi-istruzione"
          >
            <span className="size-2 shrink-0 rotate-45 bg-[#ffd21f]" aria-hidden="true" />
            {istruzione}
          </p>

          {selCampo && (
            <div className="space-y-2.5" data-testid="basi-menu-ordini">
              <SchedaCarta carta={selCampo.carta} vita={selCampo.vita} />
              {selCampo.forma && (
                <div className="space-y-1.5" data-testid="basi-forma">
                  {(() => {
                    const f = selCampo.forma;
                    const tipo: TipoOrdine = f.annuncio ? "annuncia" : "trasforma";
                    const motivo = motivoOrdine(stato, piano, selCampo.uid, tipo);
                    const conBalzo = f.balzo;
                    return (
                      <>
                        <PulsanteForma
                          forma={f}
                          vita={selCampo.vita}
                          tipo={tipo}
                          motivo={motivo}
                          max={stato.ordini_max}
                          onClick={() => scegliOrdine(selCampo.uid, tipo)}
                        />
                        {conBalzo && (
                          <PulsanteForma
                            forma={f}
                            vita={selCampo.vita}
                            tipo="trasforma"
                            motivo={
                              motivo ??
                              (puoBalzare(stato, piano, selCampo.uid) ? null : "nessunPosto")
                            }
                            max={stato.ordini_max}
                            balzo
                            onClick={() => balza(selCampo.uid)}
                          />
                        )}
                      </>
                    );
                  })()}
                </div>
              )}
              <p className="text-xs font-black uppercase tracking-wider text-[#c7cabc]">
                {fmt(B.ordineSu, { nome: selCampo.carta.nome })}
              </p>
              <div className="grid grid-cols-2 gap-1.5 md:grid-cols-3">
                {TIPI_ORDINE.map((t) => (
                  <PulsanteOrdine
                    key={t}
                    tipo={t}
                    motivo={motivoOrdine(stato, piano, selCampo.uid, t)}
                    max={stato.ordini_max}
                    onClick={() => scegliOrdine(selCampo.uid, t)}
                  />
                ))}
              </div>
              <button type="button" className="btn px-3 py-1 text-xs" onClick={() => setSel(null)}>
                {B.annulla}
              </button>
            </div>
          )}
          {cartaMano && <SchedaCarta carta={cartaMano} costo={cartaMano.costo} />}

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
                  className={carta.costo > energia ? "opacity-40 grayscale" : ""}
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

          <div className="sticky bottom-[calc(4.25rem+env(safe-area-inset-bottom))] z-30 -mx-3 -mb-3 flex flex-wrap items-center gap-2 rounded-b-[6px] border-t border-[#e6d6a92e] bg-[#14242bf2] px-3 py-2 backdrop-blur md:bottom-2">
            <button
              className="btn btn-primary min-w-44 flex-1 sm:flex-none"
              data-testid="basi-conferma"
              disabled={bloccato}
              onClick={conferma}
            >
              {B.conferma}
            </button>
            {inviato && (
              <span className="text-sm font-bold text-[#fff3d4]" data-testid="basi-inviato">
                {B.inviato} · {B.attesa}
              </span>
            )}
            {!inviato && rivalePronto && (
              <span className="text-sm text-[#c7cabc]">{B.rivalePronto}</span>
            )}
          </div>
        </div>
      )}

      {righe.length > 0 && <Racconto righe={righe} />}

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
  testId,
  onClick,
}: PostoProps) {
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
      {ist && (
        <SegnoForma uid={ist.uid} trasformata={ist.trasformata} annunciata={ist.annunciata} />
      )}
      {lampo && <span className="basi-lampo" aria-hidden="true" />}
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
