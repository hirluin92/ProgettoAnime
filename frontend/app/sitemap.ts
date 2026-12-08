import type { MetadataRoute } from "next";
import { PAGINE, SITO } from "@/lib/seo";

// Solo le pagine pubbliche: niente stanze, replay, overlay, profilo o pagine di sviluppo.
export default function sitemap(): MetadataRoute.Sitemap {
  return [
    ...PAGINE.map((p) => ({
      url: `${SITO}${p.path === "/" ? "" : p.path}`,
      changeFrequency: p.quotidiana ? ("daily" as const) : ("weekly" as const),
      priority: p.priorita,
    })),
    // quiz anime (milestone 72)
    { url: `${SITO}/quiz`, changeFrequency: "weekly" as const, priority: 0.8 },
    { url: `${SITO}/quiz/one-piece`, changeFrequency: "monthly" as const, priority: 0.6 },
  ];
}
