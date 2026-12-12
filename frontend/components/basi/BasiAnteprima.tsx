"use client";

/**
 * Milestone 87, «capire il Duello»: l'anteprima del turno sopra le carte (quanta Vita perderebbero,
 * chi cadrebbe), le frecce da chi agisce al suo bersaglio e la guida dei primi tre turni.
 */
import { useEffect, useState, type RefObject } from "react";
import it from "@/i18n/it.json";
import { Icona, PANNELLO } from "@/components/basi/BasiHud";
import type { PrevistoBasi } from "@/lib/basi";
import { useRegoleNuove, useTributi } from "./regole";

const U = it.basi.ui;
const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/** Il segno della previsione su una carta: tratteggiato, per non confonderlo con un danno vero. */
export function SegnoPrevisto({ previsto, nome }: { previsto: PrevistoBasi; nome: string }) {
  return (
    <span
      className={`num pointer-events-none absolute -left-1.5 -top-2 z-20 flex items-center gap-px rounded-[4px] border border-dashed px-1 py-px text-[max(0.66rem,calc(var(--u,30px)*0.4))] leading-none shadow-[0_2px_4px_#000c] ${
        previsto.cade
          ? "border-[#ffd0c8] bg-[#b3180a] text-white"
          : "border-[#ff8a7a] bg-[#2a0d0aee] text-[#ffb3a6]"
      }`}
      data-testid="basi-previsto"
      data-cade={previsto.cade ? "" : undefined}
      aria-label={
        previsto.cade
          ? fmt(U.anteprima.cadeDi, { nome })
          : fmt(U.anteprima.danno, { n: previsto.danni })
      }
    >
      {previsto.danni > 0 && <>−{previsto.danni}</>}
      {previsto.cade && <Icona nome="cade" className="size-[0.7em] stroke-[3]" />}
    </span>
  );
}

export interface Freccia {
  /** `data-testid` dell'elemento di partenza e di arrivo, dentro il contenitore */
  da: string;
  a: string;
  tipo: "attacca" | "difendi" | "abilita" | "sposta" | "previsto";
  /** numero scritto a metà freccia (previsione del colpo) */
  testo?: string;
}

const COLORE: Record<Freccia["tipo"], string> = {
  attacca: "#ff6a52",
  difendi: "#6fb8ff",
  abilita: "#ffd21f",
  sposta: "#ffffff",
  previsto: "#ff9a8a",
};

