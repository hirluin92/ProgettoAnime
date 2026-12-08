"use client";

import { useState } from "react";
import ZoomGame from "@/components/quiz/ZoomGame";
import it from "@/i18n/it.json";
import { QUIZ_ANIME, fmt } from "@/lib/quizAnime";

const H = it.quizAnime.hub;

/** Il quiz dei personaggi della pagina «Quiz anime»: tutti gli anime o una serie sola. */
export default function QuizAnimeScelta() {
  const [serie, setSerie] = useState<number | undefined>(undefined);
  return (
    <div className="space-y-4">
      <label className="flex flex-wrap items-center gap-2 text-sm font-bold">
        {H.scegli}
        <select
          className="rounded border border-white/20 bg-black/40 px-2 py-1.5"
          value={serie ?? ""}
          onChange={(e) => setSerie(e.target.value ? Number(e.target.value) : undefined)}
          data-testid="quiz-serie"
        >
          <option value="">{H.tutti}</option>
          {QUIZ_ANIME.map((q) => (
            <option key={q.serie} value={q.serie}>
              {fmt(H.personaggi, { nome: q.nome, n: q.personaggi.length })}
            </option>
          ))}
        </select>
      </label>
      <ZoomGame key={serie ?? "tutti"} gioco="personaggio" libero incorporato serie={serie} />
    </div>
  );
}
