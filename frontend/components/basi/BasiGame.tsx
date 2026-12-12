"use client";

import { useEffect, useState } from "react";
import { Interruttore } from "@/components/auction/SerieProva";
import { usePartitaSalvata } from "@/lib/usePartitaSalvata";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { BasiState } from "@/lib/basi";
import PartitaBasi from "./PartitaBasi";
import SceltaMazzoBasi from "./SceltaMazzoBasi";
import SegnalaProblema from "./SegnalaProblema";
import { RegoleNuove } from "./regole";

const B = it.basi;

const R = B.sceltaRegole;
// chiave nuova dalla milestone 94: tutti ripartono dalle regole del gioco
const CHIAVE_REGOLE = "basi-regole-94";

// milestone 98: la prova delle posizioni si accende a parte, e resta sul dispositivo
const CHIAVE_PROVA = "basi-prova-posizioni";

/** Le regole complete: quelle del gioco, oppure (`nuove` falso) le classiche. Con `posizioni`
 * prima vengono le differenze della prova. */
export function RegoleBasi({
  nuove = true,
  posizioni = false,
}: {
  nuove?: boolean;
  posizioni?: boolean;
}) {
  const righe = nuove ? B.regoleNuove : B.regole;
  return (
    <details className="panel p-4" data-testid="basi-regole" open={posizioni}>
      <summary className="cursor-pointer text-lg font-bold">{B.regoleBreve}</summary>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {(posizioni ? [...B.posizioni.regole, ...righe] : righe).map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </details>
  );
}

/** Duello a basi contro la CPU, con il proprio mazzo (milestone 78). */
export default function BasiGame() {
  const [livello, setLivello] = useState("normale");
  // le regole del gioco, o le classiche se si scelgono: la scelta resta sul dispositivo
  const [nuove, setNuove] = useState(true);
  useEffect(() => setNuove(localStorage.getItem(CHIAVE_REGOLE) !== "classiche"), []);
  const scegliRegole = (v: boolean) => {
    setNuove(v);
    localStorage.setItem(CHIAVE_REGOLE, v ? "nuove" : "classiche");
  };
  // la prova delle posizioni: le regole del gioco con attacco e difesa (solo qui, contro la CPU)
  const [prova, setProva] = useState(false);
  useEffect(() => setProva(localStorage.getItem(CHIAVE_PROVA) === "si"), []);
  const scegliProva = (v: boolean) => {
    setProva(v);
    localStorage.setItem(CHIAVE_PROVA, v ? "si" : "no");
  };
  const posizioni = nuove && prova;
  const {
    dati: partita,
    setDati: setPartita,
    ripresa,
    carico,
  } = usePartitaSalvata<BasiState>(
    "libera",
    (p) => p,
    (_, p) => p,
  );

  if (carico)
    return (
      <main className="mx-auto max-w-3xl p-4 pt-10">
        <p className="muted">{B.miei.carico}</p>
      </main>
    );
  if (partita)
    return (
      <PartitaBasi
        key={partita.id}
        partita={partita}
        rivale={partita.mazzo_cpu}
        salvata="libera"
        ripresa={ripresa}
        finale={() => (
          <>
            <button
              className="btn btn-primary"
              data-testid="basi-rigioca"
              onClick={() => setPartita(null)}
            >
              {B.rigioca}
            </button>
            <SegnalaProblema codice={partita.codice ?? ""} />
          </>
        )}
      />
    );

  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10">
      <h1 className="text-4xl">{B.titolo}</h1>
      <p className="muted">{B.sottotitolo}</p>
      <RegoleNuove.Provider value={nuove}>
        <SceltaMazzoBasi
          regole={posizioni ? "posizioni" : undefined}
          onInizia={async ({ profilo, indice, forme }) => {
            setPartita(
              await api<BasiState>("/api/basi/start", {
                method: "POST",
                body: JSON.stringify({
                  mazzo: "personale",
                  indice,
                  profile_id: profilo.id,
                  livello,
                  forme,
                  regole: posizioni ? "posizioni" : nuove ? "nuove" : "classiche",
                }),
              }),
            );
          }}
          extra={
            <>
              <Interruttore
                nome="regole-basi"
                titolo={R.titolo}
                spiega={R.spiega}
                si={R.nuove}
                no={R.classiche}
                stato={R.stato}
                attivo={nuove}
                isHost
                onCambia={scegliRegole}
              />
              {nuove && (
                <Interruttore
                  nome="prova-posizioni"
                  titolo={B.posizioni.scelta.titolo}
                  spiega={B.posizioni.scelta.spiega}
                  si={B.posizioni.scelta.si}
                  no={B.posizioni.scelta.no}
                  stato={B.posizioni.scelta.stato}
                  attivo={prova}
                  isHost
                  onCambia={scegliProva}
                />
              )}
              <label className="flex items-center gap-2 text-sm font-bold">
                {B.livello}
                <select
                  className="field"
                  value={livello}
                  onChange={(e) => setLivello(e.target.value)}
                >
                  {Object.entries(B.livelli).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
            </>
          }
        />
      </RegoleNuove.Provider>
      <RegoleBasi nuove={nuove} posizioni={posizioni} />
    </main>
  );
}
