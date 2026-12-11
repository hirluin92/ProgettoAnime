"use client";

import { useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { raritaDi } from "@/components/carta/Carta";
import { paletteFor } from "@/lib/animePalette";
import { ARCH_NOMI } from "@/lib/battle/labels";
import { SHOW_IMAGES } from "@/lib/api";
import type { CartaView } from "@/lib/duello";
import it from "@/i18n/it.json";

const NOMI_RARITA = it.album.rarita as Record<string, string>;
const pulisci = (t: string) => t.replace(/^(Al rivelarsi|Continuo):\s*/i, "");
const LARGHEZZA = 272;

interface Posizione {
  left: number;
  top: number;
  sopra: boolean;
}

/**
 * Scheda al passaggio del mouse (o alla tastiera): ruolo, rarità, costo, potenza, mossa e passiva.
 * Sta in un portale per non essere tagliata dalle corsie (overflow nascosto). Sui telefoni non compare:
 * lì si tocca la carta e si apre il dettaglio.
 */
export default function ConScheda({
  carta,
  potenza,
  children,
}: {
  carta: CartaView;
  potenza?: number;
  children: ReactNode;
}) {
  const rif = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<Posizione | null>(null);

  const apri = () => {
    const el = rif.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const left = Math.min(
      Math.max(8, r.left + r.width / 2 - LARGHEZZA / 2),
      window.innerWidth - LARGHEZZA - 8,
    );
    const sopra = r.top > 280;
    setPos({ left, top: sopra ? r.top - 8 : r.bottom + 8, sopra });
  };

  const pal = paletteFor(carta.anime);
  const rarita = raritaDi(carta.rating, carta.id);
  const ruolo = ARCH_NOMI[carta.arch] ?? carta.arch;
  const pot = potenza ?? carta.potenza;
  const delta = pot - carta.potenza;

  return (
    <div
      ref={rif}
      className="min-w-0"
      onPointerEnter={(e) => e.pointerType === "mouse" && apri()}
      onPointerLeave={() => setPos(null)}
      onFocus={apri}
      onBlur={() => setPos(null)}
    >
      {children}
      {pos &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            role="tooltip"
            data-testid="scheda-carta"
            className="panel-solido pointer-events-none fixed z-[70] grid gap-2 p-3 text-left"
            style={{
              left: pos.left,
              top: pos.top,
              width: LARGHEZZA,
              transform: pos.sopra ? "translateY(-100%)" : undefined,
            }}
          >
            <div className="flex items-center gap-3">
              <span
                className="grid size-14 shrink-0 place-items-center overflow-hidden border-2 border-black text-2xl font-black text-black"
                style={{ background: `linear-gradient(135deg, ${pal.from}, ${pal.to})` }}
              >
                {SHOW_IMAGES && carta.immagine_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={carta.immagine_url}
                    alt=""
                    referrerPolicy="no-referrer"
                    className="size-full object-cover"
                  />
                ) : (
                  carta.nome.charAt(0)
                )}
              </span>
              <span className="min-w-0">
                <span className="display block truncate text-xl leading-none">{carta.nome}</span>
                <span className="mt-1 block truncate text-xs font-bold muted">{pal.label}</span>
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5 text-[0.72rem] font-black uppercase tracking-wide">
              <span className="bg-[var(--carta)] px-2 py-0.5 text-black">
                {it.duello.schedaRuolo}: {ruolo}
              </span>
              <span className="border border-white/30 px-2 py-0.5" data-rarita={rarita}>
                {NOMI_RARITA[rarita]}
              </span>
              {carta.forma && (
                <span className="border border-[#ffd21f] px-2 py-0.5 text-[#ffd21f]">
                  {it.duello.schedaForma}: {carta.forma}
                </span>
              )}
            </div>
            <dl className="grid grid-cols-3 border-2 border-black bg-black text-center">
              <div className="px-1 py-1">
                <dt className="text-[0.55rem] font-black uppercase tracking-[0.15em] opacity-70">
                  {it.duello.costo}
                </dt>
                <dd className="num text-lg text-[#ffd21f]">{carta.costo}</dd>
              </div>
              <div className="px-1 py-1">
                <dt className="text-[0.55rem] font-black uppercase tracking-[0.15em] opacity-70">
                  {it.duello.potenza}
                </dt>
                <dd
                  className={`num text-lg ${
                    delta > 0 ? "text-[#6fe6ad]" : delta < 0 ? "text-[#ff9c8f]" : ""
                  }`}
                >
                  {pot}
                  {delta !== 0 && (
                    <small className="ml-1 text-[0.6rem] opacity-70">({carta.potenza})</small>
                  )}
                </dd>
              </div>
              <div className="px-1 py-1">
                <dt className="text-[0.55rem] font-black uppercase tracking-[0.15em] opacity-70">
                  {it.duello.schedaValore}
                </dt>
                <dd className="num text-lg">{carta.rating}</dd>
              </div>
            </dl>
            <p className="text-[0.78rem] leading-snug">
              <b className="text-[#ffd21f]">{it.duello.alRivelarsi}:</b>{" "}
              {pulisci(carta.testo_mossa)}
            </p>
            <p className="text-[0.78rem] leading-snug">
              <b className="text-[#6fe6ad]">{it.duello.continuo}:</b> {pulisci(carta.testo_passiva)}
            </p>
          </div>,
          document.body,
        )}
    </div>
  );
}
