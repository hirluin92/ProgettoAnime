"use client";

/**
 * Pezzi dell'interfaccia del Duello a basi nello stile dell'arena «Santuario della marea»
 * (file del committente): pannelli verde mare, testo color carta, tu in verde acqua, il rivale
 * in corallo.
 */
import { useEffect, useRef, type ReactNode } from "react";
import it from "@/i18n/it.json";
import type { CartaBasi, FormaBasi, MotivoOrdine, RigaRacconto, TipoOrdine } from "@/lib/basi";
import { useRegoleNuove, useTributi } from "./regole";

const B = it.basi;
const U = it.basi.ui;
const RG = it.basi.posizioni.ranghi;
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
  trasforma: "M11.5 2 4.5 11h5l-1 7 7-9.5h-5z",
  trappola: "M5 2.5h10v15H5zM10 6.5 12.5 10 10 13.5 7.5 10z",
  annuncia:
    "M10 4.5c-4 0-6.8 3.4-7.5 5.5.7 2.1 3.5 5.5 7.5 5.5s6.8-3.4 7.5-5.5c-.7-2.1-3.5-5.5-7.5-5.5zm0 3a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",
  forma: "M11.5 2 4.5 11h5l-1 7 7-9.5h-5z",
  abilita: "M10 2.5 12 8l5.5.2-4.3 3.4 1.5 5.4L10 14l-4.7 3 1.5-5.4-4.3-3.4L8 8z",
  cura: "M10 4v12M4 10h12",
  turno: "M10 3.5a6.5 6.5 0 1 0 6.5 6.5M10 6v4l2.5 2.5M16.5 3.5v3.5H13",
  racconto: "M5 3h10v14H5zM7.5 6.5h5m-5 3h5m-5 3h3",
  info: "M10 2.5a7.5 7.5 0 1 0 0 15 7.5 7.5 0 0 0 0-15zM10 9v5m0-7.5v.5",
  schermo: "M3 7.5V3h4.5M12.5 3H17v4.5M17 12.5V17h-4.5M7.5 17H3v-4.5",
  riduci: "M7.5 3v4.5H3M17 7.5h-4.5V3M12.5 17v-4.5H17M3 12.5h4.5V17",
};

/** colore delle forme: oro acceso */
export const ORO = "#ffd21f";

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

/** La pagoda della base, nel tetto il colore della squadra; spezzata e spenta quando cade. */
function Pagoda({ colore, caduta }: { colore: string; caduta: boolean }) {
  const tetto = caduta ? "#4a4f52" : colore;
  const legno = caduta ? "#2a2c2e" : "#3a2420";
  const luce = caduta ? "#1b1d1f" : "#ffd27a";
  return (
    <svg
      viewBox="0 0 40 38"
      aria-hidden="true"
      className="w-full drop-shadow-[0_3px_3px_#000c]"
      strokeLinejoin="round"
    >
      <g stroke="#0b1418" strokeWidth="1.3">
        {/* basamento di pietra */}
        <path d="M5 31h30l-2 5H7z" fill={caduta ? "#3d4246" : "#8a8f8a"} />
        <path d="M8 31h24" stroke="#c9cbc2" strokeWidth=".8" opacity={caduta ? 0 : 0.6} />
        {/* piano basso */}
        <path d="M10 22h20v9H10z" fill={legno} />
        <path d="M17 25h6v6h-6z" fill={luce} />
        <path d="M12 24h3v3h-3zM25 24h3v3h-3z" fill={luce} opacity=".75" />
        {/* tetto basso */}
        <path
          d="M2.5 23c5 .3 11-2.2 17.5-7.5 6.5 5.3 12.5 7.8 17.5 7.5-4.5 1.6-11 .8-17.5-3.4C13.5 24.3 7 25.1 2.5 23z"
          fill={tetto}
        />
        {/* piano alto */}
        <path d="M14 13.5h12v5.5H14z" fill={legno} />
        <path d="M18.5 15h3v4h-3z" fill={luce} />
        {/* tetto alto */}
        <path
          d="M6 14.5c4.5.2 9-1.8 14-6.5 5 4.7 9.5 6.7 14 6.5-3.8 1.4-9 .7-14-2.8-5 3.5-10.2 4.2-14 2.8z"
          fill={tetto}
        />
        {/* pinnacolo */}
        <path d="M20 2.5V8" strokeWidth="1.6" />
        <circle cx="20" cy="3.5" r="1.3" fill={caduta ? "#555" : "#ffd21f"} />
      </g>
      {/* lucentezza dei tetti */}
      {!caduta && (
        <g fill="#fff" opacity=".28">
          <path d="M8 14.2c4 0 8-1.7 12-5.4l.1 1.2c-4 3.2-8 4.3-12.1 4.2z" />
          <path d="M5 22.8c4.5 0 9.5-2 15-6.4v1.3c-5.4 3.8-10.6 5.3-15 5.1z" />
        </g>
      )}
      {caduta && (
        <g stroke="#ff6b5a" strokeWidth="1.4" fill="none" strokeLinecap="round">
          <path d="M21 4l-3 6 4 4-3 6 4 5-2 6" />
          <path d="M12 17l3 2-1 3" />
        </g>
      )}
    </svg>
  );
}

