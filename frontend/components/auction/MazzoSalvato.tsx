"use client";

import { useState } from "react";
import DuelloCard from "@/components/duello/DuelloCard";
import it from "@/i18n/it.json";
import type { AdattamentoProva, AlbumOut } from "@/lib/album";
import { api } from "@/lib/api";
import { getProfileId } from "@/lib/profile";

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

/**
 * Duello sperimentale, in lobby: scegli un tuo mazzo salvato, guarda come entra nel formato
 * (una versione per famiglia, le carte tolte e quelle aggiunte) e conferma. L'album non cambia.
 */
export default function MazzoSalvato({
  inUso,
  tolte,
  aggiunte,
  onUsa,
}: {
  inUso: string | null; // nome del mazzo salvato già in uso
  tolte: string[];
  aggiunte: string[];
  onUsa: (profileId: string, indice: number | null, tieni: string | null) => void;
}) {
  const [mazzi, setMazzi] = useState<string[] | null>(null);
  const [indice, setIndice] = useState<number | null>(null);
  const [anteprima, setAnteprima] = useState<AdattamentoProva | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const pid = getProfileId();

  if (inUso)
    return (
      <div className="space-y-1 text-sm" data-testid="mazzo-salvato-in-uso">
        <p className="font-bold">{fmt(it.prova.salvato.inUso, { nome: inUso })}</p>
        {tolte.length > 0 && (
          <p className="muted">{fmt(it.prova.salvato.tolte, { nomi: tolte.join(", ") })}</p>
        )}
        {aggiunte.length > 0 && (
          <p className="muted">{fmt(it.prova.salvato.aggiunte, { nomi: aggiunte.join(", ") })}</p>
        )}
        <button
          className="btn min-h-11 px-3 text-sm"
          onClick={() => pid && onUsa(pid, null, null)}
          data-testid="torna-pronto"
        >
          {it.prova.salvato.torna}
        </button>
      </div>
    );

  const apri = async () => {
    setErrore(null);
    if (!pid) return setErrore(it.prova.salvato.senzaProfilo);
    try {
      const a = await api<AlbumOut>(`/api/album/${pid}`);
      setMazzi(a.mazzi.map((m) => m.nome));
    } catch (e) {
      setErrore(String(e));
    }
  };

  const vedi = async (i: number, tieni: string | null = null) => {
    if (!pid) return;
    setErrore(null);
    setIndice(i);
    try {
      const q = tieni ? `?tieni=${encodeURIComponent(tieni)}` : "";
      setAnteprima(await api<AdattamentoProva>(`/api/album/${pid}/mazzi/${i}/prova${q}`));
    } catch (e) {
      setAnteprima(null);
      setErrore(
        fmt(it.prova.salvato.errore, { motivo: e instanceof Error ? e.message : String(e) }),
      );
    }
  };

  if (mazzi === null)
    return (
      <div className="space-y-1">
        <button className="btn min-h-11 px-3 text-sm" onClick={apri} data-testid="usa-salvato">
          {it.prova.salvato.usa}
        </button>
        {errore && <p className="text-sm text-amber-200">{errore}</p>}
      </div>
    );

  return (
    <div className="space-y-2 rounded border border-white/15 p-3" data-testid="mazzi-salvati">
      {mazzi.length === 0 ? (
        <p className="text-sm muted">{it.prova.salvato.nessuno}</p>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-bold">{it.prova.salvato.scegli}</span>
          {mazzi.map((nome, i) => (
            <button
              key={i}
              className={`btn min-h-11 px-3 text-sm ${i === indice ? "btn-primary" : ""}`}
              onClick={() => vedi(i)}
              data-testid={`salvato-${i}`}
            >
              {nome}
            </button>
          ))}
        </div>
      )}
      {errore && <p className="text-sm text-amber-200">{errore}</p>}
      {anteprima && indice !== null && (
        <div className="space-y-2" data-testid="anteprima-salvato">
          {anteprima.conflitti.length > 0 && (
            <div className="space-y-1 text-sm">
              <p>{it.prova.salvato.conflitto}</p>
              <div className="flex flex-wrap gap-2">
                {anteprima.versioni.map((v) => (
                  <button
                    key={v}
                    className={`btn min-h-11 px-3 text-sm ${v === anteprima.tenuta ? "btn-primary" : ""}`}
                    aria-pressed={v === anteprima.tenuta}
                    onClick={() => vedi(indice, v)}
                    data-testid={`tieni-${v}`}
                  >
                    {it.prova.salvato.tieni} {anteprima.nomi[v] ?? v}
                  </button>
                ))}
              </div>
              <p className="muted">
                {fmt(it.prova.salvato.tolte, {
                  nomi: anteprima.tolte.map((x) => anteprima.nomi[x] ?? x).join(", "),
                })}{" "}
                ·{" "}
                {fmt(it.prova.salvato.aggiunte, {
                  nomi: anteprima.aggiunte.map((x) => anteprima.nomi[x] ?? x).join(", "),
                })}
              </p>
              <p className="muted">{it.prova.salvato.originale}</p>
            </div>
          )}
          <ul className="grid grid-cols-4 gap-2">
            {anteprima.carte.map((c) => (
              <li key={c.id}>
                <DuelloCard carta={c} mano conScheda />
              </li>
            ))}
          </ul>
          <div className="flex gap-2">
            <button
              className="btn btn-primary min-h-11 px-3 text-sm"
              onClick={() => pid && onUsa(pid, indice, anteprima.tenuta)}
              data-testid="conferma-salvato"
            >
              {it.prova.salvato.conferma}
            </button>
            <button
              className="btn min-h-11 px-3 text-sm"
              onClick={() => {
                setMazzi(null);
                setAnteprima(null);
                setIndice(null);
              }}
            >
              {it.prova.salvato.annulla}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
