"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { CartaBasi, MieiBasi } from "@/lib/basi";
import { useProfile } from "@/lib/profile";
import { fmt } from "./BasiBoard";
import { CartaMano } from "./BasiCornice";

const E = it.basi.editor;
const RUOLI = it.basi.ui.ruoli as Record<string, string>;

type Bozza = { nome: string; carte: string[] };

/** Editor dei mazzi del Duello a basi (milestone 78): 14 carte diverse fra quelle possedute. */
export default function MazziBasiEditor() {
  const { profile, loading } = useProfile();
  const [miei, setMiei] = useState<MieiBasi | null>(null);
  const [bozze, setBozze] = useState<Bozza[]>([]);
  const [attivo, setAttivo] = useState(0);
  const [ruolo, setRuolo] = useState<string | null>(null);
  const [sporco, setSporco] = useState(false);
  const [messaggio, setMessaggio] = useState<{ ok: boolean; testo: string } | null>(null);

  useEffect(() => {
    if (!profile) return;
    api<MieiBasi>(`/api/basi/miei/${profile.id}`)
      .then((m) => {
        setMiei(m);
        setBozze(m.mazzi.map((x) => ({ nome: x.nome, carte: x.carte })));
      })
      .catch((e) => setMessaggio({ ok: false, testo: (e as Error).message }));
  }, [profile]);

  const perId = useMemo(() => new Map((miei?.carte ?? []).map((c) => [c.id, c])), [miei]);
  const max = miei?.mazzo ?? 14;
  const bozza = bozze[attivo];
  const nelMazzo = new Set(bozza?.carte ?? []);
  const ruoli = [...new Set((miei?.carte ?? []).map((c) => c.ruolo))];
  const visibili = (miei?.carte ?? []).filter((c) => !ruolo || c.ruolo === ruolo);

  const cambia = (f: (b: Bozza) => Bozza) => {
    setBozze((bs) => bs.map((b, k) => (k === attivo ? f(b) : b)));
    setSporco(true);
    setMessaggio(null);
  };
  const tocca = (c: CartaBasi) => {
    if (!bozza) return;
    if (nelMazzo.has(c.id)) cambia((b) => ({ ...b, carte: b.carte.filter((i) => i !== c.id) }));
    else if (bozza.carte.length >= max) setMessaggio({ ok: false, testo: fmt(E.pieno, { max }) });
    else cambia((b) => ({ ...b, carte: [...b.carte, c.id] }));
  };
  const nuovo = () => {
    setBozze((bs) => [...bs, { nome: fmt(E.nomeNuovo, { n: bs.length + 1 }), carte: [] }]);
    setAttivo(bozze.length);
    setSporco(true);
  };
  const elimina = () => {
    setBozze((bs) => bs.filter((_, k) => k !== attivo));
    setAttivo(0);
    setSporco(true);
  };
  const salva = async () => {
    if (!profile) return;
    try {
      const m = await api<MieiBasi>(`/api/basi/miei/${profile.id}`, {
        method: "PUT",
        body: JSON.stringify({ mazzi: bozze }),
      });
      setMiei(m);
      setSporco(false);
      setMessaggio({ ok: true, testo: E.salvato });
    } catch (e) {
      setMessaggio({ ok: false, testo: (e as Error).message });
    }
  };

  if (loading || (profile && !miei && !messaggio))
    return <main className="mx-auto max-w-5xl p-4 pt-10 muted">{it.basi.miei.carico}</main>;
  if (!profile)
    return (
      <main className="mx-auto max-w-3xl space-y-4 p-4 pt-10">
        <h1 className="text-4xl">{E.titolo}</h1>
        <p>{E.senzaProfilo}</p>
        <Link href="/duello/basi" className="btn btn-primary">
          {E.vaiGioca}
        </Link>
      </main>
    );

  // curva dei costi del mazzo: quante carte per ogni costo (6 = 6 o più)
  const curva = [1, 2, 3, 4, 5, 6].map(
    (v) =>
      (bozza?.carte ?? [])
        .map((i) => perId.get(i)?.costo ?? 0)
        .filter((c) => (v === 6 ? c >= 6 : c === v)).length,
  );
  const alto = Math.max(1, ...curva);

  return (
    <main className="mx-auto max-w-5xl space-y-4 p-3 pt-8 md:p-6" data-testid="basi-editor">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-4xl">{E.titolo}</h1>
          <p className="text-sm muted">{E.sottotitolo}</p>
        </div>
        <Link href="/duello/basi" className="text-sm font-bold underline">
          {E.vaiGioca}
        </Link>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {bozze.map((b, k) => (
          <button
            key={k}
            type="button"
            className={`rounded-full border-2 px-3 py-1 text-sm font-bold ${
              k === attivo ? "border-[#ffd21f] bg-[#ffd21f1a]" : "border-[var(--line-forte)]"
            }`}
            data-testid={`editor-mazzo-${k}`}
            onClick={() => setAttivo(k)}
          >
            {b.nome || "—"} · {b.carte.length}/{max}
          </button>
        ))}
        {bozze.length < (miei?.max_mazzi ?? 5) && (
          <button
            type="button"
            className="rounded-full border-2 border-dashed border-[var(--line-forte)] px-3 py-1 text-sm font-bold"
            data-testid="editor-nuovo"
            onClick={nuovo}
          >
            + {E.nuovo}
          </button>
        )}
      </div>

      {bozza && (
        <section className="panel space-y-3 p-3 md:p-4">
          <div className="flex flex-wrap items-center gap-3">
            <input
              className="field min-w-0 flex-1"
              value={bozza.nome}
              maxLength={24}
              aria-label={E.nome}
              data-testid="editor-nome"
              onChange={(e) => cambia((b) => ({ ...b, nome: e.target.value }))}
            />
            <span
              className={`num text-lg ${bozza.carte.length === max ? "text-[#7effd0]" : "text-[#ffd21f]"}`}
              data-testid="editor-conteggio"
            >
              {fmt(E.conteggio, { n: bozza.carte.length, max })}
            </span>
          </div>
          <div className="flex items-end gap-3">
            <div className="flex h-12 items-end gap-1" aria-label={E.curva} role="img">
              {curva.map((n, k) => (
                <span key={k} className="flex w-5 flex-col items-center gap-0.5">
                  <span
                    className="w-full rounded-t-[2px] bg-[#ffd21f]"
                    style={{ height: `${(n / alto) * 2}rem`, opacity: n ? 1 : 0.15 }}
                  />
                  <span className="text-[0.6rem] font-bold muted">{k === 5 ? "6+" : k + 1}</span>
                </span>
              ))}
            </div>
            <span className="text-xs muted">{E.curva}</span>
          </div>
          <div className="grid grid-cols-5 gap-x-2 gap-y-4 pl-2 pt-2 sm:grid-cols-7 md:grid-cols-[repeat(14,minmax(0,1fr))]">
            {Array.from({ length: max }, (_, k) => {
              const c = perId.get(bozza.carte[k] ?? "");
              return c ? (
                <CartaMano
                  key={c.id}
                  carta={c}
                  scelta={false}
                  spenta={false}
                  testId={`editor-slot-${k}`}
                  ariaLabel={`${c.nome}: ${E.nelMazzo}`}
                  onClick={() => tocca(c)}
                />
              ) : (
                <span
                  key={`vuoto-${k}`}
                  className="aspect-[7/10] rounded-[7px] border-2 border-dashed border-white/15"
                />
              );
            })}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              className="btn btn-primary"
              disabled={!sporco}
              data-testid="editor-salva"
              onClick={() => void salva()}
            >
              {E.salva}
            </button>
            {!sporco && bozza.carte.length === max && (
              <Link href="/duello/basi" className="btn" data-testid="editor-gioca">
                {E.gioca}
              </Link>
            )}
            <button
              type="button"
              className="ml-auto text-sm font-bold text-[#ff9a8a] underline"
              data-testid="editor-elimina"
              onClick={elimina}
            >
              {E.elimina}
            </button>
          </div>
          {messaggio && (
            <p
              role={messaggio.ok ? "status" : "alert"}
              className={`text-sm font-bold ${messaggio.ok ? "text-[#7effd0]" : "text-[#ff9a8a]"}`}
              data-testid="editor-messaggio"
            >
              {messaggio.testo}
            </p>
          )}
        </section>
      )}

      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <h2 className="mr-2 text-xl">{fmt(E.collezione, { n: miei?.carte.length ?? 0 })}</h2>
          {[null, ...ruoli].map((r) => (
            <button
              key={r ?? "tutti"}
              type="button"
              className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${
                ruolo === r ? "border-[#ffd21f] text-[#ffd21f]" : "border-[var(--line-forte)]"
              }`}
              onClick={() => setRuolo(r)}
            >
              {r ? (RUOLI[r] ?? r) : E.tutti}
            </button>
          ))}
          <Link href="/negozio" className="ml-auto text-xs font-bold underline muted">
            {E.pacchetti}
          </Link>
        </div>
        <div className="grid grid-cols-4 gap-x-3 gap-y-5 pl-2 pt-2 sm:grid-cols-6 md:grid-cols-8">
          {visibili.map((c) => (
            <div key={c.id} className="space-y-1">
              <CartaMano
                carta={c}
                scelta={nelMazzo.has(c.id)}
                spenta={false}
                testId={`editor-carta-${c.id}`}
                ariaLabel={`${c.nome}, ${RUOLI[c.ruolo] ?? c.ruolo}${nelMazzo.has(c.id) ? `: ${E.nelMazzo}` : ""}`}
                onClick={() => tocca(c)}
              />
              <p className="truncate text-center text-[0.6rem] font-bold uppercase muted">
                {RUOLI[c.ruolo] ?? c.ruolo}
              </p>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
