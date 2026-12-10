"use client";

import it from "@/i18n/it.json";

/**
 * Il server non ha risposto e non si sa se il profilo c'è: si offre di riprovare, non di crearne
 * uno nuovo (scrivere un nome qui rinominava il profilo vero — milestone 88).
 */
export default function ProfiloNonCaricato({ onRiprova }: { onRiprova: () => void }) {
  return (
    <div className="panel space-y-3 p-4" data-testid="profilo-non-caricato">
      <p role="alert" className="text-sm font-bold text-[#ff5a5a]">
        {it.errori.serverNonRaggiungibile}
      </p>
      <button className="btn" onClick={onRiprova} data-testid="profilo-riprova">
        {it.errori.riprova}
      </button>
    </div>
  );
}
