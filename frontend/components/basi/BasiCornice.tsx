"use client";

/**
 * La cornice del Duello a basi nello stile del Santuario: trave laccata, targa del turno appesa,
 * medaglioni, gemme d'energia, pagode delle basi, carte della mano e pulsante di conferma.
 * Solo aspetto: i dati arrivano da BasiBoard.
 */

import { useId } from "react";
import type { CartaBasi } from "@/lib/basi";

const ORO = "#e2bd62";

/** La trave rossa in cima, con le punte che salgono come il portale dell'arena. */
export function Trave() {
  const id = useId();
  return (
    <svg
      className="pointer-events-none absolute inset-x-0 top-0 h-9 w-full md:h-8"
      viewBox="0 0 390 40"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={`lacca${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#e2402a" />
          <stop offset=".5" stopColor="#a8180c" />
          <stop offset="1" stopColor="#5a0804" />
        </linearGradient>
      </defs>
      <path d="M-4 0Q195 14 394 0V9Q195 23-4 9Z" fill="#120806" />
      <path
        d="M-4 8Q195 22 394 8V18Q195 32-4 18Z"
        fill={`url(#lacca${id})`}
        stroke={ORO}
        strokeWidth="1"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}

/** La targa del turno appesa alla trave: numero grande dorato e i turni come rombini. */
export function TargaTurno({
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
    <h1 className="relative w-[5.75rem] md:w-28" data-testid="basi-turno">
      <span className="sr-only">{testo}</span>
      <span className="absolute -top-1.5 left-4 h-2.5 w-[3px] bg-[#e2bd62]" aria-hidden="true" />
      <span className="absolute -top-1.5 right-4 h-2.5 w-[3px] bg-[#e2bd62]" aria-hidden="true" />
      <span
        className="block rounded-[4px] border-2 border-[#e2bd62] bg-[linear-gradient(#2a1a12,#140b07)] px-1 pb-1.5 pt-1 text-center shadow-[0_0_0_2px_#3a0d08,0_0_0_3.5px_#e2bd6299,0_8px_18px_#000]"
        aria-hidden="true"
      >
        <span className="block pl-1 text-[0.53rem] font-black tracking-[0.3em] text-[#e2bd62]">
          {etichetta.toUpperCase()}
        </span>
        <span className="num bg-[linear-gradient(#fff7d0,#ffd34a_55%,#c27c00)] bg-clip-text text-[1.9rem] leading-none text-transparent [filter:drop-shadow(0_2px_0_#000)] md:text-[2.2rem]">
          {n}
        </span>
        <span className="num text-xs text-[#e2bd62aa]">/{max}</span>
        <span className="mt-1 flex justify-center gap-[2.5px]">
          {Array.from({ length: max }, (_, k) => (
            <span
              key={k}
              className={`size-1 rotate-45 ${
                k === n - 1
                  ? "bg-[#ffd34a] shadow-[0_0_5px_#ffd34a]"
                  : k < n - 1
                    ? "bg-[#e2bd62]"
                    : k + 1 >= assedioDal
                      ? "bg-[#ff5a3c66]"
                      : "bg-white/15"
              }`}
            />
          ))}
        </span>
      </span>
    </h1>
  );
}

/** Ritratto rotondo con anello d'oro e bordo nel colore di squadra. */
export function Medaglione({
  immagine,
  mia,
  piccolo,
}: {
  immagine?: string | null;
  mia: boolean;
  piccolo?: boolean;
}) {
  return (
    <span
      className={`grid shrink-0 place-items-center rounded-full bg-[conic-gradient(from_200deg,#ffe9a0,#b8862a,#ffe9a0,#8a5a10,#ffe9a0)] p-[3px] shadow-[0_3px_8px_#000c] ${
        piccolo ? "size-10" : "size-12 md:size-14"
      }`}
      aria-hidden="true"
    >
      <span
        className={`grid size-full place-items-center overflow-hidden rounded-full border-[2.5px] bg-[#140b07] ${
          mia ? "border-[#21b89a]" : "border-[#d8261a]"
        }`}
      >
        {immagine ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={immagine} alt="" className="size-full object-cover object-[50%_15%]" />
        ) : (
          <span className={`text-lg ${mia ? "text-[#5ff0c8]" : "text-[#ff8a6a]"}`}>
            {mia ? "▲" : "◆"}
          </span>
        )}
      </span>
    </span>
  );
}

/** Gemma sfaccettata d'energia; spenta se `spenta`. */
export function Gemma({
  n,
  className = "size-[1.6rem]",
  spenta,
}: {
  n?: number | string;
  className?: string;
  spenta?: boolean;
}) {
  const id = useId();
  return (
    <span
      className={`relative inline-block shrink-0 ${className} ${spenta ? "opacity-25 grayscale" : ""}`}
      aria-hidden="true"
    >
      <svg viewBox="0 0 40 40" className="absolute inset-0 size-full">
        <defs>
          <linearGradient id={`gemma${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#fff6b0" />
            <stop offset=".45" stopColor="#ffcf1f" />
            <stop offset="1" stopColor="#b86f00" />
          </linearGradient>
        </defs>
        <path
          d="M20 1 38 14 31 38H9L2 14z"
          fill={`url(#gemma${id})`}
          stroke="#3a2200"
          strokeWidth="2.5"
        />
        <path
          d="M20 1 27 14H13zM2 14h36M13 14l7 24 7-24"
          fill="none"
          stroke="#fff8"
          strokeWidth="1.2"
        />
        <path d="M20 1 13 14 2 14z" fill="#fff5" />
      </svg>
      {n !== undefined && (
        <span className="num absolute inset-0 grid place-items-center pt-[12%] text-[0.8rem] leading-none text-[#2a1600]">
          {n}
        </span>
      )}
    </span>
  );
}

/** Le basi ancora in piedi come pagode accese nel colore di squadra. */
export function Pagode({
  in_piedi,
  mia,
  etichetta,
}: {
  in_piedi: boolean[];
  mia: boolean;
  etichetta: string;
}) {
  return (
    <span className="flex items-center gap-px" aria-label={etichetta} role="img">
      {in_piedi.map((v, k) => (
        <svg
          key={k}
          viewBox="0 0 20 20"
          className="size-[15px]"
          style={
            v
              ? {
                  fill: mia ? "#5ff0c8" : "#ff8a6a",
                  filter: `drop-shadow(0 0 3px ${mia ? "#2fd8a8" : "#ff6a4a"})`,
                }
              : { fill: "#ffffff25" }
          }
          aria-hidden="true"
        >
          <path d="M10 1 3 5h14zM5 6h10v3H5zM2 9h16l-2 2H4zM6 11h8v4H6zM3 15h14l-1.5 2h-11zM8 17h4v2H8z" />
        </svg>
      ))}
    </span>
  );
}

/** Lanterne degli ordini: accese quelle che restano. */
export function Lanterne({ restano, max }: { restano: number; max: number }) {
  return (
    <span className="flex items-center gap-0.5" aria-hidden="true">
      {Array.from({ length: max }, (_, k) => (
        <span
          key={k}
          className={`h-3 w-[9px] rounded-[4px] border border-[#5a2a00] ${
            k < restano
              ? "bg-[radial-gradient(#fff3a0,#ff9a2a)] shadow-[0_0_6px_#ff9a2a]"
              : "bg-[#333]"
          }`}
        />
      ))}
    </span>
  );
}

const SPADA =
  "M15.5 2.5 18 2l-.5 2.5-8 8-2-2zM6 11l3 3-1.5 1.5-1-1-2.3 2.3a1 1 0 0 1-1.4-1.4L5 13.1l-1-1z";
const SCUDO = "M10 1.5 3 4v5c0 4.3 3 7.6 7 9.5 4-1.9 7-5.2 7-9.5V4z";

/** Una carta della mano: cornice d'oro, costo nella gemma, vita nel cuore, attacco e difesa. */
export function CartaMano({
  carta,
  scelta,
  spenta,
  stelle,
  tributo,
  effetto,
  effettoMano,
  testId,
  ariaLabel,
  onClick,
}: {
  carta: CartaBasi;
  scelta: boolean;
  spenta: boolean;
  /** regole a tributi (numeri a centinaia): le stelle al posto del costo, la Vita in fila con
   * Attacco e Difesa, e il cartellino di chi chiede un tributo (il testo da scrivere) */
  stelle?: number;
  tributo?: string | null;
  /** il nome dell'effetto della carta scarsa; `effettoMano`: si usa scartandola dalla mano */
  effetto?: string | null;
  effettoMano?: boolean;
  testId?: string;
  ariaLabel?: string;
  /** senza onClick la carta è solo un disegno (home, vetrine) */
  onClick?: () => void;
}) {
  const larga = stelle !== undefined;
  const classe = `relative block aspect-[7/10] w-full rounded-[7px] p-[2.5px] text-left ${
    scelta
      ? "bg-[linear-gradient(150deg,#fffbe0,#ffd34a_40%,#ffb000)] shadow-[0_0_0_1.5px_#000,0_0_18px_4px_#ffd34acc,0_10px_16px_#000]"
      : "bg-[linear-gradient(150deg,#fff1b8,#c8952e_30%,#6a4410_60%,#e8c060)] shadow-[0_0_0_1.5px_#000,0_6px_12px_#000c]"
  }`;
  const interno = (
    <>
      <span
        className={`relative block size-full overflow-hidden rounded-[5px] bg-[#23313b] ${spenta ? "grayscale" : ""}`}
      >
        {carta.immagine_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={carta.immagine_url}
            alt=""
            className="size-full object-cover object-[50%_18%]"
            draggable={false}
          />
        )}
        <span className="absolute inset-0 bg-[linear-gradient(transparent_45%,#000d_85%)]" />
        {/* sul telefono Attacco e Difesa stanno in colonna a sinistra: nel ventaglio la carta
            accanto copre il lato destro, mai quello sinistro */}
        <span
          className={`absolute bottom-[17%] left-[4%] flex flex-col gap-px ${larga ? "items-start" : "md:flex-row md:gap-0.5"}`}
          data-testid="basi-mano-numeri"
        >
          <span className="num flex items-center gap-px rounded-full border border-black bg-[linear-gradient(#ff5a3c,#a8180c)] py-px pl-0.5 pr-1 text-[0.7rem] leading-none text-white md:text-sm">
            <svg viewBox="0 0 20 20" className="size-[0.7rem] fill-current" aria-hidden="true">
              <path d={SPADA} />
            </svg>
            {carta.att}
          </span>
          <span className="num flex items-center gap-px rounded-full border border-black bg-[linear-gradient(#4aa8ff,#1452a8)] py-px pl-0.5 pr-1 text-[0.7rem] leading-none text-white md:text-sm">
            <svg viewBox="0 0 20 20" className="size-[0.7rem] fill-current" aria-hidden="true">
              <path d={SCUDO} />
            </svg>
            {carta.dif}
          </span>
          {larga && (
            <span
              className="num flex items-center gap-px rounded-full border border-black bg-[linear-gradient(#ff7a8a,#b0142a)] py-px pl-0.5 pr-1 text-[0.7rem] leading-none text-white md:text-sm"
              data-testid="basi-mano-vita"
            >
              <svg viewBox="0 0 24 24" className="size-[0.7rem] fill-current" aria-hidden="true">
                <path d="M12 21s-8-5.3-8-11a4.6 4.6 0 0 1 8-3.1A4.6 4.6 0 0 1 20 10c0 5.7-8 11-8 11z" />
              </svg>
              {carta.vita}
            </span>
          )}
        </span>
        <span className="absolute inset-x-0 bottom-0 h-[15%] truncate border-t border-[#e2bd62] bg-[linear-gradient(#3a0d08,#1a0604)] px-0.5 text-center text-[0.55rem] font-black uppercase leading-[1.45] text-[#f7ead0] md:text-[0.62rem]">
          {carta.nome}
        </span>
      </span>
      {spenta && <span className="absolute inset-0 rounded-[7px] bg-black/45" />}
      {larga ? (
        <span
          className="absolute -left-1.5 -top-2 flex flex-col items-start gap-px"
          aria-hidden="true"
        >
          <span
            className="num rounded-full border border-black bg-[linear-gradient(#fff6b0,#ffcf1f_45%,#b86f00)] px-1 py-px text-[0.72rem] leading-none text-[#2a1800] shadow-[0_1px_2px_#000] md:text-sm"
            data-testid="basi-mano-stelle"
          >
            ★{stelle}
          </span>
          {!!tributo && (
            <span
              className="rounded-full border border-black bg-[linear-gradient(#b06cff,#5a1fa8)] px-1 py-px text-[0.5rem] font-black uppercase leading-none tracking-wide text-white shadow-[0_1px_2px_#000] md:text-[0.6rem]"
              data-testid="basi-mano-tributo"
            >
              {tributo}
            </span>
          )}
          {!!effetto && (
            <span
              className={`max-w-full truncate rounded-full border border-black px-1 py-px text-[0.5rem] font-black uppercase leading-none tracking-wide shadow-[0_1px_2px_#000] md:text-[0.6rem] ${
                effettoMano
                  ? "bg-[linear-gradient(#ffb36b,#c8550a)] text-[#2a0d00]"
                  : "bg-[linear-gradient(#7effd0,#12805c)] text-[#00231a]"
              }`}
              data-testid="basi-mano-effetto"
            >
              {effetto}
            </span>
          )}
        </span>
      ) : (
        <Gemma n={carta.costo} className="!absolute -left-2 -top-2 size-[1.6rem] md:size-8" />
      )}
      <span
        className={`absolute -left-[7px] top-[1.15rem] size-[1.6rem] md:top-6 md:size-8 ${larga ? "hidden" : ""}`}
        aria-hidden="true"
      >
        <svg viewBox="0 0 24 24" className="absolute inset-0 size-full">
          <path
            d="M12 21s-8-5.3-8-11a4.6 4.6 0 0 1 8-3.1A4.6 4.6 0 0 1 20 10c0 5.7-8 11-8 11z"
            fill="#d8261a"
            stroke="#2a0400"
            strokeWidth="1.6"
          />
        </svg>
        <span className="num absolute inset-0 grid place-items-center pb-[12%] text-[0.7rem] leading-none text-white [-webkit-text-stroke:2.5px_#2a0400] [paint-order:stroke_fill] md:text-sm">
          {carta.vita}
        </span>
      </span>
    </>
  );
  if (!onClick)
    return (
      <div className={classe} aria-hidden="true">
        {interno}
      </div>
    );
  return (
    <button
      type="button"
      className={classe}
      data-testid={testId}
      data-scelta={scelta ? "" : undefined}
      aria-label={ariaLabel}
      aria-pressed={scelta}
      onClick={onClick}
    >
      {interno}
    </button>
  );
}

/** Il pulsante di conferma: lacca rossa, bordo d'oro, «CONFERMA» su una riga. */
export function PulsanteConferma({
  testo,
  sotto,
  etichetta,
  disabled,
  onClick,
}: {
  testo: string;
  sotto: string;
  etichetta: string;
  disabled: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      className="group relative h-[4.6rem] w-24 shrink-0 rounded-[14px] bg-[linear-gradient(150deg,#fff1b8,#c8952e_35%,#6a4410_65%,#e8c060)] p-[3.5px] shadow-[0_0_0_2px_#000,0_5px_0_#000,0_10px_18px_#000] transition active:translate-y-[3px] active:shadow-[0_0_0_2px_#000,0_2px_0_#000] disabled:cursor-not-allowed disabled:opacity-60 disabled:grayscale md:h-20 md:w-40"
      data-testid="basi-conferma"
      aria-label={etichetta}
      disabled={disabled}
      onClick={onClick}
    >
      <span className="relative grid size-full place-items-center overflow-hidden rounded-[11px] bg-[radial-gradient(ellipse_at_50%_20%,#ff7a4a,#c8200f_55%,#7a0a04)] text-center">
        <span className="absolute inset-y-0 -left-1/3 w-2/5 -skew-x-[20deg] bg-[linear-gradient(90deg,transparent,#ffffff40,transparent)] transition-transform duration-700 group-hover:translate-x-[300%]" />
        <span className="absolute inset-1 rounded-[8px] border border-[#ffd34a66]" />
        <span className="relative">
          <span className="block font-display text-[1.3rem] leading-none tracking-wide text-[#fff6dc] [-webkit-text-stroke:3px_#4a0600] [paint-order:stroke_fill] md:text-[1.7rem]">
            {testo}
          </span>
          <span className="mt-0.5 block text-[0.53rem] font-black tracking-[0.2em] text-[#ffd9a0] md:text-[0.65rem]">
            {sotto}
          </span>
        </span>
      </span>
    </button>
  );
}

/** Una fila di ritratti sovrapposti: il colpo d'occhio di un mazzo. */
export function RitrattiMazzo({
  carte,
  n = 7,
}: {
  carte: { id: string; nome: string; immagine_url?: string | null }[];
  n?: number;
}) {
  return (
    <span className="flex" aria-hidden="true">
      {carte.slice(0, n).map((c) => (
        <span
          key={c.id}
          className="-ml-2.5 size-10 shrink-0 overflow-hidden rounded-full border-2 border-[#e2bd62] bg-[#140b07] shadow-[0_2px_4px_#000a] first:ml-0"
        >
          {c.immagine_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={c.immagine_url} alt="" className="size-full object-cover object-[50%_18%]" />
          )}
        </span>
      ))}
    </span>
  );
}
