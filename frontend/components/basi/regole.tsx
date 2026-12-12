"use client";

import { createContext, useContext } from "react";
import it from "@/i18n/it.json";

/** Vero quando la partita usa le regole del gioco (le «nuove», milestone 94); falso con le
 * classiche, che restano nel Duello libero e nelle stanze: cambiano testi e pulsanti. */
export const RegoleNuove = createContext(true);
export const useRegoleNuove = () => useContext(RegoleNuove);

/** Vero nella prova senza energia (milestone 100): una carta per turno e tributi. Lo dice la
 * plancia, dallo stato della partita: cambia i testi che parlavano di energia. */
export const Tributi = createContext(false);
export const useTributi = () => useContext(Tributi);

/** Il cartellino che ricorda, in partita, che si provano le posizioni (milestone 98). */
export function EtichettaPosizioni() {
  return (
    <span
      className="ml-2 rounded-full border border-[#5fb6ff] px-2 py-px text-xs font-black text-[#5fb6ff]"
      data-testid="basi-regole-posizioni"
    >
      {it.basi.posizioni.inPartita}
    </span>
  );
}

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
