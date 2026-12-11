"use client";

/**
 * Comandi della partita a tutto schermo (milestone 69): le icone degli ordini ai lati
 * dell'arena, l'icona dorata della forma, la mano coperta del rivale e i pannelli richiudibili.
 */
import type { ReactNode } from "react";
import it from "@/i18n/it.json";
import type {
  CartaBasi,
  FormaBasi,
  FusioneBasi,
  MotivoOrdine,
  PianoBasi,
  StatoBasi,
  TipoOrdine,
} from "@/lib/basi";
import { motivoTrappola } from "@/lib/basi";
import { Icona, ORO, PANNELLO, RIVALE } from "./BasiHud";
import { useRegoleNuove } from "./regole";

const B = it.basi;
const U = it.basi.ui;
const S = it.basi.ui.schermo;
const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/** perché un ordine non si può dare, o cosa fa (`nuove`: con le regole di prova) */
export function spiegazione(
  tipo: TipoOrdine,
  motivo: MotivoOrdine | null,
  max: number,
  nuove = false,
) {
  if (motivo !== null) return fmt((U.motivi as Record<string, string>)[motivo], { max });
  const testi: Record<string, string> = nuove
    ? { ...B.spiegaOrdini, ...B.spiegaOrdiniNuove }
    : B.spiegaOrdini;
  return testi[tipo];
}

const ICONA =
  "pointer-events-auto flex w-[3.7rem] flex-col items-center gap-0.5 rounded-[10px] border px-1 py-1.5 text-center text-[0.6rem] font-black leading-tight shadow-[0_3px_8px_#000b] backdrop-blur transition active:translate-y-px md:w-20 md:text-xs";

/**
 * Un ordine come icona da toccare. Se non si può dare resta spenta ma toccabile: dice il perché
 * (sul telefono non c'è il passaggio del mouse).
 */
export function IconaOrdine({
  tipo,
  motivo,
  max,
  onClick,
  onSpiega,
}: {
  tipo: TipoOrdine;
  motivo: MotivoOrdine | null;
  max: number;
  onClick: () => void;
  onSpiega: (testo: string) => void;
}) {
  const nuove = useRegoleNuove();
  const spenta = motivo !== null;
  const testo = spiegazione(tipo, motivo, max, nuove);
  return (
    <button
      type="button"
      className={`${ICONA} ${
        spenta
          ? "border-[#ffffff1f] bg-[#0b151be0] text-[#8b9792] opacity-70"
          : "border-[#e6d6a980] bg-[#101d26ee] text-[#fff3d4] hover:border-[#fff3d4]"
      }`}
      aria-disabled={spenta}
      aria-label={`${B.ordini[tipo]}. ${testo}`}
      title={testo}
      data-testid={`basi-ordine-${tipo}`}
      onClick={() => (spenta ? onSpiega(testo) : onClick())}
    >
      <span className={spenta ? "" : "text-[#ffd21f]"}>
        <Icona nome={tipo} className="size-6 md:size-7" />
      </span>
      {B.ordini[tipo]}
    </button>
  );
}

/** L'abilità della carta: nome della tecnica, energia e cosa fa. */
export function IconaAbilita({
  carta,
  motivo,
  max,
  onClick,
  onSpiega,
}: {
  carta: CartaBasi;
  motivo: MotivoOrdine | null;
  max: number;
  onClick: () => void;
  onSpiega: (testo: string) => void;
}) {
  const nuove = useRegoleNuove();
  const spenta = motivo !== null;
  const testo = spenta ? spiegazione("abilita", motivo, max) : carta.testo_attiva;
  const costo = !nuove
    ? fmt(U.abilitaCosto, { n: carta.costo_attiva })
    : motivo === "mossaUsata"
      ? U.abilitaUsata
      : U.abilitaGratis;
  return (
    <button
      type="button"
      className={`${ICONA} col-span-2 !w-auto ${
        spenta
          ? "border-[#ffffff1f] bg-[#0b151be0] text-[#8b9792] opacity-70"
          : "border-[#8fd8ff] bg-[#0f2633ee] text-[#fff3d4] hover:border-[#fff3d4]"
      }`}
      aria-disabled={spenta}
      aria-label={`${B.ordini.abilita}: ${carta.attiva}. ${testo}`}
      title={testo}
      data-testid="basi-ordine-abilita"
      onClick={() => (spenta ? onSpiega(testo) : onClick())}
    >
      <span className={spenta ? "" : "text-[#8fd8ff]"}>
        <Icona nome="abilita" className="size-6 md:size-7" />
      </span>
      <span className="line-clamp-1">{carta.attiva}</span>
      <span className="text-[#ffd21f]" data-testid="basi-mossa-costo">
        {costo}
      </span>
    </button>
  );
}

