import dati from "@/lib/quiz-anime.json";
import it from "@/i18n/it.json";
import type { Metadata } from "next";
import { APP_NAME } from "@/lib/constants";

/** Le serie con una pagina «Quiz <anime>» (milestone 72), da scripts/gen_quiz_anime.py. */
export interface QuizAnime {
  slug: string;
  serie: number;
  nome: string;
  titolo: string;
  titolo_en: string | null;
  anno: number | null;
  studio: string[];
  generi: string[];
  episodi: number | null;
  personaggi: { nome: string; ruolo: string }[];
}

export const QUIZ_ANIME = dati as QuizAnime[];
export const quizDi = (slug: string) => QUIZ_ANIME.find((q) => q.slug === slug);

export const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));

const GENERI = it.quiz.generiNomi as Record<string, string>;
export const genere = (g: string) => GENERI[g] ?? g;

/** Metadati di una pagina dei quiz: titolo, descrizione, canonico e immagine di condivisione. */
export function metaQuiz(titolo: string, descrizione: string, path: string): Metadata {
  const completo = `${titolo} · ${APP_NAME}`;
  const immagine = "/og/personaggio";
  return {
    title: titolo,
    description: descrizione,
    alternates: { canonical: path },
    openGraph: {
      type: "website",
      locale: "it_IT",
      siteName: APP_NAME,
      url: path,
      title: completo,
      description: descrizione,
      images: [{ url: immagine, width: 1200, height: 630, alt: completo }],
    },
    twitter: {
      card: "summary_large_image",
      title: completo,
      description: descrizione,
      images: [immagine],
    },
  };
}
