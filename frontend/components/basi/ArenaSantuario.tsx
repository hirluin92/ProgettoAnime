"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { createArenaRenderer } from "@/lib/arena/santuario";
import type { Geometria } from "@/lib/arena/basi3d";
import it from "@/i18n/it.json";

/** Un elemento HTML posato sull'arena: corsia 0-2, `z` lungo la corsia (−8 rivale, +8 tu). */
export interface SegnoArena {
  chiave: string;
  corsia: number;
  z: number;
  /** spostamento laterale dal centro della corsia */
  x?: number;
  contenuto: ReactNode;
}

const CENTRI = [-5, 0, 5];
const QUOTA = 0.97; // altezza del piano delle corsie
/** la vista di gioco del file del committente: dall'alto, proiezione ortogonale */
const VISTA = { az: 0, el: 1.18, d: 27.5, at: [0, 0.8, 0] as [number, number, number] };
/** in partita si inquadrano solo le tre piste con le basi: fuori resta il contorno dell'isola */
const PISTE: [number, number] = [7.6, 8.1];
const EFFETTI = "inkiri-arena-effetti";

/**
 * L'arena «Santuario della marea» con il motore di resa del committente, e sopra gli elementi
 * del gioco. La visuale è ferma; acqua, foschia e lanterne si muovono finché gli effetti sono
 * accesi e la pagina è visibile (circa 30 immagini al secondo), altrimenti si disegna solo
 * quando cambia la misura.
 */
