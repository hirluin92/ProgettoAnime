"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { RitrattiMazzo } from "@/components/basi/BasiCornice";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import type { MazzoBasi, MieiBasi } from "@/lib/basi";
import { useProfile } from "@/lib/profile";
import { saveToken } from "@/lib/ws";

const T = it.sceltaDuello;

/** La pagina del Duello (milestone 78): Duello a basi in grande, poi Draft e Asta 7 contro 7. */
export default function DuelloScelta() {
  const router = useRouter();
  const { profile } = useProfile();
  const [volti, setVolti] = useState<MazzoBasi["carte"]>([]);
  const [nome, setNome] = useState("");
  const [errore, setErrore] = useState<string | null>(null);

  useEffect(() => {
    if (profile?.name) setNome((n) => n || profile.name);
  }, [profile]);
  // i volti sulla scheda: quelli del tuo mazzo, altrimenti i capitani dei mazzi pronti
  useEffect(() => {
    const pronti = () =>
      api<MazzoBasi[]>("/api/basi/mazzi")
        .then((ms) => setVolti(ms.map((m) => m.carte[0]).filter((c) => c !== undefined)))
        .catch(() => undefined);
    if (!profile) {
      void pronti();
      return;
    }
    api<MieiBasi>(`/api/basi/miei/${profile.id}`)
      .then((m) => {
        const ids = m.mazzi.find((x) => !x.errori.length)?.carte ?? [];
        const perId = new Map(m.carte.map((c) => [c.id, c]));
        const mie = ids.map((i) => perId.get(i)).filter((c) => c !== undefined);
        if (mie.length) setVolti([...mie].sort((a, b) => b.costo - a.costo));
        else void pronti();
      })
      .catch(() => void pronti());
  }, [profile]);

  const creaAsta = async () => {
    setErrore(null);
    try {
      const r = await api<{ code: string; token: string }>("/api/rooms", {
        method: "POST",
        body: JSON.stringify({ name: nome.trim(), streamer_channel: null, modo: null }),
      });
      saveToken(r.code, r.token);
      router.push(`/stanza/${r.code}`);
    } catch (e) {
      setErrore((e as Error).message);
    }
  };

  return (
    <main className="mx-auto max-w-4xl space-y-5 p-4 pt-10 md:pt-14">
      <header className="space-y-1">
        <h1 className="text-5xl">{T.titolo}</h1>
        <p className="muted">{T.sottotitolo}</p>
      </header>

      {/* la scelta principale: grande, nei colori del santuario */}
      <section
        className="relative overflow-hidden rounded-[14px] bg-[linear-gradient(150deg,#fff1b8,#c8952e_30%,#6a4410_60%,#e8c060)] p-[3px] shadow-[0_0_0_2px_#000,0_14px_30px_#000c]"
        data-testid="scelta-basi"
      >
        <div className="relative overflow-hidden rounded-[11px] bg-[radial-gradient(ellipse_at_80%_0%,#5a1a12,#1a0b08_55%,#0b0605)] p-5 md:p-7">
          <svg
            className="pointer-events-none absolute inset-x-0 top-0 h-6 w-full opacity-90"
            viewBox="0 0 390 24"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path d="M-4 0Q195 12 394 0V8Q195 20-4 8Z" fill="#a8180c" />
          </svg>
          <span className="inline-block rounded-full border border-[#e2bd62] bg-[#140b07] px-2.5 py-0.5 text-[0.65rem] font-black uppercase tracking-[0.2em] text-[#e2bd62]">
            {T.principale}
          </span>
          <div className="mt-3 flex flex-col gap-5 md:flex-row md:items-center">
            <div className="flex-1 space-y-2">
              <h2 className="display text-4xl text-[#fff3d4] md:text-6xl">{T.basiTitolo}</h2>
              <p className="max-w-md text-[#f3e6d6]">{T.basiTesto}</p>
            </div>
            <div className="origin-left scale-125 pl-1 md:origin-center md:scale-150 md:pr-10">
              <RitrattiMazzo carte={volti} n={5} />
            </div>
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <Link
              href="/duello/basi"
              className="grid h-16 min-w-48 place-items-center rounded-[12px] bg-[linear-gradient(150deg,#fff1b8,#c8952e_35%,#6a4410_65%,#e8c060)] p-[3px] shadow-[0_0_0_2px_#000,0_5px_0_#000] transition active:translate-y-[3px] active:shadow-[0_0_0_2px_#000,0_2px_0_#000]"
              data-testid="scelta-basi-gioca"
            >
              <span className="grid size-full place-items-center rounded-[9px] bg-[radial-gradient(ellipse_at_50%_20%,#ff7a4a,#c8200f_55%,#7a0a04)] px-6 font-display text-3xl tracking-wide text-[#fff6dc] [-webkit-text-stroke:3px_#4a0600] [paint-order:stroke_fill]">
                {T.basiGioca.toUpperCase()}
              </span>
            </Link>
            <Link
              href="/duello/basi/mazzi"
              className="text-sm font-bold text-[#e2bd62] underline"
              data-testid="scelta-basi-mazzi"
            >
              {T.basiMazzi}
            </Link>
          </div>
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        <section className="panel flex flex-col gap-3 p-5" data-testid="scelta-draft">
          <h2 className="text-3xl">{T.draftTitolo}</h2>
          <p className="text-sm muted">{T.draftTesto}</p>
          <Link
            href="/duello/draft"
            className="btn btn-primary mt-auto"
            data-testid="scelta-draft-gioca"
          >
            {T.draftGioca}
          </Link>
        </section>
        <section className="panel flex flex-col gap-3 p-5" data-testid="scelta-asta">
          <h2 className="text-3xl">{T.astaTitolo}</h2>
          <p className="text-sm muted">{T.astaTesto}</p>
          <form
            className="mt-auto flex flex-wrap gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              void creaAsta();
            }}
          >
            <input
              className="field min-w-0 flex-1"
              value={nome}
              maxLength={24}
              placeholder={T.astaNome}
              aria-label={T.astaNome}
              data-testid="scelta-asta-nome"
              onChange={(e) => setNome(e.target.value)}
            />
            <button
              className="btn btn-primary"
              disabled={!nome.trim()}
              data-testid="scelta-asta-crea"
            >
              {T.astaCrea}
            </button>
          </form>
          {errore && (
            <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
              {errore}
            </p>
          )}
          <Link href="/con-gli-amici" className="text-xs font-bold underline muted">
            {T.astaEntra}
          </Link>
        </section>
      </div>
    </main>
  );
}
