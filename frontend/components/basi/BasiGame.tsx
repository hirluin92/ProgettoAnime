"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type {
  BasiState,
  EventoBasi,
  MazzoBasi,
  MieiBasi,
  PianoBasi,
  StatoBasi,
  TurnoBasiOut,
} from "@/lib/basi";
import { creaProfilo, useProfile } from "@/lib/profile";
import BasiBoard, { fmt } from "./BasiBoard";
import { RitrattiMazzo } from "./BasiCornice";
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

const M = B.miei;

/** Duello a basi contro la CPU, con il proprio mazzo (milestone 78). */
export default function BasiGame() {
  const { profile, loading } = useProfile();
  const [pronti, setPronti] = useState<MazzoBasi[]>([]);
  const [miei, setMiei] = useState<MieiBasi | null>(null);
  const [scelto, setScelto] = useState(0);
  const [nome, setNome] = useState("");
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
      .then(setPronti)
      .catch(() => setErrore(it.duello.errore));
  }, []);
  const caricaMiei = useCallback(() => {
    if (!profile) return;
    api<MieiBasi>(`/api/basi/miei/${profile.id}`)
      .then((m) => {
        setMiei(m);
        const primo = m.mazzi.findIndex((x) => !x.errori.length);
        setScelto((k) => (m.mazzi[k] && !m.mazzi[k].errori.length ? k : Math.max(0, primo)));
      })
      .catch((e) => setErrore(e instanceof Error ? e.message : it.duello.errore));
  }, [profile]);
  useEffect(caricaMiei, [caricaMiei]);

  const creaIlProfilo = async () => {
    setErrore(null);
    try {
      await creaProfilo(nome.trim());
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    }
  };

  const prendiRegalo = async (mazzo: string) => {
    if (!profile) return;
    setErrore(null);
    try {
      const m = await api<MieiBasi>(`/api/basi/miei/${profile.id}/regalo`, {
        method: "POST",
        body: JSON.stringify({ mazzo }),
      });
      setMiei(m);
      setScelto(m.mazzi.length - 1);
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    }
  };

  const inizia = async () => {
    if (!profile) return;
    setErrore(null);
    try {
      const g = await api<BasiState>("/api/basi/start", {
        method: "POST",
        body: JSON.stringify({
          mazzo: "personale",
          indice: scelto,
          profile_id: profile.id,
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

  const carteDi = (ids: string[]) => {
    const tutte = new Map(
      [...(miei?.carte ?? []), ...pronti.flatMap((m) => m.carte)].map((c) => [c.id, c]),
    );
    return ids.map((i) => tutte.get(i)).filter((c) => c !== undefined);
  };
  const mazzo = miei?.mazzi[scelto];
  const avviso = errore && (
    <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
      {errore}
    </p>
  );

  let corpo: React.ReactNode;
  if (loading || (profile && !miei)) {
    corpo = <p className="muted">{M.carico}</p>;
  } else if (!profile) {
    corpo = (
      <form
        className="panel space-y-3 p-4"
        onSubmit={(e) => {
          e.preventDefault();
          void creaIlProfilo();
        }}
      >
        <p className="text-xl font-black">{M.profiloTitolo}</p>
        <p className="text-sm muted">{M.profiloTesto}</p>
        <input
          className="field w-full"
          value={nome}
          maxLength={24}
          placeholder={M.profiloNome}
          aria-label={M.profiloNome}
          data-testid="basi-nome"
          onChange={(e) => setNome(e.target.value)}
        />
        {avviso}
        <button className="btn btn-primary" disabled={!nome.trim()} data-testid="basi-crea-profilo">
          {M.profiloCrea}
        </button>
      </form>
    );
  } else if (miei && !miei.mazzi.length && !miei.regalo) {
    corpo = (
      <section className="space-y-3" data-testid="basi-regalo">
        <h2 className="text-2xl">{M.regaloTitolo}</h2>
        <p className="text-sm muted">{M.regaloTesto}</p>
        {avviso}
        <div className="grid gap-3 sm:grid-cols-2">
          {pronti.map((m) => (
            <div key={m.id} className="panel flex flex-col gap-2 p-3">
              <div className="flex items-center justify-between gap-2">
                <b className="text-lg">{m.nome}</b>
                <RitrattiMazzo carte={m.carte} n={5} />
              </div>
              <p className="text-xs muted">
                {fmt(M.campioni, { nomi: (m.campioni ?? []).map((c) => c.nome).join(", ") })}
              </p>
              <p className="text-xs muted">{m.carte.map((c) => c.nome).join(", ")}</p>
              <button
                className="btn btn-primary mt-auto"
                data-testid={`basi-regalo-${m.id}`}
                onClick={() => void prendiRegalo(m.id)}
              >
                {M.regaloScegli}
              </button>
            </div>
          ))}
        </div>
      </section>
    );
  } else if (miei && !miei.mazzi.length) {
    corpo = (
      <div className="panel space-y-3 p-4">
        <p className="font-bold">{M.senzaMazzi}</p>
        <Link href="/duello/basi/mazzi" className="btn btn-primary" data-testid="basi-costruisci">
          {M.costruisci}
        </Link>
      </div>
    );
  } else {
    corpo = (
      <div className="panel space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="font-bold">{M.tuoiMazzi}</p>
          <Link
            href="/duello/basi/mazzi"
            className="text-sm font-bold underline"
            data-testid="basi-modifica-mazzi"
          >
            {M.modifica}
          </Link>
        </div>
        <div className="grid gap-2 sm:grid-cols-2">
          {miei?.mazzi.map((m, k) => (
            <label
              key={`${m.nome}-${k}`}
              className={`flex cursor-pointer flex-col gap-1.5 rounded-[8px] border-2 p-2.5 ${
                scelto === k ? "border-[#ffd21f] bg-[#ffd21f0f]" : "border-[var(--line-forte)]"
              } ${m.errori.length ? "opacity-60" : ""}`}
            >
              <span className="flex items-center gap-2">
                <input
                  type="radio"
                  name="mazzo"
                  checked={scelto === k}
                  disabled={!!m.errori.length}
                  onChange={() => {
                    setScelto(k);
                    setForme({});
                  }}
                  data-testid={`basi-mio-${k}`}
                />
                <b className="truncate">{m.nome}</b>
                <span className="ml-auto text-xs muted">{fmt(M.carte, { n: m.carte.length })}</span>
              </span>
              <RitrattiMazzo carte={carteDi(m.carte)} />
              {m.errori.length > 0 && (
                <span className="text-xs font-bold text-[#ff9a8a]">
                  {fmt(M.nonValido, { motivo: m.errori.join("; ") })}
                </span>
              )}
            </label>
          ))}
        </div>
        <SceltaForme
          campioni={mazzo?.campioni ?? []}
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
        {avviso}
        <button
          className="btn btn-primary text-lg"
          data-testid="basi-inizia"
          disabled={!mazzo || mazzo.errori.length > 0}
          onClick={inizia}
        >
          {B.inizia}
        </button>
      </div>
    );
  }

  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10">
      <h1 className="text-4xl">{B.titolo}</h1>
      <p className="muted">{B.sottotitolo}</p>
      {corpo}
      <RegoleBasi />
    </main>
  );
}
