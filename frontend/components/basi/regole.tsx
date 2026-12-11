"use client";

import { createContext, useContext } from "react";
import it from "@/i18n/it.json";

/** Vero quando la partita usa le regole del gioco (le «nuove», milestone 94); falso con le
 * classiche, che restano nel Duello libero e nelle stanze: cambiano testi e pulsanti. */
export const RegoleNuove = createContext(true);
export const useRegoleNuove = () => useContext(RegoleNuove);

/** Il cartellino che ricorda, in partita, che si gioca con le regole classiche. */
export function EtichettaRegoleClassiche() {
  return (
    <span
      className="ml-2 rounded-full border border-[#ffd21f] px-2 py-px text-xs font-black text-[#ffd21f]"
      data-testid="basi-regole-classiche"
    >
      {it.basi.sceltaRegole.inPartita}
    </span>
  );
}