interface Linea extends Freccia {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

/**
 * Le frecce sopra l'arena. Le posizioni si leggono dagli elementi già disegnati (l'arena 3D posa i
 * suoi segni un fotogramma dopo), quindi vale sia per la plancia 3D sia per quella piatta.
 */
export function Frecce({
  contenitore,
  frecce,
}: {
  contenitore: RefObject<HTMLElement | null>;
  frecce: Freccia[];
}) {
  const [linee, setLinee] = useState<Linea[]>([]);
  const chiave = frecce.map((f) => `${f.da}>${f.a}:${f.tipo}:${f.testo ?? ""}`).join("|");
  useEffect(() => {
    const el = contenitore.current;
    if (!el || frecce.length === 0) {
      setLinee([]);
      return;
    }
    let frame = 0;
    let dopo: ReturnType<typeof setTimeout> | undefined;
    const misura = () => {
      const r = el.getBoundingClientRect();
      const centro = (id: string) => {
        const b = el.querySelector(`[data-testid="${id}"]`)?.getBoundingClientRect();
        if (!b || !b.width) return null;
        return { x: b.left + b.width / 2 - r.left, y: b.top + b.height / 2 - r.top, r: b.height };
      };
      const out: Linea[] = [];
      for (const f of frecce) {
        const a = centro(f.da);
        const b = centro(f.a);
        if (!a || !b) continue;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const lung = Math.hypot(dx, dy) || 1;
        // parte e arriva al bordo degli elementi, non al centro: non copre i numeri delle carte
        const t1 = Math.min(0.4, (a.r * 0.42) / lung);
        const t2 = Math.min(0.4, (b.r * 0.42) / lung);
        out.push({
          ...f,
          x1: a.x + dx * t1,
          y1: a.y + dy * t1,
          x2: b.x - dx * t2,
          y2: b.y - dy * t2,
        });
      }
      setLinee(out);
    };
    const programma = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        frame = requestAnimationFrame(misura);
      });
      clearTimeout(dopo);
      dopo = setTimeout(misura, 300);
    };
    programma();
    const oss = new ResizeObserver(programma);
    oss.observe(el);
    return () => {
      cancelAnimationFrame(frame);
      clearTimeout(dopo);
      oss.disconnect();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `chiave` riassume le frecce
  }, [chiave, contenitore]);
  if (linee.length === 0) return null;
  return (
    <svg
      className="pointer-events-none absolute inset-0 z-[15] size-full overflow-visible"
      aria-hidden="true"
      data-testid="basi-frecce"
    >
      <defs>
        {(Object.keys(COLORE) as Freccia["tipo"][]).map((t) => (
          <marker
            key={t}
            id={`basi-punta-${t}`}
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="5"
            markerHeight="5"
            orient="auto-start-reverse"
          >
            <path d="M0 0 10 5 0 10z" fill={COLORE[t]} stroke="#000" strokeWidth="0.8" />
          </marker>
        ))}
      </defs>
      {linee.map((l) => (
        <g key={`${l.da}>${l.a}:${l.tipo}`} data-testid={`basi-freccia-${l.tipo}`}>
          <line
            x1={l.x1}
            y1={l.y1}
            x2={l.x2}
            y2={l.y2}
            stroke="#000"
            strokeWidth="5.5"
            opacity=".7"
          />
          <line
            x1={l.x1}
            y1={l.y1}
            x2={l.x2}
            y2={l.y2}
            stroke={COLORE[l.tipo]}
            strokeWidth="2.6"
            strokeLinecap="round"
            strokeDasharray={l.tipo === "previsto" || l.tipo === "sposta" ? "6 5" : undefined}
            markerEnd={`url(#basi-punta-${l.tipo})`}
          />
          {l.testo && (
            <text
              x={(l.x1 + l.x2) / 2}
              y={(l.y1 + l.y2) / 2}
              textAnchor="middle"
              dominantBaseline="central"
              className="num"
              fontSize="15"
              fill="#fff"
              stroke="#000"
              strokeWidth="3.5"
              paintOrder="stroke"
            >
              {l.testo}
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}

const GUIDA = "inkiri-basi-guida";

/** La guida va mostrata? (prima partita: finché non la finisci o la salti) */
export function guidaDaFare(): boolean {
  try {
    return localStorage.getItem(GUIDA) !== "fatta";
  } catch {
    return false;
  }
}

export function chiudiGuida(): void {
  try {
    localStorage.setItem(GUIDA, "fatta");
  } catch {
    // archivio non disponibile: la guida tornerà
  }
}

export function riapriGuida(): void {
  try {
    localStorage.removeItem(GUIDA);
  } catch {
    // niente da fare
  }
}

/** Un passo della guida dei primi turni: una cosa sola da imparare per turno. */
export function Guida({
  passo,
  onCapito,
  onSalta,
}: {
  /** 0, 1, 2 */
  passo: number;
  onCapito: () => void;
  onSalta: () => void;
}) {
  const nuove = useRegoleNuove();
  const tributi = useTributi();
  const scritti = nuove ? U.guida.passiNuove : U.guida.passi;
  // senza energia il primo passo spiega la carta per turno e i tributi
  const passi = tributi ? [it.basi.posizioni.tributi.guida, ...scritti.slice(1)] : scritti;
  return (
    <div
      className={`${PANNELLO} pointer-events-none mx-auto w-full max-w-md bg-[#14242bf7] p-2.5 md:p-3`}
      role="note"
      data-testid="basi-guida"
    >
      <p className="text-[0.7rem] font-black uppercase tracking-wide text-[#ffd21f]">
        {fmt(U.guida.titolo, { n: passo + 1, tot: passi.length })}
      </p>
      <p className="mt-1 text-[0.82rem] leading-snug text-[#fff3d4] md:text-sm">{passi[passo]}</p>
      <div className="mt-2 flex items-center justify-between gap-2">
        <button
          type="button"
          className="pointer-events-auto min-h-9 rounded-full px-2 text-xs font-bold text-[#c7cabc] underline"
          data-testid="basi-guida-salta"
          onClick={onSalta}
        >
          {U.guida.salta}
        </button>
        <button
          type="button"
          className="pointer-events-auto min-h-9 rounded-full bg-[#ffd21f] px-4 text-sm font-black text-black"
          data-testid="basi-guida-capito"
          onClick={onCapito}
        >
          {U.guida.avanti}
        </button>
      </div>
    </div>
  );
}
