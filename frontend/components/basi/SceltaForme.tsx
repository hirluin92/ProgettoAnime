"use client";

import it from "@/i18n/it.json";
import type { CampioneBasi } from "@/lib/basi";
import { useRegoleNuove } from "./regole";

const fmt = (t: string, v: Record<string, string | number>) =>
  t.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));
const F = it.basi.ui.forma;

/** In lobby: per ogni campione del mazzo, la forma che potrà prendere (milestone 67). Il rivale
 * non vede la scelta. `scelte`: campione -> forma; se manca, vale la prima. */
export default function SceltaForme({
  campioni,
  scelte,
  onScegli,
}: {
  campioni: CampioneBasi[];
  scelte: Record<string, string>;
  onScegli: (campione: string, forma: string) => void;
}) {
  const nuove = useRegoleNuove();
  if (!campioni.length) return null;
  return (
    <div className="space-y-2" data-testid="basi-scelta-forme">
      <p className="font-bold">{nuove ? F.scegliNuove : F.scegli}</p>
      <p className="text-xs muted">{nuove ? F.scegliSpiegaNuove : F.scegliSpiega}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        {campioni.map((c) => {
          // regole nuove: una sola forma, la trasformazione più forte (quella che costava di più)
          const forme = nuove
            ? c.forme
                .slice()
                .sort((a, b) => b.supplemento - a.supplemento)
                .slice(0, 1)
            : c.forme;
          const attiva = nuove ? forme[0]?.id : (scelte[c.id] ?? c.forme[0]?.id);
          return (
            <fieldset key={c.id} className="space-y-1 border-2 border-[var(--line-forte)] p-2">
              <legend className="px-1 text-sm font-black">{c.nome}</legend>
              {forme.map((f) => {
                // con le regole nuove ogni forma ha altri numeri: quelli che si giocano davvero
                const n =
                  nuove && f.att_nuove != null
                    ? {
                        att: f.att_nuove,
                        dif: f.dif_nuove ?? f.dif,
                        vita: f.vita_nuove ?? f.vita,
                        testo: f.testo_attiva_nuove ?? f.testo_attiva,
                        passiva: f.testo_passiva_nuove ?? f.testo_passiva,
                      }
                    : {
                        att: f.att,
                        dif: f.dif,
                        vita: f.vita,
                        testo: f.testo_attiva,
                        passiva: f.testo_passiva,
                      };
                return (
                  <label
                    key={f.id}
                    className={`block cursor-pointer rounded-[4px] border p-1.5 text-xs ${
                      attiva === f.id ? "border-[#ffd21f] bg-[#ffd21f14]" : "border-transparent"
                    }`}
                  >
                    {f.immagine_url && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={f.immagine_url}
                        alt=""
                        className="float-right ml-2 h-16 w-12 rounded-[3px] object-cover object-top"
                      />
                    )}
                    <input
                      type="radio"
                      name={`forma-${c.id}`}
                      className="mr-1.5"
                      checked={attiva === f.id}
                      disabled={forme.length === 1}
                      onChange={() => onScegli(c.id, f.id)}
                      data-testid={`basi-forma-${f.id}`}
                    />
                    <b>{f.nome}</b>{" "}
                    <span className="muted">
                      {!nuove && `+${f.supplemento}⚡ · `}
                      {fmt(F.numeri, { att: n.att, dif: n.dif, vita: n.vita })}
                    </span>
                    <span className="block muted">
                      {f.attiva}: {n.testo} {f.passiva}: {n.passiva}
                    </span>
                    <span className="block clear-both" />
                  </label>
                );
              })}
              {forme.length === 1 && !nuove && <p className="text-[0.65rem] muted">{F.unica}</p>}
            </fieldset>
          );
        })}
      </div>
    </div>
  );
}
