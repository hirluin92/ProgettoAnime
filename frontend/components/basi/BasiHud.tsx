"use client";

/**
 * Pezzi dell'interfaccia del Duello a basi nello stile dell'arena «Santuario della marea»
 * (file del committente): pannelli verde mare, testo color carta, tu in verde acqua, il rivale
 * in corallo.
 */
import type { ReactNode } from "react";
import it from "@/i18n/it.json";
import type { CartaBasi, MotivoOrdine, RigaRacconto, TipoOrdine } from "@/lib/basi";

const B = it.basi;
const U = it.basi.ui;
const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

export const TU = "#a3f4db";
export const RIVALE = "#ffb494";
export const PANNELLO =
  "rounded-[6px] border border-[#e6d6a92e] bg-[linear-gradient(135deg,#1d3035,#14242b_58%)] shadow-[0_6px_18px_#0008]";

/** icone a tratto, 20×20 */
const TRATTI: Record<string, string> = {
  vulcano: "m2 16 6-9 2 2 2-2 6 9zM8 7l1.5 5 1-2.5 1.5 2M8 4 7 2m4 2 .8-2",
  ghiaccio: "m4 7 5-5 5 3 2 7-6 6-6-4zM9 2l1 16m4-13-4 5-6-3",
  nebbia: "M2 7h9c2.6 0 2.7-3.3.8-3.3M3.3 10.5H16m-11.2 3.7h6c1 0 1.6.6 1.8 1.4",
  attacca: "M4 16 15 5m0 0V2.5M15 5h2.5M6 11.5l2.5 2.5M3 17l2-2",
  difendi: "M10 2.5 4 5v4.2c0 3.7 2.5 6.6 6 8.3 3.5-1.7 6-4.6 6-8.3V5z",
  schiva: "M3 7h8.5a2.5 2.5 0 1 0-2.5-2.5M3 11h11a2.5 2.5 0 1 1-2.5 2.5M3 15h5",
  sposta: "M3 7h12l-3-3m5 9H5l3 3",
  passa: "M10 2.5 12 8l5.5.2-4.3 3.4 1.5 5.4L10 14l-4.7 3 1.5-5.4-4.3-3.4L8 8z",
  ritirata: "M8 4.5 4 8.5l4 4M4 8.5h8a4 4 0 0 1 0 8H9",
  base: "M4 17V6l2 1.5L8 5l2 2 2-2 2 2.5L16 6v11zM8.5 17v-4h3v4",
  cade: "M5 5l10 10M15 5 5 15",
  schiera: "M10 3v14M3 10h14",
  fine: "M5 17V3m0 1h9l-2 3 2 3H5",
};

export function Icona({ nome, className = "size-4" }: { nome: string; className?: string }) {
  return (
    <svg
      viewBox="0 0 20 20"
      aria-hidden="true"
      className={`${className} shrink-0 fill-none stroke-current stroke-[1.7] [stroke-linecap:round] [stroke-linejoin:round]`}
    >
      <path d={TRATTI[nome] ?? TRATTI.fine} />
    </svg>
  );
}

/** le tre piste dell'arena, sempre in quest'ordine */
export const TERRENI = [
  { icona: "vulcano", colore: "#ff9a5c" },
  { icona: "ghiaccio", colore: "#8fd8ff" },
  { icona: "nebbia", colore: "#bcd8cc" },
];

