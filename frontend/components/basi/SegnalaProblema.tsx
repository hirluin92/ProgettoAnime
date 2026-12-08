"use client";

/**
 * «Segnala un problema» nel Duello a basi (milestone 71): segna il registro della partita come
 * segnalato, con una nota facoltativa, e mostra il codice da comunicare.
 */
import { useState } from "react";
import it from "@/i18n/it.json";
import { api } from "@/lib/api";

const S = it.basi.segnala;

export default function SegnalaProblema({ codice }: { codice?: string | null }) {
  const [aperto, setAperto] = useState(false);
  const [nota, setNota] = useState("");
  const [stato, setStato] = useState<"pronto" | "invio" | "fatto" | "errore">("pronto");
  if (!codice) return null;

  const invia = async () => {
    setStato("invio");
    try {
      await api("/api/basi/segnala", {
        method: "POST",
        body: JSON.stringify({ codice, nota: nota.trim() }),
      });
      setStato("fatto");
    } catch {
      setStato("errore");
    }
  };

  if (stato === "fatto")
    return (
      <p
        className="rounded-[5px] border border-[#a3f4db55] bg-[#0f2a2a] p-2 text-xs text-[#e8e2cf]"
        data-testid="basi-segnalato"
      >
        {S.grazie} <b className="font-mono text-sm text-[#ffd21f]">{codice}</b>
        <span className="block text-[0.7rem] text-[#c7cfc4]">{S.spiega}</span>
      </p>
    );
  if (!aperto)
    return (
      <button
        type="button"
        className="text-xs font-bold text-[#ffb494] underline underline-offset-2"
        data-testid="basi-segnala"
        onClick={() => setAperto(true)}
      >
        {S.tasto}
      </button>
    );
  return (
    <div className="space-y-1.5" data-testid="basi-segnala-modulo">
      <label className="block text-xs font-bold text-[#fff3d4]" htmlFor="basi-segnala-nota">
        {S.domanda}
      </label>
      <textarea
        id="basi-segnala-nota"
        className="w-full rounded-[5px] border border-[#e6d6a955] bg-[#0b151b] p-1.5 text-xs text-[#fff3d4]"
        rows={3}
        maxLength={500}
        placeholder={S.esempio}
        value={nota}
        onChange={(e) => setNota(e.target.value)}
        data-testid="basi-segnala-nota"
      />
      <div className="flex items-center gap-2">
        <button
          type="button"
          className="btn btn-primary px-3 py-1 text-xs"
          disabled={stato === "invio"}
          data-testid="basi-segnala-invia"
          onClick={invia}
        >
          {S.invia}
        </button>
        <button type="button" className="text-xs muted" onClick={() => setAperto(false)}>
          {it.basi.annulla}
        </button>
        {stato === "errore" && <span className="text-xs text-[#ff9a8a]">{S.errore}</span>}
      </div>
    </div>
  );
}
