import type { MetadataRoute } from "next";
import { QUIZ_ANIME } from "@/lib/quizAnime";
import { PAGINE, SITO } from "@/lib/seo";

// Solo le pagine pubbliche: niente stanze, replay, overlay, profilo o pagine di sviluppo.
export default function sitemap(): MetadataRoute.Sitemap {
  return [
    ...PAGINE.map((p) => ({
      url: `${SITO}${p.path === "/" ? "" : p.path}`,
      changeFrequency: p.quotidiana ? ("daily" as const) : ("weekly" as const),
      priority: p.priorita,
    })),
    // i quiz per anime (milestone 72)
    { url: `${SITO}/quiz`, changeFrequency: "weekly" as const, priority: 0.8 },
    ...QUIZ_ANIME.map((q) => ({
      url: `${SITO}/quiz/${q.slug}`,
      changeFrequency: "monthly" as const,
      priority: 0.7,
    })),
  ];
}