/** L'icona dorata della forma: ritratto, nome della forma e supplemento d'energia. */
export function IconaForma({
  forma,
  tipo,
  motivo,
  max,
  vita,
  onClick,
  onSpiega,
}: {
  /** vita della carta adesso: per dire fin dove sale */
  vita: number;
  forma: FormaBasi;
  tipo: TipoOrdine;
  motivo: MotivoOrdine | null;
  max: number;
  onClick: () => void;
  onSpiega: (testo: string) => void;
}) {
  const spenta = motivo !== null;
  const testo = spenta
    ? spiegazione(tipo, motivo, max)
    : [`${forma.attiva}: ${forma.testo_attiva}`, `${forma.passiva}: ${forma.testo_passiva}`].join(
        " ",
      );
  const nuove = useRegoleNuove();
  const verbo = nuove ? S.risvegliati : S.trasformati;
  const nomeOrdine = nuove ? B.ordiniNuove.trasforma : B.ordini[tipo];
  return (
    <button
      type="button"
      className={`pointer-events-auto flex min-w-0 flex-1 items-center gap-2 rounded-[10px] border-2 px-1.5 py-1 text-left text-[0.62rem] font-black leading-tight shadow-[0_3px_8px_#000b] transition active:translate-y-px md:text-xs ${
        spenta
          ? "border-[#ffffff1f] bg-[#0b151bf0] text-[#8b9792] opacity-80"
          : "basi-forma-pronta border-[#ffd21f] bg-[linear-gradient(120deg,#4a370a,#1a1606)] text-[#fff3d4]"
      }`}
      aria-disabled={spenta}
      aria-label={`${nomeOrdine}: ${forma.nome}. ${testo}`}
      title={testo}
      data-testid={`basi-ordine-${tipo}`}
      onClick={() => (spenta ? onSpiega(testo) : onClick())}
    >
      <span
        className="relative grid size-10 shrink-0 place-items-center overflow-hidden rounded-full border-2 md:size-12"
        style={{ borderColor: spenta ? "#5b6461" : ORO }}
      >
        {forma.immagine_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={forma.immagine_url}
            alt=""
            className={`absolute inset-0 size-full object-cover object-top ${spenta ? "grayscale" : ""}`}
          />
        )}
        <span className="relative rounded-full bg-[#000a] p-0.5" style={{ color: ORO }}>
          <Icona nome={tipo} className="size-3.5" />
        </span>
      </span>
      <span className="min-w-0">
        <span className="block truncate text-[0.75rem] md:text-sm">
          <span style={{ color: spenta ? undefined : ORO }}>{verbo}</span> · {forma.nome}
        </span>
        <span className="mt-0.5 flex flex-wrap gap-1">
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#ffd21f]">
            {!nuove
              ? fmt(U.forma.supplemento, { n: forma.supplemento })
              : spenta
                ? U.forma.risveglio
                : U.forma.risveglioPronto}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#a3f4db]">
            {fmt(U.forma.vita, { n: forma.aumento, max: vita + forma.aumento })}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#e8e2cf]">
            {fmt(U.forma.numeri, { att: forma.att, dif: forma.dif, vita: forma.vita })}
          </span>
        </span>
        {spenta && <span className="block text-[#ff9a8a]">{testo}</span>}
      </span>
    </button>
  );
}

/** Le carte in mano al rivale, coperte. */
export function ManoCoperta({ n, compatta }: { n: number; compatta?: boolean }) {
  return (
    <span
      className="flex items-center gap-1"
      aria-label={fmt(S.carteRivale, { n })}
      data-testid="basi-carte-rivale"
    >
      <span className={compatta ? "hidden md:flex" : "flex"} aria-hidden="true">
        {Array.from({ length: Math.min(n, 7) }, (_, k) => (
          <span
            key={k}
            className="-ml-1.5 h-4 w-3 rounded-[2px] border bg-[repeating-linear-gradient(45deg,#5a2a22,#5a2a22_2px,#3a1a16_2px,#3a1a16_4px)] first:ml-0"
            style={{ borderColor: RIVALE }}
          />
        ))}
      </span>
      <span>{fmt(S.carteRivaleBreve, { n })}</span>
    </span>
  );
}

