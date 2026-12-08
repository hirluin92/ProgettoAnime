"use client";

import Script from "next/script";
import { useEffect, useState } from "react";
import { useConsent } from "@/components/CookieBanner";
import { GA_ID, sitoVero } from "@/lib/googleAnalytics";

type Finestra = Window & Record<string, unknown>;

/**
 * Google Analytics 4 (milestone 73): parte SOLO se l'utente ha accettato il banner, come gli altri
 * strumenti di analisi; senza segnali pubblicitari. Se il consenso viene ritirato si ferma e
 * cancella i suoi cookie.
 */
export default function GoogleAnalytics() {
  const consent = useConsent();
  const [host, setHost] = useState("");
  useEffect(() => setHost(window.location.hostname), []);

  useEffect(() => {
    if (consent === "accepted" || !sitoVero(host)) return;
    (window as unknown as Finestra)[`ga-disable-${GA_ID}`] = true;
    for (const c of document.cookie.split(";")) {
      const nome = c.split("=")[0].trim();
      if (nome.startsWith("_ga")) {
        document.cookie = `${nome}=; Max-Age=0; path=/; domain=.${host.replace(/^www\./, "")}`;
        document.cookie = `${nome}=; Max-Age=0; path=/`;
      }
    }
  }, [consent, host]);

  if (consent !== "accepted" || !sitoVero(host)) return null;
  return (
    <>
      <Script
        src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`}
        strategy="afterInteractive"
      />
      <Script id="ga-init" strategy="afterInteractive">
        {`window['ga-disable-${GA_ID}']=false;window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}window.gtag=gtag;gtag('js',new Date());gtag('config','${GA_ID}',{allow_google_signals:false,allow_ad_personalization_signals:false});`}
      </Script>
    </>
  );
}
