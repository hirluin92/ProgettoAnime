"use client";

import Emblema from "@/components/Emblema";
import Icon from "@/components/Icon";
import { CartaMano } from "@/components/basi/BasiCornice";
import { ENSO, FENDENTE, GOCCE } from "@/lib/pennello";
import Link from "next/link";
import { useEffect, useState } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { CartaBasi, MazzoBasi } from "@/lib/basi";
import { APP_NAME } from "@/lib/constants";
import { useProfile } from "@/lib/profile";
import { nomeLega, type RankedStato } from "@/lib/ranked";

const fmt = (s: string, v: Record<string, string | number>) =>
  s.replace(/\{(\w+)\}/g, (_, k) => String(v[k] ?? ""));

const base = (
  id: string,
  nome: string,
  anime: string,
  ruolo: string,
  [costo, att, dif, vita]: number[],
  immagine_url: string,
): CartaBasi =>
  ({
    id,
    nome,
    anime,
    ruolo,
    costo,
    att,
    dif,
    vita,
    immagine_url,
    passiva: "",
    testo_passiva: "",
    attiva: "",
    testo_attiva: "",
  }) as CartaBasi;

// Tre carte vere del Duello a basi (immagini collegate da AniList); i numeri si aggiornano dai mazzi pronti.
const VETRINA: CartaBasi[] = [
  base(
    "son-goku",
    "Son Goku",
    "dragon-ball",
    "lottatore",
    [6, 7, 2, 13],
    "https://s4.anilist.co/file/anilistcdn/character/large/246-wsRRr6z1kii8.png",
  ),
  base(
    "monkey-d-luffy",
    "Monkey D. Luffy",
    "one-piece",
    "capitano",
    [5, 5, 1, 17],
    "https://s4.anilist.co/file/anilistcdn/character/large/b40-MNypXsxSRb1R.png",
  ),
  base(
    "naruto-uzumaki",
    "Naruto Uzumaki",
    "naruto",
    "capitano",
    [5, 5, 1, 15],
    "https://s4.anilist.co/file/anilistcdn/character/large/b17-phjcWCkRuIhu.png",
  ),
];

const SFIDE_VISTE = "sfide-viste";
const oggiRoma = () => new Date().toLocaleDateString("en-CA", { timeZone: "Europe/Rome" });

/**
 * La scena d'apertura, disegnata a inchiostro: un grande cerchio a pennello vermiglio, una lama che
 * entra di taglio con la sua pennellata, schizzi e retino; davanti, tre carte che arrivano una dopo
 * l'altra. I piani si muovono con il puntatore a velocità diverse (parallasse): solo variabili CSS.
 */
