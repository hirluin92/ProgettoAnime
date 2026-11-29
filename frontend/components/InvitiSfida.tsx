"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import it from "@/i18n/it.json";
import { chiudiInvito, invitiRicevuti, type Invito } from "@/lib/amici";
import { getProfileId, useProfile } from "@/lib/profile";

const OGNI_MS = 8000;

/** Avviso in basso: un amico ti ha sfidato a duello. Controlla ogni pochi secondi, solo con un account. */
export default function InvitiSfida() {
  const { profile } = useProfile();
  const router = useRouter();
  const [inviti, setInviti] = useState<Invito[]>([]);
  const attivo = !!profile?.username;

  useEffect(() => {
    if (!attivo || !getProfileId()) return;
    let vivo = true;
    const giro = () => {
      if (document.hidden) return;
      invitiRicevuti()
        .then((r) => vivo && setInviti(r))
        .catch(() => undefined);
    };
    giro();
    const t = setInterval(giro, OGNI_MS);
    return () => {
      vivo = false;
      clearInterval(t);
    };
  }, [attivo]);

  const invito = inviti[0];
  if (!invito) return null;

  const chiudi = () => {
    setInviti((l) => l.filter((i) => i.id !== invito.id));
    chiudiInvito(invito.id).catch(() => undefined);
  };
  const entra = () => {
    chiudi();
    router.push(`/stanza/${invito.codice}`);
  };

  return (
    <div
      role="alert"
      aria-label={it.amici.invitoLabel}
      data-testid="invito-sfida"
      className="panel-solido fixed inset-x-3 bottom-20 z-50 mx-auto flex max-w-md flex-wrap items-center gap-2 p-3 md:bottom-4"
    >
      <p className="min-w-0 flex-1 font-bold">
        {it.amici.invitoTitolo.replace("{nome}", invito.da_nome)}
      </p>
      <button className="btn btn-primary min-h-11 px-4" data-testid="invito-entra" onClick={entra}>
        {it.amici.invitoEntra}
      </button>
      <button className="btn min-h-11 px-3" onClick={chiudi}>
        {it.amici.invitoNo}
      </button>
    </div>
  );
}
