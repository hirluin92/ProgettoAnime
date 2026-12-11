"use client";

import { createContext, useContext } from "react";
import it from "@/i18n/it.json";

/** Vero quando la partita usa le regole nuove di prova (milestone 90): cambia testi e pulsanti. */
export const RegoleNuove = createContext(false);
export const useRegoleNuove = () => useContext(RegoleNuove);

/** Il cartellino che ricorda, in partita, che si gioca con le regole nuove. */
export function EtichettaRegoleNuove() {
  return (
    <span
      className="ml-2 rounded-full border border-[#ffd21f] px-2 py-px text-xs font-black text-[#ffd21f]"
      data-testid="basi-regole-nuove"
    >
      {it.basi.sceltaRegole.inPartita}
    </span>
  );
}
