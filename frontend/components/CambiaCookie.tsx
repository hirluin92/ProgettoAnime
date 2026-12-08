"use client";

import { cambiaScelta } from "@/components/CookieBanner";
import it from "@/i18n/it.json";

/** In /info: riapre il banner dei cookie per cambiare la scelta (milestone 73). */
export default function CambiaCookie() {
  return (
    <button type="button" className="btn" onClick={cambiaScelta} data-testid="cambia-cookie">
      {it.cookie.cambia}
    </button>
  );
}