/** La base sull'arena: la pagoda, sotto la barra della vita; il danno dell'ultimo turno vola su. */
export function StemmaBase({
  vita,
  max,
  caduta,
  mia,
  danno,
  previsto = 0,
  testId,
  soloBarra = false,
}: {
  vita: number;
  max: number;
  caduta: boolean;
  mia: boolean;
  danno: number;
  /** danni previsti in questo turno se il rivale non cambia nulla (0 = niente da mostrare) */
  previsto?: number;
  testId: string;
  /** sull'arena 3D la base è già disegnata: qui solo la barra */
  soloBarra?: boolean;
}) {
  const colore = mia ? TU : RIVALE;
  const quota = Math.max(0, Math.min(1, vita / max));
  const bassa = !caduta && quota < 0.34;
  return (
    <div
      className={`relative flex flex-col items-center ${soloBarra ? "w-[calc(var(--u,30px)*2.3)] min-w-12 max-w-28" : "w-[calc(var(--u,30px)*3.1)] min-w-16 max-w-36"}`}
      data-testid={testId}
      aria-label={
        caduta ? B.baseCaduta : `${B.base} ${mia ? B.tu : B.lui}: ${fmt(B.vita, { n: vita })}`
      }
    >
      {!soloBarra && (
        <div className={`w-[74%] ${caduta ? "opacity-80 grayscale-[.4]" : ""}`}>
          <Pagoda colore={colore} caduta={caduta} />
        </div>
      )}
      {caduta ? (
        <span className="-mt-1 rounded-[4px] border-2 border-[#0b1418] bg-[#8c1a10] px-1.5 text-[0.6rem] font-black uppercase leading-[1.35] tracking-wide text-white shadow-[0_2px_4px_#000c] md:text-xs">
          {U.caduta}
        </span>
      ) : (
        <span
          className={`relative -mt-1 block h-[1.05rem] w-full overflow-hidden rounded-full border-2 border-[#0b1418] bg-[#0b1418] shadow-[0_2px_5px_#000c] md:h-[1.35rem] ${
            bassa ? "animate-pulse" : ""
          }`}
        >
          <span
            className="absolute inset-y-0 left-0 rounded-full transition-[width] duration-700"
            style={{
              width: `${quota * 100}%`,
              background: bassa
                ? "linear-gradient(#ff8a7a,#d9361f)"
                : `linear-gradient(${colore}, color-mix(in srgb, ${colore} 55%, #0b1418))`,
            }}
          />
          <span className="absolute inset-x-0 top-0 h-1/2 rounded-t-full bg-white/20" />
          <span className="num absolute inset-0 grid place-items-center text-[0.68rem] leading-none text-white [text-shadow:0_1px_0_#000,0_0_3px_#000] md:text-sm">
            {vita}
          </span>
        </span>
      )}
      {danno > 0 && (
        <span
          className={`basi-danno num absolute -right-3 ${soloBarra ? "-top-5" : "top-[22%]"} text-sm text-[#ff5a45] [text-shadow:0_1px_0_#000,0_0_4px_#000] md:text-lg`}
          data-testid="basi-danno"
        >
          −{danno}
        </span>
      )}
      {previsto > 0 && danno <= 0 && !caduta && (
        <span
          className={`num pointer-events-none absolute -left-2 ${soloBarra ? "-top-4" : "top-[22%]"} rounded-[4px] border border-dashed px-1 py-px text-[0.7rem] leading-none shadow-[0_2px_4px_#000c] md:text-sm ${
            previsto >= vita
              ? "border-[#ffd0c8] bg-[#b3180a] text-white"
              : "border-[#ff8a7a] bg-[#2a0d0aee] text-[#ffb3a6]"
          }`}
          data-testid="basi-base-prevista"
          aria-label={fmt(U.anteprima.base, { n: previsto })}
        >
          −{previsto}
        </span>
      )}
      <span className="sr-only">
        {vita}/{max}
      </span>
    </div>
  );
}

