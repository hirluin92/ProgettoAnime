"use client";

import Caricamento from "@/components/Caricamento";
import { motion } from "framer-motion";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { fmt } from "@/components/duello/DuelloBoard";
import Icon from "@/components/Icon";
import AnimeSearch from "@/components/quiz/AnimeSearch";
import RisultatoPopup from "@/components/quiz/RisultatoPopup";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import { useProfile } from "@/lib/profile";
import {
  FONTI,
  FORMATI,
  SOGLIE_INDIZI_ANIMEDLE,
  STAGIONI,
  quadratini,
  type AnimedleEsito,
  type AnimedleStato,
  type IndizioAnimedle,
  type FeedbackAnimedle,
  type SoluzioneAnime,
  type VoceAnime,
  leggiVisti,
  segnaVisto,
} from "@/lib/quiz";

interface Riga {
  anime: VoceAnime;
  feedback: FeedbackAnimedle;
  serie?: boolean; // stessa serie, altra stagione
}

const COLONNE = [
  "anno",
  "episodi",
  "voto",
  "studio",
  "generi",
  "formato",
  "fonte",
  "stagione",
] as const;
const NOMI = it.quiz.animedle.colonne as Record<string, string>;
function colore(esito: string, vicino?: boolean) {
  if (esito === "uguale") return "bg-[#35d68a] border-black text-black";
  if (esito === "parziale" || vicino) return "bg-[#ffd21f] border-black text-black";
  return "bg-[#201f26] border-[rgb(243_236_221/0.18)] text-white";
}

function Cella({
  i,
  esito,
  vicino,
  children,
}: {
  i: number;
  esito: string;
  vicino?: boolean;
  children: React.ReactNode;
}) {
  return (
    <motion.div
      initial={{ rotateX: 90, opacity: 0 }}
      animate={{ rotateX: 0, opacity: 1 }}
      transition={{ delay: 0.15 + i * 0.16, duration: 0.45 }}
      className={`grid min-h-[4.2rem] place-items-center border-2 px-1.5 py-1 text-center text-[0.8rem] font-black leading-tight ${colore(esito, vicino)}`}
      data-esito={esito}
    >
      {children}
    </motion.div>
  );
}

function Frecce({ esito }: { esito: string }) {
  if (esito === "piu") return <Icon name="arrowup" className="size-5" />;
  if (esito === "meno") return <Icon name="arrowdown" className="size-5" />;
  return null;
}

function RigaView({ r }: { r: Riga }) {
  const f = r.feedback;
  return (
    <div
      className="grid grid-cols-[7.5rem_repeat(8,minmax(4.6rem,1fr))] items-stretch gap-1.5"
      data-testid="animedle-riga"
    >
      <motion.div
        initial={{ opacity: 0, x: -10 }}
        animate={{ opacity: 1, x: 0 }}
        className="flex items-center border-2 border-black bg-carta px-2 text-[0.8rem] font-black leading-tight text-nero"
      >
        <span className="min-w-0">
          <span className="line-clamp-3">{r.anime.nome}</span>
          {r.serie && (
            <span className="mt-0.5 block text-[0.65rem] font-black uppercase tracking-wide text-[#b3200f]">
              {it.quiz.stessaSerieBreve}
            </span>
          )}
        </span>
      </motion.div>
      {(["anno", "episodi", "voto"] as const).map((c, i) => (
        <Cella key={c} i={i} esito={f[c].esito} vicino={f[c].vicino}>
          <span className="flex flex-col items-center">
            <span className="text-base">{c === "voto" ? `${f[c].valore}/100` : f[c].valore}</span>
            <Frecce esito={f[c].esito} />
          </span>
        </Cella>
      ))}
      <Cella i={3} esito={f.studio.esito}>
        {f.studio.valori.join(", ") || "—"}
      </Cella>
      <Cella i={4} esito={f.generi.esito}>
        <span className="text-[0.7rem]">
          {f.generi.valori.map((g, k) => (
            <span key={g} className={f.generi.giusti.includes(g) ? "" : "opacity-60"}>
              {(it.quiz.generiNomi as Record<string, string>)[g] ?? g}
              {k < f.generi.valori.length - 1 ? ", " : ""}
            </span>
          ))}
        </span>
      </Cella>
      <Cella i={5} esito={f.formato.esito}>
        {FORMATI[f.formato.valore] ?? f.formato.valore}
      </Cella>
      <Cella i={6} esito={f.fonte.esito}>
        {FONTI[f.fonte.valore] ?? f.fonte.valore}
      </Cella>
      <Cella i={7} esito={f.stagione.esito}>
        {STAGIONI[f.stagione.valore] ?? f.stagione.valore}
      </Cella>
    </div>
  );
}

