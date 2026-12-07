"use client";

import dynamic from "next/dynamic";
import type { SegnoArena } from "@/components/basi/ArenaSantuario";
import it from "@/i18n/it.json";
import type { IstanzaView, StatoView } from "@/lib/types/server";

// il motore dell'arena si scarica solo quando qualcuno apre la vista
const ArenaSantuario = dynamic(() => import("@/components/basi/ArenaSantuario"), { ssr: false });

/** come nel file del committente: fino a 4 carte per lato, due file da due; tu in basso (z > 0) */
function posa(i: number, quante: number, lato: number): { x: number; z: number } {
  const verso = lato === 0 ? 1 : -1;
  const x = quante === 1 ? 0 : i % 2 ? 1.04 : -1.04;
  const z = quante <= 2 ? 3.52 : i < 2 ? 2.12 : 4.84;
  return { x, z: verso * z };
}

function Tessera({ ist, rivale }: { ist: IstanzaView; rivale: boolean }) {
  return (
    <div
      className={`relative h-[calc(var(--u,30px)*2.25)] w-[calc(var(--u,30px)*1.8)] overflow-hidden rounded-[4px] border bg-[#23313b] shadow-[0_3px_4px_#000a] ${
        rivale ? "border-[#ffb494]" : "border-[#a3f4db]"
      }`}
      title={ist.carta.nome}
      data-testid="arena-carta"
    >
      {ist.carta.immagine_url && (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={ist.carta.immagine_url}
          alt=""
          className="absolute inset-0 size-full object-cover object-[50%_30%]"
        />
      )}
      <span className="absolute left-0 top-0 rounded-br-[4px] bg-[#101d26f2] px-1 py-0.5 text-[0.65rem] font-black leading-none text-[#fff8db] md:text-sm">
        {ist.potenza}
      </span>
      <span className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-[#08151bf7] to-transparent px-0.5 pt-2 text-center text-[0.5rem] font-bold text-[#fff3d4] md:text-[0.65rem]">
        {ist.carta.nome}
      </span>
    </div>
  );
}

/**
 * Il Duello sull'arena «Santuario della marea»: le carte in campo e, al centro di ogni corsia,
 * il luogo con i totali. Solo da guardare: si gioca dalla plancia sotto.
 */
export default function ArenaDuello({ stato }: { stato: StatoView }) {
  const segni: SegnoArena[] = stato.luoghi.flatMap((luogo, k) => [
    ...[0, 1].flatMap((lato) => {
      const carte = (stato.corsie[k]?.[lato] ?? []).slice(0, 4);
      return carte.map((ist, i) => ({
        chiave: `carta-${ist.uid}`,
        corsia: k,
        ...posa(i, carte.length, lato),
        contenuto: <Tessera ist={ist} rivale={lato === 1} />,
      }));
    }),
    {
      chiave: `luogo-${k}`,
      corsia: k,
      z: 0,
      contenuto: (
        <span className="flex flex-col items-center whitespace-nowrap rounded-[4px] bg-[#101d26e0] px-1.5 py-0.5 text-center leading-tight">
          <span className="max-w-24 truncate text-[0.6rem] font-bold text-[#fff3d4] md:max-w-36 md:text-xs">
            {luogo.nome}
          </span>
          <span className="num text-[0.65rem] font-black md:text-sm">
            <span className="text-[#ffb494]">◆{stato.totali[k]?.[1] ?? 0}</span>{" "}
            <span className="text-[#a3f4db]">▲{stato.totali[k]?.[0] ?? 0}</span>
          </span>
        </span>
      ),
    },
  ]);
  return (
    <div aria-label={it.prova.arena3d.mostra}>
      <ArenaSantuario segni={segni} />
    </div>
  );
}
