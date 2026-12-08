import Link from "next/link";
import JsonLd from "@/components/JsonLd";
import it from "@/i18n/it.json";
import { QUIZ_ANIME, fmt, metaQuiz } from "@/lib/quizAnime";
import { SITO } from "@/lib/seo";

const H = it.quizAnime.hub;

export const metadata = metaQuiz(H.titolo, fmt(H.descrizione, { n: QUIZ_ANIME.length }), "/quiz");

/** Pagina «Quiz anime» (milestone 72): l'elenco dei quiz per serie, resa dal server. */
export default function QuizHub() {
  return (
    <main className="mx-auto max-w-5xl space-y-6 p-4 pt-6" data-testid="quiz-hub">
      <header className="testata space-y-2">
        <h1 className="text-4xl sm:text-5xl">{H.h1}</h1>
        <p className="max-w-2xl text-[0.95rem] font-medium muted">{H.intro}</p>
      </header>
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {QUIZ_ANIME.map((q) => (
          <li key={q.slug}>
            <Link
              href={`/quiz/${q.slug}`}
              className="panel flex h-full flex-col gap-1 p-3 transition hover:-translate-y-0.5"
              data-testid={`quiz-link-${q.slug}`}
            >
              <span className="font-bold leading-tight">
                {fmt(it.quizAnime.pagina.h1, { anime: q.nome })}
              </span>
              <span className="text-xs muted">
                {fmt(H.personaggi, { n: q.personaggi.length })}
                {q.anno ? ` · ${q.anno}` : ""}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <section className="panel space-y-2 p-4">
        <h2 className="text-xl font-bold">{H.altriGiochi}</h2>
        <p className="text-sm muted">{H.altriGiochiTesto}</p>
        <Link href="/sfide" className="btn">
          {it.seo.briciole.sfide}
        </Link>
      </section>
      <JsonLd
        dati={{
          "@context": "https://schema.org",
          "@type": "ItemList",
          itemListElement: QUIZ_ANIME.map((q, i) => ({
            "@type": "ListItem",
            position: i + 1,
            url: `${SITO}/quiz/${q.slug}`,
            name: fmt(it.quizAnime.pagina.h1, { anime: q.nome }),
          })),
        }}
      />
    </main>
  );
}