const chiave = (giorno: string) => `arena.animedle.${giorno}`;

export default function AnimedleGame({ libero }: { libero: boolean }) {
  const { profile, loading, reload } = useProfile();
  const [stato, setStato] = useState<AnimedleStato | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [righe, setRighe] = useState<Riga[]>([]);
  const [finito, setFinito] = useState(false);
  const [vinto, setVinto] = useState(false);
  const [crediti, setCrediti] = useState(0);
  const [soluzione, setSoluzione] = useState<SoluzioneAnime | null>(null);
  const [indizi, setIndizi] = useState<IndizioAnimedle[]>([]);
  const [errore, setErrore] = useState<string | null>(null);
  const [copiato, setCopiato] = useState(false);
  const [popup, setPopup] = useState(false);
  const massimo = stato?.tentativi_max ?? 8;

  const avvia = useCallback(async () => {
    setErrore(null);
    setRighe([]);
    setFinito(false);
    setVinto(false);
    setCrediti(0);
    setSoluzione(null);
    setIndizi([]);
    try {
      if (libero) {
        const n = await api<{ token: string; tentativi_max: number }>("/api/quiz/animedle/nuovo", {
          method: "POST",
          body: JSON.stringify({ visti: leggiVisti("animedle") }),
        });
        segnaVisto("animedle", n.token);
        setToken(n.token);
        setStato({
          giorno: "",
          tentativi_max: n.tentativi_max,
          tentativi_fatti: 0,
          finito: false,
          vinto: false,
          serie: 0,
          crediti: 0,
          indizi: [],
          bersaglio: null,
        });
        return;
      }
      const q = profile ? `?profile_id=${profile.id}` : "";
      const s = await api<AnimedleStato>(`/api/quiz/animedle/stato${q}`);
      setStato(s);
      setFinito(s.finito);
      setVinto(s.vinto);
      setCrediti(s.crediti);
      setSoluzione(s.bersaglio);
      setIndizi(s.indizi);
      const salvato = window.localStorage.getItem(chiave(s.giorno));
      if (salvato) setRighe(JSON.parse(salvato) as Riga[]);
    } catch (e) {
      setErrore((e as Error).message);
    }
  }, [libero, profile]);

  useEffect(() => {
    if (!loading) void avvia();
  }, [loading, avvia]);

  const ETICHETTE = it.quiz.indiziAnimedle as Record<string, string>;
  const prossimaSoglia = SOGLIE_INDIZI_ANIMEDLE.find((n) => n > righe.length) ?? null;
  const provati = useMemo(() => new Set(righe.map((r) => r.anime.id)), [righe]);

  const prova = async (a: VoceAnime) => {
    if (!stato || finito) return;
    setErrore(null);
    try {
      const esito = await api<AnimedleEsito>("/api/quiz/animedle/guess", {
        method: "POST",
        body: JSON.stringify({
          anime_id: a.id,
          profile_id: !libero && profile ? profile.id : undefined,
          token: libero ? token : undefined,
          n: righe.length + 1,
        }),
      });
      const nuove = [...righe, { anime: a, feedback: esito.feedback, serie: !!esito.stessa_serie }];
      if (esito.stessa_serie && !esito.finito)
        setErrore(it.quiz.stessaSerie.replace("{nome}", a.nome));
      setRighe(nuove);
      setIndizi(esito.indizi);
      if (!libero && stato.giorno)
        window.localStorage.setItem(chiave(stato.giorno), JSON.stringify(nuove));
      if (esito.finito) {
        setTimeout(() => {
          setFinito(true);
          setPopup(true);
          setVinto(esito.giusto);
          setCrediti(esito.crediti);
          setSoluzione(esito.bersaglio);
          if (esito.crediti) void reload();
          void aggiornaSerie();
        }, 1900);
      }
    } catch (e) {
      setErrore((e as Error).message);
    }
  };

  const aggiornaSerie = async () => {
    if (libero || !profile) return;
    try {
      setStato(await api<AnimedleStato>(`/api/quiz/animedle/stato?profile_id=${profile.id}`));
    } catch {
      /* la serie si aggiorna al prossimo caricamento */
    }
  };

  const arrenditi = async () => {
    try {
      const s = await api<SoluzioneAnime>("/api/quiz/animedle/arrenditi", {
        method: "POST",
        body: JSON.stringify({ profile_id: !libero && profile ? profile.id : undefined, token }),
      });
      setSoluzione(s);
      setFinito(true);
      setPopup(true);
    } catch (e) {
      setErrore((e as Error).message);
    }
  };

  const condividi = async () => {
    const testo = `${it.quiz.animedle.titolo} ${stato?.giorno ?? ""} ${vinto ? righe.length : "X"}/${massimo}\n${righe
      .map((r) => quadratini(r.feedback))
      .join("\n")}`;
    try {
      await navigator.clipboard.writeText(testo);
      setCopiato(true);
      setTimeout(() => setCopiato(false), 2500);
    } catch {
      setErrore(it.quiz.copiaNonRiuscita);
    }
  };

  if (loading || !stato)
    return <Caricamento titolo={it.seo.animedle.h1} testo={errore ?? undefined} />;

  return (
    <main className="mx-auto max-w-7xl space-y-5 p-4 pt-6" data-testid="animedle">
      <header className="testata flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1">
          <span className="eyebrow">{libero ? it.quiz.allenamento : it.quiz.delGiorno}</span>
          <h1 className="text-4xl sm:text-5xl">{it.quiz.animedle.titolo}</h1>
          <p className="max-w-2xl text-[0.95rem] font-medium muted">{it.quiz.animedle.intro}</p>
        </div>
        <div className="flex gap-2">
          <Link href={libero ? "/sfide/animedle" : "/sfide/animedle?libero=1"} className="btn">
            {libero ? it.quiz.delGiorno : it.quiz.allenamento}
          </Link>
          {libero && (
            <button className="btn" onClick={() => void avvia()} data-testid="animedle-nuovo">
              {it.quiz.nuova}
            </button>
          )}
        </div>
      </header>

      {!libero && !profile && <p className="balloon text-sm">{it.quiz.senzaProfilo}</p>}

      <section className="panel space-y-3 p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span data-testid="animedle-tentativi" className="num text-base">
            {fmt(it.quiz.tentativi, { n: righe.length, max: massimo })}
          </span>
          {!libero && stato.serie > 0 && (
            <span className="chip">
              <Icon name="flame" className="size-4 text-orange-400" />
              {fmt(it.quiz.serie, { n: stato.serie })}
            </span>
          )}
        </div>
        {(indizi.length > 0 || (!finito && prossimaSoglia !== null)) && (
          <div
            className="space-y-2 border-2 border-dashed border-[var(--line-forte)] bg-black/20 p-3"
            data-testid="animedle-indizi"
          >
            {indizi.length > 0 && (
              <ul className="flex flex-wrap items-center gap-2">
                {indizi.map((i) =>
                  i.k === "copertina" ? (
                    <li key={i.k} className="flex items-center gap-2">
                      <b className="text-sm text-cyan-200">{ETICHETTE[i.k]}:</b>
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={i.v}
                        alt=""
                        referrerPolicy="no-referrer"
                        className="h-24 rounded-lg border border-white/20 object-cover"
                        style={{ filter: `blur(${finito ? 0 : 7}px)` }}
                      />
                    </li>
                  ) : (
                    <li key={i.k} className="chip px-3 py-1 text-[0.9rem]">
                      <b className="text-cyan-200">{ETICHETTE[i.k] ?? i.k}:</b> {i.v}
                    </li>
                  ),
                )}
              </ul>
            )}
            {!finito && prossimaSoglia !== null && (
              <p className="text-xs muted">
                {fmt(it.quiz.prossimoIndizio, { n: prossimaSoglia - righe.length })}
              </p>
            )}
          </div>
        )}
        {!finito && (
          <AnimeSearch onScegli={(a) => void prova(a)} esclusi={provati} testId="animedle-cerca" />
        )}
        {errore && (
          <p
            role="alert"
            className="border-2 border-[#ffd21f] bg-[#ffd21f]/10 p-2 text-sm font-bold text-amber-200"
          >
            {errore}
          </p>
        )}
        <p className="text-center text-xs muted lg:hidden">{it.quiz.animedle.scorri}</p>
        <div className="overflow-x-auto pb-2">
          <div className="min-w-[56rem] space-y-1.5">
            <div className="grid grid-cols-[7.5rem_repeat(8,minmax(4.6rem,1fr))] gap-1.5 px-1 text-center text-[0.7rem] font-extrabold uppercase tracking-widest muted">
              <span className="text-left">{it.quiz.animedle.colonne.anime}</span>
              {COLONNE.map((c) => (
                <span key={c}>{NOMI[c]}</span>
              ))}
            </div>
            {[...righe].reverse().map((r) => (
              <RigaView key={r.anime.id} r={r} />
            ))}
            {righe.length === 0 && (
              <p className="vuoto my-2 text-sm font-bold">{it.quiz.animedle.vuoto}</p>
            )}
          </div>
        </div>
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs muted">
          <li className="flex items-center gap-1.5">
            <i className="size-3 border border-black bg-[#35d68a]" />{" "}
            {it.quiz.animedle.legendaGiusto}
          </li>
          <li className="flex items-center gap-1.5">
            <i className="size-3 border border-black bg-[#ffd21f]" />{" "}
            {it.quiz.animedle.legendaVicino}
          </li>
          <li className="flex items-center gap-1.5">
            <i className="size-3 border border-white/30 bg-[#201f26]" />{" "}
            {it.quiz.animedle.legendaNo}
          </li>
          <li className="flex items-center gap-1.5">
            <Icon name="arrowup" className="size-3.5" /> {it.quiz.animedle.legendaFreccia}
          </li>
        </ul>
        {!finito && righe.length > 0 && (
          <button
            className="min-h-11 text-sm font-bold underline muted"
            onClick={() => void arrenditi()}
          >
            {it.quiz.arrenditi}
          </button>
        )}
      </section>

      {soluzione && (
        <RisultatoPopup
          finito={finito}
          aperto={popup}
          onApri={() => setPopup(true)}
          onChiudi={() => setPopup(false)}
          vinto={vinto}
          nome={soluzione.titolo_en || soluzione.titolo}
          dettaglio={`${soluzione.titolo} · ${soluzione.anno}`}
          immagine={soluzione.cover}
          crediti={crediti}
          copiato={copiato}
          onCondividi={() => void condividi()}
          libero={libero}
          onNuova={() => {
            setPopup(false);
            void avvia();
          }}
          testId="animedle"
        />
      )}
    </main>
  );
}
