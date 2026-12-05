"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import { caricaElenco, caricaPersonaggi, caricaSigle, normalizza, type Voce } from "@/lib/quiz";

// Campo di ricerca con suggerimenti: si scrive un titolo (anche in giapponese romanizzato o sigla)
// e si sceglie dall'elenco. Funziona con tastiera (frecce e Invio) e con il tocco.
// Con `sigle` si può rispondere anche con il titolo del brano o con l'artista.

export default function AnimeSearch({
  onScegli,
  esclusi,
  disabilitato,
  testId = "anime-ricerca",
  personaggi,
  sigle,
  tipi,
}: {
  onScegli: (a: Voce) => void;
  esclusi?: Set<number>;
  disabilitato?: boolean;
  testId?: string;
  personaggi?: boolean;
  sigle?: boolean;
  tipi?: string[]; // quali risposte sono ammesse (anime, brano, artista)
}) {
  const [elenco, setElenco] = useState<Voce[]>([]);
  const [nonCarica, setNonCarica] = useState(false);
  const [riprova, setRiprova] = useState(0);
  const [q, setQ] = useState("");
  const [aperto, setAperto] = useState(false);
  const [sel, setSel] = useState(0);
  const ref = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (sigle) {
      Promise.all([caricaElenco(api), caricaSigle(api)])
        .then(([anime, brani]) =>
          setElenco([
            ...anime.map((a): Voce => ({ ...a, tipo: "anime" })),
            ...brani.map((b): Voce => ({
              id: b.id,
              nome: b.nome,
              alt: b.alt,
              k: b.k,
              anno: 0,
              tipo: b.tipo,
            })),
          ]),
        )
        .then(() => setNonCarica(false))
        .catch(() => setNonCarica(true));
      return;
    }
    (personaggi ? caricaPersonaggi(api) : caricaElenco(api))
      .then((e) => {
        setElenco(e);
        setNonCarica(false);
      })
      .catch(() => setNonCarica(true));
  }, [personaggi, sigle, riprova]);

  const risultati = useMemo(() => {
    const n = normalizza(q);
    if (n.length < 1) return [];
    // Si risponde con il nome dell'anime, senza la stagione: una serie compare una volta sola.
    const gruppo = (a: Voce) => `${a.tipo ?? "anime"}-${a.serie ?? `id${a.id}`}`;
    // una serie già provata (ed era sbagliata) non si ripropone con un'altra stagione
    const provate = new Set(
      esclusi?.size
        ? elenco.filter((a) => (a.tipo ?? "anime") === "anime" && esclusi.has(a.id)).map(gruppo)
        : [],
    );
    const trovati = elenco.filter(
      (a) =>
        !((a.tipo ?? "anime") === "anime" && (esclusi?.has(a.id) || provate.has(gruppo(a)))) &&
        (!tipi || tipi.includes(a.tipo ?? "anime")) &&
        a.k.includes(n),
    );
    // prima chi ha proprio quel titolo, poi chi inizia con il testo, poi gli altri
    const voto = (a: Voce) => {
      const titoli = a.k.split(" | ");
      if (titoli.includes(n)) return 0;
      return titoli[0].startsWith(n) ? 1 : 2;
    };
    const voti = new Map(trovati.map((a) => [a, voto(a)]));
    trovati.sort((x, y) => voti.get(x)! - voti.get(y)!);
    // della stessa serie resta la voce migliore (a parità, la più conosciuta: l'elenco è in ordine)
    const uscite = new Set<string>();
    const unici = trovati.filter((a) => !uscite.has(gruppo(a)) && uscite.add(gruppo(a)));
    return unici.slice(0, 8);
  }, [q, elenco, esclusi, tipi]);

  const scegli = (a: Voce) => {
    onScegli(a);
    setQ("");
    setAperto(false);
    setSel(0);
    ref.current?.focus();
  };

  const segnaposto = sigle
    ? it.quiz.stanza.cercaSigla
    : personaggi
      ? it.quiz.cercaPersonaggio
      : it.quiz.cerca;

  return (
    <div className="relative">
      {nonCarica && (
        <p role="alert" className="mb-1 text-sm text-amber-200" data-testid="elenco-non-carica">
          {it.quiz.elencoNonCarica}{" "}
          <button type="button" className="underline" onClick={() => setRiprova((r) => r + 1)}>
            {it.quiz.riprovaElenco}
          </button>
        </p>
      )}
      <input
        ref={ref}
        role="combobox"
        aria-expanded={aperto && risultati.length > 0}
        aria-controls="anime-lista"
        aria-label={segnaposto}
        placeholder={segnaposto}
        autoComplete="off"
        disabled={disabilitato}
        className="field w-full text-lg"
        value={q}
        data-testid={testId}
        onChange={(e) => {
          setQ(e.target.value);
          setAperto(true);
          setSel(0);
        }}
        onFocus={() => setAperto(true)}
        onBlur={() => setTimeout(() => setAperto(false), 150)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setSel((s) => Math.min(risultati.length - 1, s + 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setSel((s) => Math.max(0, s - 1));
          } else if (e.key === "Enter" && risultati[sel]) {
            e.preventDefault();
            scegli(risultati[sel]);
          } else if (e.key === "Escape") setAperto(false);
        }}
      />
      {aperto && risultati.length > 0 && (
        <ul
          id="anime-lista"
          role="listbox"
          className="panel panel-solido absolute inset-x-0 top-full z-30 mt-1 max-h-80 overflow-y-auto p-1"
        >
          {risultati.map((a, i) => (
            <li key={`${a.tipo ?? "x"}-${a.id}`} role="option" aria-selected={i === sel}>
              <button
                type="button"
                className={`flex min-h-11 w-full items-baseline justify-between gap-3 px-3 py-2 text-left ${
                  i === sel ? "bg-carta text-nero" : "hover:bg-white/10"
                }`}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => scegli(a)}
                data-testid="anime-voce"
              >
                <span className="min-w-0">
                  <b className="block truncate">{a.nome}</b>
                  {a.alt && <span className="block truncate text-xs muted">{a.alt}</span>}
                </span>
                <span className="flex shrink-0 items-center gap-2">
                  {a.anno > 0 && <span className="text-xs tabular-nums muted">{a.anno}</span>}
                  {a.tipo && (
                    <span className="chip px-2 py-0 text-[0.65rem]">
                      {it.quiz.stanza.tipoRisposta[a.tipo]}
                    </span>
                  )}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