export default function ArenaSantuario({
  segni,
  fuoco = null,
  mondo,
  chiaveMondo = "",
  onErrore,
  senzaCornice,
  className = "h-[clamp(420px,128vw,560px)] md:h-[clamp(480px,62vw,640px)]",
}: {
  /** senza bordo né angoli: l'arena sfuma nella pagina */
  senzaCornice?: boolean;
  /** altezza del riquadro (a schermo intero: «h-full») */
  className?: string;
  /** oggetti da aggiungere al mondo; il mondo si ricostruisce quando cambia `chiaveMondo` */
  mondo?: (g: Geometria) => void;
  chiaveMondo?: string;
  segni: SegnoArena[];
  /** corsia da illuminare (0-2), o null */
  fuoco?: number | null;
  onErrore?: () => void;
}) {
  const tela = useRef<HTMLCanvasElement>(null);
  const strato = useRef<HTMLDivElement>(null);
  const etichette = useRef<Record<string, HTMLDivElement | null>>({});
  const posti = useRef<SegnoArena[]>(segni);
  posti.current = segni;
  const [effetti, setEffetti] = useState(true);
  const effettiRef = useRef(true);
  const [pronta, setPronta] = useState(false);
  const [errore, setErrore] = useState(false);
  const motore = useRef<{
    renderer: ReturnType<typeof createArenaRenderer>;
    tempo: () => number;
    ridisegna: () => void;
  } | null>(null);

  useEffect(() => {
    const ridotti = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const salvato = localStorage.getItem(EFFETTI);
    const v = salvato ? salvato === "si" : !ridotti;
    setEffetti(v);
    effettiRef.current = v;
  }, []);

  useEffect(() => {
    const canvas = tela.current;
    if (!canvas) return;
    let renderer: ReturnType<typeof createArenaRenderer> | null = null;
    try {
      const gl = canvas.getContext("webgl", { alpha: false, antialias: true, depth: true });
      if (!gl) throw new Error("WebGL non disponibile");
      renderer = createArenaRenderer(canvas, gl, mondo);
    } catch {
      setErrore(true);
      onErrore?.();
      return;
    }
    let vivo = true;
    let frame = 0;
    let tempo = 10;
    let dipinto = 0;
    let sporco = true;
    let firma = "";

    const posa = (m: Float32Array) => {
      const w = canvas.clientWidth;
      const h = canvas.clientHeight;
      const proietta = (x: number, y: number, z: number) => {
        const q = m[3] * x + m[7] * y + m[11] * z + m[15];
        return {
          x: ((1 + (m[0] * x + m[4] * y + m[8] * z + m[12]) / q) * w) / 2,
          y: ((1 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / q) * h) / 2,
        };
      };
      // la visuale è ferma: si ricalcola solo quando cambia la misura o cambiano i segni
      const nuova = `${w}x${h}/${posti.current.map((s) => s.chiave).join(",")}`;
      if (nuova === firma) return;
      firma = nuova;
      const unita = Math.abs(proietta(1, QUOTA, 0).x - proietta(0, QUOTA, 0).x);
      strato.current?.style.setProperty("--u", `${unita.toFixed(2)}px`);
      for (const s of posti.current) {
        const div = etichette.current[s.chiave];
        if (!div) continue;
        const p = proietta(CENTRI[s.corsia] + (s.x ?? 0), QUOTA, s.z);
        div.style.transform = `translate(-50%, -50%) translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`;
        div.style.visibility = "visible";
      }
    };

    const misura = () => {
      const cw = canvas.clientWidth;
      const ch = canvas.clientHeight;
      const r = Math.min(window.devicePixelRatio || 1, 1.55, Math.sqrt(2300000 / (cw * ch || 1)));
      const w = Math.max(2, Math.round(cw * r));
      const h = Math.max(2, Math.round(ch * r));
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
        firma = "";
        sporco = true;
      }
    };

    const passo = (ora: number) => {
      if (!vivo) return;
      frame = requestAnimationFrame(passo);
      if (document.hidden) return;
      const muove = effettiRef.current;
      if (!sporco && !(muove && ora - dipinto >= 32)) return;
      if (muove) tempo += Math.min(0.1, (ora - (dipinto || ora)) / 1000);
      const vista = renderer!.render(VISTA.az, VISTA.el, VISTA.d, VISTA.at, tempo, true, PISTE);
      posa(vista.camera);
      dipinto = ora;
      sporco = false;
      setPronta(true);
    };

    const osservatore = new ResizeObserver(() => {
      misura();
      firma = "";
      sporco = true;
    });
    osservatore.observe(canvas);
    const perso = (e: Event) => {
      e.preventDefault();
      setErrore(true);
      onErrore?.();
    };
    canvas.addEventListener("webglcontextlost", perso);
    const ridisegna = () => {
      firma = "";
      sporco = true;
    };
    window.addEventListener("inkiri-arena-ridisegna", ridisegna);
    motore.current = { renderer: renderer!, tempo: () => tempo, ridisegna };
    misura();
    frame = requestAnimationFrame(passo);
    return () => {
      vivo = false;
      motore.current = null;
      cancelAnimationFrame(frame);
      osservatore.disconnect();
      canvas.removeEventListener("webglcontextlost", perso);
      window.removeEventListener("inkiri-arena-ridisegna", ridisegna);
      // niente loseContext(): in sviluppo React rimonta subito sulla stessa tela, che resterebbe persa
    };
    // il mondo si ricostruisce solo quando cambiano gli oggetti (una base che cade)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chiaveMondo]);

  // pista illuminata: con le onde ferme il tempo non scorre, quindi la luce va accesa subito
  useEffect(() => {
    const m = motore.current;
    if (!m) return;
    m.renderer.setFocus(fuoco === null ? 300 : CENTRI[fuoco], m.tempo(), effettiRef.current);
    m.ridisegna();
  }, [fuoco, pronta, chiaveMondo]);

  // nuovi segni (carte schierate, posti diversi): ricollocali al prossimo disegno
  const chiavi = segni.map((s) => s.chiave).join(",");
  useEffect(() => {
    window.dispatchEvent(new Event("inkiri-arena-ridisegna"));
  }, [chiavi]);

  const cambiaEffetti = () => {
    const v = !effetti;
    setEffetti(v);
    effettiRef.current = v;
    localStorage.setItem(EFFETTI, v ? "si" : "no");
  };

  return (
    <div
      ref={strato}
      className={`relative w-full overflow-hidden bg-[#12282b] ${senzaCornice ? "" : "rounded-[6px] border border-black/60"} ${className}`}
      data-testid="arene-3d"
    >
      <canvas
        ref={tela}
        className="absolute inset-0 block size-full"
        aria-label={it.basi.arena.descrizione}
      />
      {!pronta && (
        <p className="absolute inset-0 grid place-items-center text-sm text-white/70">
          {errore ? it.prova.arena3d.errore : it.prova.arena3d.carico}
        </p>
      )}
      {segni.map((s) => (
        <div
          key={s.chiave}
          ref={(d) => {
            etichette.current[s.chiave] = d;
          }}
          className="pointer-events-none absolute left-0 top-0 z-10"
          style={{ visibility: "hidden" }}
          data-testid={`segno-3d-${s.chiave}`}
        >
          {s.contenuto}
        </div>
      ))}
      <button
        type="button"
        className="absolute bottom-2 right-2 z-20 rounded-full border border-[#e6d6a966] bg-[#101d26e6] px-2.5 py-1 text-[0.65rem] font-bold text-[#fff3d4]"
        aria-pressed={effetti}
        data-testid="arena-effetti"
        onClick={cambiaEffetti}
      >
        {effetti ? it.basi.arena.sospendi : it.basi.arena.attiva}
      </button>
    </div>
  );
}
