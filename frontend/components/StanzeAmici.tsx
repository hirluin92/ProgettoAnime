"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import Icon from "@/components/Icon";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";
import { saveToken } from "@/lib/ws";

/** Il modulo delle stanze con gli amici: asta e torneo, quiz musicale, duello 1 contro 1, codice. */
export default function StanzeAmici() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [streamer, setStreamer] = useState(false);
  const [channel, setChannel] = useState("");
  const [error, setError] = useState<string | null>(null);

  const create = async (modo?: "quiz" | "duello" | "prova") => {
    setError(null);
    try {
      const r = await api<{ code: string; token: string }>("/api/rooms", {
        method: "POST",
        body: JSON.stringify({
          name,
          streamer_channel: streamer ? channel : null,
          modo: modo === "duello" || modo === "prova" ? modo : null,
        }),
      });
      saveToken(r.code, r.token);
      router.push(modo === "quiz" ? `/stanza/${r.code}?modo=quiz` : `/stanza/${r.code}`);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const join = async () => {
    setError(null);
    try {
      await api(`/api/rooms/${code.trim().toUpperCase()}`);
      router.push(`/stanza/${code.trim().toUpperCase()}`);
    } catch (e) {
      // «non trovata» solo se il server l'ha detto davvero; altrimenti è un problema di rete
      const m = (e as Error).message.toLowerCase();
      setError(
        m.includes("non trovata") || m.includes("404")
          ? it.errori.stanzaNonTrovata
          : it.errori.serverNonRaggiungibile,
      );
    }
  };

  return (
    <section className="panel-vivo space-y-4 p-5 sm:p-7">
      <div>
        <h2 className="text-3xl">{it.home.titolo}</h2>
        <p className="text-sm font-bold muted">{it.home.creaSotto}</p>
      </div>
      <input
        aria-label={it.home.tuoNome}
        placeholder={it.home.tuoNome}
        className="field w-full"
        value={name}
        onChange={(e) => setName(e.target.value)}
      />
      <label className="flex min-h-11 cursor-pointer items-center gap-2.5 text-sm font-medium muted">
        <input
          type="checkbox"
          className="size-5"
          checked={streamer}
          onChange={(e) => setStreamer(e.target.checked)}
        />
        {it.home.stanzaStreamer}
      </label>
      {streamer && (
        <input
          aria-label={it.home.canale}
          placeholder={it.home.canale}
          className="field w-full"
          value={channel}
          onChange={(e) => setChannel(e.target.value)}
        />
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <button
          className="btn btn-primary w-full text-lg"
          disabled={!name.trim() || (streamer && !channel.trim())}
          onClick={() => void create()}
        >
          {it.home.creaStanza}
        </button>
        <button
          className="btn w-full text-lg"
          disabled={!name.trim() || streamer}
          onClick={() => void create("duello")}
          data-testid="crea-duello"
        >
          <Icon name="swords" className="size-[1.2em]" /> {it.home.creaDuello}
        </button>
        <button
          className="btn w-full text-base sm:col-span-2"
          disabled={!name.trim() || (streamer && !channel.trim())}
          onClick={() => void create("quiz")}
          data-testid="crea-quiz"
        >
          <Icon name="music" className="size-[1.2em]" /> {it.home.creaQuiz}
        </button>
      </div>
      <p className="text-xs font-bold muted">{it.home.creaDuelloSotto}</p>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <button
          className="btn min-h-9 px-3 text-sm"
          disabled={!name.trim() || streamer}
          onClick={() => void create("prova")}
          data-testid="crea-prova"
        >
          <span className="chip !py-0 text-[0.6rem]">{it.prova.etichetta}</span>{" "}
          {it.prova.creaProva}
        </button>
        <span className="text-xs muted">{it.prova.creaProvaSotto}</span>
        <Link href="/duello/basi" className="text-xs font-bold underline" data-testid="link-basi">
          {it.basi.link}
        </Link>
      </div>
      {!name.trim() && <p className="text-xs font-bold muted">{it.home.scriviNome}</p>}
      <div className="flex items-center gap-3 text-xs font-black uppercase tracking-[0.2em] muted">
        <span className="h-px flex-1 bg-[var(--line-forte)]" />
        {it.home.oppure}
        <span className="h-px flex-1 bg-[var(--line-forte)]" />
      </div>
      <div className="flex flex-wrap gap-3">
        <input
          aria-label={it.home.codice}
          placeholder={it.home.codice}
          maxLength={5}
          className="field num min-w-[10rem] flex-1 text-center uppercase tracking-[0.3em] placeholder:font-sans placeholder:text-sm placeholder:tracking-normal"
          value={code}
          onChange={(e) => setCode(e.target.value)}
        />
        <button className="btn flex-1" disabled={code.trim().length < 5} onClick={join}>
          {it.home.entraCodice}
        </button>
      </div>
      {error && (
        <p
          role="alert"
          className="border-2 border-rose-400 bg-rose-400/10 p-2 text-sm font-bold text-rose-300"
        >
          {error}
        </p>
      )}
    </section>
  );
}