function Tavola({ carte }: { carte: CartaBasi[] }) {
  const pos = [
    "left-[4%] top-[20%] w-[31%] -rotate-[10deg]",
    "left-1/2 top-[4%] z-10 w-[37%] -translate-x-1/2",
    "right-[4%] top-[18%] w-[31%] rotate-[9deg]",
  ];
  const profondita = [14, 24, 17];
  const muovi = (e: React.PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty(
      "--px",
      (((e.clientX - r.left) / r.width - 0.5) * 2).toFixed(2),
    );
    e.currentTarget.style.setProperty(
      "--py",
      (((e.clientY - r.top) / r.height - 0.5) * 2).toFixed(2),
    );
  };
  const fermo = (e: React.PointerEvent<HTMLDivElement>) => {
    e.currentTarget.style.setProperty("--px", "0");
    e.currentTarget.style.setProperty("--py", "0");
  };
  return (
    <div
      className="scena mx-auto aspect-[10/9] w-full max-w-[36rem]"
      aria-hidden="true"
      onPointerMove={muovi}
      onPointerLeave={fermo}
    >
      <svg
        viewBox="0 0 400 360"
        className="absolute inset-0 size-full overflow-visible"
        data-piano=""
        style={{ ["--z" as string]: -10 }}
      >
        <defs>
          <pattern id="scena-retino" width="9" height="9" patternUnits="userSpaceOnUse">
            <circle cx="4.5" cy="4.5" r="1.7" fill="#f3ecdd" opacity="0.35" />
          </pattern>
        </defs>
        <circle cx="318" cy="250" r="112" fill="url(#scena-retino)" />
        <g className="scena-enso" style={{ transformOrigin: "200px 176px" }}>
          <g transform="translate(22 -2) scale(5.55)">
            <path d={ENSO} fill="#000" transform="translate(1 1.4)" />
            <path d={ENSO} fill="#e0301f" />
            <path d={GOCCE} fill="#e0301f" />
          </g>
        </g>
      </svg>
      <svg
        viewBox="0 0 400 360"
        className="absolute inset-0 size-full overflow-visible"
        data-piano=""
        style={{ ["--z" as string]: -4 }}
      >
        <g className="scena-lama">
          {/* la pennellata del fendente e la lama */}
          <g transform="translate(34 338) rotate(-41) scale(2.2 2.6)">
            <path d={FENDENTE} fill="#0e0d10" transform="translate(0 -9)" />
          </g>
          <g transform="translate(70 316) rotate(-41)">
            <path
              d="M0 -8 250 -6Q292 -5 322 0 290 7 250 7L0 8Z"
              fill="#f3ecdd"
              stroke="#000"
              strokeWidth="3"
              strokeLinejoin="round"
            />
            <path d="M6 2Q60 6 120 2T240 2Q280 2 300 0L250 6 6 7Z" fill="#0e0d10" opacity="0.22" />
            <rect
              x="-10"
              y="-19"
              width="11"
              height="38"
              rx="3"
              fill="#ffd21f"
              stroke="#000"
              strokeWidth="3"
            />
            <rect
              x="-86"
              y="-8"
              width="77"
              height="16"
              rx="3"
              fill="#0e0d10"
              stroke="#000"
              strokeWidth="3"
            />
            <path
              d="M-80 0l8-7 8 7-8 7zM-62 0l8-7 8 7-8 7zM-44 0l8-7 8 7-8 7zM-26 0l8-7 8 7-8 7z"
              fill="#e0301f"
            />
            <rect
              x="-94"
              y="-10"
              width="9"
              height="20"
              rx="3"
              fill="#ffd21f"
              stroke="#000"
              strokeWidth="3"
            />
          </g>
        </g>
        <g className="scena-schizzo" fill="#0e0d10" stroke="#f3ecdd" strokeWidth="1.2">
          <circle cx="352" cy="46" r="9" />
          <circle cx="374" cy="66" r="4.5" />
          <circle cx="338" cy="24" r="3" />
          <circle cx="40" cy="300" r="6" />
        </g>
      </svg>
      {carte.map((c, i) => (
        <div
          key={c.id}
          className={`absolute ${pos[i]}`}
          data-piano=""
          style={{ ["--z" as string]: profondita[i] }}
        >
          <div className="scena-carta" style={{ ["--i" as string]: i }}>
            <div className="float" style={{ ["--i" as string]: i }}>
              <CartaMano carta={c} scelta={i === 1} spenta={false} />
            </div>
          </div>
        </div>
      ))}
      <span className="absolute -left-1 top-0 z-20" data-piano="" style={{ ["--z" as string]: 30 }}>
        <span
          className="onoma colpo text-[clamp(2.6rem,9vw,4.8rem)]"
          style={{ ["--i" as string]: 13 }}
        >
          {it.home.grido}
        </span>
      </span>
      <span
        className="balloon reveal absolute bottom-[1%] right-0 z-20 text-sm sm:text-base"
        style={{ ["--i" as string]: 16 }}
      >
        {it.home.balloon}
      </span>
    </div>
  );
}

