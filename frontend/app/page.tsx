import Guida from "@/components/Guida";
import Home, { Collezione } from "@/components/Home";
import JsonLd from "@/components/JsonLd";
import LinkSfide from "@/components/LinkSfide";
import it from "@/i18n/it.json";
import { APP_NAME } from "@/lib/constants";
import { conNome, meta, SITO } from "@/lib/seo";

export const metadata = meta("home", "/");

export default function HomePage() {
  return (
    <>
      <Home />
      <LinkSfide />
      <Collezione />
      <Guida chiave="home" />
      <JsonLd
        dati={{
          "@context": "https://schema.org",
          "@graph": [
            {
              "@type": "Organization",
              "@id": `${SITO}/#organizzazione`,
              name: APP_NAME,
              url: SITO,
              logo: {
                "@type": "ImageObject",
                url: `${SITO}/icons/icon-512.png`,
                width: 512,
                height: 512,
              },
              description: conNome(it.seo.home.descrizione),
            },
            {
              "@type": "WebSite",
              "@id": `${SITO}/#sito`,
              url: SITO,
              name: APP_NAME,
              alternateName: it.seo.nomiAlternativi,
              inLanguage: "it",
              description: conNome(it.seo.home.descrizione),
              publisher: { "@id": `${SITO}/#organizzazione` },
            },
            {
              "@type": ["VideoGame", "WebApplication"],
              "@id": `${SITO}/#gioco`,
              name: APP_NAME,
              url: SITO,
              inLanguage: "it",
              description: conNome(it.seo.home.descrizione),
              genre: ["Gioco di carte", "Strategia"],
              gamePlatform: "Browser web",
              applicationCategory: "GameApplication",
              operatingSystem: "Qualsiasi (browser)",
              playMode: ["SinglePlayer", "MultiPlayer"],
              isAccessibleForFree: true,
              offers: { "@type": "Offer", price: "0", priceCurrency: "EUR" },
              image: `${SITO}/og/home`,
              publisher: { "@id": `${SITO}/#organizzazione` },
            },
          ],
        }}
      />
    </>
  );
}
