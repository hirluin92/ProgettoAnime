"use client";

import Link from "next/link";
import { useState } from "react";
import { fmt } from "@/components/basi/BasiBoard";
import PartitaBasi from "@/components/basi/PartitaBasi";
import SceltaMazzoBasi from "@/components/basi/SceltaMazzoBasi";
import SegnalaProblema from "@/components/basi/SegnalaProblema";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { RankedEsito } from "@/lib/ranked";
import { nomeLega, type RankedStart } from "@/lib/ranked";

function EsitoRanked({ e }: { e: RankedEsito }) {
  const d = e.mmr_dopo - e.mmr_prima;
  const lega = nomeLega(e.lega_dopo, e.divisione_dopo);
  return (
    <div className="panel panel-solido space-y-1 p-4 text-left" data-testid="ranked-esito">
      <p className="font-bold">
        {fmt(it.ranked.risultato, { a: e.mmr_prima, b: e.mmr_dopo, d: `${d >= 0 ? "+" : ""}${d}` })}
      </p>
      <p className="text-sm muted">
        {lega}
        {e.in_piazzamento ? ` · ${it.ranked.piazzamentoFatto}` : ""}
      </p>
      {e.promosso && (
        <p className="font-bold text-emerald-300">{fmt(it.ranked.promosso, { lega })}</p>
      )}
      {e.retrocesso && (
        <p className="font-bold text-rose-300">{fmt(it.ranked.retrocesso, { lega })}</p>
      )}
    </div>
  );
}

/** Classificata del Duello a basi col proprio mazzo (milestone 80). */
export default function RankedBasi() {
  const [inizio, setInizio] = useState<RankedStart | null>(null);

  if (inizio) {
    const a = inizio.avversario;
    return (
      <PartitaBasi
        key={inizio.partita.id}
        partita={inizio.partita}
        rivale={`${a.nome} · ${nomeLega(a.lega, a.divisione)}`}
        finale={({ turno }) => (
          <>
            {turno?.ranked && <EsitoRanked e={turno.ranked} />}
            <div className="flex flex-wrap justify-center gap-2">
              <button
                className="btn btn-primary"
                data-testid="ranked-altra"
                onClick={() => setInizio(null)}
              >
                {it.ranked.altra}
              </button>
              <Link href="/ranked" className="btn" data-testid="ranked-torna">
                {it.ranked.torna}
              </Link>
            </div>
            <SegnalaProblema codice={inizio.partita.codice ?? ""} />
          </>
        )}
      />
    );
  }

  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10">
      <span className="eyebrow">{it.ranked.titolo}</span>
      <h1 className="text-4xl">{it.ranked.sceltaTitolo}</h1>
      <p className="muted">{it.ranked.intro}</p>
      <SceltaMazzoBasi
        testoInizia={it.ranked.iniziaBasi}
        onInizia={async ({ profilo, indice, forme }) => {
          setInizio(
            await api<RankedStart>(`/api/ranked/${profilo.id}/start`, {
              method: "POST",
              body: JSON.stringify({ indice, forme }),
            }),
          );
        }}
      />
      <p className="text-sm">
        <Link href="/ranked" className="underline">
          {it.ranked.torna}
        </Link>
      </p>
    </main>
  );
}