function Vignetta({
  href,
  icon,
  title,
  text,
  accent,
  n,
  className = "",
  grande,
  piccola,
  cta = it.home.vai,
}: {
  href: string;
  icon: string;
  title: string;
  text: string;
  accent: string;
  n: string;
  className?: string;
  grande?: boolean;
  /** tessera compatta: icona, titolo e una riga; niente retino né numero */
  piccola?: boolean;
  cta?: string;
}) {
  if (piccola)
    return (
      <Link
        href={href}
        className={`panel-hover group flex min-h-[4.75rem] items-center gap-2.5 p-2.5 sm:p-3 ${className}`}
        style={{ ["--accent" as string]: accent }}
      >
        <Emblema nome={icon} tinta={accent} className="size-14 sm:size-16" />
        <span className="min-w-0">
          <span className="display block text-xl leading-none sm:text-2xl">{title}</span>
          <span className="mt-1 hidden text-sm font-medium leading-snug muted sm:block">
            {text}
          </span>
        </span>
      </Link>
    );
  return (
    <Link
      href={href}
      className={`panel-hover group relative isolate flex min-h-[9.5rem] flex-col overflow-hidden p-5 ${grande ? "md:p-8" : ""} ${className}`}
      style={{ ["--accent" as string]: accent }}
    >
      {grande && (
        <i
          aria-hidden="true"
          className="retino absolute inset-y-0 right-0 -z-10 w-3/5 opacity-40"
          style={{
            WebkitMaskImage: "linear-gradient(250deg, #000, transparent 75%)",
            maskImage: "linear-gradient(250deg, #000, transparent 75%)",
          }}
        />
      )}
      <span
        aria-hidden="true"
        className={`pointer-events-none absolute -z-10 transition-transform duration-300 group-hover:scale-105 ${
          grande ? "-bottom-6 -right-4 md:-bottom-10 md:-right-6" : "-bottom-5 -right-3"
        }`}
      >
        <Emblema
          nome={icon}
          tinta={accent}
          className={grande ? "size-52 md:size-[22rem]" : "size-32"}
        />
      </span>
      <span className="flex items-center gap-2">
        <span className="num text-sm" style={{ color: accent }}>
          {n}
        </span>
        {grande && (
          <span className="chip border-black bg-carta text-nero">{it.home.principale}</span>
        )}
      </span>
      <span
        className={`display mt-1 block italic leading-[0.95] ${grande ? "text-5xl md:text-7xl" : "text-3xl"}`}
      >
        {title}
      </span>
      <span
        className={`mt-2 block font-medium leading-snug muted ${grande ? "max-w-[19rem] text-base md:max-w-sm md:text-lg" : "max-w-[62%] text-[0.95rem]"}`}
      >
        {text}
      </span>
      {grande ? (
        <span className="btn btn-primary mt-auto w-fit px-7 text-lg">
          <Icon name={icon} className="size-[1.1em]" /> {cta}
        </span>
      ) : (
        <span
          className="display mt-auto flex items-center gap-2 pt-4 text-lg tracking-wider"
          style={{ color: accent }}
        >
          {cta}
          <span
            aria-hidden="true"
            className="inline-block h-[3px] w-8 bg-current transition-all duration-200 group-hover:w-14"
          />
        </span>
      )}
    </Link>
  );
}

/** Per chi ha già un profilo: livello, lega, Kiri, carte e le scorciatoie di tutti i giorni. */
function Bentornato() {
  const { profile } = useProfile();
  const [lega, setLega] = useState<string | null>(null);
  const [sfideNuove, setSfideNuove] = useState(false);
  useEffect(() => {
    setSfideNuove(window.localStorage.getItem(SFIDE_VISTE) !== oggiRoma());
  }, []);
  useEffect(() => {
    if (!profile?.id) return;
    let vivo = true;
    api<RankedStato>(`/api/ranked/${profile.id}`)
      .then(
        (r) => vivo && !r.in_piazzamento && r.partite > 0 && setLega(nomeLega(r.lega, r.divisione)),
      )
      .catch(() => undefined);
    return () => {
      vivo = false;
    };
  }, [profile?.id]);
  if (!profile) return null;
  const voce = "chip !border-[var(--line-forte)] !bg-transparent !text-[0.8rem] !normal-case";
  return (
    <section
      className="panel mt-10 flex flex-wrap items-center gap-x-4 gap-y-3 p-4 sm:p-5"
      data-testid="home-bentornato"
      aria-label={fmt(it.home.bentornato, { nome: profile.name })}
    >
      <p className="display text-2xl leading-none sm:text-3xl">
        {fmt(it.home.bentornato, { nome: profile.name })}
      </p>
      <ul className="flex flex-wrap gap-2 text-sm font-bold">
        <li className={voce}>{fmt(it.home.bLivello, { n: profile.livello })}</li>
        {lega && <li className={voce}>{fmt(it.home.bLega, { lega })}</li>}
        <li className={voce}>{fmt(it.home.bKiri, { n: profile.crediti })}</li>
        <li className={voce}>
          {fmt(it.home.bCarte, { n: profile.collezione.length, tot: profile.collezione_totale })}
        </li>
      </ul>
      <div className="flex flex-wrap gap-2 sm:ml-auto">
        <Link
          href="/duello/basi/mazzi"
          className="btn min-h-11 px-4 text-base"
          data-testid="home-mazzi"
        >
          <Icon name="cards" className="size-[1.1em]" /> {it.home.bMazzi}
        </Link>
        <Link href="/sfide" className="btn min-h-11 px-4 text-base" data-testid="home-sfide-oggi">
          <Icon name="sparkles" className="size-[1.1em]" />{" "}
          {sfideNuove ? it.home.bSfideNuove : it.home.bSfide}
        </Link>
      </div>
    </section>
  );
}