/** Un pulsante tondo della barra in alto. */
export function TastoBarra({
  icona,
  etichetta,
  attivo,
  onClick,
  testId,
  nuovo,
  children,
}: {
  /** c'è qualcosa di nuovo da leggere: pallino dorato */
  nuovo?: boolean;
  icona?: string;
  etichetta: string;
  attivo?: boolean;
  onClick: () => void;
  testId: string;
  children?: ReactNode;
}) {
  return (
    <button
      type="button"
      className={`relative grid size-[2.15rem] place-items-center rounded-full border-2 border-[#e2bd62] text-[0.7rem] font-black shadow-[0_0_0_1.5px_#000,0_3px_6px_#000] transition ${
        attivo
          ? "bg-[radial-gradient(circle_at_35%_30%,#7a5a20,#3a2808)] text-[#ffe9a0]"
          : "bg-[radial-gradient(circle_at_35%_30%,#4a3a2a,#1a120c)] text-[#f3dca0] hover:brightness-125"
      }`}
      aria-label={etichetta}
      aria-pressed={attivo}
      title={etichetta}
      data-testid={testId}
      onClick={onClick}
    >
      {children ?? <Icona nome={icona ?? "fine"} className="size-4" />}
      {nuovo && (
        <span
          className="absolute -right-0.5 -top-0.5 size-2.5 rounded-full border border-black bg-[#ffd21f]"
          data-testid={`${testId}-nuovo`}
        />
      )}
    </button>
  );
}

/** Un pannello sopra l'arena (racconto, piste, dettagli della carta), con la «×» per chiuderlo. */
export function PannelloArena({
  titolo,
  onChiudi,
  children,
  testId,
}: {
  titolo: string;
  onChiudi: () => void;
  children: ReactNode;
  testId?: string;
}) {
  return (
    <div
      className={`${PANNELLO} pointer-events-auto absolute inset-x-1.5 top-1.5 z-30 flex max-h-[52%] flex-col bg-[#14242bf5] p-2.5`}
      data-testid={testId}
    >
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <p className="font-serif text-base font-bold text-[#fff3d4]">{titolo}</p>
        <button
          type="button"
          className="grid size-7 place-items-center rounded-full border border-[#e6d6a955] text-[#fff3d4]"
          aria-label={S.chiudi}
          data-testid="basi-chiudi-pannello"
          onClick={onChiudi}
        >
          <Icona nome="cade" className="size-3.5" />
        </button>
      </div>
      <div className="min-h-0 overflow-y-auto pr-1">{children}</div>
    </div>
  );
}

/** L'ordine «Fusione»: la carta che nasce, i suoi numeri e quanto dura. Azzurro, non oro: il
 * Risveglio resta un'altra cosa. */
