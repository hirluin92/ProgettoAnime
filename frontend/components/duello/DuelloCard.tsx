"use client";

import Carta, { raritaDi } from "@/components/carta/Carta";
import { ARCH_NOMI } from "@/lib/battle/labels";
import type { CartaView } from "@/lib/duello";
import it from "@/i18n/it.json";
import ConScheda from "./ConScheda";

const pulisci = (t: string) => t.replace(/^(Al rivelarsi|Continuo):\s*/i, "");
const NOMI_RARITA = it.album.rarita as Record<string, string>;

interface Props {
  carta: CartaView;
  potenza?: number; // potenza attuale in campo (con gli effetti)
  compact?: boolean;
  mano?: boolean; // carta in mano: più bassa, senza testi (gli effetti si leggono alla selezione)
  selected?: boolean;
  dim?: boolean;
  onClick?: () => void;
  testId?: string;
  tilt?: boolean; // anche le carte «mano» possono inclinarsi (apertura delle bustine)
  conScheda?: boolean; // al passaggio del mouse compare la scheda con ruolo, costo ed effetti
}

/** La carta del Duello: è la carta unica del sito (components/carta/Carta) con costo, potenza ed effetti. */
export default function DuelloCard({
  carta,
  potenza,
  mano,
  selected,
  dim,
  onClick,
  testId,
  tilt,
  conScheda,
}: Props) {
  const carteView = (
    <Carta
      nome={carta.nome}
      anime={carta.anime}
      rating={carta.rating}
      idCarta={carta.id}
      immagine={carta.immagine_url}
      costo={carta.costo}
      potenza={potenza ?? carta.potenza}
      base={carta.potenza}
      // in mano la forma si mostra solo se si gioca già trasformata (Duello sperimentale)
      forma={mano && !carta.dal_turno ? null : carta.forma}
      sotto={`${ARCH_NOMI[carta.arch] ?? carta.arch} · ${NOMI_RARITA[raritaDi(carta.rating, carta.id)]}`}
      misura={mano ? "mano" : "piena"}
      tilt={!mano || tilt}
      scelta={selected}
      className={dim ? "opacity-45" : ""}
      onClick={onClick}
      testId={testId}
      title={conScheda ? "" : undefined}
      ariaLabel={onClick ? `${carta.nome}, ${it.duello.costo} ${carta.costo}` : undefined}
      testi={
        mano ? undefined : (
          <>
            <span className="t-rivela block">
              <b>{it.duello.alRivelarsi}</b> {pulisci(carta.testo_mossa)}
            </span>
            <span className="t-continuo block">
              <b>{it.duello.continuo}</b> {pulisci(carta.testo_passiva)}
            </span>
          </>
        )
      }
    />
  );
  return conScheda ? (
    <ConScheda carta={carta} potenza={potenza}>
      {carteView}
    </ConScheda>
  ) : (
    carteView
  );
}

/** Miniatura in corsia: la stessa carta in misura «mini». Tocca per il dettaglio. */
export function DuelloTile({
  carta,
  potenza,
  onClick,
  tinta,
  forma,
}: {
  carta: CartaView;
  potenza: number;
  onClick?: () => void;
  tinta?: "tu" | "cpu";
  forma?: boolean; // Duello sperimentale: mostra la forma attuale (es. «Gear 4») sulla miniatura
}) {
  return (
    <ConScheda carta={carta} potenza={potenza}>
      <div className="relative">
        {forma && carta.forma && (
          <span
            className="pointer-events-none absolute left-0.5 top-0.5 z-10 bg-[#ffd21f] px-1 text-[0.55rem] font-black uppercase text-black md:text-[0.65rem]"
            data-testid="tile-forma"
          >
            {carta.forma}
          </span>
        )}
        <Carta
          nome={carta.nome}
          anime={carta.anime}
          rating={carta.rating}
          idCarta={carta.id}
          immagine={carta.immagine_url}
          potenza={potenza}
          base={carta.potenza}
          misura="mini"
          fermo
          title=""
          onClick={onClick ?? (() => undefined)}
          ariaLabel={`${carta.nome}, ${it.duello.potenza} ${potenza}`}
          testId="duello-tile"
          className={tinta === "cpu" ? "tile-cpu" : "tile-tu"}
        />
      </div>
    </ConScheda>
  );
}
