"use client";

import DuelloCard from "@/components/duello/DuelloCard";
import it from "@/i18n/it.json";
import { CARTE_CONFRONTO, MOSSE_NUOVE } from "@/lib/duelloProva";
import MazzoSalvato from "./MazzoSalvato";
import type { RoomView } from "@/lib/messages";

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/**
 * Duello sperimentale: i due mazzi pronti, chi li gioca, la versione di Luffy scelta da ognuno
 * (base che evolve sul campo, oppure Gear 4 / Gear 5 da giocare dalla mano) e, per l'host,
 * «Inverti i mazzi».
 */
export default function MazziProva({
  room,
  me,
  onInverti,
  onVersione,
  onMazzoProprio,
}: {
  room: RoomView;
  me?: string;
  onInverti?: () => void; // solo per l'host
  onVersione?: (carta: string) => void;
  onMazzoProprio?: (profileId: string, indice: number | null, tieni: string | null) => void;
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
            {me && m.giocatore === me && onMazzoProprio && (
              <MazzoSalvato
                inUso={m.proprio ?? null}
                tolte={m.tolte ?? []}
                aggiunte={m.aggiunte ?? []}
                onUsa={onMazzoProprio}
              />
            )}
            {m.versioni && m.versioni.length > 1 && (
              <Versioni
                versioni={m.versioni}
                scelta={m.versione ?? ""}
                mio={!!me && m.giocatore === me}
                onScegli={onVersione}
                id={m.id}
              />
            )}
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

type Versione = NonNullable<RoomView["mazzi_prova"]>[number]["versioni"][number];

/** La scelta della carta con le forme (Luffy, Goku, Vegeta, Naruto): la tua si cambia, quella dell'altro si vede soltanto. */
function Versioni({
  versioni,
  scelta,
  mio,
  onScegli,
  id,
}: {
  versioni: Versione[];
  scelta: string;
  mio: boolean;
  onScegli?: (carta: string) => void;
  id: string;
}) {
  const testo = (v: Versione) =>
    v.dal_turno
      ? fmt(it.prova.versioni.diretta, { nome: v.nome, forma: v.forma ?? "", t: v.dal_turno })
      : fmt(it.prova.versioni.base, { nome: v.nome });
  const attuale = versioni.find((v) => v.id === scelta) ?? versioni[0];
  if (!mio)
    return (
      <p className="text-sm muted" data-testid={`versione-${id}`}>
        {fmt(it.prova.versioneAltro, { nome: testo(attuale) })}
      </p>
    );
  return (
    <fieldset className="space-y-1" data-testid={`versioni-${id}`}>
      <legend className="text-sm font-bold">{it.prova.versione}</legend>
      <div className="flex flex-wrap gap-2">
        {versioni.map((v) => (
          <button
            key={v.id}
            className={`btn min-h-11 px-3 text-sm ${v.id === scelta ? "btn-primary" : ""}`}
            aria-pressed={v.id === scelta}
            onClick={() => onScegli?.(v.id)}
            data-testid={`versione-${v.id}`}
          >
            {testo(v)} · {v.costo}⚡ {v.potenza}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
