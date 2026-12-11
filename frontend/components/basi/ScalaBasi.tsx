"use client";

import { useEffect, useState } from "react";
import PremioPanel from "@/components/PremioPanel";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { BasiState, RunBasi, ScalaEsito } from "@/lib/basi";
import { usePartitaSalvata } from "@/lib/usePartitaSalvata";
import { fmt } from "./BasiBoard";
import PartitaBasi from "./PartitaBasi";
import SceltaMazzoBasi from "./SceltaMazzoBasi";
import { RegoleBasi } from "./BasiGame";

const S = it.scala;

/** Scelta di un potenziamento dopo un gradino vinto, oppure fine della corsa con il premio. */
function EsitoScala({
  e,
  busy,
  onScegli,
  onNuova,
}: {
  e: ScalaEsito;
  busy: boolean;
  onScegli: (i: number) => void;
  onNuova: () => void;
}) {
  return (
    <div className="panel panel-solido space-y-3 p-4 text-left" data-testid="scala-esito">
      <p className="text-center font-bold">
        {e.finita ? `${e.completata ? S.completata : S.fine} · ` : ""}
        {fmt(S.vinti, { n: e.vinti })}
      </p>
      {!e.finita && (
        <>
          <h3 className="eyebrow text-center">{S.sceglPot}</h3>
          <p className="text-center text-xs muted">{S.sceglPotTesto}</p>
          <div className="grid gap-2 sm:grid-cols-3">
            {e.offerte.map((o, i) => (
              <button
                key={o.tipo}
                className="btn btn-primary flex min-h-20 flex-col gap-1"
                disabled={busy}
                data-testid={`scala-offerta-${i}`}
                onClick={() => onScegli(i)}
              >
                <span className="text-lg">
                  +{o.quanto} {S.tipi[o.tipo]}
                </span>
                <span className="text-xs normal-case">{o.carta_nome}</span>
              </button>
            ))}
          </div>
        </>
      )}
      {e.finita && (
        <>
          {e.premio && <PremioPanel premio={e.premio} />}
          <button className="btn btn-primary w-full" data-testid="scala-nuova" onClick={onNuova}>
            {S.nuova}
          </button>
        </>
      )}
    </div>
  );
}

