import Link from "next/link";
import QuizAnimeScelta from "@/components/quiz/QuizAnimeScelta";
import it from "@/i18n/it.json";
import { metaQuiz } from "@/lib/quizAnime";

const H = it.quizAnime.hub;

export const metadata = metaQuiz(H.titolo, H.descrizione, "/quiz");

/** «Quiz anime» (milestone 72): il quiz dei personaggi, di tutti gli anime o di una serie. */
export default function QuizAnimePage() {
  return (
    <main className="mx-auto max-w-4xl space-y-6 p-4 pt-6" data-testid="quiz-hub">
      <header className="testata space-y-2">
        <h1 className="text-4xl sm:text-5xl">{H.h1}</h1>
        <p className="max-w-2xl text-[0.95rem] font-medium muted">{H.intro}</p>
      </header>

      <section className="panel p-4 sm:p-5">
        <QuizAnimeScelta />
      </section>

      <section className="space-y-2">
        <h2 className="text-2xl font-bold">{H.comeTitolo}</h2>
        {H.come.map((t) => (
          <p key={t} className="text-[0.95rem] muted">
            {t}
          </p>
        ))}
        <Link href="/quiz/one-piece" className="text-sm font-bold underline">
          {H.onePiece}
        </Link>
      </section>

      <section className="panel space-y-2 p-4">
        <h2 className="text-xl font-bold">{H.altriGiochi}</h2>
        <p className="text-sm muted">{H.altriGiochiTesto}</p>
        <div className="flex flex-wrap gap-2">
          <Link href="/sfide" className="btn">
            {it.seo.briciole.sfide}
          </Link>
          <Link href="/duello" className="btn btn-primary">
            {it.quizAnime.pagina.duello}
          </Link>
        </div>
      </section>
    </main>
  );
}