/** Gli effetti delle piste, sopra la partita. Toccarne una la illumina sull'arena. */
export function SchedePiste({
  corsie,
  fuoco,
  onFuoco,
}: {
  corsie: { nome: string; testo: string }[];
  fuoco: number | null;
  onFuoco: (k: number | null) => void;
}) {
  return (
    <div className="grid grid-cols-3 gap-1.5 md:gap-3" aria-label={U.effettiPiste}>
      {corsie.map((c, k) => {
        const t = TERRENI[k] ?? TERRENI[0];
        const acceso = fuoco === k;
        return (
          <button
            key={k}
            type="button"
            className={`${PANNELLO} min-w-0 p-1.5 text-left transition md:p-2.5 ${
              acceso ? "ring-2 ring-offset-1 ring-offset-black" : "hover:border-[#e6d6a966]"
            }`}
            style={acceso ? ({ "--tw-ring-color": t.colore } as React.CSSProperties) : undefined}
            aria-pressed={acceso}
            title={U.toccaPista}
            data-testid={`basi-corsia-${k}`}
            onClick={() => onFuoco(acceso ? null : k)}
          >
            <span className="flex items-center gap-1" style={{ color: t.colore }}>
              <Icona nome={t.icona} className="size-3.5 md:size-5" />
              <span className="truncate font-serif text-[0.8rem] font-bold leading-tight text-[#fff3d4] md:text-lg">
                {c.nome}
              </span>
            </span>
            <span className="mt-0.5 block text-[0.62rem] leading-snug text-[#d5dccf] md:text-[0.8rem]">
              {c.testo}
            </span>
          </button>
        );
      })}
    </div>
  );
}

/** Lo stemma della base posato sull'arena: vita, barra, danno dell'ultimo turno, caduta. */
export function StemmaBase({
  vita,
  max,
  caduta,
  mia,
  danno,
  testId,
}: {
  vita: number;
  max: number;
  caduta: boolean;
  mia: boolean;
  danno: number;
  testId: string;
}) {
  const colore = mia ? TU : RIVALE;
  const quota = Math.max(0, Math.min(1, vita / max));
  return (
    <div
      className="relative"
      data-testid={testId}
      aria-label={
        caduta ? B.baseCaduta : `${B.base} ${mia ? B.tu : B.lui}: ${fmt(B.vita, { n: vita })}`
      }
    >
      <div
        className={`flex min-w-[4.2rem] flex-col gap-0.5 rounded-[5px] border px-1.5 pb-1 pt-0.5 shadow-[0_3px_6px_#000c] md:min-w-[6rem] md:px-2 ${
          caduta ? "border-[#ff6b5a] bg-[#2a1114f0]" : "bg-[#101d26f0]"
        }`}
        style={caduta ? undefined : { borderColor: colore }}
      >
        <span
          className="flex items-center justify-center gap-1 whitespace-nowrap text-[0.65rem] font-black leading-none md:text-sm"
          style={{ color: caduta ? "#ff8a7a" : colore }}
        >
          <Icona nome={caduta ? "cade" : "base"} className="size-3 md:size-4" />
          {caduta ? (
            U.caduta
          ) : (
            <span className="num tabular-nums">
              {vita}
              <span className="font-bold opacity-60">/{max}</span>
            </span>
          )}
        </span>
        {!caduta && (
          <span className="block h-1 overflow-hidden rounded-full bg-[#ffffff1f] md:h-1.5">
            <span
              className="block h-full rounded-full transition-[width] duration-700"
              style={{
                width: `${quota * 100}%`,
                background: quota < 0.34 ? "#ff6b5a" : colore,
              }}
            />
          </span>
        )}
      </div>
      {danno > 0 && (
        <span
          className="absolute -right-2 -top-2 rounded-full border border-black bg-[#e0301f] px-1 text-[0.6rem] font-black leading-tight text-white shadow md:text-xs"
          data-testid="basi-danno"
        >
          −{danno}
        </span>
      )}
    </div>
  );
}

/** La targa con il nome della pista, al centro della corsia sull'arena. */
export function TargaPista({ nome, corsia }: { nome: string; corsia: number }) {
  const t = TERRENI[corsia] ?? TERRENI[0];
  return (
    <span className="flex items-center gap-1 whitespace-nowrap rounded-[4px] border border-[#e6d6a966] bg-[#101d26e6] px-1.5 py-0.5 shadow-[0_2px_5px_#000b]">
      <span style={{ color: t.colore }}>
        <Icona nome={t.icona} className="size-3 md:size-4" />
      </span>
      <span className="font-serif text-[0.62rem] font-bold tracking-wide text-[#fff3d4] md:text-sm">
        {nome}
      </span>
    </span>
  );
}