export function IconaFusione({
  fusione,
  motivo,
  max,
  onClick,
  onSpiega,
}: {
  fusione: FusioneBasi;
  motivo: MotivoOrdine | null;
  max: number;
  onClick: () => void;
  onSpiega: (testo: string) => void;
}) {
  const F = U.fusione;
  const c = fusione.carta;
  const spenta = motivo !== null;
  const testo = spenta
    ? spiegazione("fondi", motivo, max)
    : fmt(F.spiega, { mossa: c.attiva, testo: c.testo_attiva, n: fusione.turni });
  return (
    <button
      type="button"
      className={`pointer-events-auto flex min-w-0 flex-1 items-center gap-2 rounded-[10px] border-2 px-1.5 py-1 text-left text-[0.62rem] font-black leading-tight shadow-[0_3px_8px_#000b] transition active:translate-y-px md:text-xs ${
        spenta
          ? "border-[#ffffff1f] bg-[#0b151bf0] text-[#8b9792] opacity-80"
          : "border-[#7fe9ff] bg-[linear-gradient(120deg,#0b3a47,#06161c)] text-[#fff3d4]"
      }`}
      aria-disabled={spenta}
      aria-label={`${B.ordini.fondi}: ${fusione.nome}. ${testo}`}
      title={testo}
      data-testid="basi-ordine-fondi"
      onClick={() => (spenta ? onSpiega(testo) : onClick())}
    >
      <span
        className="grid size-10 shrink-0 place-items-center rounded-full border-2 md:size-12"
        style={{
          borderColor: spenta ? "#5b6461" : "#7fe9ff",
          color: spenta ? "#8b9792" : "#b9f6ff",
        }}
      >
        <Icona nome="fondi" className="size-5" />
      </span>
      <span className="min-w-0">
        <span className="block truncate text-[0.75rem] md:text-sm">
          {fmt(F.pronta, { nome: fusione.nome })}
        </span>
        <span className="mt-0.5 flex flex-wrap gap-1">
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#b9f6ff]">{F.gratis}</span>
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#ffd21f]">
            {fmt(F.turni, { n: fusione.turni })}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#e8e2cf]">
            {fmt(F.numeri, { att: c.att, dif: c.dif })}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1 text-[#a3f4db]">{F.vita}</span>
        </span>
        {spenta && <span className="block text-[#ff9a8a]">{testo}</span>}
      </span>
    </button>
  );
}

/** Le trappole coperte: per ognuna cosa fa, quanto costa e su quale pista metterla. */
export function SchedeTrappole({
  stato,
  piano,
  onMetti,
  onTogli,
  fermo,
}: {
  stato: StatoBasi;
  piano: PianoBasi;
  onMetti: (tipo: string, corsia: number) => void;
  onTogli: (tipo: string) => void;
  /** piano già inviato o partita finita: si guarda soltanto */
  fermo: boolean;
}) {
  const T = B.trappole;
  const no = T.no as Record<string, string>;
  return (
    <div className="flex flex-col gap-1.5" data-testid="basi-trappole">
      <p className="text-[0.7rem] leading-snug text-[#c7cabc] md:text-xs">{T.spiega}</p>
      {(stato.trappole ?? []).map((t) => {
        const messa = (piano.trappole ?? []).find((x) => x.tipo === t.tipo);
        return (
          <div
            key={t.tipo}
            className="rounded-[8px] border border-[#e6d6a933] bg-[#0d1a21] p-1.5"
            data-testid={`basi-trappola-${t.tipo}`}
          >
            <div className="flex flex-wrap items-center gap-1 text-xs font-black text-[#fff3d4]">
              <span className="text-[#a3f4db]">
                <Icona nome="trappola" className="size-4" />
              </span>
              {t.nome}
              <span className="rounded-[3px] bg-[#101d26] px-1 text-[0.65rem] text-[#ffd21f]">
                {t.costo > 0 ? fmt(T.costo, { n: t.costo }) : T.gratis}
              </span>
              <span className="ml-auto flex items-center gap-1 text-[0.7rem]">
                {t.usata ? (
                  <span className="text-[#8b9792]">{T.usata}</span>
                ) : messa ? (
                  <>
                    <span className="text-[#a3f4db]">
                      {fmt(T.inPista, { n: messa.corsia + 1 })}
                    </span>
                    {!fermo && (
                      <button
                        type="button"
                        className="rounded-[6px] border border-[#ff9a8a] px-2 py-0.5 text-[#ffd0c8]"
                        data-testid={`basi-trappola-togli-${t.tipo}`}
                        onClick={() => onTogli(t.tipo)}
                      >
                        {T.togli}
                      </button>
                    )}
                  </>
                ) : (
                  stato.corsie.map((_, c) => {
                    const m = fermo ? "pista" : motivoTrappola(stato, piano, t.tipo, c);
                    return (
                      <button
                        key={c}
                        type="button"
                        className={`min-w-7 rounded-[6px] border px-2 py-0.5 ${
                          m
                            ? "border-[#ffffff1f] text-[#8b9792] opacity-70"
                            : "border-[#a3f4db] bg-[#0f2f2a] text-[#eafff8]"
                        }`}
                        disabled={!!m}
                        title={m ? no[m] : undefined}
                        aria-label={fmt(T.pista, { n: c + 1 })}
                        data-testid={`basi-trappola-${t.tipo}-${c}`}
                        onClick={() => onMetti(t.tipo, c)}
                      >
                        {c + 1}
                      </button>
                    );
                  })
                )}
              </span>
            </div>
            <p className="mt-0.5 text-[0.7rem] leading-snug text-[#d5dccf] md:text-xs">{t.testo}</p>
          </div>
        );
      })}
    </div>
  );
}