/** La Scala del Duello a basi col proprio mazzo (milestone 80). */
export default function ScalaBasi() {
  const [run, setRun] = useState<RunBasi | null>(null);
  const [partita, setPartita] = useState<BasiState | null>(null);
  const [busy, setBusy] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  // il gradino in corso resta nel browser: ricaricare la pagina non lo fa perdere (milestone 87)
  const salvata = usePartitaSalvata<{ run: RunBasi; partita: BasiState }>(
    "scala",
    (d) => d.partita,
    (d, p) => ({ ...d, partita: p }),
  );
  const { dati: ripresi, ripresa, setDati: salva } = salvata;
  useEffect(() => {
    if (!ripresi || !ripresa) return;
    setRun(ripresi.run);
    setPartita(ripresi.partita);
  }, [ripresi, ripresa]);

  const esegui = async (f: () => Promise<void>) => {
    setBusy(true);
    setErrore(null);
    try {
      await f();
    } catch (e) {
      setErrore(e instanceof Error ? e.message : it.duello.errore);
    } finally {
      setBusy(false);
    }
  };
  const combatti = () =>
    esegui(async () => {
      if (!run) return;
      const p = await api<BasiState>(`/api/scala-basi/${run.run_id}/gioca`, { method: "POST" });
      setPartita(p);
      salva({ run, partita: p });
    });
  const scegli = (i: number) =>
    esegui(async () => {
      if (!run) return;
      const r = await api<RunBasi>(`/api/scala-basi/${run.run_id}/scegli`, {
        method: "POST",
        body: JSON.stringify({ indice: i }),
      });
      setRun(r);
      setPartita(null);
      salva(null);
    });
  const nuova = () => {
    setRun(null);
    setPartita(null);
    salva(null);
  };

  if (salvata.carico)
    return (
      <main className="mx-auto max-w-3xl p-4 pt-10">
        <p className="muted">{it.basi.miei.carico}</p>
      </main>
    );

  if (run && partita)
    return (
      <PartitaBasi
        key={partita.id}
        partita={partita}
        rivale={partita.mazzo_cpu}
        salvata="scala"
        ripresa={ripresa}
        finale={({ turno }) =>
          turno?.scala ? (
            <EsitoScala e={turno.scala} busy={busy} onScegli={scegli} onNuova={nuova} />
          ) : (
            <button className="btn btn-primary" onClick={nuova}>
              {S.nuova}
            </button>
          )
        }
      />
    );

  if (run)
    return (
      <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10" data-testid="scala-hub">
        <span className="eyebrow">{S.titolo}</span>
        <h1 className="text-4xl" data-testid="scala-gradino">
          {fmt(S.gradino, { n: run.gradino, tot: run.max_gradini })}
          {run.boss && <span className="ml-3 text-[#ff5a45]">{S.boss}</span>}
        </h1>
        <div className="panel space-y-1 p-4">
          <p className="font-bold">{fmt(S.rivale, { nome: run.rivale })}</p>
          <p className="text-sm muted">
            {run.vita_rivale || run.attacco_rivale
              ? fmt(run.vita_rivale < 0 ? S.forzaRivaleMeno : S.forzaRivale, {
                  v: Math.abs(run.vita_rivale),
                }) + (run.attacco_rivale ? fmt(S.forzaBoss, { a: run.attacco_rivale }) : "")
              : S.senzaBonus}
          </p>
          <p className="text-sm">{fmt(S.vinti, { n: run.vinti })}</p>
        </div>
        <div className="panel space-y-2 p-4">
          <p className="font-bold">{fmt(S.tuoMazzo, { nome: run.nome_mazzo })}</p>
          <div className="grid grid-cols-7 gap-1.5" aria-hidden="true">
            {run.mazzo.map((c) => (
              <span
                key={c.id}
                title={c.nome}
                className={`aspect-square overflow-hidden rounded-full border-2 bg-[#140b07] ${
                  run.potenziate[c.id]
                    ? "border-[#ffd21f] shadow-[0_0_8px_#ffd21f]"
                    : "border-[#e2bd62]"
                }`}
              >
                {c.immagine_url && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={c.immagine_url}
                    alt=""
                    className="size-full object-cover object-[50%_18%]"
                  />
                )}
              </span>
            ))}
          </div>
          <p className="eyebrow pt-1">{S.potenziate}</p>
          {Object.keys(run.potenziate).length ? (
            <ul className="text-sm" data-testid="scala-potenziate">
              {run.mazzo
                .filter((c) => run.potenziate[c.id])
                .map((c) => (
                  <li key={c.id}>
                    <b>{c.nome}</b>: {run.potenziate[c.id]}
                  </li>
                ))}
            </ul>
          ) : (
            <p className="text-sm muted">{S.nessunPotenziamento}</p>
          )}
        </div>
        {errore && (
          <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
            {errore}
          </p>
        )}
        {run.offerte.length > 0 ? (
          <EsitoScala
            e={{
              gradino: run.gradino,
              vinto: true,
              finita: false,
              completata: false,
              vinti: run.vinti,
              offerte: run.offerte,
              premio: null,
            }}
            busy={busy}
            onScegli={scegli}
            onNuova={nuova}
          />
        ) : (
          <button
            className="btn btn-primary min-h-14 w-full text-xl"
            disabled={busy || run.finita}
            onClick={() => void combatti()}
            data-testid="scala-combatti"
          >
            {fmt(S.combatti, { n: run.gradino })}
          </button>
        )}
      </main>
    );

  return (
    <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10">
      <span className="eyebrow">{S.titolo}</span>
      <h1 className="text-4xl">{S.sceltaTitolo}</h1>
      <p className="muted">{S.descrizione}</p>
      <SceltaMazzoBasi
        testoInizia={S.inizia}
        onInizia={async ({ profilo, indice, forme }) => {
          setRun(
            await api<RunBasi>("/api/scala-basi/start", {
              method: "POST",
              body: JSON.stringify({ profile_id: profilo.id, indice, forme }),
            }),
          );
        }}
      />
      <RegoleBasi />
    </main>
  );
}