/** Una riga del giocatore: segno di squadra, nome e voci (energia, mano, basi…). */
export function RigaGiocatore({
  mia,
  nome,
  children,
  testId,
}: {
  mia: boolean;
  nome: string;
  children: ReactNode;
  testId?: string;
}) {
  const colore = mia ? TU : RIVALE;
  return (
    <div
      className={`${PANNELLO} flex flex-wrap items-center gap-x-3 gap-y-1 px-2.5 py-1.5 text-xs font-bold text-[#e8e6d6] md:text-sm`}
      data-testid={testId}
    >
      <span className="flex items-center gap-1.5" style={{ color: colore }}>
        <span aria-hidden="true">{mia ? "▲" : "◆"}</span>
        <span className="font-serif text-sm md:text-base">{nome}</span>
      </span>
      <span className="h-px min-w-3 flex-1 bg-[#e6d6a933]" aria-hidden="true" />
      {children}
    </div>
  );
}

/** Basi ancora in piedi: tre pallini nel colore di squadra. */
export function PalliniBasi({ in_piedi, mia }: { in_piedi: boolean[]; mia: boolean }) {
  return (
    <span
      className="flex items-center gap-1"
      aria-label={fmt(U.basiInPiedi, { n: in_piedi.filter(Boolean).length })}
    >
      <Icona nome="base" className="size-3.5 opacity-70" />
      {in_piedi.map((v, k) => (
        <span
          key={k}
          className="size-2 rounded-full border"
          style={{
            borderColor: mia ? TU : RIVALE,
            background: v ? (mia ? TU : RIVALE) : "transparent",
          }}
        />
      ))}
    </span>
  );
}

/** Gettoni d'energia: pieni quelli che restano, vuoti quelli già spesi nel piano. */
export function Gettoni({ rimasta, totale }: { rimasta: number; totale: number }) {
  return (
    <span className="flex items-center gap-0.5" aria-hidden="true">
      {Array.from({ length: Math.max(totale, rimasta) }, (_, k) => (
        <span
          key={k}
          className={`size-2.5 rotate-45 rounded-[2px] border border-[#ffd21f] ${k < rimasta ? "bg-[#ffd21f]" : ""}`}
        />
      ))}
    </span>
  );
}

/** Ritratto, nome, numeri e abilità della carta scelta (in mano o in campo). */
export function SchedaCarta({
  carta,
  vita,
  costo,
  rivale,
  children,
}: {
  carta: CartaBasi;
  vita?: number;
  costo?: number;
  rivale?: boolean;
  children?: ReactNode;
}) {
  const colore = rivale ? RIVALE : TU;
  return (
    <div className="flex gap-2.5 md:gap-3.5">
      <div
        className="relative h-24 w-[4.6rem] shrink-0 overflow-hidden rounded-[5px] border bg-[#23313b] md:h-32 md:w-24"
        style={{ borderColor: colore }}
      >
        {carta.immagine_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={carta.immagine_url}
            alt=""
            className="absolute inset-0 size-full object-cover object-[50%_30%]"
          />
        )}
      </div>
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-baseline gap-x-2">
          <strong className="font-serif text-lg leading-tight text-[#fff3d4] md:text-2xl">
            {carta.nome}
          </strong>
        </div>
        <div className="flex flex-wrap gap-1.5 text-xs font-black">
          {vita !== undefined && (
            <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5" style={{ color: colore }}>
              {fmt(U.vitaDi, { n: vita, max: carta.potenza })}
            </span>
          )}
          {vita === undefined && (
            <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#fff3d4]">
              {fmt(U.potenza, { n: carta.potenza })}
            </span>
          )}
          {costo !== undefined && (
            <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#ffd21f]">
              {fmt(U.costo, { n: costo })}
            </span>
          )}
        </div>
        {carta.testo_mossa && (
          <p className="text-[0.78rem] leading-snug text-[#e1e6d9] md:text-sm">
            <span className="font-black text-[#ffd21f]">{U.abilita} · </span>
            {carta.testo_mossa}
          </p>
        )}
        {carta.testo_passiva && (
          <p className="text-[0.78rem] leading-snug text-[#e1e6d9] md:text-sm">
            <span className="font-black text-[#8fd8ff]">{U.passiva} · </span>
            {carta.testo_passiva}
          </p>
        )}
        {children}
      </div>
    </div>
  );
}