/** La targa con il nome della pista, al centro della corsia sull'arena. */
export function TargaPista({
  nome,
  effetto,
  favorito,
  corsia,
  trappolaMia,
  trappolaSua,
}: {
  /** la mia trappola coperta in questa pista, già scritta; e se il rivale ne ha una */
  trappolaMia?: string;
  trappolaSua?: boolean;
  nome: string;
  /** cosa fa il potere, in poche parole: sempre scritto, non dietro un tasto */
  effetto?: string;
  /** regole nuove: il ruolo favorito della pista, già scritto («Attaccante +1 Att») */
  favorito?: string;
  corsia: number;
}) {
  const t = TERRENI[corsia] ?? TERRENI[0];
  return (
    <span
      className={`relative flex max-w-[max(6.2rem,calc(var(--u,30px)*4.4))] flex-col items-center rounded-[5px] border border-[#e6d6a966] bg-[#101d26e6] px-1.5 pt-0.5 text-center shadow-[0_2px_5px_#000b] ${
        trappolaMia ? "pb-2.5" : "pb-0.5"
      }`}
      data-testid={`basi-targa-${corsia}`}
    >
      <span className="flex items-center gap-1 whitespace-nowrap">
        <span style={{ color: t.colore }}>
          <Icona nome={t.icona} className="size-3 md:size-4" />
        </span>
        <span className="font-serif text-[0.72rem] font-bold tracking-wide text-[#fff3d4] md:text-sm">
          {nome}
        </span>
      </span>
      {effetto && (
        <span className="text-[0.66rem] font-semibold leading-[1.15] text-[#d5dccf] md:text-xs">
          {effetto}
        </span>
      )}
      {favorito && (
        <span
          className="text-[0.66rem] font-bold leading-[1.15] text-[#ffd76a] md:text-xs"
          data-testid={`basi-favorito-${corsia}`}
        >
          ★ {favorito}
        </span>
      )}
      {/* le trappole coperte, a cavallo del bordo: in alto quella del rivale, in basso la mia */}
      {trappolaSua && (
        <span
          className="absolute -top-2.5 right-1 flex items-center gap-0.5 rounded-[3px] border border-[#ffb494] bg-[#3a1512] px-1 text-[0.62rem] font-black leading-[1.3] text-[#ffb494] md:text-xs"
          title={it.basi.trappole.suaTitolo}
          data-testid={`basi-trappola-sua-${corsia}`}
        >
          <Icona nome="trappola" className="size-3" />?
          <span className="sr-only">{it.basi.trappole.sua}</span>
        </span>
      )}
      {trappolaMia && (
        <span
          className="absolute -bottom-2.5 left-1/2 flex -translate-x-1/2 items-center gap-0.5 whitespace-nowrap rounded-[3px] border border-[#a3f4db] bg-[#0f2f2a] px-1 text-[0.62rem] font-black leading-[1.3] text-[#a3f4db] md:text-xs"
          data-testid={`basi-trappola-mia-${corsia}`}
        >
          <Icona nome="trappola" className="size-3" />
          {trappolaMia}
        </span>
      )}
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

/** Attacco e Difesa sulla carta (la Vita è il numero grande): rosso e azzurro. */
export function AttDif({ att, dif, piccola }: { att: number; dif: number; piccola?: boolean }) {
  return (
    <span
      className={`pointer-events-none absolute bottom-0 left-0 z-10 flex overflow-hidden rounded-tr-[4px] font-black leading-none ${
        piccola ? "text-[0.5rem] md:text-[0.65rem]" : "num text-[0.7rem] md:text-sm"
      }`}
      aria-hidden="true"
      data-testid="basi-attdif"
    >
      <span
        className={
          piccola
            ? "bg-[#7a1f1af2] px-0.5 py-px text-[#ffd6cf]"
            : "bg-[#c4210f] px-1 py-0.5 text-white"
        }
      >
        {att}
      </span>
      <span
        className={
          piccola
            ? "bg-[#163e5af2] px-0.5 py-px text-[#d6efff]"
            : "bg-[#1f6fb5] px-1 py-0.5 text-white"
        }
      >
        {dif}
      </span>
    </span>
  );
}

/** Energia in una gemma: il numero grande dentro, il massimo piccolo accanto. */
export function Gemma({ n, max, piccola }: { n: number; max?: number; piccola?: boolean }) {
  return (
    <span className="flex items-center gap-1" aria-hidden="true">
      <span
        className={`num grid place-items-center bg-[linear-gradient(160deg,#fff3a0,#ffd21f_45%,#c98a00)] leading-none ${piccola ? "size-6 text-sm" : "size-7 text-base md:size-8 md:text-lg"} text-[#2a1a00]`}
        style={{ clipPath: "polygon(50% 0,100% 50%,50% 100%,0 50%)" }}
      >
        {n}
      </span>
      {max !== undefined && (
        <span className="text-[0.65rem] font-black text-[#ffd21fb0]">/{max}</span>
      )}
    </span>
  );
}

/** Il turno: «TURNO» piccolo, il numero grande e i turni segnati come tacche. */
export function MedagliaTurno({
  n,
  max,
  assedioDal,
  testo,
  etichetta,
}: {
  n: number;
  max: number;
  assedioDal: number;
  testo: string;
  etichetta: string;
}) {
  return (
    <h1
      className="flex shrink-0 flex-col justify-center rounded-[6px] border border-[#e6d6a955] bg-[linear-gradient(180deg,#2a3f45,#14232a)] px-2 py-1 shadow-[inset_0_1px_0_#ffffff22]"
      data-testid="basi-turno"
    >
      <span className="sr-only">{testo}</span>
      <span className="flex items-baseline gap-1 leading-none" aria-hidden="true">
        <span className="text-[0.55rem] font-black uppercase tracking-[0.12em] text-[#e6d6a9]">
          {etichetta}
        </span>
        <span className="num text-lg text-[#fff3d4] md:text-xl">{n}</span>
        <span className="num text-xs text-[#e6d6a9aa]">/{max}</span>
      </span>
      <span className="mt-0.5 flex gap-[2px]" aria-hidden="true">
        {Array.from({ length: max }, (_, k) => (
          <span
            key={k}
            className={`h-1 w-1.5 rounded-[1px] ${
              k < n - 1
                ? k + 1 >= assedioDal
                  ? "bg-[#ff5a5a]"
                  : "bg-[#e6d6a9]"
                : k === n - 1
                  ? "bg-[#ffd21f] shadow-[0_0_4px_#ffd21f]"
                  : k + 1 >= assedioDal
                    ? "bg-[#ff5a5a44]"
                    : "bg-[#ffffff22]"
            }`}
          />
        ))}
      </span>
    </h1>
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
  vitaMax,
  att,
  dif,
  costo,
  rivale,
  ranghi,
  children,
}: {
  carta: CartaBasi;
  /** regole a ranghi: mostra il rango della carta e l'indole del personaggio */
  ranghi?: boolean;
  /** in campo: Vita, Attacco e Difesa di adesso */
  vita?: number;
  vitaMax?: number;
  att?: number;
  dif?: number;
  costo?: number;
  rivale?: boolean;
  children?: ReactNode;
}) {
  const nuove = useRegoleNuove();
  const tributi = useTributi();
  const TR = B.posizioni.tributi;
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
          {carta.forma && (
            <span
              className="rounded-[3px] px-1.5 py-0.5 text-xs font-black text-[#1b1407]"
              style={{ background: ORO }}
              data-testid="basi-scheda-forma"
            >
              {carta.forma}
            </span>
          )}
        </div>
        <div className="flex flex-wrap gap-1.5 text-xs font-black">
          {ranghi && carta.rango && (
            <span
              className="rounded-[3px] px-1.5 py-0.5 text-[#1b1407]"
              style={{ background: ORO }}
              title={RG.spiegaRango}
              data-testid="basi-scheda-rango"
            >
              {(RG.nomi as Record<string, string>)[carta.rango] ?? carta.rango}
            </span>
          )}
          {ranghi && carta.indole && !carta.forma && carta.rango !== "campione" && (
            <span
              className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#d9c9ff]"
              title={(RG.spiegaIndole as Record<string, string>)[carta.indole]}
              data-testid="basi-scheda-indole"
            >
              {(RG.indoli as Record<string, string>)[carta.indole] ?? carta.indole}
            </span>
          )}
          <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#e8e2cf]">
            {(nuove ? { ...U.ruoli, ...U.ruoliNuove } : (U.ruoli as Record<string, string>))[
              carta.ruolo as keyof typeof U.ruoli
            ] ?? carta.ruolo}
          </span>
          <span
            className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#ff9a8a]"
            data-testid="basi-scheda-att"
          >
            {U.statistiche.attBreve} {att ?? carta.att}
          </span>
          <span
            className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#8fd8ff]"
            data-testid="basi-scheda-dif"
          >
            {U.statistiche.difBreve} {dif ?? carta.dif}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5" style={{ color: colore }}>
            {vita !== undefined
              ? fmt(U.vitaDi, { n: vita, max: vitaMax ?? carta.vita })
              : `${U.statistiche.vita} ${carta.vita}`}
          </span>
          {tributi && !!carta.livello && (
            <span
              className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#ffd21f]"
              title={fmt(carta.livello === 1 ? TR.stella : TR.stelle, { n: carta.livello })}
              data-testid="basi-scheda-stelle"
            >
              ★ {carta.livello}
            </span>
          )}
          {!tributi && costo !== undefined && (
            <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#ffd21f]">
              {fmt(U.costo, { n: costo })}
            </span>
          )}
        </div>
        {tributi && costo !== undefined && (
          <p
            className={`text-[0.78rem] font-black leading-snug md:text-sm ${carta.tributi ? "text-[#d9b8ff]" : "text-[#9fe8c8]"}`}
            data-testid="basi-scheda-tributo"
          >
            {!carta.tributi
              ? TR.libera
              : carta.tributi === 1
                ? TR.chiede
                : fmt(TR.chiedePiu, { n: carta.tributi })}
          </p>
        )}
        {carta.testo_attiva && (
          <p className="text-[0.78rem] leading-snug text-[#e1e6d9] md:text-sm">
            <span className="font-black text-[#ffd21f]">
              {carta.attiva} ·{" "}
              {nuove ? U.abilitaGratis : fmt(U.abilitaCosto, { n: carta.costo_attiva })} ·{" "}
            </span>
            {carta.testo_attiva}
          </p>
        )}
        {carta.testo_passiva && (
          <p className="text-[0.78rem] leading-snug text-[#e1e6d9] md:text-sm">
            <span className="font-black text-[#8fd8ff]">
              {U.passiva}: {carta.passiva} ·{" "}
            </span>
            {carta.testo_passiva}
          </p>
        )}
        {carta.effetto && (
          <p
            className="text-[0.78rem] leading-snug text-[#e1e6d9] md:text-sm"
            data-testid="basi-scheda-effetto"
          >
            <span
              className={`font-black ${carta.effetto_mano ? "text-[#ffb36b]" : "text-[#7effd0]"}`}
            >
              {fmt(B.posizioni.effetti.scheda, { nome: carta.effetto })} ·{" "}
            </span>
            {carta.testo_effetto}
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
  const nuove = useRegoleNuove();
  const tributi = useTributi();
  const di = (classici: Record<string, string>, nuovi: Record<string, string>) =>
    (nuove ? { ...classici, ...nuovi } : classici)[tipo];
  // senza energia la ritirata non rende niente
  const senzaResa = tributi && tipo === "ritirata";
  const T = B.posizioni.tributi;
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
      title={senzaResa ? T.spiegaRitirata : di(B.spiegaOrdini, B.spiegaOrdiniNuove)}
      aria-label={di(B.ordini, B.ordiniNuove)}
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
          {di(B.ordini, B.ordiniNuove)}
        </span>
        <span
          className={`block text-[0.68rem] leading-snug ${spenta ? "text-[#ff9a8a]" : "text-[#c7cfc4]"}`}
        >
          {spenta
            ? fmt((U.motivi as Record<string, string>)[motivo], { max })
            : senzaResa
              ? T.breveRitirata
              : di(U.breve, U.breveNuove)}
        </span>
      </span>
    </button>
  );
}

/** Il pulsante della forma di un campione: nome, supplemento, vita, effetto e passiva. */
export function PulsanteForma({
  forma,
  vita,
  tipo,
  motivo,
  max,
  onClick,
}: {
  forma: FormaBasi;
  vita: number;
  tipo: TipoOrdine;
  motivo: MotivoOrdine | null;
  max: number;
  onClick: () => void;
}) {
  const F = U.forma;
  const nuove = useRegoleNuove();
  const nomeOrdine = nuove ? B.ordiniNuove.trasforma : B.ordini[tipo];
  const spiega = nuove ? B.spiegaOrdiniNuove.trasforma : B.spiegaOrdini.trasforma;
  const spenta = motivo !== null;
  return (
    <button
      type="button"
      className={`flex w-full items-start gap-2.5 rounded-[6px] border-2 p-2.5 text-left transition ${
        spenta
          ? "cursor-not-allowed border-[#ffffff1a] bg-[#0d181e] opacity-70"
          : "border-[#ffd21f] bg-[linear-gradient(135deg,#3a2c08,#1a1606)] shadow-[0_0_14px_#ffd21f55] hover:brightness-110 active:translate-y-px"
      }`}
      disabled={spenta}
      title={spiega}
      aria-label={`${nomeOrdine}: ${forma.nome}`}
      data-testid={`basi-ordine-${tipo}`}
      onClick={onClick}
    >
      <span className={spenta ? "text-[#7d8a86]" : "text-[#ffd21f]"}>
        <Icona nome={tipo} className="mt-0.5 size-6" />
      </span>
      <span className="min-w-0 space-y-0.5">
        <span className="block text-sm font-black leading-tight text-[#fff3d4]">
          {nomeOrdine} · <span style={{ color: ORO }}>{forma.nome}</span>
        </span>
        <span className="flex flex-wrap gap-1.5 text-[0.7rem] font-black">
          <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#ffd21f]">
            {!nuove
              ? fmt(F.supplemento, { n: forma.supplemento })
              : spenta
                ? F.risveglio
                : F.risveglioPronto}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#a3f4db]">
            {fmt(F.vita, { n: forma.aumento, max: vita + forma.aumento })}
          </span>
          <span className="rounded-[3px] bg-[#101d26] px-1.5 py-0.5 text-[#e8e2cf]">
            {fmt(F.numeri, { att: forma.att, dif: forma.dif, vita: forma.vita })}
          </span>
        </span>
        {spenta ? (
          <span className="block text-[0.7rem] leading-snug text-[#ff9a8a]">
            {fmt((U.motivi as Record<string, string>)[motivo], { max })}
          </span>
        ) : (
          <span className="block space-y-0.5 text-[0.7rem] leading-snug text-[#e8e2cf]">
            {forma.testo_attiva && (
              <span className="block">
                <b className="text-[#ffd21f]">{forma.attiva}:</b> {forma.testo_attiva}
              </span>
            )}
            {forma.testo_passiva && (
              <span className="block">
                <b className="text-[#ffd21f]">{forma.passiva}:</b> {forma.testo_passiva}
              </span>
            )}
            {forma.attesa > 1 && (
              <span className="block">{fmt(F.attesa, { n: forma.attesa })}</span>
            )}
          </span>
        )}
      </span>
    </button>
  );
}

/** Il segno sulla carta in campo: la forma presa (oro, vista da entrambi). */
export function SegnoForma({ trasformata, uid }: { trasformata?: boolean; uid: number }) {
  if (!trasformata) return null;
  return (
    <span
      className="pointer-events-none absolute -bottom-2 left-1/2 z-20 flex -translate-x-1/2 items-center gap-0.5 whitespace-nowrap rounded-[3px] px-1 py-px text-[0.6rem] font-black leading-none text-[#1b1407] shadow-[0_0_10px_#ffd21f]"
      style={{ background: ORO }}
      data-testid={`basi-trasformata-${uid}`}
    >
      <Icona nome="trasforma" className="size-3" />
      {U.forma.trasformata}
    </span>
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
  forma: "trasforma",
  abilita: "abilita",
  cura: "cura",
  turno: "turno",
  trappola: "trappola",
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
export function Racconto({ righe, nudo }: { righe: RigaRacconto[]; nudo?: boolean }) {
  const lista = (
    <ul
      className={`space-y-1 text-[0.8rem] leading-snug text-[#d5dccf] ${nudo ? "" : "max-h-56 overflow-y-auto pr-1"}`}
      data-testid={nudo ? "basi-racconto" : undefined}
    >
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
  );
  if (nudo) return lista;
  return (
    <div className={`${PANNELLO} p-3`} data-testid="basi-racconto">
      <p className="mb-2 font-serif text-base font-bold text-[#fff3d4]">{B.racconto}</p>
      {lista}
    </div>
  );
}

/** «Passi il turno senza fare nulla?»: una volta sola, la prima che confermi un turno vuoto. */
export function AvvisoSenzaOrdini({
  onIndietro,
  onConferma,
}: {
  onIndietro: () => void;
  onConferma: () => void;
}) {
  const nuove = useRegoleNuove();
  const tributi = useTributi();
  const indietro = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    indietro.current?.focus();
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onIndietro();
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [onIndietro]);
  return (
    <div
      className="fixed inset-0 z-[60] grid place-items-center bg-[#071019c4] p-4 backdrop-blur-sm"
      onClick={onIndietro}
    >
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="basi-avviso-titolo"
        aria-describedby="basi-avviso-testo"
        className={`${PANNELLO} w-full max-w-sm space-y-3 p-5`}
        data-testid="basi-avviso"
        onClick={(e) => e.stopPropagation()}
      >
        <p className="flex items-center gap-2 text-[#ffd21f]">
          <Icona nome="attacca" className="size-5" />
          <strong
            id="basi-avviso-titolo"
            className="font-serif text-xl leading-tight text-[#fff3d4]"
          >
            {U.avvisoTitolo}
          </strong>
        </p>
        <p id="basi-avviso-testo" className="text-sm leading-snug text-[#d5dccf]">
          {tributi
            ? B.posizioni.tributi.avvisoNiente
            : nuove
              ? U.avvisoNienteNuove
              : U.avvisoNiente}
        </p>
        <div className="flex flex-wrap gap-2 pt-1">
          <button
            ref={indietro}
            type="button"
            className="btn flex-1"
            data-testid="basi-avviso-indietro"
            onClick={onIndietro}
          >
            {U.avvisoIndietro}
          </button>
          <button
            type="button"
            className="btn btn-primary flex-1"
            data-testid="basi-avviso-conferma"
            onClick={onConferma}
          >
            {U.avvisoConferma}
          </button>
        </div>
      </div>
    </div>
  );
}
