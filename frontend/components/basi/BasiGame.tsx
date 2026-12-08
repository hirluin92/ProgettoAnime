"use client";

import { useEffect, useState } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type {
  BasiState,
  EventoBasi,
  MazzoBasi,
  PianoBasi,
  StatoBasi,
  TurnoBasiOut,
} from "@/lib/basi";
import { useProfile } from "@/lib/profile";
import BasiBoard, { fmt } from "./BasiBoard";
import SceltaForme from "./SceltaForme";
import SegnalaProblema from "./SegnalaProblema";

const B = it.basi;

export function RegoleBasi() {
  return (
    <details className="panel p-4" open>
      <summary className="cursor-pointer text-lg font-bold">{B.regoleTitolo}</summary>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {B.regole.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </details>
  );
}

/** Duello a basi contro la CPU (milestone 62, sperimentale). */
export default function BasiGame() {
  const { profile } = useProfile();
  const [mazzi, setMazzi] = useState<MazzoBasi[]>([]);
  const [personali, setPersonali] = useState<string[]>([]);
  const [scelta, setScelta] = useState("ciurma");
  const [livello, setLivello] = useState("normale");
  const [forme, setForme] = useState<Record<string, string>>({});
  const [partita, setPartita] = useState<{ id: string; rivale: string; codice: string } | null>(
    null,
  );
  const [stato, setStato] = useState<StatoBasi | null>(null);
  const [eventi, setEventi] = useState<EventoBasi[]>([]);
  const [vinto, setVinto] = useState<boolean | null>(null);
  const [occupato, setOccupato] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);

  useEffect(() => {
    api<MazzoBasi[]>("/api/basi/mazzi")
      .then(setMazzi)
      .catch(() => setErrore(it.duello.errore));
  }, []);
  useEffect(() => {
    if (!profile) return;
    api<{ mazzi: { nome: string; carte: string[] }[] }>(`/api/album/${profile.id}`)
      .then((a) => setPersonali(a.mazzi.map((m) => m.nome)))
      .catch(() => undefined);
  }, [profile]);

  const inizia = async () => {
    setErrore(null);
    const personale = scelta.startsWith("p:");
    try {
      const g = await api<BasiState>("/api/basi/start", {
        method: "POST",
        body: JSON.stringify({
          mazzo: personale ? "personale" : scelta,
          indice: personale ? Number(scelta.slice(2)) : 0,
          profile_id: profile?.id ?? null,
          livello,
          forme,
        }),
      });
      setPartita({ id: g.id, rivale: g.mazzo_cpu, codice: g.codice ?? "" });
      setStato(g.stato);
      setEventi([]);
      setVinto(null);
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    }
  };

  const conferma = async (piano: PianoBasi) => {
    if (!partita) return;
    setOccupato(true);
    try {
      const o = await api<TurnoBasiOut>(`/api/basi/${partita.id}/turno`, {
        method: "POST",
        body: JSON.stringify(piano),
      });
      setStato(o.stato);
      setEventi(o.eventi);
      setVinto(o.vinto);
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    } finally {
      setOccupato(false);
    }
  };

  if (partita && stato)
    return (
      <main className="mx-auto max-w-5xl space-y-3 p-3 pt-6 md:p-6">
        <p className="text-sm font-bold" data-testid="basi-rivale">
          {fmt(B.rivale, { mazzo: partita.rivale })}
        </p>
        {errore && (
          <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
            {errore}
          </p>
        )}
        {stato.finita && (
          <div className="panel space-y-3 p-5 text-center" data-testid="basi-esito">
            <p className="display text-4xl">
              {vinto === null ? B.esito.pareggio : vinto ? B.esito.vittoria : B.esito.sconfitta}
            </p>
            <button
              className="btn btn-primary"
              data-testid="basi-rigioca"
              onClick={() => setPartita(null)}
            >
              {B.rigioca}
            </button>
            <SegnalaProblema codice={partita.codice} />
          </div>
        )}
        <BasiBoard
          stato={stato}
          eventi={eventi}
          onConferma={conferma}
          occupato={occupato}
          codice={partita.codice}
        />
      </main>
    );

  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10">
      <h1 className="text-4xl">{B.titolo}</h1>
      <p className="muted">{B.sottotitolo}</p>
      <RegoleBasi />
      <div className="panel space-y-3 p-4">
        <p className="font-bold">{B.scegliMazzo}</p>
        <div className="grid gap-2 sm:grid-cols-2">
          {mazzi.map((m) => (
            <label
              key={m.id}
              className={`cursor-pointer border-2 p-2 ${scelta === m.id ? "border-[#ffd21f]" : "border-[var(--line-forte)]"}`}
            >
              <input
                type="radio"
                name="mazzo"
                className="mr-2"
                checked={scelta === m.id}
                onChange={() => setScelta(m.id)}
                data-testid={`basi-mazzo-${m.id}`}
              />
              <b>{m.nome}</b>
              <span className="block text-xs muted">{m.carte.map((c) => c.nome).join(", ")}</span>
            </label>
          ))}
          {personali.map((nome, k) => (
            <label key={nome} className="cursor-pointer border-2 border-[var(--line-forte)] p-2">
              <input
                type="radio"
                name="mazzo"
                className="mr-2"
                checked={scelta === `p:${k}`}
                onChange={() => setScelta(`p:${k}`)}
              />
              {fmt(B.mazzoPersonale, { nome })}
            </label>
          ))}
        </div>
        <SceltaForme
          campioni={mazzi.find((m) => m.id === scelta)?.campioni ?? []}
          scelte={forme}
          onScegli={(c, f) => setForme((x) => ({ ...x, [c]: f }))}
        />
        <label className="flex items-center gap-2 text-sm font-bold">
          {B.livello}
          <select className="field" value={livello} onChange={(e) => setLivello(e.target.value)}>
            {Object.entries(B.livelli).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        {errore && (
          <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
            {errore}
          </p>
        )}
        <button
          className="btn btn-primary text-lg"
          data-testid="basi-inizia"
          disabled={!mazzi.length}
          onClick={inizia}
        >
          {B.inizia}
        </button>
      </div>
    </main>
  );
}
