"use client";

import DuelloCard from "@/components/duello/DuelloCard";
import it from "@/i18n/it.json";
import { CARTE_CONFRONTO, MOSSE_NUOVE } from "@/lib/duelloProva";
import type { RoomView } from "@/lib/messages";

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/** Duello sperimentale: i due mazzi pronti, chi li gioca e (per l'host) «Inverti i mazzi». */
export default function MazziProva({
  room,
  onInverti,
}: {
  room: RoomView;
  onInverti?: () => void; // solo per l'host
}) {
  const nome = (id: string | null) => room.players.find((p) => p.id === id)?.name;
  return (
    <section className="panel space-y-4 p-5" data-testid="mazzi-prova">
      <header className="space-y-1">
        <span className="eyebrow">{it.prova.etichetta}</span>
        <h3 className="text-3xl">{it.prova.titolo}</h3>
        <p className="text-sm muted">{it.prova.spiega}</p>
      </header>
      <div className="grid gap-5 lg:grid-cols-2">
        {(room.mazzi_prova ?? []).map((m) => (
          <div key={m.id} className="space-y-2" data-testid={`mazzo-${m.id}`}>
            <h4 className="flex items-baseline justify-between gap-2 text-xl">
              {m.nome}
              <span className="text-sm font-bold muted" data-testid={`mazzo-${m.id}-di`}>
                {nome(m.giocatore)
                  ? fmt(it.prova.mazzoDi, { nome: nome(m.giocatore) ?? "" })
                  : it.prova.nessuno}
              </span>
            </h4>
            <ul className="grid grid-cols-4 gap-2">
              {m.carte.map((c) => {
                const nuova = MOSSE_NUOVE.has(c.mossa);
                const confronto = CARTE_CONFRONTO.has(c.id);
                return (
                  <li key={c.id} className="relative">
                    <DuelloCard carta={c} mano conScheda />
                    {(nuova || confronto) && (
                      <span
                        className={`absolute -top-1.5 left-1 px-1 text-[0.55rem] font-black uppercase tracking-wide ${
                          nuova ? "bg-[#ffd21f] text-black" : "bg-white/80 text-black"
                        }`}
                      >
                        {nuova ? it.prova.cambiata : it.prova.confronto}
                      </span>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>
      {onInverti && (
        <button className="btn" onClick={onInverti} data-testid="inverti-mazzi">
          {it.prova.inverti}
        </button>
      )}
    </section>
  );
}
