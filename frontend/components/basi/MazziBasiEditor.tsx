"use client";

import Link from "next/link";
import { type ReactNode, useEffect, useMemo, useState } from "react";
import it from "@/i18n/it.json";
import { paletteFor } from "@/lib/animePalette";
import { api } from "@/lib/api";
import type { CartaBasi, FormaBasi, MazzoBasi, MieiBasi } from "@/lib/basi";
import {
  fasciaCosto,
  type Filtri,
  filtraCarte,
  nomeAnime,
  type Ordine,
  ORDINI,
  SENZA_FILTRI,
} from "@/lib/filtriMazzo";
import { useProfile } from "@/lib/profile";
import { fmt } from "./BasiBoard";
import { CartaMano } from "./BasiCornice";
import { SchedaCarta } from "./BasiHud";

const E = it.basi.editor;
const RUOLI = it.basi.ui.ruoli as Record<string, string>;
type Bozza = { nome: string; carte: string[] };

function Pillola({
  attiva,
  onClick,
  testId,
  children,
}: {
  attiva: boolean;
  onClick: () => void;
  testId?: string;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-bold ${
        attiva ? "border-[#ffd21f] bg-[#ffd21f1a] text-[#ffd21f]" : "border-[var(--line-forte)]"
      }`}
      aria-pressed={attiva}
      data-testid={testId}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

function RigaFiltro({ titolo, children }: { titolo: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-14 shrink-0 text-[0.65rem] font-black uppercase muted">{titolo}</span>
      <div className="-my-1 flex gap-1.5 overflow-x-auto py-1 md:flex-wrap">{children}</div>
    </div>
  );
}

/** Editor dei mazzi del Duello a basi (milestone 78, rifatto nella 85): 14 carte diverse fra
 * quelle possedute, con filtri per anime, costo, ruolo e nome e la scheda di ogni carta. */
export default function MazziBasiEditor() {
  const { profile, loading } = useProfile();
  const [miei, setMiei] = useState<MieiBasi | null>(null);
  const [forme, setForme] = useState<Map<string, FormaBasi[]>>(new Map());
  const [bozze, setBozze] = useState<Bozza[]>([]);
  const [attivo, setAttivo] = useState(0);
  const [filtri, setFiltri] = useState<Filtri>(SENZA_FILTRI);
  const [ordine, setOrdine] = useState<Ordine>("costo");
  const [dettaglio, setDettaglio] = useState<CartaBasi | null>(null);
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

  // le forme dei campioni: dai mazzi pronti e dai mazzi già salvati
  useEffect(() => {
    api<MazzoBasi[]>("/api/basi/mazzi")
      .then((ms) =>
        setForme((prima) => {
          const m = new Map(prima);
          for (const c of ms.flatMap((x) => x.campioni ?? [])) m.set(c.id, c.forme);
          return m;
        }),
      )
      .catch(() => undefined);
  }, []);
  useEffect(() => {
    if (!miei) return;
    setForme((prima) => {
      const m = new Map(prima);
      for (const c of miei.mazzi.flatMap((x) => x.campioni)) m.set(c.id, c.forme);
      return m;
    });
  }, [miei]);

  // Esc chiude la scheda
  useEffect(() => {
    if (!dettaglio) return;
    const via = (e: KeyboardEvent) => e.key === "Escape" && setDettaglio(null);
    window.addEventListener("keydown", via);
    return () => window.removeEventListener("keydown", via);
  }, [dettaglio]);

  const carte = useMemo(() => miei?.carte ?? [], [miei]);
  const perId = useMemo(() => new Map(carte.map((c) => [c.id, c])), [carte]);
  const max = miei?.mazzo ?? 14;
  const bozza = bozze[attivo];
  const nelMazzo = new Set(bozza?.carte ?? []);

  const conta = (chiave: (c: CartaBasi) => string | number) => {
    const m = new Map<string | number, number>();
    for (const c of carte) m.set(chiave(c), (m.get(chiave(c)) ?? 0) + 1);
    return m;
  };
  const perAnime = [...conta((c) => c.anime)].sort(
    (a, b) => b[1] - a[1] || nomeAnime(String(a[0])).localeCompare(nomeAnime(String(b[0])), "it"),
  );
  const perCosto = conta((c) => fasciaCosto(c.costo));
  const ruoli = [...new Set(carte.map((c) => c.ruolo))];
  const visibili = filtraCarte(carte, filtri, ordine);
  const filtrato =
    filtri.anime !== null || filtri.costo !== null || filtri.ruolo !== null || !!filtri.cerca;
  const alterna = <K extends keyof Filtri>(k: K, v: Filtri[K]) =>
    setFiltri((f) => ({ ...f, [k]: f[k] === v ? SENZA_FILTRI[k] : v }));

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

  const nelMazzoCarte = (bozza?.carte ?? []).flatMap((i) => perId.get(i) ?? []);
  // curva dei costi del mazzo: quante carte per ogni costo (6 = 6 o più)
  const curva = [1, 2, 3, 4, 5, 6].map(
    (v) => nelMazzoCarte.filter((c) => fasciaCosto(c.costo) === v).length,
  );
  const alto = Math.max(1, ...curva);
  const animeMazzo = [...new Set(nelMazzoCarte.map((c) => c.anime))]
    .map((a) => [a, nelMazzoCarte.filter((c) => c.anime === a).length] as const)
    .sort((a, b) => b[1] - a[1]);
  // con le regole del gioco il campione ha una sola forma: la più forte (quella che costava di più)
  const formeDettaglio = dettaglio
    ? [...(forme.get(dettaglio.id) ?? [])].sort((a, b) => b.supplemento - a.supplemento).slice(0, 1)
    : [];

  return (
    <main
      className="mx-auto max-w-5xl space-y-4 p-3 pb-40 pt-8 sm:pb-24 md:p-6 md:pb-6"
      data-testid="basi-editor"
    >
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
          <div className="flex flex-wrap items-end gap-x-6 gap-y-2">
            <div className="flex items-end gap-3">
              <div className="flex h-12 items-end gap-1" aria-label={E.curva} role="img">
                {curva.map((n, k) => (
                  <span key={k} className="flex w-5 flex-col items-center gap-0.5">
                    <span className="text-[0.55rem] font-bold muted">{n || ""}</span>
                    <span
                      className="w-full rounded-t-[2px] bg-[#ffd21f]"
                      style={{ height: `${(n / alto) * 1.6}rem`, opacity: n ? 1 : 0.15 }}
                    />
                    <span className="text-[0.6rem] font-bold muted">{k === 5 ? "6+" : k + 1}</span>
                  </span>
                ))}
              </div>
              <span className="text-xs muted">{E.curva}</span>
            </div>
            {animeMazzo.length > 0 && (
              <div className="min-w-0 flex-1 space-y-1" data-testid="editor-per-anime">
                <p className="text-[0.65rem] font-black uppercase muted">{E.perAnime}</p>
                <div className="flex flex-wrap gap-1">
                  {animeMazzo.map(([a, n]) => {
                    const pal = paletteFor(a);
                    return (
                      <span
                        key={a}
                        className="rounded-[3px] px-1.5 py-0.5 text-[0.7rem] font-black text-white"
                        style={{ background: `linear-gradient(90deg, ${pal.from}, ${pal.to})` }}
                      >
                        {pal.label} {n}
                      </span>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
          <div className="grid grid-cols-5 gap-x-2 gap-y-4 pl-2 pt-2 sm:grid-cols-7 lg:max-w-3xl">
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
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="mr-2 text-xl">{fmt(E.collezione, { n: carte.length })}</h2>
          <Link href="/negozio" className="ml-auto text-xs font-bold underline muted">
            {E.pacchetti}
          </Link>
        </div>

        <div className="panel space-y-2 p-3" data-testid="editor-filtri">
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="search"
              className="field min-w-0 flex-1"
              placeholder={E.cerca}
              aria-label={E.cerca}
              value={filtri.cerca}
              data-testid="editor-cerca"
              onChange={(e) => setFiltri((f) => ({ ...f, cerca: e.target.value }))}
            />
            <label className="flex items-center gap-1.5 text-xs font-bold">
              <span className="muted">{E.ordina}</span>
              <select
                className="field py-1"
                value={ordine}
                data-testid="editor-ordina"
                onChange={(e) => setOrdine(e.target.value as Ordine)}
              >
                {ORDINI.map((o) => (
                  <option key={o} value={o}>
                    {E.ordini[o]}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <RigaFiltro titolo={E.filtroAnime}>
            {perAnime.map(([a, n]) => (
              <Pillola
                key={a}
                attiva={filtri.anime === a}
                testId={`editor-anime-${a}`}
                onClick={() => alterna("anime", String(a))}
              >
                {nomeAnime(String(a))} {n}
              </Pillola>
            ))}
          </RigaFiltro>
          <RigaFiltro titolo={E.filtroCosto}>
            {[1, 2, 3, 4, 5, 6]
              .filter((v) => perCosto.has(v))
              .map((v) => (
                <Pillola
                  key={v}
                  attiva={filtri.costo === v}
                  testId={`editor-costo-${v}`}
                  onClick={() => alterna("costo", v)}
                >
                  {v === 6 ? "6+" : v} · {perCosto.get(v)}
                </Pillola>
              ))}
          </RigaFiltro>
          <RigaFiltro titolo={E.filtroRuolo}>
            {ruoli.map((r) => (
              <Pillola
                key={r}
                attiva={filtri.ruolo === r}
                testId={`editor-ruolo-${r}`}
                onClick={() => alterna("ruolo", r)}
              >
                {RUOLI[r] ?? r}
              </Pillola>
            ))}
          </RigaFiltro>
          <div className="flex items-center gap-3 text-xs font-bold">
            <span className="muted" data-testid="editor-risultati">
              {fmt(E.risultati, { n: visibili.length })}
            </span>
            {filtrato && (
              <button
                type="button"
                className="underline"
                data-testid="editor-azzera"
                onClick={() => setFiltri(SENZA_FILTRI)}
              >
                {E.azzera}
              </button>
            )}
          </div>
        </div>

        {visibili.length === 0 ? (
          <p className="muted">{E.nessuna}</p>
        ) : (
          <div className="grid grid-cols-3 gap-x-3 gap-y-5 pl-2 pt-2 sm:grid-cols-5 md:grid-cols-7">
            {visibili.map((c) => {
              const dentro = nelMazzo.has(c.id);
              return (
                <div key={c.id} className="relative space-y-1">
                  <div className={dentro ? "opacity-55" : ""}>
                    <CartaMano
                      carta={c}
                      scelta={dentro}
                      spenta={false}
                      testId={`editor-carta-${c.id}`}
                      ariaLabel={`${c.nome}, ${RUOLI[c.ruolo] ?? c.ruolo}${dentro ? `: ${E.nelMazzo}` : ""}`}
                      onClick={() => tocca(c)}
                    />
                  </div>
                  {dentro && (
                    <span className="pointer-events-none absolute left-1/2 top-1/3 -translate-x-1/2 whitespace-nowrap rounded-full bg-[#7effd0] px-2 py-0.5 text-[0.65rem] font-black text-[#062a1d] shadow">
                      ✓ {E.nelMazzo}
                    </span>
                  )}
                  <button
                    type="button"
                    className="absolute -right-1.5 -top-1.5 grid size-7 place-items-center rounded-full border-2 border-black bg-[#fff3d4] font-serif text-sm font-black italic text-[#1b1407] shadow"
                    aria-label={fmt(E.info, { nome: c.nome })}
                    data-testid={`editor-info-${c.id}`}
                    onClick={() => setDettaglio(c)}
                  >
                    i
                  </button>
                  <p className="truncate text-center text-[0.6rem] font-bold uppercase muted">
                    {RUOLI[c.ruolo] ?? c.ruolo} · {nomeAnime(c.anime)}
                  </p>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {bozza && (
        <div className="fixed inset-x-0 bottom-[calc(3.5rem+env(safe-area-inset-bottom))] z-40 flex sm:bottom-0 items-center gap-3 border-t border-[var(--line-forte)] bg-[#0d1117f2] px-4 py-2.5 backdrop-blur md:hidden">
          <span
            className={`num text-lg ${bozza.carte.length === max ? "text-[#7effd0]" : "text-[#ffd21f]"}`}
            data-testid="editor-barra-conteggio"
          >
            {bozza.carte.length}/{max}
          </span>
          <span className="min-w-0 flex-1 truncate text-sm font-bold">{bozza.nome}</span>
          <button
            className="btn btn-primary"
            disabled={!sporco}
            data-testid="editor-barra-salva"
            onClick={() => void salva()}
          >
            {E.salvaBreve}
          </button>
        </div>
      )}

      {dettaglio && (
        <div
          className="fixed inset-0 z-[60] grid place-items-end bg-black/70 p-0 sm:place-items-center sm:p-4"
          onClick={() => setDettaglio(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label={dettaglio.nome}
            className="panel w-full max-w-lg space-y-3 p-4"
            data-testid="editor-scheda"
            onClick={(e) => e.stopPropagation()}
          >
            <SchedaCarta carta={dettaglio} costo={dettaglio.costo}>
              <p className="text-xs font-bold muted">{nomeAnime(dettaglio.anime)}</p>
            </SchedaCarta>
            {formeDettaglio.length > 0 && (
              <div className="space-y-1" data-testid="editor-scheda-forme">
                <p className="text-[0.65rem] font-black uppercase muted">{E.forme}</p>
                {formeDettaglio.map((f) => (
                  <p key={f.id} className="text-sm">
                    {fmt(E.formaRiga, {
                      nome: f.nome,
                      att: f.att_nuove ?? f.att,
                      dif: f.dif_nuove ?? f.dif,
                      vita: f.vita_nuove ?? f.vita,
                    })}
                  </p>
                ))}
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              {bozza && (
                <button
                  type="button"
                  className={`btn ${nelMazzo.has(dettaglio.id) ? "" : "btn-primary"}`}
                  data-testid="editor-scheda-metti"
                  onClick={() => {
                    tocca(dettaglio);
                    setDettaglio(null);
                  }}
                >
                  {nelMazzo.has(dettaglio.id) ? E.togli : E.metti}
                </button>
              )}
              <button
                type="button"
                className="btn ml-auto"
                data-testid="editor-scheda-chiudi"
                onClick={() => setDettaglio(null)}
              >
                {E.chiudi}
              </button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
