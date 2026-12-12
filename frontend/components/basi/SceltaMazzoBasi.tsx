"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { MazzoBasi, MieiBasi } from "@/lib/basi";
import ProfiloNonCaricato from "@/components/ProfiloNonCaricato";
import { creaProfilo, useProfile, type ProfileView } from "@/lib/profile";
import { fmt } from "./BasiBoard";
import { RitrattiMazzo } from "./BasiCornice";
import SceltaForme from "./SceltaForme";

const B = it.basi;
const M = B.miei;

interface Props {
  /** avvia la partita (o la corsa) con il mazzo scelto; un errore si mostra sotto il pulsante */
  onInizia: (p: {
    profilo: ProfileView;
    indice: number;
    forme: Record<string, string>;
  }) => Promise<void>;
  testoInizia?: string;
  /** contenuto in più prima del pulsante (es. il livello della CPU) */
  extra?: ReactNode;
  /** le regole con cui si giocherà, se non sono quelle del gioco: i mazzi si vedono con quelle */
  regole?: string;
}

const RANGHI = ["campione", "forte", "media", "scarsa"] as const;

/** «2 campioni · 2 forti · 5 medie · 5 scarse»: quante carte di ogni rango ha il mazzo. */
export function ricettaRanghi(carte: { rango?: string }[]): string {
  const P = B.posizioni.ranghi.plurali as Record<string, string>;
  return RANGHI.map((r) => [carte.filter((c) => c.rango === r).length, P[r]] as const)
    .filter(([n]) => n > 0)
    .map(([n, nome]) => `${n} ${nome}`)
    .join(" · ");
}

/** Profilo, mazzo in regalo e scelta del mazzo a basi e delle forme (milestone 78, riusata dalla 80). */
export default function SceltaMazzoBasi({ onInizia, testoInizia, extra, regole }: Props) {
  const q = regole ? `?regole=${encodeURIComponent(regole)}` : "";
  const { profile, loading, errore: profiloIgnoto, reload } = useProfile();
  const [pronti, setPronti] = useState<MazzoBasi[]>([]);
  const [miei, setMiei] = useState<MieiBasi | null>(null);
  const [scelto, setScelto] = useState(0);
  const [nome, setNome] = useState("");
  const [forme, setForme] = useState<Record<string, string>>({});
  const [occupato, setOccupato] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);

  const caricaPronti = useCallback(() => {
    api<MazzoBasi[]>(`/api/basi/mazzi${q}`)
      .then(setPronti)
      .catch((e) => setErrore(e instanceof Error ? e.message : it.duello.errore));
  }, [q]);
  useEffect(caricaPronti, [caricaPronti]);
  const caricaMiei = useCallback(() => {
    if (!profile) return;
    api<MieiBasi>(`/api/basi/miei/${profile.id}${q}`)
      .then((m) => {
        setMiei(m);
        const primo = m.mazzi.findIndex((x) => !x.errori.length);
        setScelto((k) => (m.mazzi[k] && !m.mazzi[k].errori.length ? k : Math.max(0, primo)));
      })
      .catch((e) => setErrore(e instanceof Error ? e.message : it.duello.errore));
  }, [profile, q]);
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
      if (q) caricaMiei(); // con altre regole i mazzi si vedono con quelle
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    }
  };

  const inizia = async () => {
    if (!profile) return;
    setErrore(null);
    setOccupato(true);
    try {
      await onInizia({ profilo: profile, indice: scelto, forme });
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    } finally {
      setOccupato(false);
    }
  };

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
  if (profile && !miei && errore) {
    // il server non ha risposto: non si resta su «Carico…» per sempre
    corpo = (
      <div className="panel space-y-3 p-4" data-testid="basi-carico-errore">
        <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
          {B.ui.errori.carico}
        </p>
        <button
          className="btn"
          data-testid="basi-riprova"
          onClick={() => {
            setErrore(null);
            caricaPronti();
            caricaMiei();
          }}
        >
          {B.ui.errori.riprova}
        </button>
      </div>
    );
  } else if (loading || (profile && !miei)) {
    corpo = <p className="muted">{M.carico}</p>;
  } else if (!profile && profiloIgnoto) {
    corpo = <ProfiloNonCaricato onRiprova={() => void reload()} />;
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
              {regole === "posizioni" && (
                <span className="text-xs muted" data-testid={`basi-mio-ranghi-${k}`}>
                  {ricettaRanghi(carteDi(m.carte))}
                  {m.a_ranghi ? `. ${B.posizioni.ranghi.mazzoPronto}` : ""}
                </span>
              )}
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
        {extra}
        {avviso}
        <button
          className="btn btn-primary text-lg"
          data-testid="basi-inizia"
          disabled={!mazzo || mazzo.errori.length > 0 || occupato}
          onClick={() => void inizia()}
        >
          {testoInizia ?? B.inizia}
        </button>
      </div>
    );
  }

  return <>{corpo}</>;
}
