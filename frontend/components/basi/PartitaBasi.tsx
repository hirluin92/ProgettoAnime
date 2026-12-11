"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type {
  AnteprimaBasi,
  BasiState,
  EventoBasi,
  PianoBasi,
  StatoBasi,
  TurnoBasiOut,
} from "@/lib/basi";
import { scordaPartita } from "@/lib/usePartitaSalvata";
import { EtichettaPosizioni, EtichettaRegoleClassiche, RegoleNuove } from "./regole";
import BasiBoard, { fmt } from "./BasiBoard";

const B = it.basi;

interface Props {
  partita: BasiState;
  /** nome del rivale (mazzo della CPU o giocatore della Classificata) */
  rivale: string;
  /** cosa mostrare a partita finita (esito, premi, pulsanti) */
  finale: (fine: { vinto: boolean | null; turno: TurnoBasiOut | null }) => ReactNode;
  /** il modo con cui la partita è salvata nel browser: a partita finita si dimentica */
  salvata?: string;
  /** la partita è stata ripresa dopo una ricarica: lo si dice sulla plancia */
  ripresa?: boolean;
}

/** Una partita del Duello a basi contro la CPU: plancia, turni e riquadro finale. */
export default function PartitaBasi({ partita, rivale, finale, salvata, ripresa }: Props) {
  const [stato, setStato] = useState<StatoBasi>(partita.stato);
  const [eventi, setEventi] = useState<EventoBasi[]>([]);
  const [ultimo, setUltimo] = useState<TurnoBasiOut | null>(null);
  const [occupato, setOccupato] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  const [nota, setNota] = useState<string | null>(ripresa ? B.ui.errori.ripresa : null);
  useEffect(() => {
    if (!nota) return;
    const t = setTimeout(() => setNota(null), 6000);
    return () => clearTimeout(t);
  }, [nota]);

  const conferma = async (piano: PianoBasi) => {
    setOccupato(true);
    setErrore(null);
    try {
      const o = await api<TurnoBasiOut>(`/api/basi/${partita.id}/turno`, {
        method: "POST",
        body: JSON.stringify(piano),
      });
      setStato(o.stato);
      setEventi(o.eventi);
      setUltimo(o);
      if (o.finita && salvata) scordaPartita(salvata);
      // a partita finita possono essere arrivati premi: il saldo in alto si aggiorna
      if (o.finita) window.dispatchEvent(new Event("profile-change"));
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    } finally {
      setOccupato(false);
    }
  };
  // l'anteprima è un aiuto: se la richiesta fallisce la plancia resta senza numeri previsti
  const anteprima = useCallback(
    (piano: PianoBasi) =>
      api<AnteprimaBasi>(`/api/basi/${partita.id}/anteprima`, {
        method: "POST",
        body: JSON.stringify(piano),
      }).catch(() => null),
    [partita.id],
  );

  const nuove = stato.regole === "nuove";
  return (
    <main className="mx-auto max-w-5xl space-y-3 p-3 pt-6 md:p-6">
      <p className="text-sm font-bold" data-testid="basi-rivale">
        {fmt(B.rivale, { mazzo: rivale })}
        {!nuove && <EtichettaRegoleClassiche />}
        {stato.posizioni && <EtichettaPosizioni />}
      </p>
      {stato.finita && (
        <div className="panel space-y-3 p-5 text-center" data-testid="basi-esito">
          <p className="display text-4xl">
            {stato.vincitore === null
              ? B.esito.pareggio
              : stato.vincitore === 0
                ? B.esito.vittoria
                : B.esito.sconfitta}
          </p>
          {finale({ vinto: ultimo?.vinto ?? null, turno: ultimo })}
        </div>
      )}
      <RegoleNuove.Provider value={nuove}>
        <BasiBoard
          stato={stato}
          eventi={eventi}
          onConferma={conferma}
          occupato={occupato}
          codice={partita.codice ?? ""}
          anteprima={anteprima}
          errore={errore}
          nota={nota}
        />
      </RegoleNuove.Provider>
    </main>
  );
}
