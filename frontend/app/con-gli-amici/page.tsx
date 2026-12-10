import Link from "next/link";
import Guida from "@/components/Guida";
import StanzeAmici from "@/components/StanzeAmici";
import it from "@/i18n/it.json";
import { meta } from "@/lib/seo";

export const metadata = meta("conAmici", "/con-gli-amici");

/** Le stanze con gli amici (asta e torneo, quiz musicale, duello 1 contro 1, streamer). */
export default function ConGliAmiciPage() {
  return (
    <>
      <main
        className="mx-auto grid max-w-7xl items-start gap-10 px-4 pb-6 pt-8 sm:px-5 sm:pt-12 lg:grid-cols-[1fr_1.1fr]"
        style={{ ["--accent" as string]: "var(--magenta)" }}
      >
        <div className="space-y-4">
          <span className="eyebrow">{it.conAmici.eyebrow}</span>
          <h1 className="text-5xl leading-[0.95] sm:text-6xl">{it.conAmici.h1}</h1>
          <p className="max-w-md font-medium muted">{it.conAmici.testo}</p>
          <ol className="grid gap-3 pt-2">
            {it.home.passi.map((p) => (
              <li key={p.n} className="flex items-start gap-3">
                <span className="num grid size-10 shrink-0 place-items-center border-2 border-black bg-carta text-sm text-nero">
                  {p.n}
                </span>
                <span>
                  <b className="display block text-xl tracking-wide">{p.t}</b>
                  <span className="text-sm muted">{p.d}</span>
                </span>
              </li>
            ))}
          </ol>
          <p className="pt-2 text-sm font-medium muted">
            {it.conAmici.amici}:{" "}
            <Link href="/amici" className="font-bold text-carta underline">
              {it.conAmici.amiciLink}
            </Link>
          </p>
        </div>
        <StanzeAmici />
      </main>
      <Guida
        chiave="conAmici"
        briciole={[
          { nome: it.seo.briciole.home, path: "/" },
          { nome: it.conAmici.h1, path: "/con-gli-amici" },
        ]}
      />
    </>
  );
}