export default function Home() {
  const [carte, setCarte] = useState<CartaBasi[]>(VETRINA);

  useEffect(() => {
    let vivo = true;
    api<MazzoBasi[]>("/api/basi/mazzi")
      .then((ms) => {
        const tutte = new Map(ms.flatMap((m) => m.carte).map((c) => [c.id, c]));
        if (vivo) setCarte(VETRINA.map((c) => tutte.get(c.id) ?? c));
      })
      .catch(() => undefined);
    return () => {
      vivo = false;
    };
  }, []);

  return (
    <main className="mx-auto max-w-7xl px-4 pb-6 pt-6 sm:px-5 sm:pt-10">
      <section className="grid grid-cols-[minmax(0,1fr)] items-center gap-8 lg:grid-cols-[1.05fr_1fr] lg:gap-10">
        <div className="min-w-0 space-y-6">
          <header className="space-y-4">
            <span className="eyebrow reveal" style={{ ["--i" as string]: 0 }}>
              {it.home.eyebrow}
            </span>
            <p
              className="taglio text-grad display italic text-[clamp(4.2rem,19vw,9rem)] leading-[0.84] tracking-normal lg:text-[clamp(5.5rem,10vw,9.5rem)]"
              data-testo={APP_NAME}
              aria-hidden="true"
            >
              <span>{APP_NAME}</span>
              <i aria-hidden="true" />
            </p>
            <h1
              className="reveal display text-[clamp(1.9rem,7.5vw,3.4rem)] leading-[0.95] text-carta"
              style={{ ["--i" as string]: 1 }}
            >
              <span className="sr-only">{APP_NAME}: </span>
              {it.home.h1}
            </h1>
            <p
              className="reveal max-w-xl text-lg font-medium leading-relaxed text-[#dcd5c5]"
              style={{ ["--i" as string]: 2 }}
            >
              {it.home.sottotitolo}
            </p>
          </header>

          <div className="reveal space-y-3" style={{ ["--i" as string]: 3 }}>
            <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
              <Link
                href="/duello/basi"
                className="btn btn-primary min-h-16 w-full px-6 text-xl sm:w-auto"
                data-testid="cta-duello"
              >
                <Icon name="swords" className="size-[1.1em]" /> {it.home.ctaDuello}
              </Link>
              <Link
                href="/quiz"
                className="btn min-h-16 w-full px-5 text-lg sm:w-auto"
                data-testid="cta-quiz"
              >
                <Icon name="sparkles" className="size-[1.1em]" /> {it.home.ctaQuiz}
              </Link>
            </div>
            <p className="text-sm font-bold muted">{it.home.sottoCta}</p>
          </div>
        </div>

        <Tavola carte={carte} />
      </section>

      <Bentornato />

      <section className="mt-16 space-y-6 sm:mt-24" aria-labelledby="home-modi">
        <div>
          <span className="eyebrow">{it.home.modalita}</span>
          <h2 id="home-modi" className="mt-1 text-4xl leading-none sm:text-5xl">
            {it.home.modalitaTitolo}
          </h2>
        </div>
        <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr]">
          {/* il Duello a basi: la porta principale, con le sue varianti sotto */}
          <div
            className="panel-hover relative isolate flex min-h-[15rem] flex-col overflow-hidden p-5 md:p-8"
            style={{ ["--accent" as string]: "#ff5a45" }}
            data-testid="home-duello"
          >
            <i
              aria-hidden="true"
              className="retino absolute inset-y-0 right-0 -z-10 w-3/5 opacity-40"
              style={{
                WebkitMaskImage: "linear-gradient(250deg, #000, transparent 75%)",
                maskImage: "linear-gradient(250deg, #000, transparent 75%)",
              }}
            />
            <span
              aria-hidden="true"
              className="pointer-events-none absolute -bottom-6 -right-4 -z-10 md:-bottom-10 md:-right-6"
            >
              <Emblema nome="swords" tinta="#ff5a45" className="size-52 md:size-[20rem]" />
            </span>
            <span className="num text-sm text-[#ff5a45]">01</span>
            <h3 className="display mt-1 text-5xl italic leading-[0.95] md:text-7xl">
              {it.home.duelloTitolo}
            </h3>
            <p className="mt-2 max-w-[22rem] font-medium leading-snug muted md:max-w-md md:text-lg">
              {it.home.duelloTesto}
            </p>
            <ol className="mt-5 grid max-w-md gap-2.5">
              {it.home.duelloPassi.map((p, i) => (
                <li key={p} className="flex items-start gap-3 font-medium leading-snug">
                  <span className="num grid size-8 shrink-0 place-items-center border-2 border-black bg-carta text-sm text-nero">
                    {i + 1}
                  </span>
                  <span className="pt-1">{p}</span>
                </li>
              ))}
            </ol>
            <div className="mt-auto space-y-4 pt-6">
              <Link href="/duello/basi" className="btn btn-primary w-fit px-7 text-lg">
                <Icon name="swords" className="size-[1.1em]" /> {it.home.ctaDuello}
              </Link>
              <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm font-bold">
                {(
                  [
                    ["/ranked", it.home.rankedTitolo],
                    ["/scala", it.home.scalaTitolo],
                    ["/come-si-gioca", it.home.linkRegole],
                    ["/duello", it.home.linkAltriModi],
                  ] as const
                ).map(([href, testo]) => (
                  <li key={href}>
                    <Link
                      href={href}
                      className="inline-flex min-h-11 items-center underline hover:text-white"
                    >
                      {testo}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <div className="grid gap-6">
            <Vignetta
              href="/quiz"
              icon="sparkles"
              n="02"
              title={it.home.quizTitolo}
              text={it.home.quizTesto}
              accent="#3fd0f0"
            />
            <Vignetta
              href="/sfide"
              icon="trophy"
              n="03"
              title={it.home.sfideTitolo}
              text={it.home.sfideTesto}
              accent="#ffd21f"
            />
            <Vignetta
              href="/con-gli-amici"
              icon="music"
              n="04"
              title={it.home.conAmiciTitolo}
              text={it.home.conAmiciTesto}
              accent="#ff5fa8"
            />
          </div>
        </div>
      </section>
    </main>
  );
}

/** La collezione: album, bustine e mazzi. Sta dopo le sfide di oggi. */
export function Collezione() {
  return (
    <section className="mx-auto mt-14 max-w-7xl px-4 sm:px-5" aria-labelledby="home-collezione">
      <span className="eyebrow">{it.home.collezioneEyebrow}</span>
      <h2 id="home-collezione" className="mt-1 text-4xl leading-none sm:text-5xl">
        {it.home.collezioneTitolo}
      </h2>
      <div className="mt-5 grid gap-4 sm:grid-cols-3">
        <Vignetta
          piccola
          href="/duello/basi/mazzi"
          icon="swords"
          n="05"
          title={it.home.mazziTitolo}
          text={it.home.mazziBreve}
          accent="#ff5a45"
        />
        <Vignetta
          piccola
          href="/album"
          icon="cards"
          n="06"
          title={it.nav.album}
          text={it.home.albumBreve}
          accent="#35d68a"
        />
        <Vignetta
          piccola
          href="/negozio"
          icon="coin"
          n="07"
          title={it.home.negozioTitolo}
          text={it.home.negozioBreve}
          accent="#ffd21f"
        />
      </div>
    </section>
  );
}
