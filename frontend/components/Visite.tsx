"use client";

import { Analytics } from "@vercel/analytics/next";
import { useConsent } from "@/components/CookieBanner";

/**
 * Conteggio delle visite (Vercel Web Analytics, senza cookie). Come gli altri strumenti di analisi
 * parte SOLO se l'utente ha accettato il banner: è quello che promettiamo nel banner e in /info.
 */
export default function Visite() {
  const consent = useConsent();
  if (consent !== "accepted") return null;
  return <Analytics />;
}
