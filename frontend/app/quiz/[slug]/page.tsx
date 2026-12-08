import Link from "next/link";
import { notFound } from "next/navigation";
import JsonLd from "@/components/JsonLd";
import ZoomGame from "@/components/quiz/ZoomGame";
import it from "@/i18n/it.json";
import { QUIZ_ANIME, fmt, genere, metaQuiz, quizDi } from "@/lib/quizAnime";
import { SITO } from "@/lib/seo";

const P = it.quizAnime.pagina;
const RUOLI = P.ruoli as Record<string, string>;

export const dynamicParams = false;
export function generateStaticParams() {
  return QUIZ_ANIME.map((q) => ({ slug: q.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const q = quizDi((await params).slug);
  if (!q) return {};
  const v = { anime: q.nome, n: q.personaggi.length };
  return metaQuiz(fmt(P.titolo, v), fmt(P.descrizione, v), `/quiz/${q.slug}`);
}

/** «Quiz <anime>» (milestone 72): il quiz dei personaggi di una serie, con il testo per chi cerca. */
export default async function QuizAnimePage({ params }: { params: Promise<{ slug: string }> }) {
  const q = quizDi((await params).slug);
  if (!q) notFound();
  const v = { anime: q.nome, n: q.personaggi.length };
  const briciole = [
    { nome: it.seo.briciole.home, path: "/" },
    { nome: it.seo.briciole.quiz, path: "/quiz" },
    { nome: fmt(P.h1, v), path: `/quiz/${q.slug}` },
  ];
  const fatti: [string, string][] = [
    [P.titoloOriginale, q.titolo],
    [P.anno, q.anno ? String(q.anno) : ""],
    [P.studio, q.studio.join(", ")],
    [P.episodi, q.episodi ? String(q.episodi) : ""],
    [P.generi, q.generi.map(genere).join(", ")],
  ];
  return (
    <main className="mx-auto max-w-4xl space-y-6 p-4 pt-6" data-testid="quiz-anime">
      <nav aria-label="Percorso" className="text-sm font-bold">
        <ol className="flex flex-wrap items-center gap-x-2">
          {briciole.map((b, i) => (
            <li key={b.path} className="flex items-center gap-2">
              {i > 0 && (
                <span aria-hidden="true" className="muted">
                  /
                </span>
              )}
              {i < briciole.length - 1 ? (
                <Link href={b.path} className="underline muted hover:text-white">
                  {b.nome}
                </Link>
              ) : (
                <span aria-current="page">{b.nome}</span>
              )}
            </li>
          ))}
        </ol>
      </nav>
      <header className="testata space-y-2">
        <h1 className="text-4xl sm:text-5xl">{fmt(P.h1, v)}</h1>
        <p className="max-w-2xl text-[0.95rem] font-medium muted">{fmt(P.sottotitolo, v)}</p>
      </header>

      <section className="panel p-4 sm:p-5">
        <ZoomGame gioco="personaggio" libero serie={{ id: q.serie, nome: fmt(P.h1, v) }} />
      </section>

      <section className="space-y-2">
        <h2 className="text-2xl font-bold">{fmt(P.comeTitolo, v)}</h2>
        {P.come.map((t) => (
          <p key={t} className="text-[0.95rem] muted">
            {fmt(t, v)}
          </p>
        ))}
      </section>

      <section className="space-y-2">
        <h2 className="text-2xl font-bold">{fmt(P.personaggiTitolo, v)}</h2>
        <ul className="flex flex-wrap gap-2" data-testid="quiz-personaggi">
          {q.personaggi.map((p) => (
            <li key={p.nome} className="chip">
              {p.nome}
              {RUOLI[p.ruolo] && <span className="ml-1 text-xs muted">· {RUOLI[p.ruolo]}</span>}
            </li>
          ))}
        </ul>
      </section>

      <section className="space-y-2">
        <h2 className="text-2xl font-bold">{P.animeTitolo}</h2>
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
          {fatti
            .filter(([, x]) => x)
            .map(([k, x]) => (
              <div key={k} className="contents">
                <dt className="font-bold">{k}</dt>
                <dd className="muted">{x}</dd>
              </div>
            ))}
        </dl>
        <p className="text-xs muted">{P.fonte}</p>
      </section>

      <section className="panel space-y-2 p-4">
        <p className="text-sm">{P.giocaAncora}</p>
        <Link href="/duello" className="btn btn-primary">
          {P.duello}
        </Link>
      </section>

      <section className="space-y-2">
        <h2 className="text-2xl font-bold">{P.altri}</h2>
        <ul className="flex flex-wrap gap-2">
          {QUIZ_ANIME.filter((x) => x.slug !== q.slug).map((x) => (
            <li key={x.slug}>
              <Link href={`/quiz/${x.slug}`} className="chip hover:text-white">
                {fmt(P.h1, { anime: x.nome })}
              </Link>
            </li>
          ))}
        </ul>
        <Link href="/quiz" className="text-sm font-bold underline">
          {P.tutti}
        </Link>
      </section>

      <JsonLd
        dati={{
          "@context": "https://schema.org",
          "@type": "BreadcrumbList",
          itemListElement: briciole.map((b, i) => ({
            "@type": "ListItem",
            position: i + 1,
            name: b.nome,
            item: `${SITO}${b.path === "/" ? "" : b.path}`,
          })),
        }}
      />
    </main>
  );
}