/** Un ordine: icona, nome, cosa fa; se non si può dare, il perché. */
export function PulsanteOrdine({
  tipo,
  motivo,
  max,
  onClick,
}: {
  tipo: TipoOrdine;
  motivo: MotivoOrdine | null;
  max: number;
  onClick: () => void;
}) {
  const spenta = motivo !== null;
  return (
    <button
      type="button"
      className={`flex min-h-14 items-start gap-2 rounded-[5px] border p-2 text-left transition ${
        spenta
          ? "cursor-not-allowed border-[#ffffff1a] bg-[#0d181e] opacity-70"
          : "border-[#e6d6a955] bg-[#101d26] hover:border-[#fff3d4] hover:bg-[#16303a] active:translate-y-px"
      }`}
      disabled={spenta}
      title={(B.spiegaOrdini as Record<string, string>)[tipo]}
      aria-label={B.ordini[tipo]}
      data-testid={`basi-ordine-${tipo}`}
      onClick={onClick}
    >
      <span className={spenta ? "text-[#7d8a86]" : "text-[#ffd21f]"}>
        <Icona nome={tipo} className="mt-0.5 size-5" />
      </span>
      <span className="min-w-0">
        <span
          className={`block text-sm font-black leading-tight ${spenta ? "text-[#9aa5a0]" : "text-[#fff3d4]"}`}
        >
          {B.ordini[tipo]}
        </span>
        <span
          className={`block text-[0.68rem] leading-snug ${spenta ? "text-[#ff9a8a]" : "text-[#c7cfc4]"}`}
        >
          {spenta
            ? fmt((U.motivi as Record<string, string>)[motivo], { max })
            : (U.breve as Record<string, string>)[tipo]}
        </span>
      </span>
    </button>
  );
}

const ICONA_RIGA: Record<RigaRacconto["tipo"], string> = {
  schiera: "schiera",
  colpo: "attacca",
  colpoBase: "base",
  schiva: "schiva",
  difesa: "difendi",
  cade: "cade",
  base: "base",
  cadutaBase: "base",
  movimento: "sposta",
  potere: "passa",
  fine: "fine",
};

/** numeri dei danni e della vita in grassetto */
function conNumeri(testo: string) {
  return testo.split(/(−\d+|\d+ danni|\+\d+)/).map((p, k) =>
    k % 2 ? (
      <b key={k} className="font-black text-[#fff3d4]">
        {p}
      </b>
    ) : (
      p
    ),
  );
}

/** Il racconto dell'ultimo turno, riga per riga con icona e colore di squadra. */
export function Racconto({ righe }: { righe: RigaRacconto[] }) {
  return (
    <div className={`${PANNELLO} p-3`} data-testid="basi-racconto">
      <p className="mb-2 font-serif text-base font-bold text-[#fff3d4]">{B.racconto}</p>
      <ul className="max-h-56 space-y-1 overflow-y-auto pr-1 text-[0.8rem] leading-snug text-[#d5dccf]">
        {righe.map((r, k) => {
          const colore = r.lato === 0 ? TU : r.lato === 1 ? RIVALE : "#c7cabc";
          const grave = r.tipo === "cadutaBase" || r.tipo === "base" || r.tipo === "cade";
          return (
            <li
              key={k}
              className={`flex items-start gap-2 rounded-[4px] px-1.5 py-0.5 ${
                r.tipo === "cadutaBase" ? "bg-[#e0301f2e]" : ""
              }`}
            >
              <span style={{ color: grave && r.tipo !== "cade" ? "#ff8a7a" : colore }}>
                <Icona nome={ICONA_RIGA[r.tipo]} className="mt-px size-4" />
              </span>
              <span>
                <span
                  className="mr-1 inline-block size-1.5 -translate-y-px rounded-full align-middle"
                  style={{ background: colore }}
                  aria-hidden="true"
                />
                {conNumeri(r.testo)}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
