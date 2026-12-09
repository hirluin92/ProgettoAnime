"use client";

import { useState, type ReactNode } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { BasiState, EventoBasi, PianoBasi, StatoBasi, TurnoBasiOut } from "@/lib/basi";
import BasiBoard, { fmt } from "./BasiBoard";

const B = it.basi;

interface Props {
  partita: BasiState;
  /** nome del rivale (mazzo della CPU o giocatore della Classificata) */
  rivale: string;
  /** cosa mostrare a partita finita (esito, premi, pulsanti) */
  finale: (fine: { vinto: boolean | null; turno: TurnoBasiOut | null }) => ReactNode;
}

/** Una partita del Duello a basi contro la CPU: plancia, turni e riquadro finale. */
export default function PartitaBasi({ partita, rivale, finale }: Props) {
  const [stato, setStato] = useState<StatoBasi>(partita.stato);
  const [eventi, setEventi] = useState<EventoBasi[]>([]);
  const [ultimo, setUltimo] = useState<TurnoBasiOut | null>(null);
  const [occupato, setOccupato] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);

  const conferma = async (piano: PianoBasi) => {
    setOccupato(true);
    try {
      const o = await api<TurnoBasiOut>(`/api/basi/${partita.id}/turno`, {
        method: "POST",
        body: JSON.stringify(piano),
      });
      setStato(o.stato);
      setEventi(o.eventi);
      setUltimo(o);
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    } finally {
      setOccupato(false);
    }
  };

  return (
    <main className="mx-auto max-w-5xl space-y-3 p-3 pt-6 md:p-6">
      <p className="text-sm font-bold" data-testid="basi-rivale">
        {fmt(B.rivale, { mazzo: rivale })}
      </p>
      {errore && (
        <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
          {errore}
        </p>
      )}
      {stato.finita && (
        <div className="panel space-y-3 p-5 text-center" data-testid="basi-esito">
          <p className="display text-4xl">
            {ultimo?.vinto === null || !ultimo
              ? B.esito.pareggio
              : ultimo.vinto
                ? B.esito.vittoria
                : B.esito.sconfitta}
          </p>
          {finale({ vinto: ultimo?.vinto ?? null, turno: ultimo })}
        </div>
      )}
      <BasiBoard
        stato={stato}
        eventi={eventi}
        onConferma={conferma}
        occupato={occupato}
        codice={partita.codice ?? ""}
      />
    </main>
  );
}
