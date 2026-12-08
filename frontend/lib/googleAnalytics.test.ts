import { describe, expect, it } from "vitest";
import { sitoVero } from "@/lib/googleAnalytics";

describe("Google Analytics solo sul sito vero", () => {
  it("accetta inkiri.it e www, rifiuta anteprime e sviluppo", () => {
    expect(sitoVero("www.inkiri.it")).toBe(true);
    expect(sitoVero("inkiri.it")).toBe(true);
    expect(sitoVero("progetto-anime.vercel.app")).toBe(false);
    expect(sitoVero("localhost")).toBe(false);
    expect(sitoVero("inkiri.it.evil.com")).toBe(false);
  });
});
